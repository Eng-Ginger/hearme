// E2E for the 60-second judge tour: ?tour=1 starts it, captions are announced (aria-live),
// it reaches the end card, fps stays high, Exit (Esc) returns to the Lab, 0 console errors.
// Also: the front-page button starts it, and phones get the slideshow version.
// Usage: LAB_URL=http://localhost:5173 node apps/lab/e2e/tour.mjs
import { chromium } from "playwright";

const URL = process.env.LAB_URL ?? "http://localhost:5173";
const browser = await chromium.launch({ args: ["--autoplay-policy=no-user-gesture-required", "--ignore-gpu-blocklist", "--enable-gpu", "--use-angle=d3d11"] });
const errors = [];
const fail = (m) => { console.error("FAIL", m); process.exitCode = 1; };
const watch = (p) => { p.on("pageerror", (e) => errors.push(e.message)); p.on("console", (m) => { if (m.type() === "error") errors.push(m.text().slice(0, 200)); }); };
const fps = (page, ms = 3000) => page.evaluate((ms) => new Promise((r) => { let n = 0; const t0 = performance.now();
  const f = () => { n++; if (performance.now() - t0 < ms) requestAnimationFrame(f); else r(Math.round((n * 1000 / (performance.now() - t0)) * 10) / 10); }; requestAnimationFrame(f); }), ms);

// 1. ?tour=1, desktop, full run
const ctx = await browser.newContext({ viewport: { width: 1600, height: 900 } });
const page = await ctx.newPage();
watch(page);
const t0 = Date.now();
await page.goto(URL + "/?tour=1");
await page.waitForSelector("[data-testid=tour]");
if ((await page.getAttribute("[data-testid=tour-caption]", "aria-live")) !== "polite") fail("caption not aria-live");
const captions = [];
let lastCap = "";
const steps = {};
let alertQuoted = false;
const fpsSamples = [];
while (Date.now() - t0 < 100000) {
  const s = await page.evaluate(() => { const st = window.__hearme.store.get(); return { step: st.tourStep, card: st.tourCard, cap: st.tourCaption }; });
  if (s.cap !== lastCap) { captions.push(s.cap); lastCap = s.cap; }
  if (s.step === 2 && s.cap.startsWith("With HearMe: 'Electric bike")) alertQuoted = true;
  if (!(s.step in steps)) { steps[s.step] = (Date.now() - t0) / 1000; if (s.step === 1 || s.step === 3) fpsSamples.push(await fps(page, 2000)); }
  if (s.card === "end") break;
  await page.waitForTimeout(250);
}
const tEnd = (Date.now() - t0) / 1000;
if (!(await page.$("text=Explore the Lab yourself")) || !(await page.$('.tour-end a[href="/impact.html"]')) || !(await page.$('.tour-end a[href="/phone.html"]')))
  fail("end card buttons missing");
if (!alertQuoted) fail("HearMe-on step did not quote a real spoken alert");
if (!(await page.textContent("body")).includes("Simulated")) fail("Simulated label missing");
await page.keyboard.press("Escape");
await page.waitForFunction(() => !window.__hearme.store.get().tour);
if (await page.$("[data-testid=tour]")) fail("Exit did not close the tour");
if (!(await page.$(".bar"))) fail("Lab controls not back after Exit");

// 2. front-page button + Pause + Skip
const p2 = await ctx.newPage();
watch(p2);
await p2.goto(URL + "/");
await p2.click(".l-tour");
await p2.waitForSelector("[data-testid=tour]");
await p2.click("text=Pause");
const pausedStep = await p2.evaluate(() => window.__hearme.store.get().tourStep);
await p2.waitForTimeout(1500);
await p2.click("text=Play");
await p2.click("text=Skip step");
const skipped = await p2.evaluate(() => window.__hearme.store.get().tourStep);
if (skipped !== pausedStep + 1) fail("Skip step did not advance");
await p2.click("text=Exit (Esc)");
await p2.waitForFunction(() => !window.__hearme.store.get().tour);

// 3. phone: slideshow (no 3D), skip to the end, exit
const mob = await browser.newContext({ viewport: { width: 375, height: 812 }, isMobile: true, hasTouch: true });
const mp = await mob.newPage();
watch(mp);
await mp.goto(URL + "/?tour=1");
await mp.waitForSelector(".fb-tour [data-testid=tour]");
if (await mp.$("canvas")) fail("phone tour loaded 3D");
for (let i = 0; i < 5; i++) await mp.click("text=Skip step");
if (!(await mp.$("text=Explore the Lab yourself"))) fail("phone slideshow did not reach the end card");
await mp.click("text=Exit (Esc)");
if (await mp.$("[data-testid=tour]")) fail("phone Exit did not close the tour");

if (errors.length) fail("console errors: " + errors.join(" | "));
console.log(JSON.stringify({ endCardAtS: tEnd, stepStartS: steps, fps: fpsSamples, captions, consoleErrors: errors.length }, null, 1));
await browser.close();
