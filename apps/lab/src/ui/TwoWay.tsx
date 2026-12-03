// Two-way warning (opt-in, v1.3): the pedestrian's "Let riders know I'm crossing" toggle and,
// in the Two-way scenario, the rider app's screen (alert text, speed, vibration).
import { useEffect, useState } from "react";
import { engine } from "../sim/engine";
import { store, useUI } from "../state/store";

/** Subscribes the UI store to the engine's two-way events. Mount once. */
export function useTwoWayEvents() {
  useEffect(() => engine.on((e) => {
    if (e.kind === "twoway") store.set({ twoWay: e.on, pedSending: e.sending });
    else if (e.kind === "rider") store.set({ riderAlert: { uid: e.uid, text: e.alert.text_en, at: performance.now() } });
    else if (e.kind === "reset") store.set({ riderAlert: null });
  }), []);
}

export function TwoWayToggle() {
  const on = useUI((s) => s.twoWay);
  const sending = useUI((s) => s.pedSending);
  return (
    <div className="twoway" role="group" aria-label="Two-way warning">
      <label className="tw-toggle">
        <input type="checkbox" checked={on} onChange={(e) => engine.setTwoWay(e.target.checked)} />
        Let riders know I'm crossing
      </label>
      <button className="tw-btn" disabled={!on} onClick={() => engine.pressCrossing()}>I'm crossing</button>
      <span className={`tw-status ${sending ? "on" : ""}`} role="status">
        {!on ? "Off (default). Nothing is sent." : sending ? "Sending an anonymous crossing signal (no location, new ID every 10 min)" : "On. Sends only at a crossing or after \"I'm crossing\"."}
      </span>
    </div>
  );
}

/** Rider app screen for the Two-way scenario: nearest rider with the app. */
export function RiderScreen() {
  const id = useUI((s) => s.scenarioId);
  const alert = useUI((s) => s.riderAlert);
  const [snap, setSnap] = useState<{ kmh: number; braking: boolean; uid: number } | null>(null);
  useEffect(() => {
    if (id !== "twoway") return;
    const t = window.setInterval(() => {
      const riders = engine.vehicles.filter((v) => v.riderRx && !v.passed).sort((a, b) => a.trueDist - b.trueDist);
      const r = riders[0];
      setSnap(r ? { kmh: r.v * 3.6, braking: r.riderAlertT !== null && r.v < r.spec.speed - 0.1, uid: r.uid } : null);
    }, 150);
    return () => clearInterval(t);
  }, [id]);
  if (id !== "twoway") return null;
  const live = alert && snap && alert.uid === snap.uid && performance.now() - alert.at < 6000;
  return (
    <section className={`rider-screen ${live ? "alerting" : ""}`} aria-label="Rider app screen (simulated)">
      <div className="rs-head">Rider app <span>simulated</span></div>
      <div className="rs-speed"><b>{snap ? snap.kmh.toFixed(0) : "–"}</b> km/h{snap?.braking ? <em> slowing</em> : null}</div>
      <div className="rs-alert" aria-live="polite">{live ? <>📳 {alert.text}</> : "No pedestrian alerts"}</div>
      <TwoWayToggle />
      <p className="rs-note">Rider reaction (1 s, then 1.5 m/s² down to 10 km/h) is an assumption.</p>
    </section>
  );
}
