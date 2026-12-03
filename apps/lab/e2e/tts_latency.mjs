// Measures browser text-to-speech start latency: speechSynthesis.speak() -> utterance 'start' event.
// Usage: node apps/lab/e2e/tts_latency.mjs   (Chromium via Playwright, system voices; used by docs/stress/latency.md)
import { chromium } from "playwright";
const browser = await chromium.launch({ args: ["--autoplay-policy=no-user-gesture-required"] });
const page = await browser.newPage();
await page.goto("about:blank");
const r = await page.evaluate(async () => {
  const wait = (ms) => new Promise((r) => setTimeout(r, ms));
  let voices = speechSynthesis.getVoices();
  for (let i = 0; i < 20 && !voices.length; i++) { await wait(100); voices = speechSynthesis.getVoices(); }
  const en = voices.find((v) => v.lang.startsWith("en")) ?? voices[0];
  const out = [];
  for (let i = 0; i < 12; i++) {
    const u = new SpeechSynthesisUtterance("Electric bike, fast, from your left, 9 seconds");
    if (en) u.voice = en;
    u.rate = 1.1;
    const t0 = performance.now();
    const ms = await new Promise((res) => { u.onstart = () => res(performance.now() - t0); u.onerror = () => res(-1); setTimeout(() => res(-2), 4000); speechSynthesis.speak(u); });
    out.push(Math.round(ms * 10) / 10);
    speechSynthesis.cancel();
    await wait(300);
  }
  return { voice: en ? en.name : null, voices: voices.length, ms: out };
});
console.log(JSON.stringify(r));
await browser.close();
