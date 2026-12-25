from collections import defaultdict
from datetime import date
from decimal import ROUND_HALF_UP, Decimal

from db import Account, Category, Transaction


def total_income(rows):
    return sum(t.amount for t in rows if t.kind == "income")


def category_spending(rows):
    totals = defaultdict(int)
    for t in rows:
        if t.kind in ("expense", "refund"):
            totals[t.category_id] += t.amount if t.kind == "expense" else -t.amount
    return dict(totals)


def total_expenses(rows):
    return sum(category_spending(rows).values())


def cash_flow(rows):
    return total_income(rows) - total_expenses(rows)


def savings_rate(rows):
    income = total_income(rows)
    return (
        str(
            (Decimal(cash_flow(rows) * 100) / income).quantize(
                Decimal(".01"), rounding=ROUND_HALF_UP
            )
        )
        if income
        else None
    )


def month(t):
    return t.date.isoformat()[:7]


def trends(rows, months):
    groups = defaultdict(list)
    for t in rows:
        groups[month(t)].append(t)
    return [
        dict(
            month=m,
            income=total_income(groups[m]),
            expenses=total_expenses(groups[m]),
            net=cash_flow(groups[m]),
        )
        for m in months
    ]


def available_balance(accounts, rows, selected):
    return sum(a.opening for a in accounts) + cash_flow(
        [t for t in rows if month(t) <= selected]
    )


def summary(accounts, categories, rows, selected):
    current = [t for t in rows if month(t) == selected]
    names = {c.id: c.name for c in categories}
    return dict(
        month=selected,
        income=total_income(current),
        expenses=total_expenses(current),
        surplus=cash_flow(current),
        rate=savings_rate(current),
        balance=available_balance(accounts, rows, selected),
        spending={names[k]: v for k, v in category_spending(current).items()},
    )


def provision(session, user):
    accounts = [
        Account(user_id=user.id, name=name)
        for name in ["Savings", "Credit card", "Reserve"]
    ]
    categories = [
        Category(user_id=user.id, name=name)
        for name in [
            "Rent",
            "Loan EMI",
            "Food & delivery",
            "Shopping",
            "Transport",
            "Subscriptions",
            "Salary",
            "Internal",
            "Other",
        ]
    ]
    session.add_all(accounts + categories)
    session.flush()
    if not user.demo:
        return
    for m in (9, 10, 11):

        def add(
            day, merchant, value, category, kind="expense", source=0, dest=None, m=m
        ):
            session.add(
                Transaction(
                    user_id=user.id,
                    date=date(2026, m, day),
                    merchant=merchant,
                    amount=value * 100,
                    category_id=categories[category].id,
                    kind=kind,
                    account_id=accounts[source].id,
                    destination_id=accounts[dest].id if dest is not None else None,
                )
            )

        add(1, "Neem Labs • Salary", 45000, 6, "income")
        add(2, "Apartment rent", 12000, 0)
        add(4, "HDFC Bank EMI", 8000, 1)
        add(5, "Reserve transfer", 5000, 7, "transfer", 0, 2)
        add(6, "Netflix", 649, 5)
        add(8, "Spotify", 119, 5)
        add(9, "Cloud storage", 232, 5)
        add(10, "Myntra", 4000, 3, "expense", 1)
        add(13, "Myntra return", 500, 3, "refund", 1)
        add(25, "Card payment", 3500, 7, "repayment", 0, 1)
        for i in range(5):
            add(3 + i * 5, "Metro recharge" if i % 2 else "Uber", 300, 4)
            add(4 + i * 5, "BigBasket", 800, 2)
            add(6 + i * 5, ["Swiggy", "Zomato", "Udupi Cafe"][(i + m) % 3], 500, 2)
