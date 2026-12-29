import { useEffect, useRef, useState } from "react";
import {
  LineChart,
  Line,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
  ReferenceLine,
} from "recharts";
import { GitCompareArrows, RotateCcw, Target } from "lucide-react";
import { Button } from "@/components/ui/button";
import { api, money } from "@/lib/api";

type Goal = {
  id: number;
  kind: string;
  target: number;
  allocated: number;
  monthly: number;
  deadline: string;
  priority: number;
  progress: string;
  required: number | null;
  completion: string | null;
  projected: number;
};
type Action = {
  key: string;
  state: string;
  action: string;
  title: string;
  potential: number;
  assumption: string;
  confirmed: number;
};
type Plan = { items: Action[]; confirmed: number; potential: number };
type Row = {
  month: string;
  balance: number;
  income: number;
  expenses: number;
  net: number;
  deficit: number;
  debt: number;
  savings: number;
  allocated: number;
  reserve: number;
  available: number;
  coverage: string | null;
  contribution: number;
  target_gap: number;
  difference: number;
  available_difference: number;
};
type Path = { rows: Row[]; goals: Goal[] };
type Comparison = { scenario: string; baseline: Path; modified: Path };
type Props = {
  summary: {
    month: string;
    income: number;
    balance: number;
    spending: Record<string, number>;
  };
  busy: boolean;
  run: (fn: () => Promise<void>) => Promise<void>;
};
const scenarios = {
  raise: "Salary increase",
  cut: "Salary reduction",
  unemployment: "Temporary unemployment",
  rent: "Rent increase",
  purchase: "New purchase",
  emi: "New EMI",
  food: "Reduce food costs",
  subscription: "Cancel subscriptions",
  unexpected: "Unexpected expense",
  target: "Change savings target",
};
type Scenario = keyof typeof scenarios;
const kinds = [
  "Emergency fund",
  "Phone",
  "Laptop",
  "Education",
  "Vacation",
  "Vehicle",
  "Loan repayment",
];
const pattern = "[0-9]+([.][0-9]{1,2})?";
function paise(text: string) {
  const [units, fraction = ""] = text.split(".");
  return Number(units + fraction.padEnd(2, "0"));
}
const rupees = (n: number) => (n / 100).toFixed(2);
function Goals({ goals, base }: { goals: Goal[]; base?: Goal[] }) {
  return (
    <div className="day">
      {goals.map((g) => (
        <article className="surface day" key={g.id}>
          <div className="spread">
            <h2>{g.kind}</h2>
            <small>
              Priority {g.priority} · Due {g.deadline}
            </small>
          </div>
          <progress
            value={g.allocated}
            max={g.target}
            aria-label={g.kind + " funded"}
          />
          <div className="spread">
            <span>
              {money(g.allocated)} of {money(g.target)}
            </span>
            <strong>{g.progress}% funded</strong>
          </div>
          <div className="metrics">
            <div>
              <small>Monthly contribution</small>
              {money(g.monthly)}
            </div>
            <div>
              <small>Needed each month</small>
              {g.required === null ? "Deadline too soon" : money(g.required)}
            </div>
            {base && (
              <div>
                <small>Baseline completion</small>
                {base.find((b) => b.id === g.id)?.completion || "Unfunded"}
              </div>
            )}
            <div>
              <small>{base ? "Scenario" : "Estimated"} completion</small>
              {g.completion || "No date within 30 years"}
            </div>
            {base && (
              <div>
                <small>Projected allocation</small>
                {money(g.projected)}
              </div>
            )}
          </div>
        </article>
      ))}
    </div>
  );
}

function Results({ report: r }: { report: Comparison }) {
  const [metric, view] = useState<"balance" | "available" | "net" | "savings">(
    r.scenario === "target" ? "available" : "balance",
  );
  const [index, pick] = useState(r.modified.rows.length - 1);
  const row = r.modified.rows[index],
    base = r.baseline.rows[index];
  const data = r.modified.rows.map((v, i) => ({
    month: v.month,
    Baseline: r.baseline.rows[i][metric],
    Scenario: v[metric],
  }));
  const columns = {
    balance: "Total balance",
    available: "Spendable cash",
    net: "Monthly cash flow",
    savings: "Cumulative savings",
  };
  const details = {
    income: "Income",
    expenses: "Expenses",
    net: "Net cash flow",
    deficit: "Cash-flow deficit",
    debt: "EMI obligations",
    savings: "Cumulative savings",
    balance: "Closing balance",
    allocated: "In goals",
    contribution: "Added to goals",
    reserve: "Other reserves",
    target_gap: "Target shortfall",
    available: "Spendable cash",
  } as const;
  return (
    <div className="day twin">
      <section
        tabIndex={-1}
        aria-label="Projection results"
        className="surface outlook day"
      >
        <div className="spread">
          <div>
            <p>
              {scenarios[r.scenario as Scenario]} · {row.month}
            </p>
            <h2>{money(row[metric])}</h2>
          </div>
          <label>
            Compare
            <select
              value={metric}
              onChange={(e) => view(e.target.value as typeof metric)}
            >
              {Object.entries(columns).map(([k, v]) => (
                <option value={k} key={k}>
                  {v}
                </option>
              ))}
            </select>
          </label>
        </div>
        <div className="legend">
          <span>Baseline · {money(base[metric])}</span>
          <span>Scenario · {money(row[metric])}</span>
        </div>
        <div
          className="projection"
          aria-label="Monthly projections. Choose a month below for all values."
        >
          <ResponsiveContainer width="100%" height="100%">
            <LineChart
              data={data}
              margin={{ right: 20, top: 12 }}
              onClick={(state) => {
                if (
                  state.activeTooltipIndex != null &&
                  data[Number(state.activeTooltipIndex)]
                )
                  pick(Number(state.activeTooltipIndex));
              }}
            >
              <CartesianGrid
                vertical={false}
                stroke="#34383d"
                strokeDasharray="4 5"
              />
              <XAxis
                dataKey="month"
                tickFormatter={(v) => String(v).slice(2)}
                minTickGap={15}
                stroke="#b6bcc4"
                fontSize={11}
              />
              <YAxis
                tickFormatter={money}
                width={80}
                fontSize={11}
                stroke="#b6bcc4"
                tickLine={false}
                axisLine={false}
              />
              <Tooltip
                formatter={(v) => money(Number(v))}
                contentStyle={{
                  background: "#161719",
                  borderColor: "#45494c",
                  borderRadius: 12,
                }}
              />
              <ReferenceLine y={0} stroke="#ac676a" />
              <ReferenceLine
                x={row.month}
                stroke="#96999c"
                strokeDasharray="3 4"
              />
              <Line
                dataKey="Baseline"
                stroke="#b2bafd"
                strokeDasharray="5 5"
                strokeWidth={2}
                isAnimationActive={false}
              />
              <Line
                dataKey="Scenario"
                stroke="#43d6af"
                strokeWidth={3}
                isAnimationActive={false}
              />
            </LineChart>
          </ResponsiveContainer>
        </div>
        <div className="months">
          {data.map((d, i) => (
            <button
              key={d.month}
              aria-pressed={i === index}
              onClick={() => pick(i)}
            >
              {d.month}
            </button>
          ))}
        </div>
        <div className="metrics" aria-live="polite">
          <div>
            <small>Savings change</small>
            {money(row.difference)}
          </div>
          <div>
            <small>Spendable change</small>
            {money(row.available_difference)}
          </div>
          <div>
            <small>Emergency coverage</small>
            {row.coverage === null
              ? "No essential costs"
              : row.coverage + " months"}
          </div>
        </div>
        {row.balance < 0 && (
          <p className="text-amber-300">
            Projected cash is negative. Review the deficit below.
          </p>
        )}
      </section>
      <section className="surface day">
        <h2>Cash flow · {row.month}</h2>
        <table>
          <thead>
            <tr>
              <th>Measure</th>
              <th>Baseline</th>
              <th>Scenario</th>
            </tr>
          </thead>
          <tbody>
            {(Object.keys(details) as (keyof typeof details)[]).map((k) => (
              <tr key={k}>
                <th>{details[k]}</th>
                <td>{money(base[k])}</td>
                <td>{money(row[k])}</td>
              </tr>
            ))}
            <tr>
              <th>Coverage (months)</th>
              <td>{base.coverage ?? "—"}</td>
              <td>{row.coverage ?? "—"}</td>
            </tr>
          </tbody>
        </table>
      </section>
      {r.modified.goals.length > 0 && (
        <>
          <h2>Goal timelines</h2>
          <Goals goals={r.modified.goals} base={r.baseline.goals} />
        </>
      )}
    </div>
  );
}

function Forecast({ summary: s, busy }: Props) {
  const [scenario, select] = useState<Scenario>("rent"),
    [period, horizon] = useState(6),
    [amount, setAmount] = useState("2000"),
    [duration, length] = useState(3),
    [report, show] = useState<Comparison>(),
    [custom, toggle] = useState(false),
    [revision, reset] = useState(0);
  const form = useRef<HTMLFormElement>(null);
  const [live, refresh] = useState(0);
  const [status, info] = useState("Waiting for inputs");
  const [request, compare] = useState(0);
  const focus = useRef(false);
  useEffect(() => {
    let current = true;
    const timer = setTimeout(
      async () => {
        if (!form.current?.checkValidity()) {
          info("Check your inputs to refresh.");
          show(undefined);
          return;
        }
        const incomes = new FormData(form.current)
          .getAll("income")
          .map((v) => paise(String(v)));
        info("Updating forecast…");
        try {
          const next = await api("twin?month=" + s.month, "POST", {
            scenario,
            period,
            duration,
            amount: scenario === "unemployment" ? 0 : paise(amount),
            incomes,
          });
          if (!current) return;
          show(next);
          info("Live estimate");
          if (focus.current)
            requestAnimationFrame(() =>
              document.querySelector<HTMLElement>(".outlook")?.focus(),
            );
        } catch (e) {
          if (current) {
            show(undefined);
            info(e instanceof Error ? e.message : "Forecast unavailable.");
          }
        } finally {
          if (current) focus.current = false;
        }
      },
      focus.current ? 0 : 350,
    );
    return () => {
      current = false;
      clearTimeout(timer);
    };
  }, [s.month, scenario, period, duration, amount, live, request, revision]);
  const ceiling =
    scenario === "food"
      ? s.spending["Food & delivery"]
      : scenario === "subscription"
        ? s.spending.Subscriptions
        : scenario === "cut"
          ? s.income
          : 10000000;
  const max = Math.max(0, (ceiling || 0) / 100);
  function choose(k: Scenario) {
    select(k);
    length(3);
    setAmount(
      k === "subscription"
        ? rupees(Math.max(0, s.spending.Subscriptions || 0))
        : k === "food"
          ? rupees(
              Math.min(100000, Math.max(0, s.spending["Food & delivery"] || 0)),
            )
          : k === "purchase"
            ? "25000"
            : k === "cut"
              ? rupees(Math.min(s.income, 200000))
              : "2000",
    );
  }
  return (
    <div className="twin day">
      <form
        key={revision}
        className="surface day"
        ref={form}
        onChange={() => {
          focus.current = false;
          refresh((x) => x + 1);
          info("Updating forecast…");
        }}
        onSubmit={(e) => {
          e.preventDefault();
          focus.current = true;
          compare((x) => x + 1);
        }}
      >
        <div className="spread">
          <h2>What changes?</h2>
          <small>Starting cash · {money(s.balance)}</small>
        </div>
        <fieldset disabled={busy} className="day">
          <div className="purchase-fields">
            <label>
              Scenario
              <select
                aria-label="Scenario"
                value={scenario}
                onChange={(e) => choose(e.target.value as Scenario)}
              >
                {Object.entries(scenarios).map(([k, v]) => (
                  <option value={k} key={k}>
                    {v}
                  </option>
                ))}
              </select>
            </label>
            <label>
              Projection period
              <select
                aria-label="Projection period"
                value={period}
                onChange={(e) => horizon(Number(e.target.value))}
              >
                {[1, 3, 6, 12].map((n) => (
                  <option key={n} value={n}>
                    {n} month{n > 1 ? "s" : ""}
                  </option>
                ))}
              </select>
            </label>
          </div>
          {scenario !== "unemployment" && (
            <div className="slide">
              <label>
                {["unexpected", "purchase"].includes(scenario)
                  ? "One-time cost"
                  : scenario === "target"
                    ? "Total monthly target"
                    : scenario === "emi"
                      ? "Monthly instalment"
                      : "Monthly change"}{" "}
                (₹)
                <input
                  inputMode="decimal"
                  pattern={pattern}
                  required
                  value={amount}
                  onChange={(e) => setAmount(e.target.value)}
                />
              </label>
              <input
                type="range"
                aria-label="Adjust rupees"
                min="0"
                max={max}
                step="any"
                value={Math.min(max, Number(amount) || 0)}
                onChange={(e) =>
                  setAmount(
                    String(Math.min(max, Math.round(Number(e.target.value)))),
                  )
                }
              />
            </div>
          )}
          {["emi", "unemployment"].includes(scenario) && (
            <label>
              Duration · {duration} months
              <input
                type="range"
                min="1"
                max={scenario === "emi" ? 60 : 12}
                value={duration}
                onChange={(e) => length(Number(e.target.value))}
              />
            </label>
          )}
          {scenario === "target" && (
            <p>
              Contributions use this budget in priority order. Extra funds stay
              reserved. Moving cash does not increase savings.
            </p>
          )}
          <label className="tick">
            <input
              type="checkbox"
              checked={custom}
              onChange={(e) => toggle(e.target.checked)}
            />
            Edit monthly income for both forecasts
          </label>
          {custom && (
            <div className="purchase-fields">
              {Array.from({ length: period }, (_, i) => (
                <label key={i}>
                  Month {i + 1} (₹)
                  <input
                    name="income"
                    defaultValue={rupees(s.income)}
                    required
                    pattern={pattern}
                    inputMode="decimal"
                  />
                </label>
              ))}
            </div>
          )}
          <p>
            Baseline repeats {s.month} income and net expenses. Changes start
            next month. Purchases and unexpected costs apply once. Job loss
            pauses all income. Coverage uses spendable cash and emergency funds
            divided by essentials and EMI.
          </p>
          <div className="spread">
            <Button
              type="button"
              variant="ghost"
              onClick={() => {
                select("rent");
                horizon(6);
                setAmount("2000");
                length(3);
                toggle(false);
                show(undefined);
                reset(revision + 1);
              }}
            >
              <RotateCcw size={16} />
              Reset
            </Button>
            <Button type="submit">
              <GitCompareArrows size={16} />
              {busy ? "Calculating…" : "Compare forecasts"}
            </Button>
          </div>
        </fieldset>
      </form>
      <small role="status">{status}</small>
      {report && (
        <Results
          key={report.scenario + report.modified.rows.length}
          report={report}
        />
      )}
    </div>
  );
}

function PlanView({
  plan,
  change,
}: {
  plan: Plan;
  change?: (a: Action, state: string, confirmed?: number) => void;
}) {
  return (
    <div className="day">
      <div className="surface estimates">
        <div>
          <small>Potential this month</small>
          <b className="block">{money(plan.potential)}</b>
        </div>
        <div>
          <small>Confirmed by you</small>
          <b className="block">{money(plan.confirmed)}</b>
        </div>
        <p>
          Completing an action records progress only. Record any actual savings
          separately. These figures never change ledger balances.
        </p>
      </div>
      {!plan.items.length && (
        <p>
          No matching actions. Add more spending history or check a different
          month.
        </p>
      )}
      {plan.items.map((a) => (
        <article key={a.key} className="surface day">
          <div className="spread">
            <h2>{a.title}</h2>
            <small>{a.state}</small>
          </div>
          <strong>{a.action}</strong>
          <p>{a.assumption}</p>
          <div className="spread">
            <span>Estimate · {money(a.potential)}</span>
            <span>Confirmed · {money(a.confirmed)}</span>
          </div>
          {change && (
            <div className="spread">
              {a.state === "Pending" && (
                <Button onClick={() => change(a, "Accepted")}>Accept</Button>
              )}
              {a.state === "Accepted" && (
                <Button onClick={() => change(a, "Completed")}>Complete</Button>
              )}
              {["Pending", "Accepted"].includes(a.state) && (
                <Button variant="ghost" onClick={() => change(a, "Dismissed")}>
                  Dismiss
                </Button>
              )}
              {a.state === "Completed" && !a.key.endsWith("-reserve") && (
                <form
                  className="spread"
                  onSubmit={(e) => {
                    e.preventDefault();
                    change(
                      a,
                      "Completed",
                      paise(
                        String(new FormData(e.currentTarget).get("actual")),
                      ),
                    );
                  }}
                >
                  <label>
                    Actual savings (₹)
                    <input
                      name="actual"
                      inputMode="decimal"
                      pattern={pattern}
                      required
                      defaultValue={rupees(a.confirmed)}
                    />
                  </label>
                  <Button>Confirm amount</Button>
                </form>
              )}
              {a.state !== "Pending" && !a.confirmed && (
                <Button variant="outline" onClick={() => change(a, "Pending")}>
                  Reopen
                </Button>
              )}
            </div>
          )}
        </article>
      ))}
    </div>
  );
}

export function PlannerCard({ tool, data }: { tool: string; data: unknown }) {
  if (tool === "simulate_financial_scenario")
    return <Results report={data as Comparison} />;
  if (tool === "generate_savings_plan") return <PlanView plan={data as Plan} />;
  if (tool === "get_savings_goals") return <Goals goals={data as Goal[]} />;
  const g = data as {
    target: number;
    months: number;
    required: number;
    capacity: number;
    gap: number;
    completion: string | null;
  };
  return (
    <div className="surface day">
      <h2>
        {money(g.target)} in {g.months} months
      </h2>
      <p>
        Needed per month · {money(g.required)}
        <br />
        Current capacity · {money(g.capacity)}
        <br />
        Monthly gap · {money(g.gap)}
        <br />
        Projected completion · {g.completion || "Unavailable"}
      </p>
    </div>
  );
}

function Planner({
  month,
  actions,
  run,
  busy,
}: {
  month: string;
  actions: boolean;
  run: Props["run"];
  busy: boolean;
}) {
  const [data, set] = useState<{ goals: Goal[]; plan: Plan }>(),
    [editing, edit] = useState<Goal | null>(),
    [failed, fail] = useState(false);
  const path = "planner?month=" + month;
  useEffect(() => {
    let active = true;
    api(path)
      .then((x) => {
        if (active) set(x);
      })
      .catch(() => {
        if (active) fail(true);
      });
    return () => {
      active = false;
    };
  }, [path]);
  function mutate(url: string, method: string, body?: unknown) {
    run(async () => {
      await api(url, method, body);
      edit(undefined);
      set(await api(path));
    });
  }
  if (!data)
    return failed ? (
      <Button onClick={() => run(async () => set(await api(path)))}>
        Retry loading plan
      </Button>
    ) : (
      <p role="status">Reading your ledger…</p>
    );
  if (actions)
    return (
      <fieldset disabled={busy} className="day">
        <PlanView
          plan={data.plan}
          change={(a, state, confirmed = 0) =>
            mutate("actions/" + a.key, "PUT", { month, state, confirmed })
          }
        />
      </fieldset>
    );
  return (
    <div className="day">
      <div className="spread">
        <h2>Savings goals</h2>
        <Button disabled={busy} onClick={() => edit(null)}>
          <Target size={16} />
          New goal
        </Button>
      </div>
      {editing !== undefined && (
        <form
          key={editing?.id ?? "new"}
          className="surface day"
          onSubmit={(e) => {
            e.preventDefault();
            const f = Object.fromEntries(new FormData(e.currentTarget));
            mutate(
              "goals" + (editing ? "/" + editing.id : "") + "?month=" + month,
              editing ? "PUT" : "POST",
              {
                ...f,
                priority: Number(f.priority),
                target: paise(String(f.target)),
                monthly: paise(String(f.monthly)),
                allocated: paise(String(f.allocated)),
              },
            );
          }}
        >
          <fieldset disabled={busy} className="purchase-fields">
            <label>
              Goal
              <select name="kind" defaultValue={editing?.kind}>
                {kinds.map((k) => (
                  <option key={k}>{k}</option>
                ))}
              </select>
            </label>
            <label>
              Target (₹)
              <input
                required
                name="target"
                pattern={pattern}
                inputMode="decimal"
                defaultValue={editing ? rupees(editing.target) : ""}
              />
            </label>
            <label>
              Already allocated (₹)
              <input
                name="allocated"
                required
                inputMode="decimal"
                pattern={pattern}
                defaultValue={rupees(editing?.allocated ?? 0)}
              />
            </label>
            <label>
              Monthly contribution (₹)
              <input
                name="monthly"
                required
                inputMode="decimal"
                pattern={pattern}
                defaultValue={editing ? rupees(editing.monthly) : ""}
              />
            </label>
            <label>
              Target date
              <input
                name="deadline"
                type="date"
                required
                defaultValue={editing?.deadline}
              />
            </label>
            <label>
              Priority · 1 first
              <select name="priority" defaultValue={editing?.priority ?? 3}>
                {[1, 2, 3, 4, 5].map((n) => (
                  <option key={n}>{n}</option>
                ))}
              </select>
            </label>
          </fieldset>
          <div className="spread">
            <Button
              type="button"
              variant="ghost"
              onClick={() => edit(undefined)}
            >
              Cancel
            </Button>
            <Button disabled={busy}>Save goal</Button>
          </div>
        </form>
      )}
      <p>
        {!data.goals.length
          ? "Create your first goal to see its timeline. "
          : ""}
        Allocations come from existing cash. Contributions use monthly surplus
        in priority order at month-end. Goals carry across ledger months.
      </p>
      {data.goals.map((g) => (
        <div key={g.id}>
          <Goals goals={[g]} />
          <div className="spread">
            <Button
              variant="ghost"
              disabled={busy}
              onClick={() => {
                edit(g);
                window.scrollTo(0, 0);
              }}
            >
              Edit {g.kind}
            </Button>
            <Button
              variant="ghost"
              disabled={busy}
              onClick={() => {
                if (
                  window.confirm(
                    "Remove this goal? Your ledger will stay unchanged.",
                  )
                )
                  mutate("goals/" + g.id, "DELETE");
              }}
            >
              Remove
            </Button>
          </div>
        </div>
      ))}
    </div>
  );
}

export default function Twin(props: Props) {
  const [tab, open] = useState("Forecast");
  return (
    <section className="day twin">
      <div className="spread">
        <div className="months">
          {["Forecast", "Goals", "Action plan"].map((t) => (
            <button
              disabled={props.busy}
              aria-pressed={t === tab}
              key={t}
              onClick={() => open(t)}
            >
              {t}
            </button>
          ))}
        </div>
        <small>Illustrative projections · Outcomes may vary</small>
      </div>
      {tab === "Forecast" ? (
        <Forecast {...props} />
      ) : (
        <Planner
          key={tab}
          month={props.summary.month}
          actions={tab === "Action plan"}
          run={props.run}
          busy={props.busy}
        />
      )}
    </section>
  );
}
