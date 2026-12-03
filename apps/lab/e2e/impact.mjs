// E2E for /impact.html: presets, keyboard use, aria-live results, phone layout, 0 console errors.
// Writes docs/impact_dubai.png (1600x900, Dubai preset) and prints both presets' results.
// Usage: LAB_URL=http://localhost:5173 node apps/lab/e2e/impact.mjs
import { chromium } from "playwright";
import { fileURLToPath } from "node:url";
import { dirname, resolve } from "node:path";

const URL = process.env.LAB_URL ?? "http://localhost:5173";
const OUT = resolve(dirname(fileURLToPath(import.meta.url)), "../../../docs/impact_dubai.png");
const browser = await chromium.launch();
const errors = [];
const fail = (m) => { console.error("FAIL", m); process.exitCode = 1; };

async function results(page) {
  return page.$$eval("[data-testid=results] dd", (dds) => Object.fromEntries(dds.map((d) => [d.dataset.k, d.textContent])));
}

const ctx = await browser.newContext({ viewport: { width: 1600, height: 900 } });
const page = await ctx.newPage();
page.on("pageerror", (e) => errors.push(e.message));
page.on("console", (m) => { if (m.type() === "error") errors.push(m.text().slice(0, 200)); });
await page.goto(URL + "/impact.html");
await page.waitForSelector("[data-testid=results]");
if (!(await page.textContent("body")).includes("Estimate, not a prediction")) fail("big label missing");
if ((await page.getAttribute("[data-testid=results]", "aria-live")) !== "polite") fail("aria-live missing");
const unlabeled = await page.$$eval("input", (els) => els.filter((e) => !(e.labels?.length || e.getAttribute("aria-labelledby"))).length);
if (unlabeled) fail(`${unlabeled} inputs without a label`);
const dubai = await results(page);
await page.screenshot({ path: OUT });

// keyboard: Tab to the GB preset and press Enter
let reached = false;
for (let i = 0; i < 20 && !reached; i++) {
  await page.keyboard.press("Tab");
  reached = await page.evaluate(() => document.activeElement?.textContent === "Great Britain");
}
if (!reached) fail("GB preset not reachable by keyboard");
await page.keyboard.press("Enter");
await page.waitForFunction(() => document.querySelector("button[aria-pressed=true]")?.textContent === "Great Britain");
// blank vehicle numbers: no results, just the prompt
if (!(await page.$("[data-testid=results] [data-k=empty]"))) fail("GB without vehicle numbers should ask for them");
// GB test values: 23,000 shared e-scooters, 0 delivery bikes, 750,000 private e-scooters
for (const [name, v] of [["Shared e-scooters", "23000"], ["Delivery bikes", "0"], ["Private e-scooters / e-bikes", "750000"]])
  await page.getByRole("spinbutton", { name, exact: true }).fill(v);
const gb = await results(page);

// a quick button changes the result
await page.click("text=Offered to everyone (25% app)");
const gb25 = await results(page);
if (gb25.avoided === gb.avoided) fail("quick button did not change results");

// phone layout: no horizontal scroll
const mob = await browser.newContext({ viewport: { width: 375, height: 812 }, isMobile: true, hasTouch: true });
const mp = await mob.newPage();
mp.on("pageerror", (e) => errors.push(e.message));
await mp.goto(URL + "/impact.html");
await mp.waitForSelector("[data-testid=results]");
const overflow = await mp.evaluate(() => document.documentElement.scrollWidth - window.innerWidth);
if (overflow > 1) fail(`phone layout overflows by ${overflow}px`);

// links from the main page menu and the phone page
for (const p of ["/", "/phone.html"]) {
  const lp = await ctx.newPage();
  await lp.goto(URL + p + "?full=1");
  if (!(await lp.$('a[href="/impact.html"]'))) fail("no impact link on " + p);
  await lp.close();
}
if (errors.length) fail("console errors: " + errors.join(" | "));
console.log(JSON.stringify({ dubai, gb, phoneOverflowPx: overflow, consoleErrors: errors.length, screenshot: OUT }, null, 1));
await browser.close();
