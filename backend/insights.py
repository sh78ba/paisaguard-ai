"""Explainable monthly indicators. The model may rank ideas, never score cash flow."""

import json

import httpx
from sarvamai import SarvamAI
from sarvamai.core.api_error import ApiError

from assistant import money
from db import settings


def health(summary, goals, report):
    income = summary["income"]
    spend = summary["spending"]
    debt = max(0, spend.get("Loan EMI", 0))
    core = debt + sum(
        max(0, spend.get(k, 0)) for k in ("Rent", "Food & delivery", "Transport")
    )
    cash = summary["balance"] - sum(
        g.allocated for g in goals if g.kind != "Emergency fund"
    )
    net = summary["surplus"]
    factors = []
    ideas = []

    def idea(title, reason, page):
        ideas.append(dict(title=title, reason=reason, page=page))

    if income > 0 and core > 0:

        def factor(name, value, maximum, detail):
            factors.append(
                dict(
                    name=name,
                    value=max(0, min(value, maximum)),
                    maximum=maximum,
                    detail=detail,
                )
            )

        factor(
            "Saving",
            40 * net * 5 // income,
            40,
            f"{money(net)} net on {money(income)} income. Full points at 20% saved.",
        )
        factor(
            "Cash buffer",
            35 * cash // (3 * core),
            35,
            f"{money(cash)} after non-emergency earmarks. Full points for three months of essentials and EMI at {money(core)} per month.",
        )
        factor(
            "Loan payments",
            25 - ((50 * debt + income - 1) // income),
            25,
            f"{money(debt)} in recorded EMI. Points decline from 25 at zero to 0 at half of income.",
        )
        if net <= 0:
            idea(
                "Test a smaller budget",
                f"Monthly cash flow is {money(net)}. Compare lower spending in the twin.",
                6,
            )
        if cash < core * 3:
            idea(
                "Build your cash buffer",
                f"Three months of essentials and EMI would require {money(3 * core - cash)} more.",
                6,
            )
        if debt * 4 > income:
            idea(
                "Check your next instalment",
                "Existing EMI exceeds a quarter of income. Compare financing with waiting.",
                5,
            )
    else:
        idea(
            "Complete your monthly records",
            "Record income and essential spending to calculate this month's score.",
            1,
        )
    active = [o for o in report["items"] if o["status"] == "Pending" and o["monthly"]]
    if active:
        top = max(active, key=lambda o: o["monthly"])
        idea(
            top["title"],
            top["action"] + f" Potential this month: {money(top['monthly'])}.",
            4,
        )
    commitments = sum(min(g.monthly, g.target - g.allocated) for g in goals)
    if commitments > max(0, net):
        idea(
            "Revisit goal contributions",
            f"Planned deposits exceed available surplus by {money(commitments - max(0, net))}.",
            6,
        )
    if not ideas:
        idea(
            "Plan your next goal",
            "Compare a new savings target against your expected cash flow.",
            6,
        )
    return dict(
        score=sum(f["value"] for f in factors) if factors else None,
        factors=factors,
        ideas=ideas,
    )


def prioritize(ideas):
    if len(ideas) < 2 or not settings.sarvam_api_key:
        return None
    # Send only broad topic codes, never transaction descriptions or amounts.
    topics = {
        4: "possible spending reduction",
        5: "high debt burden",
        1: "missing records",
    }
    labels = [topics.get(i["page"], i["title"]) for i in ideas]
    tool = {
        "type": "function",
        "function": {
            "name": "prioritize",
            "description": "Choose the most urgent next step for financial stability.",
            "parameters": {
                "type": "object",
                "properties": {
                    "index": {"type": "integer", "enum": list(range(len(ideas)))}
                },
                "required": ["index"],
                "additionalProperties": False,
            },
        },
    }
    try:
        sdk = SarvamAI(
            api_subscription_key=settings.sarvam_api_key.get_secret_value(),
            timeout=settings.sarvam_timeout,
        )
        response = sdk.chat.completions_v2(
            model="sarvam-105b",
            messages=[
                {
                    "role": "system",
                    "content": "Rank these zero-indexed topics. Prioritise a deficit or missing data before discretionary savings. Return one tool call.",
                },
                {"role": "user", "content": json.dumps(dict(enumerate(labels)))},
            ],
            tools=[tool],
            tool_choice="required",
            reasoning_effort=None,
            max_tokens=220,
            request_options={"max_retries": 0},
        )
        fn = response.choices[0].message.tool_calls[0].function
        i = json.loads(fn.arguments)["index"]
        if fn.name == "prioritize" and type(i) is int and 0 <= i < len(ideas):
            return i
    except (
        ApiError,
        httpx.HTTPError,
        ValueError,
        IndexError,
        TypeError,
        KeyError,
        AttributeError,
    ):
        pass
    return None
