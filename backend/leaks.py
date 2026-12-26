"""Monthly, evidence-backed scenarios. All monetary values are integer paise."""

import re
from collections import defaultdict
from hashlib import sha256

from finance import category_spending, month, total_income
from merchants import normalized


def period(label):
    year, m = map(int, label.split("-"))
    return year * 12 + m


def analyze(rows, categories, selected, decisions):
    names = {c.id: c.name for c in categories}
    current = [r for r in rows if month(r) == selected]
    costs = sorted(
        (r for r in current if r.kind == "expense"), key=lambda r: (r.date, r.id)
    )
    net = category_spending(current)
    previous = [r for r in rows if period(month(r)) == period(selected) - 1]
    prior_costs = category_spending(previous)
    # Each category receives at most its net outflow. Each transaction can fund
    # just one scenario, except a subscription split into base fee and increase.
    room = {k: max(0, n) for k, n in net.items()}
    excluded = set()
    opportunities = []

    def add(
        code,
        title,
        evidence,
        reason,
        action,
        assumption,
        estimate,
        category_id,
        recurring=True,
    ):
        fingerprint = repr(
            [
                (r.id, r.amount, r.kind, r.merchant, r.date, r.category_id)
                for r in evidence
            ]
        )
        key = sha256(f"{selected}:{code}:{fingerprint}".encode()).hexdigest()[:24]
        saving = min(max(0, estimate), room[category_id])
        room[category_id] -= saving
        if saving < estimate:
            assumption += " Capped for refunds or amounts counted elsewhere."
        opportunities.append(
            dict(
                id=key,
                type=code,
                title=title,
                reason=reason,
                action=action,
                assumptions=assumption,
                monthly=saving,
                annual=saving * (12 if recurring else 1),
                status=decisions.get(key, "Pending"),
                evidence=[
                    dict(
                        id=r.id,
                        date=r.date.isoformat(),
                        merchant=r.merchant,
                        amount=r.amount,
                        kind=r.kind,
                        reference=r.reference,
                        category=names[r.category_id],
                    )
                    for r in evidence
                ],
            )
        )

    groups = defaultdict(list)
    for r in costs:
        groups[
            r.date, normalized(r.merchant), r.amount, r.account_id, r.category_id
        ].append(r)
    for group in groups.values():
        if len(group) < 2:
            continue
        first = group[0]
        add(
            "duplicate",
            f"Check {first.merchant} charges",
            group,
            "Same date, account, description and amount.",
            "Compare receipts and references before disputing a charge.",
            "Only extra copies are counted, once this month and once in the year. They may be separate purchases.",
            first.amount * (len(group) - 1),
            first.category_id,
            False,
        )
        excluded.update(r.id for r in group[1:])

    for r in costs:
        if r.id in excluded:
            continue
        name = normalized(r.merchant)
        late = re.search(r"\blate (payment )?(fee|charge|penalty)s?\b", name)
        bank = re.search(
            r"\b(bank|atm|sms|maintenance|minimum balance|overdraft|imps|neft|debit card|service|annual|account) (service )?(fee|charge|penalty)s?\b",
            name,
        )
        if late or bank:
            add(
                "late_fee" if late else "bank_charge",
                "Late payment fee" if late else "Bank charge",
                [r],
                "The description matches a late fee."
                if late
                else "The description matches a bank service charge.",
                "Set a reminder before the next due date."
                if late
                else "Check your fee schedule for a lower-cost option.",
                "Avoiding one similar fee would save this amount. No monthly repetition assumed.",
                r.amount,
                r.category_id,
                False,
            )
            excluded.add(r.id)

    matched = set()
    for r in costs:
        if r.id in excluded or names[r.category_id] != "Subscriptions":
            continue
        earlier = [
            t
            for t in previous
            if t.kind == "expense"
            and t.id not in matched
            and t.category_id == r.category_id
            and normalized(t.merchant) == normalized(r.merchant)
            and 23 <= (r.date - t.date).days <= 38
        ]
        if not earlier:
            continue
        old = min(earlier, key=lambda t: abs((r.date - t.date).days - 30))
        matched.add(old.id)
        if prior_costs[r.category_id] <= 0:
            continue
        increase = max(0, r.amount - old.amount)
        if increase:
            add(
                "increase",
                f"{r.merchant} price increase",
                [old, r],
                "This charge exceeds last month’s payment.",
                "Check the plan or ask about the previous rate.",
                "Only the increase is counted, assuming the old price remains available for 12 months.",
                increase,
                r.category_id,
            )
        add(
            "subscription",
            f"Review {r.merchant}",
            [old, r],
            "Similar subscription charges appeared in consecutive months.",
            "Check how often you use it before deciding whether to cancel.",
            "Only if you choose to cancel and the charge would recur monthly."
            + (" Excludes the separately counted increase." if increase else ""),
            r.amount - increase,
            r.category_id,
        )
        excluded.add(r.id)

    for cat, label in names.items():
        expenses = [t for t in costs if t.category_id == cat and t.id not in excluded]
        if not expenses:
            continue
        if label == "Food & delivery":
            delivery = [
                t
                for t in expenses
                if re.search(
                    r"\b(swiggy|zomato|eatsure|ubereats)\b", normalized(t.merchant)
                )
            ]
            if len(delivery) >= 3:
                add(
                    "delivery",
                    "Frequent food delivery",
                    delivery,
                    f"{len(delivery)} delivery charges after excluding possible duplicates.",
                    "Try replacing one order each month.",
                    "One average order per month, before replacement food costs.",
                    sum(t.amount for t in delivery) // len(delivery),
                    cat,
                )
        if label == "Shopping":
            income = total_income(current)
            budget = income // 10
            if income and room[cat] > budget:
                evidence = [
                    t for t in current if t.kind == "income" or t.category_id == cat
                ]
                add(
                    "discretionary",
                    "Discretionary shopping",
                    evidence,
                    "Shopping exceeded 10% of recorded income after adjustments.",
                    "Try a spending cap for optional purchases.",
                    "Illustrative 10% of income cap, repeated monthly. Purchases may be essential.",
                    room[cat] - budget,
                    cat,
                )
        history = prior_costs.get(cat, 0)
        if history > 0 and net[cat] >= history * 2 and net[cat] - history >= 50000:
            evidence = [
                t
                for t in previous + current
                if t.category_id == cat and t.kind in ("refund", "expense")
            ]
            add(
                "spike",
                f"{label} spending spike",
                evidence,
                "At least twice last month’s net spending and at least ₹500 more.",
                "Check for one-off purchases or unexpected charges.",
                "Return to last month’s level once. Only excess beyond other opportunities counts.",
                max(0, room[cat] - history),
                cat,
                False,
            )
    active = [o for o in opportunities if o["status"] != "Dismissed"]
    return dict(
        month=selected,
        count=len(active),
        monthly=sum(o["monthly"] for o in active),
        annual=sum(o["annual"] for o in active),
        items=opportunities,
    )
