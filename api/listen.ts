// HearMe listening test API (Vercel Function, Node runtime, private Vercel Blob store "hearme-listening").
//   POST /api/listen                 save one finished, anonymous test (JSON body, validated)
//   GET  /api/listen                 summary by group (people, % correct side/urgency, median + p90 reaction time)
//   GET  /api/listen?format=csv      every trial as CSV (one row per trial)
// Nothing identifying is stored: no name, no IP address, no user agent, no cookies. Only the fields validated below.
import { get, list, put } from "@vercel/blob";

const GROUPS = ["blind", "low_vision", "sighted_helper", "sighted"] as const;
const VEH = ["e_bike", "e_scooter"] as const;
const SIDES = ["left", "right"] as const;
const URG = ["normal", "urgent"] as const;
type Group = (typeof GROUPS)[number];
interface Trial { vehicle: string; side: string; urgency: string; ans_side: string; ans_urgency: string; rt_side_ms: number; rt_urgency_ms: number }
interface Result { v: 1; group: Group; eyes_closed: boolean; device: "phone" | "laptop"; headphone_tries: number; trials: Trial[]; finished_at: string }

const JSON_H = { "content-type": "application/json", "cache-control": "no-store" };
const bad = (msg: string, status = 400) => new Response(JSON.stringify({ ok: false, error: msg }), { status, headers: JSON_H });
const has = <T extends readonly string[]>(arr: T, v: unknown): v is T[number] => typeof v === "string" && (arr as readonly string[]).includes(v);
const rt = (v: unknown) => typeof v === "number" && Number.isFinite(v) && v >= 0 && v <= 60000;

function validate(b: unknown): Result | string {
  if (!b || typeof b !== "object") return "body";
  const o = b as Record<string, unknown>;
  if (!has(GROUPS, o.group)) return "group";
  if (typeof o.eyes_closed !== "boolean") return "eyes_closed";
  if (o.device !== "phone" && o.device !== "laptop") return "device";
  if (typeof o.headphone_tries !== "number" || o.headphone_tries < 1 || o.headphone_tries > 20) return "headphone_tries";
  if (!Array.isArray(o.trials) || o.trials.length !== 12) return "trials";
  const trials: Trial[] = [];
  for (const t of o.trials as Record<string, unknown>[]) {
    if (!has(VEH, t.vehicle) || !has(SIDES, t.side) || !has(URG, t.urgency) || !has(SIDES, t.ans_side) || !has(URG, t.ans_urgency)
      || !rt(t.rt_side_ms) || !rt(t.rt_urgency_ms)) return "trial";
    trials.push({ vehicle: t.vehicle, side: t.side, urgency: t.urgency, ans_side: t.ans_side, ans_urgency: t.ans_urgency,
      rt_side_ms: Math.round(t.rt_side_ms as number), rt_urgency_ms: Math.round(t.rt_urgency_ms as number) });
  }
  // only a coarse date is kept (no exact time of day)
  return { v: 1, group: o.group, eyes_closed: o.eyes_closed, device: o.device, headphone_tries: Math.round(o.headphone_tries),
    trials, finished_at: new Date().toISOString().slice(0, 10) };
}

async function loadAll(): Promise<Result[]> {
  const out: Result[] = [];
  let cursor: string | undefined;
  do {
    const page = await list({ prefix: "listen/", cursor, limit: 1000 });
    const got = await Promise.all(page.blobs.map(async (b) => {
      try {
        const r = await get(b.pathname, { access: "private" });
        if (!r?.stream) return null;
        return JSON.parse(await new Response(r.stream).text()) as Result;
      } catch { return null; }
    }));
    for (const g of got) if (g && g.v === 1) out.push(g);
    cursor = page.hasMore ? page.cursor : undefined;
  } while (cursor);
  return out;
}

const pct = (a: number, n: number) => (n ? Math.round((1000 * a) / n) / 10 : null);
function quantile(xs: number[], q: number): number | null {
  if (!xs.length) return null;
  const s = [...xs].sort((a, b) => a - b), i = (s.length - 1) * q, lo = Math.floor(i), hi = Math.ceil(i);
  return Math.round(s[lo] + (s[hi] - s[lo]) * (i - lo));
}
function summarise(rs: Result[]) {
  const row = (sel: Result[]) => {
    const tr = sel.flatMap((r) => r.trials);
    const rts = tr.map((t) => t.rt_side_ms);
    return { people: sel.length, trials: tr.length,
      side_correct_pct: pct(tr.filter((t) => t.ans_side === t.side).length, tr.length),
      urgency_correct_pct: pct(tr.filter((t) => t.ans_urgency === t.urgency).length, tr.length),
      rt_median_ms: quantile(rts, 0.5), rt_p90_ms: quantile(rts, 0.9) };
  };
  const by: Record<string, ReturnType<typeof row>> = {};
  for (const g of GROUPS) by[g] = row(rs.filter((r) => r.group === g));
  return { all: row(rs), by_group: by, eyes_closed_people: rs.filter((r) => r.eyes_closed).length, updated: new Date().toISOString() };
}

function csv(rs: Result[]): string {
  const head = "test,group,device,eyes_closed,headphone_tries,date,trial,vehicle,side,urgency,ans_side,ans_urgency,side_ok,urgency_ok,rt_side_ms,rt_urgency_ms";
  const lines = [head];
  rs.forEach((r, i) => r.trials.forEach((t, j) => lines.push([i + 1, r.group, r.device, r.eyes_closed, r.headphone_tries, r.finished_at, j + 1,
    t.vehicle, t.side, t.urgency, t.ans_side, t.ans_urgency, t.ans_side === t.side, t.ans_urgency === t.urgency, t.rt_side_ms, t.rt_urgency_ms].join(","))));
  return lines.join("\n") + "\n";
}

export async function POST(request: Request): Promise<Response> {
  const text = await request.text();
  if (text.length > 8000) return bad("too large", 413);
  let body: unknown;
  try { body = JSON.parse(text); } catch { return bad("json"); }
  const r = validate(body);
  if (typeof r === "string") return bad("invalid " + r);
  const id = crypto.randomUUID();
  await put(`listen/${id}.json`, JSON.stringify(r), { access: "private", contentType: "application/json", addRandomSuffix: false });
  return new Response(JSON.stringify({ ok: true }), { status: 201, headers: JSON_H });
}

export async function GET(request: Request): Promise<Response> {
  const rs = await loadAll();
  if (new URL(request.url).searchParams.get("format") === "csv")
    return new Response(csv(rs), { headers: { "content-type": "text/csv; charset=utf-8", "cache-control": "no-store" } });
  return new Response(JSON.stringify(summarise(rs)), { headers: JSON_H });
}
