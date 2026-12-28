from datetime import date
from types import SimpleNamespace

import pytest
from pydantic import ValidationError

import agent
import twin
from test_day3 import SUMMARY

MONTH = "2026-11"
GOAL = dict(
    kind="Phone",
    target=2500000,
    monthly=1000000,
    allocated=500000,
    priority=1,
    deadline="2027-01-31",
)


def goal(i, **changes):
    return SimpleNamespace(id=i, **{**GOAL, "deadline": date(2027, 1, 31), **changes})


@pytest.mark.parametrize("n", [1, 3, 6, 12])
def test_periods(n):
    r = twin.compare(
        SUMMARY, [], twin.Projection(period=n, scenario="rent", amount=200000)
    )
    assert len(r["baseline"]["rows"]) == n
    last = r["modified"]["rows"][-1]
    assert last["difference"] == -200000 * n
    assert last["balance"] == 3750000 + 1050000 * n
    assert last["debt"] == 800000


@pytest.mark.parametrize(
    "kind,delta",
    [
        ("raise", 300000),
        ("cut", -300000),
        ("emi", -200000),
        ("food", 300000),
        ("subscription", 300000),
        ("purchase", -100000),
        ("unexpected", -100000),
    ],
)
def test_scenarios(kind, delta):
    r = twin.compare(
        SUMMARY, [], twin.Projection(scenario=kind, period=3, duration=2, amount=100000)
    )
    assert r["modified"]["rows"][-1]["difference"] == delta


def test_negative_and_irregular():
    rows = twin.project(
        SUMMARY, [], twin.Projection(scenario="unemployment", duration=3)
    )["rows"]
    assert rows[2]["balance"] == -6000000 and rows[2]["coverage"] == "0.00"
    assert rows[2]["deficit"] == 3250000 and rows[3]["income"] == 4500000
    data = twin.compare(
        SUMMARY,
        [],
        twin.Projection(
            period=3, incomes=[0, 1000000, 6500000], scenario="cut", amount=2000000
        ),
    )
    assert [r["income"] for r in data["modified"]["rows"]] == [0, 0, 4500000]
    assert data["baseline"]["rows"][-1]["savings"] == -2250000
    with pytest.raises(ValidationError):
        twin.Projection(period=6, incomes=[0])
    with pytest.raises(ValueError):
        twin.project(
            SUMMARY, [], twin.Projection(scenario="subscription", amount=100001)
        )


def test_priority_and_completion():
    goals = [goal(2, priority=2), goal(1)]
    data = twin.project(SUMMARY, goals, twin.Projection(period=1))
    first, second = data["goals"]
    assert first["required"] == 1000000 and first["completion"] == "2027-01-31"
    assert second["completion"] == "2027-03-31"
    assert (first["projected"], second["projected"]) == (1500000, 750000)
    row = data["rows"][0]
    assert row["available"] + row["allocated"] == row["balance"] == 5000000
    assert row["savings"] == row["contribution"] == 1250000
    assert (
        twin.goal_info(goal(1, deadline=date(2026, 12, 15)), MONTH)["required"] is None
    )
    assert twin.goal_info(goal(1, allocated=2500000), MONTH)["required"] == 0
    assert (
        twin.project(SUMMARY, [goal(1, monthly=0)], twin.Projection())["goals"][0][
            "completion"
        ]
        is None
    )


def test_target_earmarks_and_deficit():
    data = twin.compare(
        SUMMARY, [goal(1)], twin.Projection(scenario="target", amount=1200000, period=1)
    )
    row = data["modified"]["rows"][0]
    assert row["difference"] == 0 and row["reserve"] == 200000
    assert row["available_difference"] == -200000
    rows = twin.project(SUMMARY, [goal(1)], twin.Projection(scenario="unemployment"))[
        "rows"
    ]
    assert rows[1]["allocated"] == 0 and rows[1]["balance"] < 0


def test_goal_api(client):
    path = "/api/goals"
    query = "?month=" + MONTH
    assert client.get("/api/planner" + query).status_code == 401
    client.post("/api/demo").raise_for_status()
    key = client.post(path + query, json=GOAL).raise_for_status().json()["id"]
    url = path + "/" + str(key)
    client.put(url + query, json={**GOAL, "monthly": 500000}).raise_for_status()
    assert (
        client.post(
            path + query, json={**GOAL, "target": 5000000, "allocated": 3500000}
        ).status_code
        == 422
    )
    assert client.get("/api/planner" + query).json()["goals"][0]["monthly"] == 500000
    assert client.get("/api/dashboard").json()["summary"] == SUMMARY | {
        "rate": "27.78",
        "spending": {**SUMMARY["spending"], "Shopping": 350000},
    }
    client.post("/api/demo").raise_for_status()
    assert client.get("/api/planner" + query).json()["goals"] == []
    assert client.put(url + query, json=GOAL).status_code == 404
    assert client.delete(url).status_code == 404


def test_actions(client):
    client.post("/api/demo").raise_for_status()

    def plan():
        return client.get("/api/planner?month=" + MONTH).json()["plan"]

    before = plan()
    item = next(x for x in before["items"] if x["potential"])

    def choose(state, confirmed=0):
        return client.put(
            "/api/actions/" + item["key"],
            json=dict(month=MONTH, state=state, confirmed=confirmed),
        )

    assert choose("Completed", 10000).status_code == 422
    choose("Dismissed").raise_for_status()
    assert plan()["potential"] == before["potential"] - item["potential"]
    choose("Accepted").raise_for_status()
    choose("Completed").raise_for_status()
    assert plan()["confirmed"] == 0
    choose("Completed", 10000).raise_for_status()
    choose("Completed", 10000).raise_for_status()
    assert plan()["confirmed"] == 10000
    assert client.get("/api/dashboard").json()["summary"]["balance"] == 3750000
    client.post("/api/demo").raise_for_status()
    assert choose("Accepted").status_code == 404


def test_tools():
    ctx = dict(
        summary=SUMMARY,
        goals=[goal(1)],
        plan=dict(items=[], potential=0, confirmed=0),
        leaks=dict(items=[]),
    )

    def call(name, question, **args):
        return agent.execute(
            name, agent.TOOLS[name][0].model_validate(args), ctx, question
        )

    assert call("get_savings_goals", "goals")[0]["kind"] == "Phone"
    assert call("generate_savings_plan", "delivery", focus="delivery")["potential"] == 0
    ctx["goals"] = []
    r = call(
        "calculate_goal_completion",
        "₹1 lakh in six months",
        amount_rupees=100000,
        months=6,
    )
    assert (r["required"], r["gap"], r["completion"]) == (1666667, 416667, "2027-07-31")
    projection = call(
        "simulate_financial_scenario",
        "job loss for three months",
        scenario="unemployment",
        duration=3,
    )
    assert projection["modified"]["rows"][2]["balance"] < 0
    with pytest.raises(ValueError):
        call(
            "simulate_financial_scenario",
            "increase rent by 2,000",
            scenario="rent",
            amount_rupees=3000,
        )


def test_release_goal_capacity():
    data = twin.completion(SUMMARY, [goal(1, allocated=2000000)], 2000000, 2)
    assert data["capacity"] == 750000
    assert data["completion"] == "2027-01-31"


def test_planner_finishes_with_explanation():
    def complete(**options):
        assert [o["function"]["name"] for o in options["tools"]] == ["explain"]
        fn = SimpleNamespace(name="explain", arguments='{"focus":"budget"}')
        msg = SimpleNamespace(tool_calls=[SimpleNamespace(function=fn)])
        return SimpleNamespace(choices=[SimpleNamespace(message=msg)])

    client = SimpleNamespace(chat=SimpleNamespace(completions_v2=complete))
    report = twin.compare(SUMMARY, [], twin.Projection(scenario="rent", amount=200000))
    assert (
        agent.choose(
            client,
            "rent increase",
            MONTH,
            [dict(tool="simulate_financial_scenario", data=report)],
        )[0]
        == "explain"
    )


def test_no_invented_phone_price():
    result = agent.execute(
        "simulate_purchase",
        agent.Simulation(product="phone"),
        dict(summary=SUMMARY),
        "Should I buy a phone now or wait?",
    )
    assert result["needs_price"] and "price" not in result
    assert "price" in agent.facts("simulate_purchase", result)["overview"]
