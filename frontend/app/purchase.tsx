import { useState } from "react";
import {
  BarChart,
  Bar,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
  ReferenceLine,
} from "recharts";
import { Button } from "@/components/ui/button";
import { api, money } from "@/lib/api";

type Scenario = {
  remaining: number;
  reserve_shortfall: number;
  monthly_goal_gap: number;
  feasible: boolean | null;
};
export type Analysis = {
  product: string;
  price: number;
  date: string;
  method: string;
  priority: string;
  down: number;
  balance: number;
  income: number;
  essential: number;
  existing_emi: number;
  upcoming: number;
  target: number;
  reserve: number;
  free: number;
  projected: number;
  cash: Scenario;
  financed: Scenario;
  loan: { emi: number; interest: number; total: number; final_payment: number };
  total_cost: number;
  wait_months: number | null;
  alternative: string | null;
  wait_remaining: number | null;
  feasible: boolean | null;
  explanation: string;
  assumptions: string[];
};

function verdict(ok: boolean | null) {
  return ok === null ? "Insufficient data" : ok ? "Fits budget" : "Over budget";
}
export function Comparison({ data: d }: { data: Analysis }) {
  const chart = [
    { name: "Cash", value: d.cash.remaining },
    { name: "Wait", value: d.wait_remaining },
    { name: "EMI", value: d.financed.remaining },
  ];
  return (
    <article className="surface analysis day">
      <div className="spread">
        <h2>
          {d.product} · {money(d.price)}
        </h2>
        <strong className={d.feasible ? "text-primary" : "text-amber-300"}>
          {d.method} · {verdict(d.feasible)}
        </strong>
      </div>
      <p>{d.explanation}</p>
      <div className="choices">
        <div>
          <small>Cash · {d.date}</small>
          <b>{money(d.cash.remaining)}</b>
          <p>
            {verdict(d.cash.feasible)} · {money(d.cash.reserve_shortfall)}{" "}
            buffer gap
          </p>
        </div>
        <div>
          <small>Wait · {d.alternative ?? "No projection"}</small>
          <b>{d.wait_remaining === null ? "—" : money(d.wait_remaining)}</b>
          <p>
            {d.wait_months === null
              ? "No reliable saving period"
              : d.wait_months + " full months from ledger close"}
          </p>
        </div>
        <div>
          <small>EMI · {money(d.down)} down</small>
          <b>{money(d.financed.remaining)}</b>
          <p>
            {verdict(d.financed.feasible)} · {money(d.loan.emi)}/mo
          </p>
        </div>
      </div>
      <strong>Cash left immediately after purchase</strong>
      <div className="h-48 min-w-0">
        <ResponsiveContainer width="100%" height="100%">
          <BarChart data={chart}>
            <CartesianGrid vertical={false} stroke="#303336" />
            <XAxis dataKey="name" tickLine={false} stroke="#a7abb2" />
            <YAxis
              width={76}
              tickFormatter={money}
              stroke="#a7abb2"
              fontSize={11}
            />
            <Tooltip
              cursor={{ fill: "#ffffff08" }}
              contentStyle={{
                background: "#191b1e",
                border: "none",
                borderRadius: 10,
              }}
              formatter={(v) => [money(Number(v)), "Remaining"]}
            />
            <ReferenceLine y={0} stroke="#80838a" />
            <Bar
              dataKey="value"
              fill="#43d6af"
              maxBarSize={50}
              radius={5}
              isAnimationActive={false}
            />
          </BarChart>
        </ResponsiveContainer>
      </div>
      <p>
        EMI leaves future instalments to pay. Interest {money(d.loan.interest)}{" "}
        · Total with down payment {money(d.total_cost)} · Last instalment{" "}
        {money(d.loan.final_payment)}
      </p>
      <div className="metrics">
        {Object.entries({
          "Closing balance": d.balance,
          "Monthly income": d.income,
          "Essential spending": d.essential,
          "Existing EMI": d.existing_emi,
          "Upcoming payments": d.upcoming,
          "Emergency reserve": d.reserve,
          "Savings target": d.target,
          "Free each month": d.free,
          "Projected funds": d.projected,
          "Cash · monthly goal gap": d.cash.monthly_goal_gap,
          "EMI · monthly goal gap": d.financed.monthly_goal_gap,
          "EMI · buffer gap": d.financed.reserve_shortfall,
        }).map(([label, value]) => (
          <div key={label}>
            <small>{label}</small>
            <strong>{money(value)}</strong>
          </div>
        ))}
      </div>
      <details>
        <summary>Assumptions · {d.priority} purchase</summary>
        {d.assumptions.map((a) => (
          <p className="mt-2" key={a}>
            {a}
          </p>
        ))}
      </details>
    </article>
  );
}

function paise(v: FormDataEntryValue | undefined) {
  if (!v) return null;
  const [units, fraction = ""] = String(v).split(".");
  return Number(units + fraction.padEnd(2, "0"));
}
export function Simulator({
  month,
  busy,
  run,
}: {
  month: string;
  busy: boolean;
  run: (fn: () => Promise<void>) => Promise<void>;
}) {
  const [result, set] = useState<Analysis>();
  const start = new Date(month + "-01T00:00:00Z");
  start.setUTCMonth(start.getUTCMonth() + 1);
  const first = start.toISOString().slice(0, 10);
  return (
    <div className="day simulator">
      <form
        className="surface day"
        onChange={() => set(undefined)}
        onSubmit={(e) => {
          e.preventDefault();
          const f = Object.fromEntries(new FormData(e.currentTarget));
          run(async () =>
            set(
              await api("purchase", "POST", {
                ...f,
                month,
                price: paise(f.price),
                down: paise(f.down),
                months: Number(f.months),
                target: paise(f.target),
                reserve: paise(f.reserve),
              }),
            ),
          );
        }}
      >
        <h2>Should I buy this?</h2>
        <p>
          Compare paying cash, saving up and financing from the selected month’s
          closing balance.
        </p>
        <fieldset disabled={busy} className="purchase-fields">
          <label>
            Product
            <input
              required
              maxLength={90}
              name="product"
              defaultValue="Phone"
            />
          </label>
          <label>
            Price (₹)
            <input
              name="price"
              required
              inputMode="decimal"
              pattern="[0-9]+([.][0-9]{1,2})?"
              defaultValue="25000"
            />
          </label>
          <label>
            Purchase date
            <input
              type="date"
              name="date_requested"
              min={first}
              defaultValue={first}
              required
            />
          </label>
          <label>
            Payment method
            <select name="method">
              <option>Cash</option>
              <option>EMI</option>
            </select>
          </label>
          <label>
            Down payment (₹)
            <input
              name="down"
              required
              inputMode="decimal"
              pattern="[0-9]+([.][0-9]{1,2})?"
              defaultValue="0"
            />
          </label>
          <label>
            EMI term (months)
            <input
              type="number"
              min="1"
              max="360"
              name="months"
              required
              defaultValue="12"
            />
          </label>
          <label>
            Annual interest (%)
            <input
              type="number"
              min="0"
              max="100"
              step=".0001"
              name="rate"
              required
              defaultValue="12"
            />
          </label>
          <label>
            Priority
            <select name="priority">
              <option>Planned</option>
              <option>Essential</option>
              <option>Optional</option>
            </select>
          </label>
          <label>
            Monthly savings target (₹)
            <input
              name="target"
              inputMode="decimal"
              pattern="[0-9]+([.][0-9]{1,2})?"
              placeholder="10% of income"
            />
          </label>
          <label>
            Emergency reserve (₹)
            <input
              name="reserve"
              inputMode="decimal"
              pattern="[0-9]+([.][0-9]{1,2})?"
              placeholder="Essentials + EMI"
            />
          </label>
        </fieldset>
        <Button disabled={busy}>Compare options</Button>
      </form>
      {result && <Comparison data={result} />}
    </div>
  );
}
