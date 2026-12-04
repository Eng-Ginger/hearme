// Accessibility check with axe-core on every page we ship: Lab (landing + running), 60-second tour,
// phone app, city dashboard, impact calculator, credits. WCAG 2.0/2.1 A + AA rules.
// Usage: LAB_URL=http://localhost:4173 node apps/lab/e2e/axe.mjs [out.json]
// Exits 1 if any serious or critical violation remains.
import { chromium } from "playwright";
import { AxeBuilder } from "@axe-core/playwright";
import { writeFileSync } from "node:fs";

const URL = process.env.LAB_URL ?? "http://localhost:4173";
const PAGES = [
  { name: "Lab (landing)", path: "/" },
  { name: "Lab (running)", path: "/?autostart=1", wait: 2500 },
  { name: "Lab (two-way scenario)", path: "/?scenario=twoway&autostart=1", wait: 2500 },
  { name: "60-second tour", path: "/?tour=1", wait: 3000 },
  { name: "Phone app", path: "/phone.html" },
  { name: "City dashboard", path: "/dashboard/", wait: 1500 },
  { name: "Impact calculator", path: "/impact.html" },
  { name: "Credits", path: "/credits.html" },
  { name: "Listening test", path: "/listen.html" },
  { name: "Listening results", path: "/listen-results.html", wait: 1500 },
  { name: "Pilot map", path: "/pilot.html", wait: 1500 },
];
const browser = await chromium.launch({ args: ["--autoplay-policy=no-user-gesture-required"] });
const ctx = await browser.newContext({ viewport: { width: 1600, height: 900 } });
const out = [];
for (const p of PAGES) {
  const page = await ctx.newPage();
  await page.goto(URL + p.path, { waitUntil: "load" });
  await page.waitForTimeout(p.wait ?? 800);
  const r = await new AxeBuilder({ page }).withTags(["wcag2a", "wcag2aa", "wcag21a", "wcag21aa"]).analyze();
  const v = r.violations.map((x) => ({ id: x.id, impact: x.impact, nodes: x.nodes.length, help: x.help, targets: x.nodes.slice(0, 3).map((n) => n.target.join(" ")) }));
  const count = (imp) => v.filter((x) => x.impact === imp).reduce((s, x) => s + x.nodes, 0);
  out.push({ page: p.name, path: p.path, critical: count("critical"), serious: count("serious"), moderate: count("moderate"), minor: count("minor"), violations: v });
  await page.close();
}
await browser.close();
for (const o of out) {
  console.log(`${o.page.padEnd(24)} critical ${o.critical}  serious ${o.serious}  moderate ${o.moderate}  minor ${o.minor}`);
  for (const v of o.violations) console.log(`    [${v.impact}] ${v.id} x${v.nodes}: ${v.help} -> ${v.targets.join(" | ")}`);
}
if (process.argv[2]) writeFileSync(process.argv[2], JSON.stringify(out, null, 1));
if (out.some((o) => o.critical + o.serious > 0)) process.exitCode = 1;
