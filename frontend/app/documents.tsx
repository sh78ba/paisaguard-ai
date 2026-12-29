import { useEffect, useState, useRef } from "react";
import { CloudUpload, Download, FileText, LoaderCircle } from "lucide-react";
import { api, MatchReview, type Match } from "@/lib/api";
import { Button } from "@/components/ui/button";

type Option = { id: number; name: string };
type Job = {
  id: number;
  name: string;
  kind: string;
  state: string;
  error: string | null;
  count: number;
  imported: number[];
  linked: number;
};
type Draft = {
  index: number;
  date: string;
  merchant: string;
  direction: string;
  reference: string;
  amount: string;
  currency: string;
  category_id: number;
  kind: string;
  basis: string;
  original: Record<string, string>;
};
type Row = Draft & {
  verified: boolean;
  account_id: number;
  destination_id: number;
};
type Props = {
  accounts: Option[];
  categories: Option[];
  busy: boolean;
  run: (task: () => Promise<void>) => Promise<void>;
  imported: (month: string) => Promise<void>;
};
const kinds = [
  "Bank statement",
  "Credit card statement",
  "UPI screenshot",
  "Shopping receipt",
  "Utility bill",
];
const active = (j: Job) => ["Uploaded", "Processing"].includes(j.state);
const internal = (kind: string) => ["transfer", "repayment"].includes(kind);
function payload(r: Row) {
  const [whole, fraction = ""] = r.amount.trim().split(".");
  return {
    index: r.index,
    verified: r.verified,
    date: r.date,
    merchant: r.merchant,
    amount: Number(whole + fraction.padEnd(2, "0")),
    reference: r.reference,
    currency: r.currency,
    direction: r.direction,
    kind: r.kind,
    category_id: r.category_id,
    account_id: r.account_id,
    destination_id: internal(r.kind) ? r.destination_id : null,
  };
}
function valid(r: Row) {
  return (
    /^\d{4}-\d{2}-\d{2}$/.test(r.date) &&
    r.merchant.trim() &&
    r.merchant.trim().length <= 90 &&
    r.reference.length <= 120 &&
    /^\d{1,11}(\.\d{1,2})?$/.test(r.amount.trim()) &&
    payload(r).amount > 0 &&
    payload(r).amount <= 1e12 &&
    r.currency === "INR" &&
    r.direction &&
    r.kind &&
    (internal(r.kind)
      ? r.destination_id !== r.account_id
      : (r.direction === "debit") === (r.kind === "expense"))
  );
}
export default function Documents({
  accounts,
  categories,
  busy,
  run,
  imported,
}: Props) {
  const [jobs, setJobs] = useState<Job[]>([]);
  const [doc, setDoc] = useState<Job | null>(null);
  const [rows, setRows] = useState<Row[]>([]);
  const [kind, setKind] = useState(kinds[0]);
  const [consent, agree] = useState(false);
  const [file, setFile] = useState<File | null>(null);
  const [message, say] = useState("");
  const [drag, setDrag] = useState(false);
  const [matches, flag] = useState<Record<number, Match[]>>({});
  const [choices, choose] = useState<Record<number, number | "separate">>({});
  const [final, confirm] = useState(false);
  const picker = useRef<HTMLInputElement>(null);
  const processing = jobs.some(active);
  useEffect(() => {
    if (doc) return;
    let stopped = false;
    let timer = setTimeout(poll, 0);
    async function poll() {
      try {
        const latest: Job[] = await api("documents");
        if (stopped) return;
        setJobs(latest);
        if (!latest.some(active)) return;
      } catch {
        if (!stopped) say("Couldn’t refresh. Reopen Documents to retry.");
      }
      if (!stopped) timer = setTimeout(poll, 2500);
    }
    return () => {
      stopped = true;
      clearTimeout(timer);
    };
  }, [doc, processing]);
  function upload() {
    if (!file || !consent) return;
    const body = new FormData();
    body.append("file", file);
    body.append("consent", "true");
    run(async () => {
      const job = await api(
        "documents?kind=" + encodeURIComponent(kind),
        "POST",
        body,
      );
      say(
        job.duplicate
          ? "This file is already in your history."
          : "Upload received. You can leave while we process it.",
      );
      setFile(null);
      agree(false);
      setJobs(await api("documents"));
    });
  }
  function review(job: Job) {
    run(async () => {
      const detail = await api("documents/" + job.id);
      setRows(
        detail.rows.map((r: Draft) => ({
          ...r,
          verified: false,
          account_id:
            accounts[job.kind === kinds[1] && !internal(r.kind) ? 1 : 0].id,
          destination_id: accounts[r.kind === "repayment" ? 1 : 2].id,
        })),
      );
      flag({});
      choose({});
      setDoc(job);
      confirm(false);
      window.scrollTo(0, 0);
    });
  }
  const selected = rows.filter((r) => r.verified);
  function submit() {
    if (!doc || !final || !selected.length || !selected.every(valid)) return;
    run(async () => {
      try {
        await api("documents/" + doc.id + "/confirm", "POST", {
          rows: selected.map((r) => ({
            ...payload(r),
            match_id: choices[r.index],
          })),
        });
      } catch (e) {
        if (!(e instanceof MatchReview)) throw e;
        flag(e.matches);
        confirm(false);
        requestAnimationFrame(() =>
          document.querySelector<HTMLElement>(".pair")?.focus(),
        );
        return;
      }
      setDoc(null);
      setRows([]);
      say("Import completed.");
      await imported(
        selected
          .map((r) => r.date)
          .sort()
          .at(-1)!
          .slice(0, 7),
      );
    });
  }
  const options = (items: Option[]) =>
    items.map((c) => (
      <option key={c.id} value={c.id}>
        {c.name}
      </option>
    ));
  if (doc)
    return (
      <div className="day">
        <div className="spread">
          <h2>{doc.name}</h2>
          <Button
            disabled={busy}
            variant="outline"
            onClick={() => {
              setDoc(null);
              say("");
            }}
          >
            Back to files
          </Button>
        </div>
        <p>
          Compare each row with the source before ticking Verified. Category
          corrections are remembered. For internal movements, set the paying
          account first. Only posted INR transactions are supported. Leaving
          discards unsaved edits.
        </p>
        <div role="table" aria-label="Review transactions">
          {rows.map((r, i) => {
            function update(change: Partial<Row>) {
              confirm(false);
              flag({});
              choose({});
              setRows(
                rows.map((row, n) =>
                  n === i ? { ...r, verified: false, ...change } : row,
                ),
              );
            }
            return (
              <div
                role="row"
                key={i}
                className={"surface review " + (r.verified ? "checked" : "")}
              >
                <div role="cell" className="spread">
                  <strong>
                    #{i + 1} · {r.basis}
                  </strong>
                  <label className="tick">
                    <input
                      type="checkbox"
                      checked={r.verified}
                      disabled={!valid(r) || busy}
                      onChange={(e) => update({ verified: e.target.checked })}
                    />
                    Verified
                  </label>
                </div>
                <div role="cell" className="fields">
                  <label>
                    Date
                    <input
                      type="date"
                      value={r.date}
                      onChange={(e) => update({ date: e.target.value })}
                    />
                  </label>
                  <label>
                    Merchant
                    <input
                      value={r.merchant}
                      maxLength={90}
                      onChange={(e) => update({ merchant: e.target.value })}
                    />
                  </label>
                  <label>
                    Amount
                    <input
                      inputMode="decimal"
                      value={r.amount}
                      onChange={(e) => update({ amount: e.target.value })}
                    />
                  </label>
                  <label>
                    Currency
                    <input
                      value={r.currency}
                      placeholder="INR"
                      onChange={(e) =>
                        update({ currency: e.target.value.toUpperCase() })
                      }
                    />
                  </label>
                  <label>
                    Direction
                    <select
                      value={r.direction}
                      onChange={(e) => update({ direction: e.target.value })}
                    >
                      <option value="">Choose</option>
                      <option>debit</option>
                      <option>credit</option>
                    </select>
                  </label>
                  <label>
                    Reference
                    <input
                      maxLength={120}
                      value={r.reference}
                      placeholder="Optional"
                      onChange={(e) => update({ reference: e.target.value })}
                    />
                  </label>
                  <label>
                    Category
                    <select
                      value={r.category_id}
                      onChange={(e) =>
                        update({ category_id: Number(e.target.value) })
                      }
                    >
                      {options(categories)}
                    </select>
                  </label>
                  <label>
                    Type
                    <select
                      value={r.kind}
                      onChange={(e) => update({ kind: e.target.value })}
                    >
                      <option value="">Choose</option>
                      {[
                        "income",
                        "expense",
                        "transfer",
                        "repayment",
                        "refund",
                      ].map((k) => (
                        <option key={k}>{k}</option>
                      ))}
                    </select>
                  </label>
                  <label>
                    {internal(r.kind) ? "From account" : "Account"}
                    <select
                      value={r.account_id}
                      onChange={(e) =>
                        update({ account_id: Number(e.target.value) })
                      }
                    >
                      {options(accounts)}
                    </select>
                  </label>
                  {internal(r.kind) && (
                    <label>
                      To account
                      <select
                        value={r.destination_id}
                        onChange={(e) =>
                          update({ destination_id: Number(e.target.value) })
                        }
                      >
                        {options(accounts)}
                      </select>
                    </label>
                  )}
                </div>
                <div role="cell">
                  {!valid(r) && (
                    <p className="text-amber-300">
                      Check date, merchant, positive INR amount, direction, type
                      and accounts.
                    </p>
                  )}
                  <details>
                    <summary>Original extraction</summary>
                    {Object.entries(r.original).map(([k, v]) => (
                      <p key={k}>
                        {k} · {v || "Missing"}
                      </p>
                    ))}
                  </details>
                </div>
              </div>
            );
          })}
        </div>
        {Object.keys(matches).length > 0 && (
          <section className="pair day" tabIndex={-1}>
            <h2>Reconcile possible matches</h2>
            <p>
              No entries have been imported. Link an existing ledger entry to
              avoid counting it twice, or keep separate payments. Compare
              references with the source.
            </p>
            {selected
              .filter((r) => matches[r.index])
              .map((r) => (
                <fieldset key={r.index} disabled={busy}>
                  <legend>
                    #{r.index + 1} · {r.merchant} · ₹{r.amount} · {r.date} ·{" "}
                    {r.reference}
                  </legend>
                  {matches[r.index].map((m) => (
                    <label key={m.id}>
                      <input
                        type="radio"
                        name={"match" + r.index}
                        checked={choices[r.index] === m.id}
                        disabled={
                          choices[r.index] !== m.id &&
                          Object.values(choices).includes(m.id)
                        }
                        onChange={() => {
                          confirm(false);
                          choose({ ...choices, [r.index]: m.id });
                        }}
                      />
                      Link #{m.id} · {m.account} · {m.date} · {m.merchant} ·{" "}
                      {m.reference || "No reference"} · {m.reason}
                    </label>
                  ))}
                  <label>
                    <input
                      type="radio"
                      name={"match" + r.index}
                      checked={choices[r.index] === "separate"}
                      onChange={() => {
                        confirm(false);
                        choose({ ...choices, [r.index]: "separate" });
                      }}
                    />
                    Keep as a separate entry
                  </label>
                </fieldset>
              ))}
          </section>
        )}
        <div className="surface spread finalize">
          <label className="tick">
            <input
              type="checkbox"
              checked={final}
              disabled={
                !selected.length ||
                busy ||
                selected.some((r) => matches[r.index] && !choices[r.index])
              }
              onChange={(e) => confirm(e.target.checked)}
            />
            Finish this document and skip all unchecked rows permanently
          </label>
          <Button disabled={!final || busy} onClick={submit}>
            {Object.keys(matches).length
              ? "Confirm reconciliation"
              : "Import " + selected.length + " verified"}
          </Button>
        </div>
      </div>
    );
  return (
    <div className="day">
      <div className="spread">
        <label>
          Document type
          <select
            disabled={busy}
            value={kind}
            onChange={(e) => setKind(e.target.value)}
          >
            {kinds.map((k) => (
              <option key={k}>{k}</option>
            ))}
          </select>
        </label>
        <a
          className="flex gap-2 items-center text-primary"
          href="/api/documents/demo.pdf"
          download
        >
          <Download size={18} />
          Download demo statement
        </a>
      </div>
      <div
        className={"dropzone " + (drag ? "drag" : "")}
        onDragOver={(e) => {
          e.preventDefault();
          setDrag(true);
        }}
        onDragLeave={() => setDrag(false)}
        onDrop={(e) => {
          e.preventDefault();
          setDrag(false);
          if (!busy) {
            agree(false);
            setFile(e.dataTransfer.files[0] || null);
          }
        }}
      >
        {file && (
          <label className="tick">
            <input
              type="checkbox"
              disabled={busy}
              checked={consent}
              onChange={(e) => agree(e.target.checked)}
            />
            I consent to sending this file to Sarvam for extraction and merchant
            categorisation.
          </label>
        )}
        <CloudUpload size={32} className="text-primary" />
        <h2>{file?.name || "Drop a document here"}</h2>
        <p>PDF, PNG, JPEG or TIFF · 8 MB · 20 pages · 24 MP</p>
        <input
          hidden
          type="file"
          ref={picker}
          accept=".pdf,.png,.jpg,.jpeg,.tif,.tiff"
          onChange={(e) => {
            agree(false);
            setFile(e.target.files?.[0] || null);
            e.target.value = "";
          }}
        />
        <div className="spread">
          <Button
            variant="outline"
            disabled={busy}
            onClick={() => picker.current?.click()}
          >
            {file ? "Change file" : "Choose file"}
          </Button>
          {file && (
            <Button disabled={busy || !consent} onClick={upload}>
              Upload & extract
            </Button>
          )}
        </div>
        <small>
          Use synthetic files. Never include bank passwords, OTPs, UPI PINs or
          card security codes. Results stay in your account until deleted.
        </small>
      </div>
      <p role="status">{message}</p>
      <h2>File history</h2>
      {!jobs.length && (
        <p>
          Your files will appear here. Nothing enters your ledger until you
          confirm.
        </p>
      )}
      {jobs.map((j) => (
        <div className="surface spread" key={j.id}>
          <div className="flex gap-3 items-center">
            <FileText className="shrink-0" />
            <div>
              <strong>
                #{j.id} · {j.name}
              </strong>
              <p>
                {j.kind} · {j.state}
                {j.state === "Completed"
                  ? " · " +
                    j.imported.length +
                    " imported · " +
                    j.linked +
                    " linked"
                  : ""}
              </p>
            </div>
          </div>
          {!active(j) && (
            <Button
              disabled={busy}
              variant="ghost"
              onClick={() => {
                if (
                  window.confirm(
                    "Delete this file’s local extraction and review data? Imported entries and chat history stay. Uploading again could create duplicates.",
                  )
                )
                  run(async () => {
                    await api("documents/" + j.id, "DELETE");
                    setJobs(await api("documents"));
                    say("Extraction deleted. Imported entries are unchanged.");
                  });
              }}
            >
              Delete document
            </Button>
          )}
          {active(j) && (
            <LoaderCircle
              aria-label="Processing"
              className="motion-safe:animate-spin text-primary"
            />
          )}
          {j.error && <p role="alert">{j.error} Re-upload to retry.</p>}
          {j.state === "Needs Review" && (
            <Button disabled={busy} onClick={() => review(j)}>
              Review {j.count} rows
            </Button>
          )}
        </div>
      ))}
    </div>
  );
}
