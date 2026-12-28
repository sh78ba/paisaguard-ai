"""Scenarios use paise, monthly periods and nominal annual percentage rates."""

from datetime import date
from decimal import ROUND_HALF_UP, Decimal
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator


class Loan(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    principal: int = Field(strict=True, gt=0, le=10**12)
    months: int = Field(strict=True, ge=1, le=360)
    rate: Decimal = Field(ge=0, le=100, decimal_places=4)


class Purchase(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    product: str = Field(min_length=1, max_length=90)
    price: int = Field(strict=True, gt=0, le=10**12)
    date_requested: date
    method: Literal["Cash", "EMI"] = "Cash"
    down: int = Field(default=0, ge=0, strict=True)
    months: int = Field(default=12, ge=1, le=360, strict=True)
    rate: Decimal = Field(default=Decimal("12"), ge=0, le=100, decimal_places=4)
    priority: Literal["Essential", "Planned", "Optional"] = "Planned"
    target: int | None = Field(default=None, ge=0, le=10**12, strict=True)
    reserve: int | None = Field(default=None, ge=0, le=10**12, strict=True)

    @model_validator(mode="after")
    def check_down(self):
        if self.down >= self.price:
            raise ValueError("Down payment must be smaller than the purchase price.")
        return self


def rounded(x):
    return int(x.to_integral_value(rounding=ROUND_HALF_UP))


def amortize(loan):
    rate = loan.rate / 1200
    n = loan.months
    balance = loan.principal
    regular = rounded(
        balance * rate / (1 - (1 + rate) ** (-n)) if rate else Decimal(balance) / n
    )
    total = peak = 0
    for step in range(n):
        due = balance + rounded(balance * rate)
        payment = due if step == n - 1 else min(due, regular)
        total += payment
        balance = due - payment
        peak = max(peak, payment)
    return dict(
        emi=regular,
        final_payment=payment,
        peak=peak,
        total=total,
        interest=total - loan.principal,
    )


def shift(month, offset):
    year, m = map(int, month.split("-"))
    year, m = divmod(year * 12 + m - 1 + offset, 12)
    if not 1 <= year <= 9999:
        return None
    return date(year, m + 1, 1).isoformat()


def simulate(summary, p, goals=()):
    month = summary["month"]
    start = shift(month, 1)
    if not start or p.date_requested.isoformat() < start:
        raise ValueError("Choose a date after the selected ledger month.")
    income = summary["income"]
    balance = summary["balance"]
    spend = summary["spending"]
    essential = sum(
        max(0, spend.get(c, 0)) for c in ("Rent", "Food & delivery", "Transport")
    )
    existing = max(0, spend.get("Loan EMI", 0))
    upcoming = max(0, spend.get("Subscriptions", 0))
    target = income // 10 if p.target is None else p.target
    reserve = essential + existing if p.reserve is None else p.reserve
    # Reserve upcoming subscriptions until payday. Do not deduct them again from monthly cash flow.
    reserve = max(
        reserve, sum(g.allocated for g in goals if g.kind == "Emergency fund")
    ) + sum(g.allocated for g in goals if g.kind != "Emergency fund")
    target = max(target, sum(min(g.monthly, g.target - g.allocated) for g in goals))
    floor = reserve + upcoming
    free = summary["surplus"] - target
    known = income > 0 and any(x > 0 for x in spend.values())
    base = date.fromisoformat(start)
    elapsed = (
        (p.date_requested.year - base.year) * 12 + p.date_requested.month - base.month
    )
    projected = balance + elapsed * free
    loan = amortize(Loan(principal=p.price - p.down, months=p.months, rate=p.rate))
    gap = max(0, p.price + floor - balance)
    wait = None
    if known and free >= 0:
        if gap == 0:
            wait = 0
        elif free:
            wait = (gap + free - 1) // free
    alternative = shift(month, 1 + wait) if wait is not None else None

    def scenario(outlay, payment=0):
        left = projected - outlay
        deficit = max(0, floor - left)
        impact = max(0, payment - free)
        feasible = left >= floor and free >= payment
        return dict(
            remaining=left,
            reserve_shortfall=deficit,
            monthly_goal_gap=impact,
            feasible=feasible if known else None,
        )

    cash = scenario(p.price)
    emi = scenario(p.down, loan["peak"])
    selected = cash if p.method == "Cash" else emi
    if not known:
        explanation = "Insufficient data. Record income and expenses for a representative month first."
    elif selected["feasible"]:
        explanation = "This option preserves the cash buffer and monthly savings target under these assumptions."
    elif selected["reserve_shortfall"]:
        explanation = (
            "The upfront cost would leave less than the protected cash buffer."
        )
    else:
        explanation = "The monthly budget cannot cover this option and the savings target together."
    if known and not selected["feasible"]:
        explanation += (
            " Consider a lower-cost essential substitute."
            if p.priority == "Essential"
            else " Consider waiting or reducing the purchase price."
        )
    assumptions = [
        f"Using {month} closing funds. Each full month before purchase repeats that cash flow after setting aside the savings target. No salary is assumed on the purchase date.",
        "Essentials include rent, food and transport. The buffer covers "
        + (
            "one month of essentials and existing EMI"
            if p.reserve is None
            else "your chosen reserve"
        )
        + " plus upcoming subscriptions, estimated from the selected month.",
        (
            "Savings target defaults to 10% of income."
            if p.target is None
            else "Using your monthly savings target."
        )
        + " Waiting starts at ledger close and uses only surplus above that target.",
        f"EMI comparison uses {p.months} months at {p.rate}% nominal annual interest on a reducing balance. No fees. The highest instalment is used for affordability. Priority does not override the budget.",
    ]
    if goals:
        assumptions.append(
            "The reserve protects other goal allocations and the greater of emergency savings or the selected buffer. The monthly target covers at least the scheduled goal contributions."
        )
    return dict(
        product=p.product,
        price=p.price,
        date=p.date_requested.isoformat(),
        method=p.method,
        priority=p.priority,
        down=p.down,
        balance=balance,
        income=income,
        essential=essential,
        existing_emi=existing,
        upcoming=upcoming,
        target=target,
        reserve=reserve,
        free=free,
        projected=projected,
        cash=cash,
        financed=emi,
        loan=loan,
        total_cost=p.down + loan["total"],
        wait_months=wait,
        alternative=alternative,
        wait_remaining=balance + wait * free - p.price if alternative else None,
        feasible=selected["feasible"],
        explanation=explanation,
        assumptions=assumptions,
    )
