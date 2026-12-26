import { useRef, useState } from "react";
import { ArrowRight, ScanSearch, X } from "lucide-react";
import { Button } from "@/components/ui/button";
import { money } from "@/lib/api";

type Status = "Pending" | "Accepted" | "Dismissed";
type Opportunity = {
  id: string;
  title: string;
  reason: string;
  action: string;
  assumptions: string;
  monthly: number;
  annual: number;
  status: Status;
  evidence: {
    id: number;
    merchant: string;
    date: string;
    amount: number;
    reference: string | null;
    category: string;
    kind: string;
  }[];
};
export type Report = {
  count: number;
  monthly: number;
  annual: number;
  items: Opportunity[];
};
export function LeakSummary({
  report,
  open,
  hidden,
}: {
  report: Report;
  open: () => void;
  hidden: boolean;
}) {
  return (
    <button className="insight" onClick={open}>
      <ScanSearch />
      <span>
        <strong>Money leaks · {report.count} active</strong>
        <br />
        <small>
          {report.count
            ? "Potential savings this month"
            : "Review spending patterns"}
        </small>
      </span>
      <b>{hidden ? "••••" : money(report.monthly)}</b>
      <ArrowRight size={18} />
    </button>
  );
}
export function Leaks({
  report,
  busy,
  choose,
}: {
  report: Report;
  busy: boolean;
  choose: (id: string, status: Status) => void;
}) {
  const drawer = useRef<HTMLDialogElement>(null);
  const [selected, select] = useState("");
  const item = report.items.find((i) => i.id === selected);
  return (
    <div className="day">
      <div className="surface estimates">
        <div>
          <p>Potential this month</p>
          <b>{money(report.monthly)}</b>
        </div>
        <div>
          <p>Over a year</p>
          <b>{money(report.annual)}</b>
        </div>
        <p>
          Estimates include pending and accepted ideas. One-off charges count
          once. Accepting records your intent and leaves your ledger unchanged.
        </p>
      </div>
      {!report.items.length && (
        <div className="surface">
          <h2>No patterns flagged</h2>
          <p>
            Try a different month or import more history to compare spending.
          </p>
        </div>
      )}
      <div className="ideas">
        {report.items.map((o) => (
          <article key={o.id} className="surface idea">
            <div className="spread">
              <h2>{o.title}</h2>
              <small>{o.status}</small>
            </div>
            <p>{o.reason}</p>
            <div>
              <b>{money(o.monthly)}</b> this month · {money(o.annual)} over a
              year
            </div>
            <div>{o.action}</div>
            <small>{o.assumptions}</small>
            <div className="spread mt-auto">
              <button
                className="text-primary py-2"
                onClick={() => {
                  select(o.id);
                  drawer.current?.showModal();
                }}
              >
                Evidence ({o.evidence.length}) →
              </button>
              <div className="flex">
                {(["Dismissed", "Accepted", "Pending"] as const).map(
                  (status) =>
                    status !== o.status && (
                      <Button
                        key={status}
                        disabled={busy}
                        variant={status === "Accepted" ? "outline" : "ghost"}
                        onClick={() => choose(o.id, status)}
                      >
                        {status === "Accepted"
                          ? "Accept"
                          : status === "Dismissed"
                            ? "Dismiss"
                            : "Reset"}
                      </Button>
                    ),
                )}
              </div>
            </div>
          </article>
        ))}
      </div>
      <dialog
        className="evidence"
        ref={drawer}
        aria-label="Transaction evidence"
      >
        <div className="spread">
          <h2>Transaction evidence</h2>
          <Button
            variant="ghost"
            aria-label="Close evidence"
            onClick={() => drawer.current?.close()}
          >
            <X size={20} />
          </Button>
        </div>
        {item && (
          <>
            <strong>{item.title}</strong>
            <p>
              {item.reason} {item.assumptions}
            </p>
            {item.evidence.map((t) => (
              <div className="source spread" key={t.id}>
                <div>
                  {t.merchant}
                  <br />
                  <small>
                    {t.date} · {t.kind} · {t.category}
                    {t.reference && " · " + t.reference}
                  </small>
                </div>
                <strong>{money(t.amount)}</strong>
              </div>
            ))}
          </>
        )}
      </dialog>
    </div>
  );
}
