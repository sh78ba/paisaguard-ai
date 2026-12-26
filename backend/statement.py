"""Deterministic synthetic statement. Never derived from a user's ledger."""

from io import BytesIO

from reportlab.lib.pagesizes import A4
from reportlab.pdfgen.canvas import Canvas

ROWS = [
    (1, "Neem Labs Salary", 45000),
    (2, "Apartment rent", -12000),
    (3, "Swiggy", -435),
    (4, "HDFC Bank EMI", -8000),
    (5, "Netflix", -799),
    (6, "Swiggy", -525),
    (8, "Spotify", -119),
    (9, "Zomato", -610),
    (10, "Myntra", -6800),
    (11, "Myntra refund", 500),
    (13, "Metro recharge", -500),
    (15, "Swiggy", -390),
    (16, "Card payment", -3500),
    (17, "Reserve transfer", -3000),
    (18, "ATM service charge", -75),
    (19, "Late payment fee", -450),
    (21, "Zomato", -425),
    (21, "Zomato", -425),
    (23, "Indigo Kite Books", -850),
]


def statement():
    buf = BytesIO()
    c = Canvas(buf, pagesize=A4, invariant=1)
    c.setTitle("PaisaGuard | Synthetic statement | Dec 2026")

    def line(x, y, s, size=10, bold=False, right=False):
        c.setFont("Helvetica-Bold" if bold else "Helvetica", size)
        (c.drawRightString if right else c.drawString)(x, y, s)

    c.setFillColorRGB(0.04, 0.19, 0.18)
    c.rect(0, 738, 596, 106, fill=1, stroke=0)
    c.setFillColorRGB(1, 1, 1)
    line(36, 790, "Aranya Demo Bank", 22, True)
    line(36, 764, "SYNTHETIC STATEMENT   /   FICTIONAL DATA ONLY", 9)
    line(558, 790, "01 - 23 DEC 2026", 12, True, True)
    line(558, 764, "SAVINGS    **** 0000", 10, False, True)
    c.setFillColorRGB(0.1, 0.16, 0.2)
    line(36, 700, "Demo account    /    INR", 13, True)
    balance = 37500
    line(558, 700, f"Opening balance    {balance:,.2f}", 11, False, True)
    cols = [
        (36, "Date"),
        (106, "Description"),
        (245, "Reference"),
        (396, "Debit"),
        (467, "Credit"),
        (558, "Balance"),
    ]
    for x, title in cols:
        line(x, 662, title, 9, True, x > 300)
    for i, (day, merchant, amount) in enumerate(ROWS):
        balance += amount
        y = 636 - i * 26
        c.setStrokeColorRGB(0.84, 0.87, 0.86)
        c.line(36, y + 17, 558, y + 17)
        for (x, _), value in zip(
            cols,
            [
                f"2026-12-{day:02}",
                merchant,
                f"PG26{1001 + i}",
                f"{-amount:,.2f}" if amount < 0 else "",
                f"{amount:,.2f}" if amount > 0 else "",
                f"{balance:,.2f}",
            ],
            strict=True,
        ):
            line(x, y, value, 9, False, x > 300)
    c.line(36, 148, 558, 148)
    line(558, 121, f"Closing balance    INR {balance:,.2f}", 12, True, True)
    line(
        36,
        65,
        "PaisaGuard AI    /    Sample for document review only. No real payments or bank details.",
        9,
    )
    line(558, 65, "1 / 1", 9, False, True)
    c.save()
    return buf.getvalue()
