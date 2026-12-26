"use client";
import { useState, useEffect, useEffectEvent, useRef, FormEvent } from "react";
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
  CircleCheck,
  LoaderCircle,
  TriangleAlert,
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
  Search,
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
import { useReducedMotion } from "@/lib/motion";
import { Button } from "@/components/ui/button";

import { api, money, SessionExpired } from "@/lib/api";
import Documents from "./documents";
import { Leaks, LeakSummary, type Report } from "./leaks";
import { Files, ScanSearch } from "lucide-react";
type Option = { name: string; id: number };
type Row = {
  document_id?: number | null;
  reference?: string | null;
  source_index?: number | null;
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
  leaks: Report;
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
// Tie each color to its category, even when monthly spending changes rank.
const categoryColors: Record<string, string> = {
  Rent: "#39caa2",
  "Loan EMI": "#719bff",
  "Food & delivery": "#efbd6b",
  Shopping: "#ae97f3",
  Transport: "#ec8687",
  Subscriptions: "#83cfea",
  Salary: "#79d3b7",
  Internal: "#bec3ce",
  Other: "#9aace2",
};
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
const label = (month: string) =>
  new Date(month + "-01T12:00").toLocaleDateString("en-IN", {
    month: "long",
    year: "numeric",
  });
const pages = [
  "Overview",
  "Transactions",
  "AI assistant",
  "Documents",
  "Money leaks",
];
const icons = [LayoutDashboard, ArrowLeftRight, Sparkles, Files, ScanSearch];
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
function Overview({
  data,
  hidden,
  hide,
}: {
  data: Data;
  hidden: boolean;
  hide: (next: boolean) => void;
}) {
  const s = data.summary;

  return (
    <>
      <div className="statement">
        <div className="landscape">
          <div className="balance-label flex items-center gap-2">
            Available balance{" "}
            <button
              onClick={() => hide(!hidden)}
              aria-label={hidden ? "Show balance" : "Hide balance"}
            >
              {hidden ? <EyeOff size={16} /> : <Eye size={16} />}
            </button>
          </div>
          <div
            key={s.month}
            className="balance"
            data-long={money(s.balance).length > 10}
            aria-live="polite"
          >
            {hidden ? "••••••" : money(s.balance)}
          </div>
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
                <span
                  className="rate"
                  data-positive={s.surplus > 0}
                  title="Savings rate"
                >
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
  const reduced = useReducedMotion();
  const parts = Object.entries(d.summary.spending)
    .sort((a, b) => b[1] - a[1])
    .map(([name, value]) => ({
      name,
      value,
      color: categoryColors[name] ?? categoryColors.Other,
    }));
  return (
    <div className="charts">
      <section>
        <div className="chartHead">
          <h2>Monthly cash flow</h2>
          <div className="flex gap-4 text-xs">
            <span>
              <i style={{ background: "var(--income)" }} />
              Income
            </span>
            <span>
              <i style={{ background: "var(--expenses)" }} />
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
                stroke="var(--line)"
              />
              <XAxis
                dataKey="month"
                tickFormatter={(m) => label(m).slice(0, 3)}
                axisLine={false}
                tick={{ fill: "var(--muted)" }}
                tickLine={false}
                dy={8}
              />
              <YAxis
                width={62}
                tickFormatter={(v) => money(v)}
                tickLine={false}
                axisLine={false}
                tick={{ fill: "var(--muted)" }}
              />
              <Tooltip
                isAnimationActive={!reduced}
                cursor={{ fill: "var(--color-raised)" }}
                contentStyle={{
                  borderRadius: 8,
                  background: "var(--color-raised)",
                  border: "1px solid var(--line)",
                }}
                itemStyle={{ color: "var(--ink)" }}
                formatter={(v) => money(Number(v))}
                labelFormatter={(v) => label(String(v))}
              />
              <Bar
                isAnimationActive={!reduced}
                animationDuration={450}
                animationBegin={0}
                dataKey="income"
                name="Income"
                fill="var(--income)"
                radius={[3, 3, 0, 0]}
                maxBarSize={24}
              />
              <Bar
                isAnimationActive={!reduced}
                animationDuration={450}
                animationBegin={0}
                dataKey="expenses"
                name="Expenses"
                fill="var(--expenses)"
                radius={[3, 3, 0, 0]}
                maxBarSize={24}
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
                      isAnimationActive={!reduced}
                      animationDuration={530}
                      animationBegin={0}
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
                      {parts.map((p) => (
                        <Cell key={p.name} fill={p.color} />
                      ))}
                    </Pie>
                  </PieChart>
                  <div className="absolute inset-0 grid place-content-center text-center">
                    <small>Net expenses</small>
                    <b
                      className="pie-total"
                      data-long={money(d.summary.expenses).length > 9}
                    >
                      {money(d.summary.expenses)}
                    </b>
                  </div>
                </div>
              )}
              <div className="legend">
                {parts.map(({ name, value, color }) => (
                  <div key={name} className="flex items-center text-sm gap-2">
                    <i style={{ background: color }} />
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
    [pending, wait] = useState("initial"),
    [hidden, hide] = useState(false),
    [confirming, confirmDelete] = useState(false),
    [notice, notify] = useState(""),
    [draft, setDraft] = useState(""),
    [question, asking] = useState(""),
    [showPassword, reveal] = useState(false),
    [register, toggle] = useState(false),
    [editing, edit] = useState<Row>(),
    [kind, type] = useState("expense"),
    [chat, messages] = useState<string[]>([]);
  const [retryMonth, setRetryMonth] = useState<string | null>(null);
  const [modal, setModal] = useState(false);
  const busy = Boolean(pending);
  const chatEnd = useRef<HTMLDivElement>(null);
  const heading = useRef<HTMLHeadingElement>(null);
  const [query, search] = useState("");
  const dialog = useRef<HTMLDialogElement>(null);
  function clearSession() {
    dialog.current?.close();
    set(null);
    list([]);
    messages([]);
    setDraft("");
    search("");
    go(0);
    hide(false);
    toggle(false);
    reveal(false);
    setModal(false);
    edit(undefined);
    confirmDelete(false);
  }
  useEffect(() => {
    if (!modal) return;
    const node = dialog.current;
    if (!node) return;
    if (!node.open) node.showModal();
    if (confirming)
      node.querySelector<HTMLButtonElement>(".delete-panel button")?.focus();
    else node.querySelector("input")?.focus();
  }, [modal, confirming]);
  async function run(work: () => Promise<void>, action = "load") {
    wait(action);
    setRetryMonth(null);
    warn("");
    notify("");
    try {
      await work();
    } catch (e) {
      if (e instanceof SessionExpired) {
        clearSession();
        if (action !== "initial" && action !== "logout")
          warn("Your session ended. Sign in again.");
      } else warn(e instanceof Error ? e.message : "Request failed.");
    } finally {
      wait("");
      asking("");
    }
  }
  useEffect(() => {
    if (!notice) return;
    const id = setTimeout(() => notify(""), 3200);
    return () => clearTimeout(id);
  }, [notice]);
  useEffect(() => {
    if (page === 2 && (question || chat.length || error))
      chatEnd.current?.scrollIntoView({ block: "nearest" });
  }, [page, question, chat, error]);
  useEffect(() => {
    if (data) document.title = pages[page] + " · PaisaGuard AI";
    else document.title = "PaisaGuard AI";
  }, [page, data]);
  async function load(month = "") {
    try {
      const d = await api("dashboard" + (month ? "?month=" + month : ""));
      const items = await api("transactions?month=" + d.summary.month);
      set(d);
      list(items);
      setDraft("");
      search("");
      messages([]);
    } catch (e) {
      if (!(e instanceof SessionExpired)) setRetryMonth(month);
      throw e;
    }
  }
  const loadSession = useEffectEvent(() => run(() => load(), "initial"));
  useEffect(() => {
    const timer = setTimeout(() => loadSession(), 0);
    return () => clearTimeout(timer);
  }, []);
  function auth(path: string, body?: unknown) {
    run(async () => {
      await api(path, "POST", body);
      if (path === "logout") return clearSession();
      await load();
      reveal(false);
    }, path);
  }
  const alert = error && (
    <p role="alert" className="text-red-200 bg-red-950 p-3 rounded-xl">
      {error}
      {retryMonth !== null && (
        <button
          className="ml-3 underline"
          onClick={() => run(() => load(retryMonth), "initial")}
        >
          Retry
        </button>
      )}
    </p>
  );
  if (!data && pending === "initial")
    return (
      <main className="boot" role="status">
        <Brand />
        <div className="track" />
        <p>Opening PaisaGuard…</p>
      </main>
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
        <div className="access" aria-busy={busy}>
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
              <div className="password-field">
                <label htmlFor="password">Password</label>
                <input
                  id="password"
                  name="password"
                  type={showPassword ? "text" : "password"}
                  autoComplete={register ? "new-password" : "current-password"}
                  minLength={10}
                  required
                  placeholder="At least 10 characters"
                />
                <button
                  type="button"
                  aria-label={showPassword ? "Hide password" : "Show password"}
                  onClick={() => reveal((v) => !v)}
                >
                  {showPassword ? <EyeOff size={18} /> : <Eye size={18} />}
                </button>
              </div>
              <Button className="w-full" disabled={busy}>
                {(pending === "login" || pending === "register") && (
                  <LoaderCircle className="spinner" size={17} />
                )}
                {register ? "Create account" : "Sign in"}
              </Button>
            </form>
            <div className="switch">
              {register ? "Already registered?" : "New to PaisaGuard?"}{" "}
              <button
                disabled={busy}
                onClick={() => {
                  warn("");
                  reveal(false);
                  toggle(!register);
                }}
              >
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
              Explore demo{" "}
              {pending === "demo" ? (
                <LoaderCircle className="spinner" size={17} />
              ) : (
                <ArrowRight size={17} />
              )}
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
    warn("");
    confirmDelete(false);
    notify("");
    setModal(true);
    edit(row);
    type(row?.kind || "expense");
  }
  function save(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    if (busy || confirming) return;
    const f = Object.fromEntries(new FormData(e.currentTarget));
    const [whole, fraction = ""] = String(f.amount).split(".");
    const body = {
      ...f,
      amount: Number(whole + fraction.padEnd(2, "0")),
      category_id: Number(f.category_id),
      account_id: Number(f.account_id),
      destination_id: f.destination_id ? Number(f.destination_id) : null,
    };
    if (!Number.isSafeInteger(body.amount) || body.amount <= 0) {
      warn("Enter an amount greater than zero.");
      return;
    }
    if (body.account_id === body.destination_id) {
      warn("Choose two different accounts.");
      return;
    }
    run(async () => {
      await api(
        "transactions" + (editing ? "/" + editing.id : ""),
        editing ? "PUT" : "POST",
        body,
      );
      dialog.current?.close();
      await load(String(f.date).slice(0, 7));
      notify(editing ? "Transaction updated" : "Transaction added");
    }, "save");
  }
  function remove() {
    if (!editing || busy) return;
    run(async () => {
      await api("transactions/" + editing.id, "DELETE");
      dialog.current?.close();
      await load(s.month);
      notify("Transaction deleted");
    }, "delete");
  }
  function ask(text: string) {
    const prompt = text.trim();
    if (!prompt || busy) return;
    asking(prompt);
    run(async () => {
      const result = await api("chat", "POST", {
        month: s.month,
        question: prompt,
      });
      messages((prev) => [...prev, prompt, result.answer]);
      if (draft.trim() === prompt) setDraft("");
    }, "chat");
  }
  function navigate(next: number) {
    search("");
    go(next);
    warn("");
    window.scrollTo(0, 0);
    requestAnimationFrame(() =>
      heading.current?.focus({ preventScroll: true }),
    );
  }
  const visibleRows =
    page === 0
      ? rows.slice(0, 5)
      : rows.filter((row) => {
          const category = categories.find(
            (c) => c.id === row.category_id,
          )?.name;
          return [row.merchant, category, row.kind]
            .join(" ")
            .toLowerCase()
            .includes(query.trim().toLowerCase());
        });
  const internal = ["transfer", "repayment"].includes(kind);
  return (
    <div className="shell">
      {busy && (
        <div className="progress-line track" role="status">
          <span className="sr-only">Working…</span>
        </div>
      )}
      {notice && (
        <div role="status" className="toast">
          <CircleCheck size={18} />
          {notice}
          <button aria-label="Dismiss" onClick={() => notify("")}>
            <X size={16} />
          </button>
        </div>
      )}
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
                onClick={() => navigate(i)}
              >
                <Icon size={18} />
                <span className="nav-long">{name}</span>
                <span className="nav-short">
                  {["Home", "Activity", "Ask AI", "Docs", "Leaks"][i]}
                </span>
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
            <h1 key={page} tabIndex={-1} ref={heading}>
              {pages[page]}
            </h1>
          </div>
          <div className="flex gap-2 items-center">
            {page !== 3 && (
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
            )}
            {page < 2 && (
              <Button disabled={busy} onClick={() => open()}>
                <Plus size={16} />
                Add entry
              </Button>
            )}
          </div>
        </header>
        {page !== 2 && !modal && alert}
        {page === 0 && <Overview data={data} hidden={hidden} hide={hide} />}
        {page === 0 && (
          <LeakSummary
            report={data.leaks}
            hidden={hidden}
            open={() => navigate(4)}
          />
        )}
        {page === 3 ? (
          <Documents
            accounts={data.accounts}
            categories={data.categories}
            run={run}
            busy={busy}
            imported={async (month) => {
              await load(month);
              navigate(4);
              notify("Verified entries imported");
            }}
          />
        ) : page === 4 ? (
          <Leaks
            report={data.leaks}
            busy={busy}
            choose={(id, status) =>
              run(async () => {
                await api("leaks/" + id, "PUT", { month: s.month, status });
                await load(s.month);
              })
            }
          />
        ) : page !== 2 ? (
          <section className="ledger" key={page}>
            <div className="flex items-center justify-between mb-3">
              <h2>{page ? "All transactions" : "Recent transactions"}</h2>
              {!page && (
                <button
                  className="more"
                  disabled={busy}
                  onClick={() => navigate(1)}
                >
                  View all <ArrowRight size={16} />
                </button>
              )}
            </div>
            {page === 1 && (
              <label className="search">
                <Search size={17} />
                <input
                  type="search"
                  aria-label="Search transactions"
                  placeholder="Search merchant, category or type"
                  value={query}
                  onChange={(e) => search(e.target.value)}
                />
              </label>
            )}
            {page === 1 && rows.length > 0 && !visibleRows.length && (
              <div className="empty">
                <Search />
                <p>No matching transactions this month.</p>
                <Button variant="outline" onClick={() => search("")}>
                  Clear search
                </Button>
              </div>
            )}
            {visibleRows.length > 0 && (
              <div className="columns">
                <span>Merchant</span>
                <span>Category</span>
                <span>Date</span>
                <span>Amount</span>
              </div>
            )}
            {visibleRows.map((row) => {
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
                    <strong
                      className={
                        credit
                          ? "credit"
                          : row.kind === "expense"
                            ? "expense"
                            : ""
                      }
                    >
                      {row.kind === "expense" ? "−" : credit ? "+" : ""}
                      {money(row.amount)}
                    </strong>
                    <small className="block capitalize">{row.kind}</small>
                  </span>
                  <ChevronRight size={15} />
                </button>
              );
            })}
            {!rows.length && (
              <div className="empty">
                <ReceiptText />
                <p>No transactions in {label(s.month)}.</p>
                <Button
                  variant="outline"
                  disabled={busy}
                  onClick={() => open()}
                >
                  Add a transaction
                </Button>
              </div>
            )}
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
                    (i % 2 ? "bg-tint" : "bg-raised text-right")
                  }
                >
                  {msg}
                </div>
              ))}
              {question && (
                <>
                  <div className="p-4 rounded-xl bg-raised">{question}</div>
                  <p className="checking">
                    <LoaderCircle size={16} className="spinner" />
                    Checking your summary…
                  </p>
                </>
              )}
              {alert}
            </div>
            <div ref={chatEnd} className="chat-end" />
            <form
              className="composer"
              onSubmit={(e) => {
                e.preventDefault();
                ask(draft);
              }}
            >
              <input
                required
                maxLength={800}
                name="question"
                value={draft}
                onChange={(e) => setDraft(e.target.value)}
                readOnly={busy}
                aria-label="Question"
                placeholder="Ask about your finances"
              />
              <Button aria-label="Send" disabled={busy || !draft.trim()}>
                <Send size={18} />
              </Button>
            </form>
          </section>
        )}
      </main>
      {modal && (
        <dialog
          aria-label={
            confirming
              ? "Delete transaction"
              : editing
                ? "Edit transaction"
                : "Add transaction"
          }
          ref={dialog}
          onClose={() => {
            setModal(false);
            edit(undefined);
          }}
          onCancel={(e) => {
            if (!busy) warn("");
            if (busy || confirming) {
              e.preventDefault();
              if (!busy) confirmDelete(false);
            }
          }}
        >
          {confirming && editing && (
            <div className="delete-panel">
              <TriangleAlert size={26} />
              <h2>Delete transaction?</h2>
              <p>
                Remove {money(editing.amount)} for {editing.merchant} from your
                ledger? This can’t be undone.
              </p>
              {alert}
              <div className="flex gap-3">
                <Button
                  autoFocus
                  disabled={busy}
                  variant="outline"
                  onClick={() => {
                    warn("");
                    confirmDelete(false);
                  }}
                >
                  Cancel
                </Button>
                <Button disabled={busy} className="danger" onClick={remove}>
                  {busy ? "Deleting…" : "Delete transaction"}
                </Button>
              </div>
            </div>
          )}
          <form
            hidden={confirming}
            onChange={() => {
              if (error) warn("");
            }}
            onSubmit={save}
            className="editor"
          >
            <div className="flex items-center justify-between">
              <h2>{editing ? "Edit transaction" : "Add transaction"}</h2>
              <button
                aria-label="Close"
                type="button"
                disabled={busy}
                onClick={() => {
                  warn("");
                  dialog.current?.close();
                }}
              >
                <X />
              </button>
            </div>
            {editing?.document_id && (
              <p>
                Document #{editing.document_id} · Row{" "}
                {(editing.source_index ?? 0) + 1}{" "}
                {editing.reference && " · " + editing.reference}
              </p>
            )}
            {!confirming && alert}
            <label>
              Merchant
              <input
                required
                name="merchant"
                pattern=".*\S.*"
                title="Enter a merchant name"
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
                {busy ? "Saving…" : "Save transaction"}
              </Button>
              {editing && (
                <Button
                  type="button"
                  variant="outline"
                  aria-label="Delete"
                  disabled={busy}
                  onClick={() => {
                    warn("");
                    confirmDelete(true);
                  }}
                >
                  <Trash2 size={18} />
                </Button>
              )}
            </div>
          </form>
        </dialog>
      )}
    </div>
  );
}
