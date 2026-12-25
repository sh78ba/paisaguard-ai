"use client";
import { useState, useEffect, useRef, FormEvent } from "react";
import {
  BarChart,
  Bar,
  XAxis,
  YAxis,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  PieChart,
  Pie,
  Cell,
} from "recharts";
import {
  Eye,
  EyeOff,
  House,
  Car,
  Utensils,
  ShoppingBag,
  Tv,
  Landmark,
  ArrowRight,
  CornerDownLeft,
  CreditCard,
  Banknote,
  LayoutDashboard,
  ArrowLeftRight,
  Sparkles,
  Wallet,
  ArrowDownLeft,
  ArrowUpRight,
  PiggyBank,
  LogOut,
  Plus,
  CalendarDays,
  ChevronRight,
  Send,
  Trash2,
  X,
  ReceiptText,
} from "lucide-react";
import { Button } from "@/components/ui/button";

type Option = { name: string; id: number };
type Row = {
  id: number;
  merchant: string;
  amount: number;
  date: string;
  account_id: number;
  destination_id: number | null;
  category_id: number;
  kind: string;
};
type Data = {
  demo: boolean;
  accounts: Option[];
  categories: Option[];
  summary: {
    month: string;
    income: number;
    expenses: number;
    balance: number;
    surplus: number;
    rate: string | null;
    spending: Record<string, number>;
  };
  trends: { month: string; income: number; expenses: number; net: number }[];
};
const colors = [
  "#135843",
  "#70a889",
  "#ebaa52",
  "#a69bce",
  "#7daac1",
  "#e48a72",
  "#a6c3bc",
  "#d1da73",
  "#bd8653",
];
const categoriesUI: Record<string, typeof House> = {
  Rent: House,
  "Loan EMI": Landmark,
  Transport: Car,
  "Food & delivery": Utensils,
  Shopping: ShoppingBag,
  Subscriptions: Tv,
  Internal: ArrowLeftRight,
  Salary: Banknote,
};
const money = (value: number) =>
  new Intl.NumberFormat("en-IN", {
    style: "currency",
    currency: "INR",
    minimumFractionDigits: 0,
    maximumFractionDigits: 2,
  }).format(value / 100);
const label = (month: string) =>
  new Date(month + "-01T12:00").toLocaleDateString("en-IN", {
    month: "long",
    year: "numeric",
  });
const pages = ["Overview", "Transactions", "AI assistant"];
const icons = [LayoutDashboard, ArrowLeftRight, Sparkles];
async function api(path: string, method = "GET", body?: unknown) {
  const r = await fetch("/api/" + path, {
    method,
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  });
  if (r.status === 401 && method === "GET") return null;
  const result = await r.json();
  if (!r.ok)
    throw Error(
      typeof result.detail === "string"
        ? result.detail
        : "Check your details and try again.",
    );
  return result;
}
function Brand() {
  return (
    <div className="wordmark">
      <svg aria-hidden="true" viewBox="0 0 40 44" width="33" height="36">
        <path fill="currentColor" d="M20 1 39 8v13Q38 35 20 43 2 35 1 21V8Z" />
        <path fill="var(--leaf)" d="M9 24Q9 10 31 10q0 19-17 19l12-14-16 13Z" />
      </svg>
      PaisaGuard<span>AI</span>
    </div>
  );
}
function Overview({ data }: { data: Data }) {
  const s = data.summary;
  const [hidden, hide] = useState(false);
  return (
    <>
      <div className="statement">
        <div className="landscape">
          <div className="flex items-center gap-2">
            <Wallet size={17} /> Available balance{" "}
            <button
              onClick={() => hide(!hidden)}
              aria-label={hidden ? "Show balance" : "Hide balance"}
            >
              {hidden ? <EyeOff size={16} /> : <Eye size={16} />}
            </button>
          </div>
          <div className="balance">{hidden ? "••••••" : money(s.balance)}</div>
          <span>Across all accounts · {label(s.month)}</span>
        </div>
        <div className="figures">
          {(
            [
              ["Income", s.income, ArrowDownLeft],
              ["Expenses", s.expenses, ArrowUpRight],
              ["Savings", s.surplus, PiggyBank],
            ] as const
          ).map(([name, amount, Icon]) => (
            <div key={name}>
              <span className="stamp">
                <Icon size={20} />
              </span>
              <div>
                <span>{name}</span>
                <strong>{money(amount)}</strong>
              </div>
              {name === "Savings" && s.rate !== null && (
                <span className="rate" title="Savings rate">
                  {s.rate}%
                </span>
              )}
            </div>
          ))}
        </div>
      </div>
      <Charts data={data} />
    </>
  );
}
function Charts({ data: d }: { data: Data }) {
  const parts = Object.entries(d.summary.spending)
    .sort((a, b) => b[1] - a[1])
    .map(([name, value]) => ({ name, value }));
  return (
    <div className="charts">
      <section>
        <div className="chartHead">
          <h2>Monthly cash flow</h2>
          <div className="flex gap-4 text-xs">
            <span>
              <i style={{ background: colors[0] }} />
              Income
            </span>
            <span>
              <i style={{ background: "#efb463" }} />
              Expenses
            </span>
          </div>
        </div>
        <div className="plot">
          <ResponsiveContainer width="100%" height="100%">
            <BarChart data={d.trends} barGap={4}>
              <CartesianGrid
                vertical={false}
                strokeDasharray="4 4"
                stroke="#e4ebe7"
              />
              <XAxis
                dataKey="month"
                tickFormatter={(m) => label(m).slice(0, 3)}
                axisLine={false}
                tickLine={false}
                dy={8}
              />
              <YAxis
                width={62}
                tickFormatter={(v) => money(v)}
                tickLine={false}
                axisLine={false}
              />
              <Tooltip
                cursor={{ fill: "#f4f6ef" }}
                contentStyle={{ borderRadius: 12 }}
                itemStyle={{ color: "#183d33" }}
                formatter={(v) => money(Number(v))}
                labelFormatter={(v) => label(String(v))}
              />
              <Bar
                dataKey="income"
                name="Income"
                fill={colors[0]}
                radius={[6, 6, 0, 0]}
                maxBarSize={30}
              />
              <Bar
                dataKey="expenses"
                name="Expenses"
                fill="#efb463"
                radius={[6, 6, 0, 0]}
                maxBarSize={30}
              />
            </BarChart>
          </ResponsiveContainer>
        </div>
      </section>
      <section>
        <h2>Spending breakdown</h2>
        <div className="breakdown">
          {parts.length ? (
            <>
              {parts.every((p) => p.value >= 0) && d.summary.expenses > 0 && (
                <div className="relative">
                  <PieChart width={172} height={172}>
                    <Pie
                      data={parts}
                      dataKey="value"
                      innerRadius={63}
                      outerRadius={84}
                      paddingAngle={1}
                      cornerRadius={3}
                      stroke="none"
                      startAngle={90}
                      endAngle={-270}
                    >
                      {parts.map((p, i) => (
                        <Cell key={p.name} fill={colors[i]} />
                      ))}
                    </Pie>
                  </PieChart>
                  <div className="absolute inset-0 grid place-content-center text-center">
                    <small>Net expenses</small>
                    <b className="text-xl">{money(d.summary.expenses)}</b>
                  </div>
                </div>
              )}
              <div className="legend">
                {parts.map(({ name, value }, i) => (
                  <div key={name} className="flex items-center text-sm gap-2">
                    <i style={{ background: colors[i] }} />
                    {name}
                    <strong className="ml-auto">{money(value)}</strong>
                  </div>
                ))}
              </div>
            </>
          ) : (
            "No expenses recorded."
          )}
        </div>
      </section>
    </div>
  );
}

export default function Home() {
  const [data, set] = useState<Data | null>(null),
    [rows, list] = useState<Row[]>([]),
    [page, go] = useState(0),
    [error, warn] = useState(""),
    [busy, wait] = useState(true),
    [register, toggle] = useState(false),
    [formId, resetForm] = useState(0),
    [editing, edit] = useState<Row>(),
    [kind, type] = useState("expense"),
    [chat, messages] = useState<string[]>([]);
  const dialog = useRef<HTMLDialogElement>(null);
  async function run(work: () => Promise<void>) {
    wait(true);
    warn("");
    try {
      await work();
    } catch (e) {
      warn(e instanceof Error ? e.message : "Request failed");
    } finally {
      wait(false);
    }
  }
  async function load(month = "") {
    const d = await api("dashboard" + (month ? "?month=" + month : ""));
    if (!d) {
      set(null);
      list([]);
      messages([]);
      go(0);
      return;
    }
    const items = await api("transactions?month=" + d.summary.month);
    set(d);
    list(items || []);
    messages([]);
  }
  useEffect(() => {
    const timer = setTimeout(() => run(() => load()), 0);
    return () => clearTimeout(timer);
  }, []);
  function auth(path: string, body?: unknown) {
    run(async () => {
      await api(path, "POST", body);
      await load();
    });
  }
  const alert = error && (
    <p role="alert" className="text-red-800 bg-red-50 p-3 rounded-xl">
      {error}
    </p>
  );
  if (!data)
    return (
      <main className="welcome">
        <div className="poster">
          <Brand />
          <div>
            <h1>
              See where your
              <br />
              money goes.
            </h1>
            <p>
              Track spending, check your savings and ask about the numbers
              behind your month.
            </p>
          </div>
        </div>
        <div className="access">
          <div>
            <Brand />
            <h2>{register ? "Create your account" : "Welcome back"}</h2>
            <p>
              {register
                ? "Start with a fresh ledger."
                : "Sign in to your PaisaGuard account."}
            </p>
            {alert}
            <form
              className="space-y-5"
              onSubmit={(e) => {
                e.preventDefault();
                auth(
                  register ? "register" : "login",
                  Object.fromEntries(new FormData(e.currentTarget)),
                );
              }}
            >
              <label>
                Email
                <input
                  name="email"
                  type="email"
                  autoComplete="email"
                  placeholder="you@example.com"
                  required
                />
              </label>
              <label>
                Password
                <input
                  name="password"
                  type="password"
                  autoComplete={register ? "new-password" : "current-password"}
                  minLength={10}
                  required
                  placeholder="At least 10 characters"
                />
              </label>
              <Button className="w-full" disabled={busy}>
                {register ? "Create account" : "Sign in"}
              </Button>
            </form>
            <div className="switch">
              {register ? "Already registered?" : "New to PaisaGuard?"}{" "}
              <button onClick={() => toggle(!register)}>
                {register ? "Sign in" : "Create an account"}
              </button>
            </div>
            <div className="divider">or</div>
            <Button
              variant="outline"
              className="w-full"
              disabled={busy}
              onClick={() => auth("demo")}
            >
              Explore demo <ArrowRight size={17} />
            </Button>
            <small className="block text-center mt-3">
              Explore three months of sample transactions.
            </small>
          </div>
        </div>
      </main>
    );
  const { summary: s, accounts, categories } = data;
  function open(row?: Row) {
    resetForm((id) => id + 1);
    warn("");
    edit(row);
    type(row?.kind || "expense");
    dialog.current?.showModal();
  }
  function save(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    const f = Object.fromEntries(new FormData(e.currentTarget));
    const [whole, fraction = ""] = String(f.amount).split(".");
    const body = {
      ...f,
      amount: Number(whole + fraction.padEnd(2, "0")),
      category_id: Number(f.category_id),
      account_id: Number(f.account_id),
      destination_id: f.destination_id ? Number(f.destination_id) : null,
    };
    run(async () => {
      await api(
        "transactions" + (editing ? "/" + editing.id : ""),
        editing ? "PUT" : "POST",
        body,
      );
      dialog.current?.close();
      await load(String(f.date).slice(0, 7));
    });
  }
  function ask(question: string) {
    if (!question.trim()) return;
    run(async () => {
      const result = await api("chat", "POST", { month: s.month, question });
      messages((prev) => [...prev, question, result.answer]);
    });
  }
  const internal = ["transfer", "repayment"].includes(kind);
  return (
    <div className="shell">
      <aside>
        <Brand />
        <nav aria-label="Main">
          {pages.map((name, i) => {
            const Icon = icons[i];
            return (
              <button
                key={name}
                disabled={busy}
                aria-current={page === i ? "page" : undefined}
                className={page === i ? "active" : ""}
                onClick={() => {
                  go(i);
                  window.scrollTo(0, 0);
                  warn("");
                }}
              >
                <Icon size={18} />
                {name}
              </button>
            );
          })}
        </nav>
        <div className="identity">
          <span>{data.demo ? "D" : "P"}</span>
          <div>
            {data.demo ? "Demo mode" : "Personal"}
            <small>INR · India</small>
          </div>
          <button
            title="Sign out"
            aria-label="Sign out"
            disabled={busy}
            onClick={() => auth("logout")}
          >
            <LogOut size={18} />
          </button>
        </div>
      </aside>
      <main className="workspace">
        <header className="flex flex-wrap gap-4 items-center justify-between">
          <div className="flex gap-3 items-center">
            <h1>{pages[page]}</h1>
          </div>
          <div className="flex gap-2 items-center">
            <div className="period">
              <CalendarDays size={16} />
              <select
                aria-label="Month"
                disabled={busy}
                className="py-2.5 text-sm"
                value={s.month}
                onChange={(e) => run(() => load(e.target.value))}
              >
                {data.trends.map((t) => (
                  <option key={t.month} value={t.month}>
                    {label(t.month)}
                  </option>
                ))}
              </select>
            </div>
            {page !== 2 && (
              <Button disabled={busy} onClick={() => open()}>
                <Plus size={16} />
                Add entry
              </Button>
            )}
          </div>
        </header>
        {alert}
        {page === 0 && <Overview data={data} />}
        {page !== 2 ? (
          <section className="ledger">
            <div className="flex items-center justify-between mb-3">
              <h2>{page ? "All transactions" : "Recent transactions"}</h2>
              {!page && (
                <button
                  className="more"
                  onClick={() => {
                    go(1);
                    window.scrollTo(0, 0);
                  }}
                >
                  View all <ArrowRight size={16} />
                </button>
              )}
            </div>
            {rows.length > 0 && (
              <div className="columns">
                <span>Merchant</span>
                <span>Category</span>
                <span>Date</span>
                <span>Amount</span>
              </div>
            )}
            {(page ? rows : rows.slice(0, 5)).map((row) => {
              const category =
                categories.find((c) => c.id === row.category_id)?.name ||
                "Other";
              const Icon =
                row.kind === "repayment"
                  ? CreditCard
                  : categoriesUI[category] || ReceiptText;
              const credit = ["refund", "income"].includes(row.kind);
              return (
                <button
                  key={row.id}
                  disabled={busy}
                  className="row"
                  onClick={() => open(row)}
                >
                  <span className="merchant">
                    <span className="stamp" data-category={category}>
                      <Icon size={18} />
                    </span>
                    <span className="min-w-0">
                      <strong className="block truncate">{row.merchant}</strong>
                      <small>
                        {row.date.slice(8)} {label(s.month).slice(0, 3)} ·{" "}
                        {category}
                      </small>
                    </span>
                  </span>
                  <span>{category}</span>
                  <span>
                    {row.date.slice(8)} {label(s.month)}
                  </span>
                  <span>
                    <strong className={credit ? "text-emerald-700" : ""}>
                      {row.kind === "expense" ? "−" : credit ? "+" : ""}
                      {money(row.amount)}
                    </strong>
                    <small className="block capitalize">{row.kind}</small>
                  </span>
                  <ChevronRight size={15} />
                </button>
              );
            })}
            {!rows.length && <p>Add your first transaction to get started.</p>}
          </section>
        ) : (
          <section className="assistant">
            <div className="assistantTitle">
              <span>
                <Sparkles size={26} />
              </span>
              <h2>Ask about {label(s.month)}</h2>
              <p>
                Ask about income, spending or savings. Sarvam receives your
                question. Your ledger stays here.
              </p>
            </div>
            <div className="suggestions">
              {[
                "How much did I save?",
                "Break down my spending",
                "What is my balance?",
              ].map((q) => (
                <Button
                  key={q}
                  variant="outline"
                  disabled={busy}
                  onClick={() => ask(q)}
                >
                  {q}
                  <CornerDownLeft size={14} />
                </Button>
              ))}
            </div>
            <div className="messages" aria-live="polite">
              {chat.map((msg, i) => (
                <div
                  key={i}
                  className={
                    "p-4 rounded-xl whitespace-pre-wrap " +
                    (i % 2 ? "bg-emerald-50" : "bg-neutral-50 text-right")
                  }
                >
                  {msg}
                </div>
              ))}
              {busy && <p>Checking your summary…</p>}
            </div>
            <form
              className="composer"
              onSubmit={(e) => {
                e.preventDefault();
                ask(String(new FormData(e.currentTarget).get("question")));
                e.currentTarget.reset();
              }}
            >
              <input
                required
                maxLength={800}
                name="question"
                aria-label="Question"
                placeholder="Ask about your finances"
              />
              <Button aria-label="Send" disabled={busy}>
                <Send size={18} />
              </Button>
            </form>
          </section>
        )}
      </main>
      <dialog
        aria-label={editing ? "Edit transaction" : "Add transaction"}
        ref={dialog}
        onClose={() => warn("")}
      >
        <form key={formId} onSubmit={save} className="editor">
          <div className="flex items-center justify-between">
            <h2>{editing ? "Edit transaction" : "Add transaction"}</h2>
            <button
              aria-label="Close"
              type="button"
              onClick={() => dialog.current?.close()}
            >
              <X />
            </button>
          </div>
          {alert}
          <label>
            Merchant
            <input
              required
              name="merchant"
              maxLength={90}
              defaultValue={editing?.merchant}
            />
          </label>
          <label>
            Amount (₹)
            <input
              name="amount"
              inputMode="decimal"
              pattern="[0-9]+([.][0-9]{1,2})?"
              required
              defaultValue={editing ? (editing.amount / 100).toFixed(2) : ""}
            />
          </label>
          <label>
            Date
            <input
              type="date"
              required
              name="date"
              defaultValue={editing?.date || s.month + "-01"}
            />
          </label>
          <label>
            Type
            <select
              name="kind"
              value={kind}
              onChange={(e) => type(e.target.value)}
            >
              {["expense", "income", "refund", "transfer", "repayment"].map(
                (v) => (
                  <option key={v}>{v}</option>
                ),
              )}
            </select>
          </label>
          <label>
            Category
            <select name="category_id" defaultValue={editing?.category_id}>
              {categories.map((c) => (
                <option key={c.id} value={c.id}>
                  {c.name}
                </option>
              ))}
            </select>
          </label>
          <label>
            Account
            <select name="account_id" defaultValue={editing?.account_id}>
              {accounts.map((c) => (
                <option key={c.id} value={c.id}>
                  {c.name}
                </option>
              ))}
            </select>
          </label>
          {internal && (
            <label>
              Destination
              <select
                name="destination_id"
                defaultValue={editing?.destination_id || accounts[1].id}
              >
                {accounts.map((c) => (
                  <option key={c.id} value={c.id}>
                    {c.name}
                  </option>
                ))}
              </select>
            </label>
          )}
          <div className="flex gap-2">
            <Button className="grow" disabled={busy}>
              Save transaction
            </Button>
            {editing && (
              <Button
                type="button"
                variant="outline"
                aria-label="Delete"
                disabled={busy}
                onClick={() => {
                  if (confirm("Delete this transaction?"))
                    run(async () => {
                      await api("transactions/" + editing.id, "DELETE");
                      dialog.current?.close();
                      await load(s.month);
                    });
                }}
              >
                <Trash2 size={18} />
              </Button>
            )}
          </div>
        </form>
      </dialog>
    </div>
  );
}
