// E2E for the listening test: consent -> group -> headphone check -> 12 keyboard-answered trials -> POST body.
// The POST to /api/listen is intercepted (nothing is saved). Usage: LAB_URL=http://localhost:8097 node apps/lab/e2e/listen.mjs
import { chromium } from "playwright";
const BASE = process.env.LAB_URL ?? "http://localhost:4173";
const browser = await chromium.launch({ args: ["--autoplay-policy=no-user-gesture-required"] });
const page = await browser.newPage();
let posted = null;
await page.route("**/api/listen", (r) => { posted = JSON.parse(r.request().postData() ?? "null"); r.fulfill({ status: 201, body: '{"ok":true}' }); });
await page.goto(BASE + "/listen.html");
await page.getByRole("checkbox").check();
await page.getByRole("button", { name: "I am blind" }).click();
await page.getByRole("button", { name: /headphone check/ }).click();
// the tone order is random and only audible: try orders until the check passes
const orders = [["Left", "Right"], ["Right", "Left"]];
let passed = false;
for (let i = 0; i < 8 && !passed; i++) {
  const o = orders[i % 2];
  for (const s of o) { await page.getByRole("button", { name: new RegExp(`${s} ear`) }).click(); await page.waitForTimeout(150); }
  passed = await page.getByRole("heading", { name: /Headphones OK/ }).isVisible().catch(() => false);
  if (!passed) await page.getByRole("button", { name: "Try again" }).click();
}
if (!passed) throw new Error("headphone check did not pass");
await page.getByRole("button", { name: /Start the 12 trials/ }).click();
for (let i = 0; i < 12; i++) {
  await page.waitForSelector(".ls-pair button:not([disabled])", { timeout: 10000 });
  await page.waitForTimeout(300 + Math.random() * 300);
  await page.keyboard.press(i % 2 ? "ArrowRight" : "ArrowLeft");
  await page.waitForTimeout(150);
  await page.keyboard.press(i % 3 ? "ArrowDown" : "ArrowUp");
  await page.waitForTimeout(100);
}
await page.getByRole("heading", { name: "Thank you!" }).waitFor({ timeout: 10000 });
await browser.close();
const ok = posted && posted.trials.length === 12 && posted.group === "blind" && posted.trials.every((t) => t.rt_side_ms > 0 && t.rt_urgency_ms >= t.rt_side_ms);
console.log(`listen e2e: ${ok ? "PASS" : "FAIL"}; trials ${posted?.trials.length}, headphone tries ${posted?.headphone_tries}, median rt ${posted && posted.trials.map((t) => t.rt_side_ms).sort((a, b) => a - b)[6].toFixed(0)} ms`);
if (!ok) process.exitCode = 1;
