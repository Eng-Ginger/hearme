// 60-SECOND JUDGE TOUR, built on the director-mode tools (engine, camera, store).
// Six timed steps. "3d" mode drives the street; "slides" mode (phones / weak devices) shows the
// poster with the same captions as a slideshow. Step timing uses simulation time in 3D (stays in
// sync if frames drop, stops while paused) and paused-aware wall time in slides mode.
import { engine } from "../sim/engine";
import { DIRECTOR_SCENARIO, SCENARIOS, type VehicleSpec } from "../sim/scenarios";
import { audio, speech } from "../audio/audio";
import { store } from "../state/store";
import { camCtl } from "../scene/cameraControl";

export type TourCard = "none" | "results" | "end";
export interface TourStep { dur: number; caption: string; card: TourCard; slide: string }

export const TOUR_STEPS: TourStep[] = [
  { dur: 8, card: "none", slide: "Sighted street at the campus gate",
    caption: "E-bikes and scooters are almost silent. A blind pedestrian can't hear this one coming." },
  { dur: 12, card: "none", slide: "Blind mode, HearMe off",
    caption: "Without HearMe: no warning." },
  { dur: 15, card: "none", slide: "Blind mode, HearMe on: spoken alert, wristband and phone app",
    caption: "With HearMe: 'Electric bike, fast, from your left.'" },
  { dur: 10, card: "none", slide: "Delivery rider scenario",
    caption: "No new hardware: a delivery rider's phone becomes the beacon." },
  { dur: 10, card: "results", slide: "Results",
    caption: "Simulated: close calls 193 → 10.0 per 1,000 crossings (real-phone calibration, receiver v1.2). Real test: heard to about 70 m. Cost: about $1.17 per protected person in Dubai." },
  { dur: 5, card: "end", slide: "End",
    caption: "That was HearMe. Explore it yourself, try the impact calculator or open the phone app." },
];
export const TOUR_LENGTH_S = TOUR_STEPS.reduce((s, x) => s + x.dur, 0);

const EBIKE: VehicleSpec = { key: "director-ebike", type: "e_bike", beacon: true, dir: 1, speed: 7.2, spawn: 0, startX: -80, z: 2.5, color: "#e8432e", seedSalt: 2027 };
const SCOOTER: VehicleSpec = { key: "tour-scooter", type: "e_scooter", beacon: true, dir: -1, speed: 6, spawn: 0, startX: 45, color: "#2e7de8" };

const reducedMotion = () => typeof matchMedia !== "undefined" && matchMedia("(prefers-reduced-motion: reduce)").matches;

let run = 0;
let offStep: (() => void) | null = null;
let stepStart = 0;      // clock value when the current step began
let tclock = 0;         // tour clock: summed simulation time (3D) or paused-aware wall time (slides)
let lastFrame = 0;
let lastEt = 0;

const clock = () => tclock;
const setMode = (m: "on" | "off") => { engine.mode = m; if (m !== "on") speech.cancel(); store.set({ mode: m }); };

function enter3d(i: number) {
  switch (i) {
    case 0:
      audio.clearVoices(); speech.cancel();
      engine.receiverMode = "gps"; engine.carry = "pocket";
      setMode("off");
      engine.reset(DIRECTOR_SCENARIO, { seed: 7, autoSpawn: false });
      audio.setAmbient(60, false);
      store.set({ view: "sighted", panelOpen: false, phoneOpen: false, wristOpen: false, scenarioId: "school", receiverMode: "gps", carry: "pocket" });
      if (reducedMotion()) { camCtl.yaw = 20; camCtl.target = null; } else { camCtl.yaw = -40; camCtl.speed = 0.25; camCtl.target = 25; }
      engine.spawn(SCOOTER);
      break;
    case 1:
      engine.clearVehicles();
      camCtl.target = null; camCtl.yaw = 0;
      store.set({ view: "blind" });
      setMode("off");
      engine.resetReceiver();
      engine.forgetSpawns(EBIKE.key);
      engine.spawn(EBIKE);
      break;
    case 2: {
      engine.clearVehicles();
      camCtl.target = null; camCtl.yaw = 0;
      store.set({ view: "blind", wristOpen: true, phoneOpen: true });
      setMode("on");
      engine.resetReceiver();
      engine.forgetSpawns(EBIKE.key);   // identical radio trace to the HearMe-off run
      engine.spawn(EBIKE);
      // quote the alert the receiver really speaks (its seconds count comes from the receiver)
      let quoted = false;
      offStep = engine.on((e) => {
        if (quoted || e.kind !== "alert" || e.muted) return;
        if (e.alert.kind === "vehicle_warn" || e.alert.kind === "vehicle_urgent") {
          quoted = true;
          store.set({ tourCaption: `With HearMe: '${e.alert.text_en}'` });
        }
      });
      break;
    }
    case 3: {
      const sc = SCENARIOS.find((s) => s.id === "delivery") ?? SCENARIOS[0];
      speech.cancel(); audio.clearVoices();
      engine.reset(sc, { autoSpawn: true });
      audio.setAmbient(sc.ambientDb, sc.night);
      camCtl.yaw = sc.ped.yaw; camCtl.target = null;
      store.set({ view: "sighted", scenarioId: sc.id, phoneOpen: true, wristOpen: true });
      setMode("on");
      break;
    }
    case 4:   // cards only: no 3D needed, so stop alerts and traffic behind them
      setMode("off");
      engine.clearVehicles();
      audio.clearVoices();
      store.set({ phoneOpen: false, wristOpen: false, spoken: "" });
      break;
  }
}

function enterStep(i: number) {
  offStep?.(); offStep = null;
  const st = TOUR_STEPS[i];
  stepStart = clock();
  store.set({ tourStep: i, tourCaption: st.caption, tourCard: st.card });
  if (store.get().tourMode === "3d") enter3d(i);
  lastEt = engine.t;   // scenario resets set engine.t back to 0
}

export function startTour(mode: "3d" | "slides") {
  const id = ++run;
  tclock = 0; lastFrame = performance.now(); lastEt = engine.t;
  store.set({ tour: true, tourMode: mode, paused: false, started: true, titleCard: "none", caption: "", spoken: "" });
  enterStep(0);
  const loop = (now: number) => {
    if (id !== run) return;
    const dt = Math.min(0.1, (now - lastFrame) / 1000);
    lastFrame = now;
    const s = store.get();
    if (s.tourMode === "3d") {
      let d = engine.t - lastEt;
      lastEt = engine.t;
      if (d < 0 || d > 0.25) d = 0;   // a scenario reset, not elapsed time
      tclock += d;
    } else if (!s.paused) tclock += dt;
    const i = s.tourStep;
    if (i < TOUR_STEPS.length - 1 && clock() - stepStart >= TOUR_STEPS[i].dur) enterStep(i + 1);
    requestAnimationFrame(loop);
  };
  requestAnimationFrame(loop);
}

export function skipTourStep() {
  const i = store.get().tourStep;
  if (i >= 0 && i < TOUR_STEPS.length - 1) enterStep(i + 1);
}

export function toggleTourPause() {
  const p = !store.get().paused;
  store.set({ paused: p });
  if (p) speech.cancel();
}

/** Leave the tour. In 3D the caller reloads the normal Lab scenario. */
export function exitTour() {
  run++;
  offStep?.(); offStep = null;
  speech.cancel();
  store.set({ tour: false, tourStep: -1, tourCaption: "", tourCard: "none", paused: false, view: "sighted", mode: "on",
    panelOpen: window.innerWidth >= 1400, phoneOpen: window.innerWidth >= 1400, wristOpen: true });
  engine.mode = "on";
}
