import { useEffect, useRef, useState } from "react";
import {
  Mic,
  Paperclip,
  Square,
  Send,
  Check,
  LoaderCircle,
} from "lucide-react";
import { Button } from "@/components/ui/button";
import { api, money, SessionExpired } from "@/lib/api";
import { wav } from "@/lib/voice";
import { Playback } from "./insights";
import { PlannerCard } from "./twin";
import { Comparison, type Analysis } from "./purchase";

type Result = { tool: string; data: unknown };
type Turn = {
  id?: number;
  question: string;
  answer: string;
  results: Result[];
};
type Props = {
  month: string;
  busy: boolean;
  run: (fn: () => Promise<void>) => Promise<void>;
};
const prompts = [
  "Can I afford a ₹25,000 phone next month?",
  "What if I lose my job for three months?",
  "How can I save ₹1 lakh in six months?",
  "How much can I save by reducing food delivery?",
  "How much did I save?",
  "Compare monthly spending",
  "Find money leaks",
  "Show my latest transactions",
  "Calculate EMI on ₹50,000 for 12 months at 10%",
];
function Card({ result: { tool, data } }: { result: Result }) {
  if (
    [
      "simulate_financial_scenario",
      "get_savings_goals",
      "calculate_goal_completion",
      "generate_savings_plan",
    ].includes(tool)
  )
    return <PlannerCard tool={tool} data={data} />;
  if (
    tool === "simulate_purchase" &&
    (data as { needs_price?: boolean }).needs_price
  )
    return null;
  if (tool === "simulate_purchase")
    return <Comparison data={data as Analysis} />;
  return (
    <div className="surface day">
      <h2 className="capitalize">{tool.replaceAll("_", " ")}</h2>
      {Object.keys(data as object).length === 0 && <p>No matches</p>}
      {Array.isArray(data) ? (
        data.map((entry, i) =>
          entry.merchant ? (
            <div key={i} className="spread">
              <span>
                {entry.merchant} · {entry.date} · {entry.kind}
              </span>
              <strong>{money(entry.amount)}</strong>
            </div>
          ) : (
            <div key={i}>
              <strong>
                {entry.title} ·{" "}
                {money(
                  tool === "get_recurring_payments"
                    ? entry.evidence.at(-1).amount
                    : entry.monthly,
                )}
              </strong>
              <p>
                {entry.reason}{" "}
                {tool === "detect_money_leaks" && entry.assumptions}
              </p>
            </div>
          ),
        )
      ) : (
        <div className="metrics">
          {Object.entries(data as Record<string, unknown>).map(([k, v]) =>
            typeof v === "object" && v !== null ? null : (
              <div key={k}>
                <small className="capitalize">{k.replaceAll("_", " ")}</small>
                <strong>
                  {typeof v === "number"
                    ? money(v)
                    : v == null
                      ? "Unavailable"
                      : String(v) + (k === "rate" ? "%" : "")}
                </strong>
              </div>
            ),
          )}
        </div>
      )}
    </div>
  );
}

async function stream(
  month: string,
  question: string,
  receive: (event: string, value: string | Result) => void,
) {
  const response = await fetch("/api/agent", {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
      Accept: "text/event-stream",
    },
    body: JSON.stringify({ month, question }),
    signal: AbortSignal.timeout(120000),
  });
  if (response.status === 401) throw new SessionExpired();
  if (!response.ok || !response.body)
    throw Error("Couldn’t open the assistant. Retry your question.");
  const reader = response.body.pipeThrough(new TextDecoderStream()).getReader();
  let buffer = "";
  try {
    while (true) {
      const { done, value } = await reader.read();
      if (done) throw Error("Connection interrupted. Please retry.");
      buffer += value;
      const frames = buffer.split(/\r?\n\r?\n/);
      buffer = frames.pop()!;
      for (const frame of frames) {
        const event = frame.match(/^event: (.+)/m)?.[1],
          raw = frame.match(/^data: (.+)/m)?.[1];
        if (!event || !raw) continue;
        const data = JSON.parse(raw);
        if (event === "error") throw Error(data.message);
        if (event === "done") return;
        receive(event, data);
      }
    }
  } finally {
    await reader.cancel();
  }
}
export default function Assistant({ month, busy, run }: Props) {
  const [history, setHistory] = useState<Turn[]>([]);
  const [draft, edit] = useState("");
  const [pending, setPending] = useState<Turn>();
  const [activity, setActivity] = useState("");
  const [language, setLanguage] = useState("Auto");
  const [hint, say] = useState("");
  const [recording, record] = useState(false);
  const [retryClip, retry] = useState<Blob>();
  const [seconds, tick] = useState(0);
  const [ready, setReady] = useState(false);
  const recorder = useRef<MediaRecorder | null>(null);
  const picker = useRef<HTMLInputElement>(null);
  const input = useRef<HTMLTextAreaElement>(null);
  const live = useRef(true);
  const timer = useRef<number>(0);
  const requesting = useRef(false);
  useEffect(() => {
    live.current = true;
    let stopped = false;
    api("history?month=" + month)
      .then((items) => {
        if (!stopped) setHistory(items);
      })
      .catch(() => {
        if (!stopped)
          say("History unavailable. Reopen the assistant to retry.");
      })
      .finally(() => {
        if (!stopped) setReady(true);
      });
    return () => {
      stopped = true;
      live.current = false;
      clearInterval(timer.current);
      recorder.current?.stream.getTracks().forEach((t) => t.stop());
    };
  }, [month]);
  function submit(question: string) {
    if (!question.trim() || busy || recording || !ready) return;
    let turn: Turn = { question, answer: "", results: [] };
    setPending(turn);
    retry(undefined);
    say("");
    edit(question);
    run(async () => {
      try {
        await stream(month, question, (event, value) => {
          if (event === "tool_started") setActivity(String(value));
          if (event === "tool_completed") setActivity("");
          if (event === "saved") turn = { ...turn, id: Number(value) };
          if (event === "result")
            turn = { ...turn, results: [...turn.results, value as Result] };
          if (event === "delta")
            turn = { ...turn, answer: turn.answer + String(value) };
          setPending(turn);
        });
        setHistory((items) => [...items, turn]);
        edit("");
      } finally {
        setActivity("");
        setPending(undefined);
      }
    });
  }
  function upload(blob: Blob) {
    retry(undefined);
    say("Transcribing with Saaras…");
    run(async () => {
      try {
        const body = new FormData();
        body.append("file", await wav(blob), "question.wav");
        const result = await api("speech?language=" + language, "POST", body);
        edit(result.transcript);
        say(
          (result.language || language) +
            " · Check the amount and edit before sending.",
        );
        requestAnimationFrame(() => input.current?.focus());
      } catch (e) {
        retry(blob);
        say("Transcription failed. Retry this clip or choose another.");
        throw e;
      }
    });
  }
  async function mic() {
    if (recording) {
      if (recorder.current?.state === "recording") recorder.current.stop();
      return;
    }
    if (requesting.current) return;
    requesting.current = true;
    let source: MediaStream | undefined;
    try {
      retry(undefined);
      say("Waiting for microphone…");
      source = await navigator.mediaDevices.getUserMedia({ audio: true });
      if (!live.current) {
        source.getTracks().forEach((t) => t.stop());
        return;
      }
      const device = new MediaRecorder(source);
      recorder.current = device;
      const parts: Blob[] = [];
      device.ondataavailable = (e) => parts.push(e.data);
      device.onstop = () => {
        clearInterval(timer.current);
        device.stream.getTracks().forEach((t) => t.stop());
        if (!live.current) return;
        record(false);
        upload(new Blob(parts, { type: device.mimeType }));
      };
      device.onerror = () => {
        device.onstop = null;
        device.stream.getTracks().forEach((t) => t.stop());
        clearInterval(timer.current);
        record(false);
        say("Recording failed. Upload a clip instead.");
      };
      device.start();
      tick(0);
      record(true);
      say("");
      const start = Date.now();
      timer.current = window.setInterval(() => {
        const elapsed = Math.floor((Date.now() - start) / 1000);
        tick(elapsed);
        if (elapsed >= 29 && device.state === "recording") device.stop();
      }, 200);
    } catch {
      source?.getTracks().forEach((t) => t.stop());
      say(
        "Microphone unavailable. Allow access on localhost or HTTPS, or upload audio.",
      );
    } finally {
      requesting.current = false;
    }
  }
  const turns = pending ? [...history, pending] : history;
  return (
    <div className="day agent">
      <section className="surface day">
        <h2>Ask PaisaGuard</h2>
        <p>
          Speak or type a question. Sarvam receives your question, recorded
          audio and selected financial facts. Never share banking credentials or
          payment codes. Review voice transcripts before sending.
        </p>
        <div className="voice-tools">
          <label>
            Language
            <select
              value={language}
              onChange={(e) => setLanguage(e.target.value)}
              disabled={busy || recording}
            >
              {["Auto", "English", "Hindi", "Hinglish", "Assamese"].map((l) => (
                <option key={l} value={l}>
                  {
                    {
                      Auto: "Auto-detect",
                      English: "English",
                      Hindi: "Hindi · हिन्दी",
                      Hinglish: "Hinglish · Hindi + English",
                      Assamese: "Assamese · অসমীয়া",
                    }[l]
                  }
                </option>
              ))}
            </select>
          </label>
          <Button variant="outline" disabled={busy} onClick={mic}>
            {recording ? (
              <>
                <Square size={16} />
                Stop · {seconds}s
              </>
            ) : (
              <>
                <Mic size={16} />
                Record
              </>
            )}
          </Button>
          <Button
            variant="outline"
            disabled={busy || recording}
            onClick={() => picker.current?.click()}
          >
            <Paperclip size={16} />
            Upload audio
          </Button>
          {retryClip && (
            <>
              <Button
                disabled={busy || recording}
                onClick={() => upload(retryClip)}
              >
                Retry clip
              </Button>
              <Button
                variant="ghost"
                onClick={() => {
                  retry(undefined);
                  say("");
                }}
              >
                Discard clip
              </Button>
            </>
          )}
          <input
            hidden
            type="file"
            accept="audio/*"
            ref={picker}
            onChange={(e) => {
              const file = e.target.files?.[0];
              e.target.value = "";
              if (file) upload(file);
            }}
          />
        </div>
        <small role="status">
          {hint ||
            "Up to 30 seconds · WAV recommended · Recording stops at 29s"}
        </small>
        <form
          onSubmit={(e) => {
            e.preventDefault();
            submit(draft.trim());
          }}
          className="ask"
        >
          <textarea
            rows={2}
            maxLength={800}
            disabled={busy || recording}
            aria-label="Question"
            ref={input}
            placeholder="What would you like to know?"
            value={draft}
            onChange={(e) => edit(e.target.value)}
            onKeyDown={(e) => {
              if (
                e.key === "Enter" &&
                !e.shiftKey &&
                !e.nativeEvent.isComposing
              ) {
                e.preventDefault();
                e.currentTarget.form?.requestSubmit();
              }
            }}
          />
          <Button
            aria-label="Send"
            disabled={busy || !draft.trim() || recording || !ready}
          >
            <Send size={18} />
          </Button>
        </form>
        <div className="suggestions">
          {prompts.map((q) => (
            <button
              key={q}
              disabled={busy || recording || !ready}
              onClick={() => submit(q)}
            >
              {q}
            </button>
          ))}
        </div>
      </section>
      <div className="spread">
        <h2>Conversation history</h2>
        <small>{month} · Newest first</small>
      </div>
      {ready && !turns.length && (
        <p>Your questions and results will appear here.</p>
      )}
      {turns
        .slice()
        .reverse()
        .map((turn, i) => (
          <section className="turn day" key={turns.length - i}>
            <strong>{turn.question}</strong>
            <div className="suggestions" role="status">
              {turn.results.map((r, j) => (
                <small key={j}>
                  <Check size={15} />
                  {r.tool.replaceAll("_", " ")}
                </small>
              ))}
              {turn === pending && (
                <small>
                  <LoaderCircle
                    className="motion-safe:animate-spin"
                    size={15}
                  />
                  {activity.replaceAll("_", " ") || "Sarvam 105B"}
                </small>
              )}
            </div>
            <div aria-live="polite">{turn.answer}</div>
            {turn.id && turn !== pending && (
              <Playback
                id={turn.id}
                hindi={
                  language === "Hindi" ||
                  language === "Hinglish" ||
                  /[अ-ह]/.test(turn.question)
                }
              />
            )}
            {turn.results.map((result, j) => (
              <Card key={j} result={result} />
            ))}
          </section>
        ))}
    </div>
  );
}
