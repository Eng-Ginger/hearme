// Live results of the HearMe listening test (/listen-results.html). Refreshes every 30 s.
import { useEffect, useState } from "react";

interface Row { people: number; trials: number; side_correct_pct: number | null; urgency_correct_pct: number | null; rt_median_ms: number | null; rt_p90_ms: number | null }
interface Summary { all: Row; by_group: Record<string, Row>; eyes_closed_people: number; updated: string }
const LABEL: Record<string, string> = { blind: "Blind", low_vision: "Low vision", sighted_helper: "Sighted helper", sighted: "Sighted" };
const f = (v: number | null, u = "") => (v === null ? "–" : `${v}${u}`);
const s = (v: number | null) => (v === null ? "–" : `${(v / 1000).toFixed(2)} s`);

export function ListenResults() {
  const [d, setD] = useState<Summary | null>(null);
  const [err, setErr] = useState(false);
  useEffect(() => {
    const load = () => fetch("/api/listen", { cache: "no-store" }).then((r) => r.json()).then((j) => { setD(j); setErr(false); }).catch(() => setErr(true));
    load();
    const id = window.setInterval(load, 30000);
    return () => clearInterval(id);
  }, []);
  const rows: [string, Row][] = d ? [["All", d.all], ...Object.entries(d.by_group).map(([k, v]) => [LABEL[k] ?? k, v] as [string, Row])] : [];
  return (
    <main className="ls">
      <a className="ls-brand" href="/">Hear<span>Me</span></a>
      <h1>Listening test: live results</h1>
      <p className="ls-muted">Real people, anonymous. Reaction time is from the start of the alert to the side answer. Updates every 30 s.
        {" "}<a href="/listen.html">Take the test</a>.</p>
      {err && <p role="alert">Could not load results.</p>}
      {d && (<>
        <p><span className="ls-big">{d.all.people}</span> people so far ({d.eyes_closed_people} with eyes closed)</p>
        <div className="ls-card" style={{ overflowX: "auto" }}>
          <table>
            <caption className="ls-sr">Results by group</caption>
            <thead><tr><th scope="col">Group</th><th scope="col">People</th><th scope="col">Correct side</th><th scope="col">Correct urgency</th><th scope="col">Median reaction</th><th scope="col">90th pct reaction</th></tr></thead>
            <tbody>{rows.map(([k, r]) => <tr key={k}><th scope="row">{k}</th><td>{r.people}</td><td>{f(r.side_correct_pct, " %")}</td><td>{f(r.urgency_correct_pct, " %")}</td><td>{s(r.rt_median_ms)}</td><td>{s(r.rt_p90_ms)}</td></tr>)}</tbody>
          </table>
        </div>
        <p className="ls-muted">Updated {new Date(d.updated).toLocaleTimeString()}. Small groups are not reliable. The spoken warning names the side, so “correct side” measures the whole alert, not 3D sound alone.</p>
      </>)}
    </main>
  );
}
