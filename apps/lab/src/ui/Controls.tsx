// Top control bar, landing screen and phone frame.
import { useEffect } from "react";
import { PhoneApp } from "@hearme/receiver-pwa";
import { engine, type HearMeMode } from "../sim/engine";
import { SCENARIOS } from "../sim/scenarios";
import { audio, speech } from "../audio/audio";
import { store, useUI } from "../state/store";
import { startDirector, stopDirector } from "../director/director";
import { camCtl } from "../scene/cameraControl";

export function loadScenario(id: string) {
  const sc = SCENARIOS.find((s) => s.id === id) ?? SCENARIOS[0];
  if (store.get().director) stopDirector();
  speech.cancel();
  audio.clearVoices();
  engine.reset(sc, { autoSpawn: true });
  engine.setTwoWay(!!sc.twoWay);   // off by default; only the Two-way scenario turns it on
  audio.setAmbient(sc.ambientDb, sc.night);
  camCtl.yaw = sc.ped.yaw; camCtl.target = null;
  store.set({ scenarioId: sc.id, caption: "", spoken: "" });
}

export function setMode(m: HearMeMode) {
  engine.mode = m;
  if (m !== "on") speech.cancel();
  store.set({ mode: m });
}

const MODES: { id: HearMeMode; label: string }[] = [{ id: "off", label: "HearMe OFF" }, { id: "on", label: "HearMe ON" }, { id: "avas", label: "AVAS sound only" }];

export function ControlBar() {
  const s = useUI((x) => x);
  return (
    <header className="bar">
      <div className="brand">Hear<span>Me</span> <small>Lab</small></div>
      <div className="seg" role="group" aria-label="View">
        <button className={s.view === "sighted" ? "on" : ""} onClick={() => store.set({ view: "sighted" })}>Sighted view</button>
        <button className={s.view === "blind" ? "on" : ""} onClick={() => store.set({ view: "blind" })}>Blind mode</button>
      </div>
      <button className={`bar-btn ${s.vibOnly ? "on" : ""}`} aria-pressed={s.vibOnly} onClick={() => { speech.cancel(); store.set({ vibOnly: !s.vibOnly }); }} title="Vibration only (V): no sound, for deaf-blind users">Vibration only</button>
      <div className="seg" role="group" aria-label="HearMe mode">
        {MODES.map((m) => <button key={m.id} className={s.mode === m.id ? "on " + m.id : ""} onClick={() => setMode(m.id)}>{m.label}</button>)}
      </div>
      <select aria-label="Scenario" value={s.scenarioId} onChange={(e) => loadScenario(e.target.value)}>
        {SCENARIOS.map((sc) => <option key={sc.id} value={sc.id}>{sc.name}</option>)}
      </select>
      <div className="seg small" role="group" aria-label="Speech language">
        <button className={s.lang === "en" ? "on" : ""} onClick={() => store.set({ lang: "en" })}>EN</button>
        <button className={s.lang === "ar" ? "on" : ""} onClick={() => store.set({ lang: "ar" })}>عربي</button>
      </div>
      <div className="spacer" />
      <button className="ghost" aria-pressed={s.panelOpen} onClick={() => store.set({ panelOpen: !s.panelOpen })}>Panel</button>
      <button className="ghost" aria-pressed={s.phoneOpen} onClick={() => store.set({ phoneOpen: !s.phoneOpen })}>Phone</button>
      <button className="ghost" aria-pressed={s.wristOpen} onClick={() => store.set({ wristOpen: !s.wristOpen })}>Band</button>
      <button className="ghost" aria-pressed={s.captionsOn} onClick={() => store.set({ captionsOn: !s.captionsOn })}>CC</button>
      <a className="ghost bar-link" href="/impact.html">Impact</a>
      <a className="ghost bar-link" href="/listen.html">Listening test</a>
      <button className="director-btn" onClick={() => startDirector()} title="Director mode (D)">● Director</button>
    </header>
  );
}

export function ScenarioBlurb() {
  const id = useUI((s) => s.scenarioId);
  const director = useUI((s) => s.director);
  const blind = useUI((s) => s.view === "blind");
  const hint = useUI((s) => s.hint);
  if (director || blind) return null;
  const sc = SCENARIOS.find((x) => x.id === id);
  return <div className="blurb"><b>{sc?.name}</b> — {sc?.blurb}<span>{hint || "Drag to look around · D director · B blind · H HearMe mode · 1-6 scenarios · ? help"}</span></div>;
}

export function PhoneFrame() {
  const open = useUI((s) => s.phoneOpen);
  if (!open) return null;
  return (
    <div className="phone-frame" aria-label="HearMe phone app (live)">
      <div className="phone-notch" />
      <div className="phone-screen"><PhoneApp embedded speakDefault={false} /></div>
    </div>
  );
}

function LoadBar() {
  const progress = useUI((s) => s.loadPct);
  const active = useUI((s) => s.loadActive);
  const done = !active && progress >= 100;
  return (
    <div className="l-load" role="progressbar" aria-valuenow={Math.round(progress)} aria-valuemin={0} aria-valuemax={100} aria-label="Loading the street">
      <div className="l-load-bar"><span style={{ width: `${done ? 100 : Math.max(4, progress)}%` }} /></div>
      <span className="l-load-txt">{done ? "Street loaded" : `Loading the street… ${Math.round(progress)}%`}</span>
    </div>
  );
}

export function Landing({ onStart, onTour }: { onStart: () => void; onTour: () => void }) {
  const started = useUI((s) => s.started);
  useEffect(() => {
    if (started) return;
    const k = (e: KeyboardEvent) => { if (e.key === "Enter") onStart(); };
    window.addEventListener("keydown", k);
    return () => window.removeEventListener("keydown", k);
  }, [started, onStart]);
  if (started) return null;
  return (
    <div className="landing">
      <div className="landing-inner">
        <button className="l-tour" onClick={onTour}>▶ 60-second tour for judges <span>(use headphones)</span></button>
        <div className="l-logo">Hear<span>Me</span></div>
        <p className="l-tag">Electric vehicles are silent. We made them speak.</p>
        <div className="l-badge">Simulation · digital prototype</div>
        <div className="l-hp"><span aria-hidden="true">🎧</span> Best with headphones: the sound is fully 3D.</div>
        <p className="l-how">How to use: press <kbd>D</kbd> for the 85 s demo, <kbd>B</kbd> for blind mode, <kbd>H</kbd> to switch HearMe on/off, <kbd>?</kbd> for all keys.</p>
        <LoadBar />
        <button className="l-start" onClick={onStart} autoFocus>Start</button>
        <p className="l-small">WFEO Hackathon 2027 · Challenge 1: Inclusive Mobility · All radio, GPS and traffic are simulated ·{" "}
          <a href="/credits.html" target="_blank" rel="noopener">Credits</a> · <a href="/phone.html" target="_blank" rel="noopener">Phone app</a> · <a href="/dashboard/" target="_blank" rel="noopener">City dashboard</a> · <a href="/impact.html">Impact calculator</a> · <a href="/listen.html">Listening test</a> · <a href="/pilot.html">Pilot map</a></p>
      </div>
    </div>
  );
}
