// Usage: npx tsx packages/receiver-core/scripts/bench.ts
// Per-packet processing time of the TypeScript receiver core (decode + filter + geometry + decision)
// over every cross-language trace, repeated. Used by docs/stress/latency.md.
import { readFileSync, readdirSync } from "node:fs";
import { join } from "node:path";
import { runTrace, type Trace } from "../src/receiver";

const dir = join(process.cwd(), "tests", "traces");
const traces = readdirSync(dir).filter((f) => f.endsWith(".json")).map((f) => JSON.parse(readFileSync(join(dir, f), "utf8")) as Trace);
const pkts = traces.reduce((s, t) => s + t.events.filter((e: { k: string }) => e.k === "pkt").length, 0);
for (let i = 0; i < 20; i++) traces.forEach(runTrace);   // warm-up (JIT)
const runs: number[] = [];
for (let r = 0; r < 15; r++) {
  const t0 = performance.now();
  for (let i = 0; i < 10; i++) traces.forEach(runTrace);
  runs.push(((performance.now() - t0) * 1000) / (pkts * 10));
}
runs.sort((a, b) => a - b);
console.log(JSON.stringify({ traces: traces.length, packets: pkts, us_per_packet_median: +runs[7].toFixed(2), us_per_packet_max: +runs[14].toFixed(2) }));
