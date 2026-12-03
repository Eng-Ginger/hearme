// Phone app e2e: 5 languages (Urdu and Arabic right-to-left), a translated spoken alert from real packets
// (sent over the same BroadcastChannel the Lab uses), vibration-only mode with custom patterns (saved),
// the two-way toggle off by default, and axe-core in Urdu with the pattern settings open.
// Usage: LAB_URL=http://localhost:8097 node apps/lab/e2e/phone.mjs
import { chromium } from "playwright";
import { AxeBuilder } from "@axe-core/playwright";
import { readFileSync } from "node:fs";

const BASE = process.env.LAB_URL ?? "http://localhost:4173";
const MSGS = JSON.parse(readFileSync(new URL("./phone_msgs.json", import.meta.url), "utf8"));
const fail = (m) => { console.error("FAIL", m); process.exitCode = 1; };
const browser = await chromium.launch();
const ctx = await browser.newContext({ viewport: { width: 400, height: 860 } });
const page = await ctx.newPage();
const errors = [];
page.on("pageerror", (e) => errors.push(e.message));
await page.goto(BASE + "/phone.html");
await page.waitForSelector(".hm-phone");
if (await page.isChecked(".hm-twoway input")) fail("two-way not off by default");

const expect = { en: ["Listening", "ltr"], ar: ["يستمع", "rtl"], ur: ["سن رہا ہے", "rtl"], hi: ["सुन रहा है", "ltr"], fr: ["À l'écoute", "ltr"] };
const got = {};
for (const [lang, [label, dir]] of Object.entries(expect)) {
  await page.selectOption(".hm-lang", lang);
  const d = await page.getAttribute(".hm-phone", "dir");
  const l = await page.textContent(".hm-listen-label");
  got[lang] = { dir: d, label: l };
  if (d !== dir || l !== label) fail(`${lang}: dir ${d} label ${l}`);
}
// translated alert from real packets (French)
await page.selectOption(".hm-lang", "fr");
const sent = await page.evaluate(async (msgs) => {
  const bc = new BroadcastChannel("hearme-radio");
  for (const m of msgs) { bc.postMessage(m); await new Promise((r) => setTimeout(r, 30)); }
  await new Promise((r) => setTimeout(r, 300));
  bc.close();
  return document.querySelector(".hm-alert-text")?.textContent;
}, MSGS);
if (!sent || !/Vélo électrique, à votre gauche, \d+ secondes?/.test(sent)) fail("French alert text: " + sent);

// vibration-only + custom pattern, persisted
await page.check(".hm-foot input[type=checkbox] >> nth=0");
await page.click(".hm-vib summary");
await page.selectOption(".hm-vib-row >> nth=0 >> select", "short_long");
await page.reload();
await page.waitForSelector(".hm-phone");
const prefs = await page.evaluate(() => JSON.parse(localStorage.getItem("hearme-phone-prefs") ?? "{}"));
if (!prefs.vibOnly || prefs.vib?.left !== "short_long" || prefs.lang !== "fr") fail("prefs not saved: " + JSON.stringify(prefs));

// axe in Urdu (RTL) with the pattern settings open
await page.selectOption(".hm-lang", "ur");
await page.click(".hm-vib summary");
const ax = await new AxeBuilder({ page }).withTags(["wcag2a", "wcag2aa", "wcag21a", "wcag21aa"]).analyze();
const bad = ax.violations.filter((v) => v.impact === "serious" || v.impact === "critical");
if (bad.length) fail("axe (Urdu): " + bad.map((v) => v.id).join(", "));
if (errors.length) fail("page errors: " + errors.join(" | "));
console.log(JSON.stringify({ languages: got, frenchAlert: sent, prefs, axeUrduSeriousCritical: bad.length, pageErrors: errors.length }, null, 1));
await browser.close();
