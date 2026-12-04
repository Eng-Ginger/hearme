// HearMe listening test (/listen.html). Anonymous, ~3 minutes, keyboard and screen-reader accessible.
// Uses the Lab's real alert engine: HRTF 3D vehicle sound + spatial earcon + spoken alert text from receiver-core.
import { useEffect, useRef, useState } from "react";
import { vehicleText } from "@hearme/receiver-core";
import { audio, speech } from "../audio/audio";

type Group = "blind" | "low_vision" | "sighted_helper" | "sighted";
type Side = "left" | "right";
type Urg = "normal" | "urgent";
type Veh = "e_bike" | "e_scooter";
interface Spec { vehicle: Veh; side: Side; urgency: Urg }
interface Trial extends Spec { ans_side: Side; ans_urgency: Urg; rt_side_ms: number; rt_urgency_ms: number }

const GROUPS: [Group, string][] = [
  ["blind", "I am blind"], ["low_vision", "I have low vision"],
  ["sighted_helper", "I am sighted and help someone who is blind or has low vision"], ["sighted", "I am sighted"],
];
const SPEED: Record<Veh, number> = { e_bike: 6.5, e_scooter: 5.0 }; // m/s
const ALERT_AT = 2.0;   // s after the vehicle sound starts
const TRIAL_MAX = 9.0;  // s: vehicle sound stops at the latest here

/** 12 trials: every vehicle x side x urgency once (8), plus 4 more drawn at random, shuffled. */
function makeTrials(): Spec[] {
  const all: Spec[] = [];
  for (const vehicle of ["e_bike", "e_scooter"] as Veh[]) for (const side of ["left", "right"] as Side[]) for (const urgency of ["normal", "urgent"] as Urg[]) all.push({ vehicle, side, urgency });
  const extra = [...all].sort(() => Math.random() - 0.5).slice(0, 4);
  return [...all, ...extra].sort(() => Math.random() - 0.5);
}

function tone(side: Side) {
  const ctx = audio.ctx!;
  const o = new OscillatorNode(ctx, { frequency: 600 }), g = new GainNode(ctx, { gain: 0 }), p = new StereoPannerNode(ctx, { pan: side === "left" ? -1 : 1 });
  const t = ctx.currentTime + 0.05;
  g.gain.setValueAtTime(0, t); g.gain.linearRampToValueAtTime(0.35, t + 0.03); g.gain.setValueAtTime(0.35, t + 0.9); g.gain.linearRampToValueAtTime(0, t + 1.0);
  o.connect(g).connect(p).connect(ctx.destination); o.start(t); o.stop(t + 1.05);
}

export function ListenTest() {
  const [step, setStep] = useState<"intro" | "hp" | "ready" | "trial" | "send" | "done" | "error">("intro");
  const [consent, setConsent] = useState(false);
  const [group, setGroup] = useState<Group | null>(null);
  const [eyes, setEyes] = useState(false);
  const [hpTries, setHpTries] = useState(0);
  const [hpSeq, setHpSeq] = useState<Side[]>([]);
  const [hpAns, setHpAns] = useState<Side[]>([]);
  const [hpMsg, setHpMsg] = useState("");
  const [specs] = useState(makeTrials);
  const [idx, setIdx] = useState(0);
  const [phase, setPhase] = useState<"wait" | "side" | "urg">("wait");
  const [live, setLive] = useState("");
  const results = useRef<Trial[]>([]);
  const cur = useRef<{ tAlert: number; side?: Side; rtSide?: number; raf?: number; timers: number[] }>({ tAlert: 0, timers: [] });
  const sideRef = useRef<HTMLButtonElement>(null), urgRef = useRef<HTMLButtonElement>(null), headRef = useRef<HTMLHeadingElement>(null);

  useEffect(() => { headRef.current?.focus(); }, [step]);

  // ---------- headphone check: one left-only and one right-only tone, random order
  async function startHp() {
    await audio.init();
    const seq: Side[] = Math.random() < 0.5 ? ["left", "right"] : ["right", "left"];
    setHpSeq(seq); setHpAns([]); setHpTries((n) => n + 1); setHpMsg("");
    setStep("hp");
    window.setTimeout(() => tone(seq[0]), 700);
  }
  function hpAnswer(s: Side) {
    const ans = [...hpAns, s];
    setHpAns(ans);
    if (ans.length < 2) { setLive("Second tone."); window.setTimeout(() => tone(hpSeq[1]), 600); return; }
    if (ans[0] === hpSeq[0] && ans[1] === hpSeq[1]) { setStep("ready"); return; }
    setHpMsg("Not quite. Check that both earbuds are in and the left one is in your left ear, then try again.");
    setLive("Not quite. Check your headphones and try again.");
  }

  // ---------- trials
  function runTrial(i: number) {
    const s = specs[i], c = cur.current;
    c.timers.forEach(clearTimeout); c.timers = []; c.side = undefined; c.rtSide = undefined;
    setPhase("wait");
    setLive(`Trial ${i + 1} of 12. Listen.`);
    const uid = 1000 + i, v = SPEED[s.vehicle], sgn = s.side === "left" ? -1 : 1;
    c.timers.push(window.setTimeout(() => {
      audio.ensureVoice(uid, s.vehicle);
      const t0 = performance.now();
      const frame = () => {
        const t = (performance.now() - t0) / 1000;
        const x = sgn * Math.max(-30, 30 - v * t);   // drives along the road 4 m in front, from the chosen side
        audio.updateVoice(uid, { x, y: 0.6, z: 0.6, speed: v, braking: false, avas: false });
        if (t < TRIAL_MAX) c.raf = requestAnimationFrame(frame); else audio.clearVoices();
      };
      frame();
      c.timers.push(window.setTimeout(() => {
        const level = s.urgency === "urgent" ? 3 : 2;
        const [en, ar] = vehicleText(level, s.vehicle, v, s.side, s.urgency === "urgent" ? 2 : 4);
        c.tAlert = performance.now();
        audio.earcon(s.urgency === "urgent" ? "urgent" : "warn", sgn * 90);
        speech.lang = "en"; speech.enabled = true;
        speech.speak(en, ar, level + (level === 3 ? 1 : 0));
        setPhase("side");
        window.setTimeout(() => sideRef.current?.focus(), 50);
      }, ALERT_AT * 1000));
    }, 1500));   // give screen readers time to finish "Trial n of 12" before any sound
  }
  function answerSide(a: Side) {
    const c = cur.current;
    if (phase !== "side") return;
    c.side = a; c.rtSide = performance.now() - c.tAlert;
    setPhase("urg"); setLive("Normal or urgent?");
    window.setTimeout(() => urgRef.current?.focus(), 50);
  }
  function answerUrg(a: Urg) {
    const c = cur.current;
    if (phase !== "urg" || !c.side) return;
    const s = specs[idx];
    results.current.push({ ...s, ans_side: c.side, ans_urgency: a, rt_side_ms: c.rtSide!, rt_urgency_ms: performance.now() - c.tAlert });
    if (c.raf) cancelAnimationFrame(c.raf);
    audio.clearVoices(); speech.cancel();
    if (idx + 1 < specs.length) { setIdx(idx + 1); runTrial(idx + 1); }
    else void submit();
  }
  useEffect(() => {
    if (step !== "trial") return;
    const k = (e: KeyboardEvent) => {
      if (e.key === "ArrowLeft" && phase === "side") { e.preventDefault(); answerSide("left"); }
      else if (e.key === "ArrowRight" && phase === "side") { e.preventDefault(); answerSide("right"); }
      else if (e.key === "ArrowDown" && phase === "urg") { e.preventDefault(); answerUrg("normal"); }
      else if (e.key === "ArrowUp" && phase === "urg") { e.preventDefault(); answerUrg("urgent"); }
    };
    window.addEventListener("keydown", k);
    return () => window.removeEventListener("keydown", k);
  });

  async function begin() {
    await audio.init();
    audio.setListener(0, 1.6, 4.6, 0);
    audio.setAmbient(62, false);   // moderate street background (~62 dB(A) mapping of the Lab)
    results.current = []; setIdx(0); setStep("trial"); runTrial(0);
  }
  async function submit() {
    setStep("send"); audio.setAmbient(40, false); audio.setMasterMuted(true);
    const body = { group, eyes_closed: eyes, device: matchMedia("(pointer: coarse)").matches ? "phone" : "laptop", headphone_tries: hpTries, trials: results.current };
    try {
      const r = await fetch("/api/listen", { method: "POST", headers: { "content-type": "application/json" }, body: JSON.stringify(body) });
      setStep(r.ok ? "done" : "error");
    } catch { setStep("error"); }
  }

  const sides = results.current.filter((t) => t.ans_side === t.side).length;
  const urgs = results.current.filter((t) => t.ans_urgency === t.urgency).length;
  const head = (t: string) => <h1 tabIndex={-1} ref={headRef}>{t}</h1>;
  const pair = (dark: boolean) => (
    <>
      {phase === "urg" ? (
        <div className="ls-pair" role="group" aria-label="Was it normal or urgent?">
          <button ref={urgRef} onClick={() => answerUrg("normal")}>Normal<span className="ls-sr"> (down arrow)</span></button>
          <button onClick={() => answerUrg("urgent")}>Urgent<span className="ls-sr"> (up arrow)</span></button>
        </div>
      ) : (
        <div className="ls-pair" role="group" aria-label="Which side did it come from?">
          <button ref={sideRef} disabled={phase !== "side"} onClick={() => answerSide("left")}>◀ Left</button>
          <button disabled={phase !== "side"} onClick={() => answerSide("right")}>Right ▶</button>
        </div>
      )}
      {!dark && <p className="ls-muted">Keys: ← left, → right, then ↓ normal, ↑ urgent.</p>}
    </>
  );

  return (
    <main className="ls">
      <a className="ls-brand" href="/">Hear<span>Me</span></a>
      <div aria-live="assertive" className="ls-sr">{live}</div>
      {step === "intro" && (<>
        {head("Listening test (about 3 minutes)")}
        <p>You will hear 12 short street sounds with a HearMe warning. Each time, say which side the bike or scooter came from, and whether the warning was normal or urgent. Use headphones or earbuds.</p>
        <div className="ls-card">
          <label className="ls-check"><input type="checkbox" checked={consent} onChange={(e) => setConsent(e.target.checked)} />
            I agree to take part. My answers are saved anonymously (no name, no IP address) for the HearMe research.</label>
        </div>
        <h2 id="g">Which describes you best?</h2>
        <div className="ls-choices" role="group" aria-labelledby="g">
          {GROUPS.map(([g, l]) => <button key={g} aria-pressed={group === g} onClick={() => setGroup(g)}>{l}</button>)}
        </div>
        <button className="ls-btn primary" disabled={!consent || !group} onClick={startHp}>Next: headphone check</button>
      </>)}
      {step === "hp" && (<>
        {head("Headphone check")}
        <p>You will hear two tones, one at a time. For each one, choose the ear you heard it in. Tone {Math.min(hpAns.length + 1, 2)} of 2.</p>
        <div className="ls-pair" role="group" aria-label="Which ear?">
          <button disabled={hpAns.length >= 2} onClick={() => hpAnswer("left")}>◀ Left ear</button>
          <button disabled={hpAns.length >= 2} onClick={() => hpAnswer("right")}>Right ear ▶</button>
        </div>
        <div className="ls-row">
          <button className="ls-btn" onClick={() => tone(hpSeq[Math.min(hpAns.length, 1)])}>Play the tone again</button>
          {hpMsg && <button className="ls-btn primary" onClick={startHp}>Try again</button>}
        </div>
        {hpMsg && <p role="alert">{hpMsg}</p>}
      </>)}
      {step === "ready" && (<>
        {head("Headphones OK. Ready?")}
        <p>Each trial: a quiet street, then a bike or scooter and a HearMe warning. Answer as fast as you can: <b>left or right</b>, then <b>normal or urgent</b>. Big buttons or arrow keys (← →, then ↓ normal, ↑ urgent).</p>
        <label className="ls-check"><input type="checkbox" checked={eyes} onChange={(e) => setEyes(e.target.checked)} />
          Eyes-closed mode: dark screen with only the big answer buttons</label>
        <button className="ls-btn primary" onClick={begin}>Start the 12 trials</button>
      </>)}
      {step === "trial" && !eyes && (<>
        {head("Listen")}
        <p className="ls-progress">Trial {idx + 1} of 12 · {phase === "wait" ? "listen…" : phase === "side" ? "Which side?" : "Normal or urgent?"}</p>
        {pair(false)}
      </>)}
      {step === "trial" && eyes && (
        <div className="ls-dark">
          <h1 tabIndex={-1} ref={headRef} className="ls-sr">Eyes-closed mode, trial {idx + 1} of 12</h1>
          {pair(true)}
        </div>
      )}
      {step === "send" && head("Saving your answers…")}
      {(step === "done" || step === "error") && (<>
        {head(step === "done" ? "Thank you!" : "Could not save")}
        <p>You got the side right in <b>{sides} of 12</b> and the urgency right in <b>{urgs} of 12</b>.</p>
        {step === "error" ? <button className="ls-btn primary" onClick={submit}>Try saving again</button>
          : <p>Your answers were saved anonymously. <a href="/listen-results.html">See everyone's results</a>.</p>}
        <p className="ls-muted">The spoken warning names the side, so this measures the whole HearMe alert (3D sound plus speech), not 3D sound alone.</p>
      </>)}
    </main>
  );
}
