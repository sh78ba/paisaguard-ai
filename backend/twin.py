"""Monthly what-if calculations. Values are paise. Reservations never change net worth."""

from calendar import monthrange
from datetime import date
from decimal import ROUND_HALF_UP, Decimal
from types import SimpleNamespace
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

from purchase import shift

Money = Annotated[int, Field(strict=True, ge=0, le=10**12)]
Kind = Literal[
    "Emergency fund",
    "Phone",
    "Laptop",
    "Education",
    "Vacation",
    "Vehicle",
    "Loan repayment",
]
Scenario = Literal[
    "baseline",
    "raise",
    "cut",
    "unemployment",
    "rent",
    "purchase",
    "emi",
    "food",
    "subscription",
    "unexpected",
    "target",
]


class Strict(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)


class GoalInput(Strict):
    kind: Kind
    target: Money = Field(gt=0)
    allocated: Money
    monthly: Money
    deadline: date = Field(strict=False)
    priority: int = Field(ge=1, le=5)

    @model_validator(mode="after")
    def funded(self):
        if self.allocated > self.target:
            raise ValueError("Allocation exceeds target.")
        return self


class Projection(Strict):
    period: Literal[1, 3, 6, 12] = 6
    scenario: Scenario = "baseline"
    amount: Money = 0
    duration: int = Field(default=3, ge=1, le=360)
    incomes: list[Money] = Field(default_factory=list, max_length=12)

    @model_validator(mode="after")
    def check(self):
        if self.incomes and len(self.incomes) != self.period:
            raise ValueError("Enter one income per projected month.")
        return self


def ratio(a, b):
    return (
        str((Decimal(a) / b).quantize(Decimal(".01"), rounding=ROUND_HALF_UP))
        if b
        else None
    )


def months_until(month, deadline):
    y, m = map(int, month.split("-"))
    return (deadline.year - y) * 12 + deadline.month - m


def end(month, offset):
    first = shift(month, offset)
    if not first:
        raise ValueError("Date outside projection range.")
    d = date.fromisoformat(first)
    return d.replace(day=monthrange(d.year, d.month)[1]).isoformat()


def goal_info(g, month):
    left = g.target - g.allocated
    n = months_until(month, g.deadline)
    # Contributions post at month-end. Mid-month deadlines exclude that month.
    if g.deadline.day < monthrange(g.deadline.year, g.deadline.month)[1]:
        n -= 1
    return dict(
        id=g.id,
        kind=g.kind,
        target=g.target,
        allocated=g.allocated,
        monthly=g.monthly,
        deadline=g.deadline.isoformat(),
        priority=g.priority,
        progress=ratio(g.allocated * 100, g.target),
        required=0 if not left else (left + n - 1) // n if n > 0 else None,
        completion=end(month, 0) if not left else None,
    )


def project(s, goals, p):
    month = s["month"]
    costs = s["spending"]
    food = max(0, costs.get("Food & delivery", 0))
    subs = max(0, costs.get("Subscriptions", 0))
    debt = max(0, costs.get("Loan EMI", 0))
    essentials = food + max(0, costs.get("Rent", 0)) + max(0, costs.get("Transport", 0))
    a = p.amount
    kind = p.scenario
    if (kind == "food" and a > food) or (kind == "subscription" and a > subs):
        raise ValueError("Reduction exceeds recorded spending in that category.")
    ordered = sorted(goals, key=lambda g: (g.priority, g.deadline, g.id))
    timeline = [goal_info(g, month) for g in ordered]
    pots = [g.allocated for g in ordered]
    balance = s["balance"]
    reserved = 0
    rows = []
    # Continue beyond the visible window solely to estimate completion dates.
    for i in range(1, 361):
        if i > p.period and all(g["completion"] for g in timeline):
            break
        income = p.incomes[i - 1] if i <= len(p.incomes) else s["income"]
        if kind == "raise":
            income += a
        if kind == "cut":
            income = max(0, income - a)
        if kind == "unemployment" and i <= p.duration:
            income = 0
        extra_emi = a if kind == "emi" and i <= p.duration else 0
        rent = a if kind == "rent" else 0
        reduction = a if kind in ("food", "subscription") else 0
        once = a if kind in ("purchase", "unexpected") and i == 1 else 0
        expense = s["expenses"] + extra_emi + rent + once - reduction
        net = income - expense
        balance += net
        # Draw unassigned reserves, then emergency funds and lower priority goals.
        short = max(0, sum(pots) + reserved - max(0, balance))
        draw = min(short, reserved)
        reserved -= draw
        short -= draw
        if short:
            for j in sorted(
                range(len(pots)),
                key=lambda j: (ordered[j].kind != "Emergency fund", -j),
            ):
                take = min(short, pots[j])
                pots[j] -= take
                short -= take
                if take:
                    timeline[j]["completion"] = None
        cap = max(0, min(net, balance - sum(pots) - reserved))
        target = (
            a
            if kind == "target"
            else sum(min(g.monthly, g.target - pots[j]) for j, g in enumerate(ordered))
        )
        budget = min(cap, target)
        remaining = budget
        for j, g in enumerate(ordered):
            paid = min(g.target - pots[j], remaining, g.monthly)
            pots[j] += paid
            remaining -= paid
            if pots[j] == g.target and not timeline[j]["completion"]:
                timeline[j]["completion"] = end(month, i)
            if i == p.period:
                timeline[j]["projected"] = pots[j]
        if kind == "target":
            reserved += remaining
        if i <= p.period:
            unassigned = balance - sum(pots) - reserved
            emergency = sum(
                pots[j] for j, g in enumerate(ordered) if g.kind == "Emergency fund"
            )
            essential = (
                essentials + rent + debt + extra_emi - (a if kind == "food" else 0)
            )
            rows.append(
                dict(
                    month=end(month, i)[:7],
                    balance=balance,
                    income=income,
                    expenses=expense,
                    net=net,
                    deficit=max(0, -net),
                    debt=debt + extra_emi,
                    savings=balance - s["balance"],
                    allocated=sum(pots),
                    reserve=reserved,
                    available=unassigned,
                    coverage=ratio(max(0, unassigned + emergency), essential),
                    contribution=budget - remaining,
                    target_gap=max(0, target - budget),
                )
            )
    return dict(rows=rows, goals=timeline)


def compare(s, goals, p):
    base = project(s, goals, Projection(period=p.period, incomes=p.incomes))
    changed = project(s, goals, p)
    for before, after in zip(base["rows"], changed["rows"], strict=True):
        after["difference"] = after["savings"] - before["savings"]
        after["available_difference"] = after["available"] - before["available"]
    return dict(baseline=base, modified=changed, scenario=p.scenario)


def plan(s, goals, leaks, records):
    items = []

    def add(key, title, action, potential, assumption):
        record = records.get(key)
        items.append(
            dict(
                key=key,
                title=title,
                action=action,
                potential=potential,
                assumption=assumption,
                state=record.state if record else "Pending",
                confirmed=record.confirmed if record else 0,
            )
        )

    for o in leaks["items"]:
        if o["status"] != "Dismissed" and o["monthly"] > 0:
            add(
                o["id"],
                o["title"],
                o["action"],
                o["monthly"],
                o["reason"] + " " + o["assumptions"],
            )
    essential = sum(
        max(0, s["spending"].get(k, 0))
        for k in ("Rent", "Food & delivery", "Transport", "Loan EMI")
    )
    held = sum(g.allocated for g in goals if g.kind == "Emergency fund")
    if held < essential and s["surplus"] > 0:
        amount = min(
            essential - held,
            max(
                0,
                s["surplus"] - sum(g.monthly for g in goals if g.allocated < g.target),
            ),
        )
        if amount:
            add(
                s["month"] + "-reserve",
                "Build an emergency fund",
                f"Consider reserving ₹{Decimal(amount) / 100:,.2f} from unused monthly surplus.",
                0,
                "One month of essentials and EMI. Moving existing funds creates no new savings.",
            )
    for key, record in records.items():
        if record.confirmed and not any(i["key"] == key for i in items):
            add(
                key,
                record.title,
                "Previously confirmed result",
                0,
                "Original spending evidence has changed.",
            )
    return dict(
        items=items,
        potential=sum(
            i["potential"] for i in items if i["state"] in ("Pending", "Accepted")
        ),
        confirmed=sum(i["confirmed"] for i in items),
    )


def completion(summary, goals, target, months):
    needed = (target + months - 1) // months
    # Existing goals get first claim. No assumption that estimated cuts have happened.
    proposed = SimpleNamespace(
        id=-1,
        kind="Proposed goal",
        priority=6,
        deadline=date.fromisoformat(end(summary["month"], months)),
        target=target,
        allocated=0,
        monthly=target,
    )
    result = project(summary, [*goals, proposed], Projection(period=1))["goals"][-1]
    free = result["projected"]
    return dict(
        target=target,
        months=months,
        required=needed,
        capacity=free,
        gap=max(0, needed - free),
        completion=result["completion"],
    )
