// Wristband vibration patterns, shared by the Lab's virtual wristband, the phone app
// (navigator.vibrate) and documented for the firmware (firmware/src/wristband).
// Pattern = alternating [on_ms, off_ms, on_ms, ...] like navigator.vibrate().
import type { AlertEvent } from "./receiver";

export const HAPTICS = {
  /** Slow double pulse: vehicle nearby. */
  aware: [120, 180, 120],
  /** Fast pulses: vehicle approaching. */
  warn: [80, 70, 80, 70, 80, 70, 80],
  /** Faster, longer burst: approaching fast / about to reach you. */
  urgent: [60, 40, 60, 40, 60, 40, 60, 40, 60, 40, 60, 40, 60],
  /** Long buzz: bus arriving. */
  bus: [900],
  /** Single short tick: place announcement (stop / crossing). */
  place: [60],
} as const;

export function hapticFor(e: AlertEvent): readonly number[] {
  switch (e.kind) {
    case "vehicle_aware": return HAPTICS.aware;
    case "vehicle_warn": return HAPTICS.warn;
    case "vehicle_urgent": return HAPTICS.urgent;
    case "bus_arriving": return HAPTICS.bus;
    default: return HAPTICS.place;
  }
}

// ---------------------------------------------------------------- vibration-only (deaf-blind) mode
// No sound at all: the side and urgency are told by distinct patterns. Defaults (survey request):
// left = 2 short, right = 3 short, urgent = 1 long. Users can pick other presets for each.
export const VIB_PRESETS = {
  two_short: [150, 120, 150],
  three_short: [150, 120, 150, 120, 150],
  one_long: [900],
  two_long: [450, 200, 450],
  short_long: [150, 150, 700],
} as const;
export type VibPreset = keyof typeof VIB_PRESETS;
export interface VibPrefs { left: VibPreset; right: VibPreset; urgent: VibPreset; other: VibPreset }
export const DEFAULT_VIB: VibPrefs = { left: "two_short", right: "three_short", urgent: "one_long", other: "two_long" };

/** Pattern for vibration-only mode, or null for no vibration (aware level stays silent to avoid fatigue). */
export function vibOnlyPattern(e: AlertEvent, prefs: VibPrefs = DEFAULT_VIB): readonly number[] | null {
  switch (e.kind) {
    case "vehicle_urgent": return VIB_PRESETS[prefs.urgent];
    case "vehicle_warn":
    case "pedestrian_ahead":
      return VIB_PRESETS[e.side === "left" ? prefs.left : e.side === "right" ? prefs.right : prefs.other];
    case "bus_arriving": case "place": return HAPTICS.place;
    default: return null;
  }
}
