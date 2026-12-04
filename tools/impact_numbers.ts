// Impact calculator numbers with the page defaults (same code as /impact.html): writes docs/impact_numbers.json.
// Run: npx tsx tools/impact_numbers.ts
import { writeFileSync } from "node:fs";
import { calculate } from "../apps/lab/src/impact/calc";
import { fromPreset } from "../apps/lab/src/impact/ImpactPage";

const out: Record<string, unknown> = { generated_by: "tools/impact_numbers.ts", note: "ESTIMATE with the impact page defaults (docs/impact.md)" };
for (const id of ["dubai"] as const) {
  const r = calculate(fromPreset(id))!;
  out[id] = { upfront_cost_usd: Math.round(r.upfrontCost), beacon_cost_usd: Math.round(r.beaconCostTotal), wristband_cost_usd: Math.round(r.wristbandCostTotal),
    cost_per_protected_person_usd: Math.round(r.costPerProtectedPerson! * 100) / 100, receivers: Math.round(r.receivers),
    injuries_avoided_per_year: Math.round(r.avoidedTotal * 100) / 100, bcr: Math.round(r.bcr! * 100) / 100 };
}
writeFileSync(new URL("../docs/impact_numbers.json", import.meta.url), JSON.stringify(out, null, 1) + "\n");
console.log(JSON.stringify(out));
