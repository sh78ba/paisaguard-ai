import { useState, useEffect } from "react";
import { ArrowUpRight, Sparkles, Volume2 } from "lucide-react";
import { Button } from "@/components/ui/button";
import { api } from "@/lib/api";

type Idea = { title: string; reason: string; page: number };
export type Health = {
  score: number | null;
  factors: { name: string; detail: string; value: number; maximum: number }[];
  ideas: Idea[];
};
export function Insights({
  month,
  health,
  open,
  hidden,
}: {
  month: string;
  health: Health;
  open: (i: number) => void;
  hidden: boolean;
}) {
  const [rank, set] = useState<{ index: number | null; ideas: Idea[] }>();
  useEffect(() => {
    if (hidden || health.ideas.length < 2) return;
    let stopped = false;
    const timer = setTimeout(
      () =>
        api("prioritize?month=" + month, "POST")
          .then((value) => {
            if (!stopped) set(value);
          })
          .catch(() => {}),
      500,
    );
    return () => {
      stopped = true;
      clearTimeout(timer);
    };
  }, [month, health, hidden]);
  const index = rank?.index;
  const ideas = rank?.ideas || health.ideas;
  const top = ideas[index ?? 0];
  return (
    <section className="pulse surface">
      <div className="score">
        <svg viewBox="0 0 100 100" aria-hidden>
          <circle cx="50" cy="50" r="44" />
          <circle
            cx="50"
            cy="50"
            r="44"
            pathLength="100"
            strokeDasharray={(hidden ? 0 : (health.score ?? 0)) + " 100"}
          />
        </svg>
        <strong>{hidden ? "••" : (health.score ?? "—")}</strong>
        <small>/ 100</small>
      </div>
      <div>
        <h2>Financial health</h2>
        <p>Monthly estimate · Independent of credit scores</p>
        {!hidden && (
          <details>
            <summary>How it’s scored</summary>
            {health.factors.length === 0 && (
              <p>Needs income and essential spending.</p>
            )}
            {health.factors.map((f) => (
              <div key={f.name}>
                <strong>
                  {f.name} · {f.value}/{f.maximum}
                </strong>
                <p>{f.detail}</p>
              </div>
            ))}
            <small>
              Essentials include rent, food, transport and loan EMI. These
              thresholds are illustrative.
            </small>
          </details>
        )}
      </div>
      {!hidden && (
        <div className="advice">
          <small>
            <Sparkles size={14} />
            {index != null
              ? "Prioritised by Sarvam 105B"
              : "Suggested next step"}
          </small>
          <button onClick={() => open(top.page)}>
            {top.title} <ArrowUpRight size={16} />
          </button>
          <p>{top.reason}</p>
          {ideas.length > 1 && (
            <details>
              <summary>More ideas</summary>
              {ideas
                .filter((i) => i !== top)
                .map((i) => (
                  <div key={i.title}>
                    <button onClick={() => open(i.page)}>{i.title} ↗</button>
                    <p>{i.reason}</p>
                  </div>
                ))}
            </details>
          )}
        </div>
      )}
    </section>
  );
}

export function Playback({ id, hindi }: { id: number; hindi: boolean }) {
  const [language, choose] = useState(hindi ? "Hindi" : "English");
  const [loading, wait] = useState(false);
  const [url, set] = useState("");
  const [error, warn] = useState("");
  useEffect(
    () => () => {
      if (url) URL.revokeObjectURL(url);
    },
    [url],
  );
  async function listen() {
    wait(true);
    warn("");
    try {
      const response = await fetch(
        "/api/playback?key=" + id + "&language=" + language,
        { method: "POST", signal: AbortSignal.timeout(30000) },
      );
      if (!response.ok) {
        const body = await response.json();
        warn(body.detail || "Playback failed.");
        return;
      }
      set(URL.createObjectURL(await response.blob()));
    } catch {
      warn("Unable to play audio. Please retry.");
    } finally {
      wait(false);
    }
  }
  return (
    <div className="listen">
      <label>
        Spoken reply
        <select
          disabled={loading}
          value={language}
          onChange={(e) => {
            choose(e.target.value);
            set("");
            warn("");
          }}
        >
          <option>English</option>
          <option value="Hindi">Hindi summary · हिन्दी</option>
        </select>
      </label>
      {url ? (
        <audio controls autoPlay src={url} aria-label="Spoken answer" />
      ) : (
        <Button onClick={listen} disabled={loading} variant="outline">
          <Volume2 size={16} />
          {loading ? "Generating…" : "Listen"}
        </Button>
      )}
      <small>
        {error || "Listen sends this answer’s figures to Sarvam Bulbul."}
      </small>
    </div>
  );
}
