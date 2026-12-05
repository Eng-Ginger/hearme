// Routes receiver events to the user: spatial earcon, speech, wristband haptics, captions.
import { hapticFor, vibOnlyPattern, type AlertEvent } from "@hearme/receiver-core";
import { engine } from "./sim/engine";
import { audio, speech, type EarconKind } from "./audio/audio";
import { store } from "./state/store";

type HapticListener = (pattern: readonly number[], label: string, level: number) => void;
const hapticSubs = new Set<HapticListener>();
export const onHaptic = (fn: HapticListener) => { hapticSubs.add(fn); return () => hapticSubs.delete(fn); };

const LABEL: Record<AlertEvent["kind"], string> = {
  vehicle_aware: "Vehicle nearby", vehicle_warn: "Approaching", vehicle_urgent: "Approaching fast",
  bus_arriving: "Bus arriving", place: "Place", pedestrian_ahead: "Pedestrian ahead",
};
const EARCON: Record<AlertEvent["kind"], EarconKind> = {
  vehicle_aware: "aware", vehicle_warn: "warn", vehicle_urgent: "urgent", bus_arriving: "bus", place: "place", pedestrian_ahead: "warn",
};

export function installAlertRouting() {
  speech.onSpeak = (text) => store.set({ spoken: text, spokenAt: performance.now() });
  return engine.on((e) => {
    if (e.kind !== "alert" || e.muted) return;
    const a = e.alert;
    const ui = store.get();
    const level0 = a.kind === "vehicle_urgent" ? 3 : a.kind === "vehicle_warn" ? 2 : a.kind === "bus_arriving" ? 2 : 1;
    if (ui.vibOnly) {
      // vibration-only (deaf-blind) mode: no sound; side and urgency by pattern (left 2 short, right 3 short, urgent 1 long)
      const pat = vibOnlyPattern(a);
      if (pat) {
        const what = a.kind === "vehicle_urgent" ? "Urgent: 1 long" : a.side === "left" ? "Left: 2 short" : a.side === "right" ? "Right: 3 short" : LABEL[a.kind];
        for (const fn of hapticSubs) fn(pat, what, level0);
        store.set({ spoken: "📳 " + what + " (" + a.text_en + ")", spokenAt: performance.now() });
      }
      if (a.kind.startsWith("vehicle")) store.set({ edgeFlash: { side: a.side, level: level0, at: performance.now() } });
      return;
    }
    audio.earcon(EARCON[a.kind], e.bearing);
    const level = a.kind === "vehicle_urgent" ? 3 : a.kind === "vehicle_warn" ? 2 : a.kind === "bus_arriving" ? 2 : 1;
    // aware = haptic only (no speech), to avoid alert fatigue
    if (a.kind !== "vehicle_aware") {
      speech.enabled = ui.speechOn;
      speech.lang = ui.lang;
      speech.speak(a.text_en, a.text_ar, level + (a.kind === "vehicle_urgent" ? 1 : 0));
    }
    // wristband: the side/urgency patterns of the phone app and the report (left 2 short, right 3 short, urgent 1 long)
    const band = vibOnlyPattern(a);
    const bandLabel = a.kind === "vehicle_urgent" ? "Urgent: 1 long" : a.side === "left" && band ? "Left: 2 short" : a.side === "right" && band ? "Right: 3 short" : LABEL[a.kind];
    for (const fn of hapticSubs) fn(band ?? hapticFor(a), bandLabel, level);
    if (a.kind.startsWith("vehicle")) store.set({ edgeFlash: { side: a.side, level, at: performance.now() } });
  });
}
