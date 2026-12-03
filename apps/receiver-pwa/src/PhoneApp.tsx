// HearMe pedestrian phone app (accessible mockup).
// Runs its own copy of receiver-core; in this digital prototype it receives packets from the
// Lab's simulated radio over a BroadcastChannel ("hearme-radio") instead of real BLE scanning.
// Languages: English, Arabic, Urdu, Hindi, French (Arabic and Urdu right-to-left). Speech uses the
// browser's voices; if the device has no voice for the language, alerts are shown as text only.
// Vibration-only mode (deaf-blind users): no sound; side and urgency by distinct, customisable patterns.
import { useEffect, useRef, useState } from "react";
import { hexToBytes, TEST_FLEET_KEY } from "@hearme/protocol";
import {
  Receiver, hapticFor, vibOnlyPattern, DEFAULT_VIB, VIB_PRESETS, type AlertEvent, type VibPrefs, type VibPreset,
} from "@hearme/receiver-core";
import { LANGS, SPEECH_TAG, T, alertText, type Lang } from "./i18n";
import "./phone.css";

export type { Lang } from "./i18n";
export interface PhoneAppProps { embedded?: boolean; speakDefault?: boolean; initialLang?: Lang }

const PREF_KEY = "hearme-phone-prefs";
interface Prefs { lang: Lang; speak: boolean; vibOnly: boolean; vib: VibPrefs }
function loadPrefs(initialLang: Lang, speak: boolean, embedded: boolean): Prefs {
  const d: Prefs = { lang: initialLang, speak, vibOnly: false, vib: { ...DEFAULT_VIB } };
  if (embedded || typeof localStorage === "undefined") return d;
  try { const p = JSON.parse(localStorage.getItem(PREF_KEY) ?? "{}"); return { ...d, ...p, vib: { ...DEFAULT_VIB, ...(p.vib ?? {}) } }; } catch { return d; }
}

/** True if the browser has a speech voice for this language (voices load asynchronously). */
function hasVoice(lang: Lang): boolean | null {
  if (typeof speechSynthesis === "undefined") return false;
  const vs = speechSynthesis.getVoices();
  if (!vs.length) return null;   // not loaded yet: unknown
  const code = LANGS.find((l) => l.id === lang)!.speech;
  return vs.some((v) => v.lang.toLowerCase().replace("_", "-").startsWith(code));
}

function vibrate(pattern: readonly number[], embedded: boolean) {
  // Browsers only allow vibration after the user has tapped the page; the embedded Lab copy never vibrates.
  const act = (navigator as Navigator & { userActivation?: { hasBeenActive: boolean } }).userActivation;
  if (!embedded && act?.hasBeenActive && "vibrate" in navigator) navigator.vibrate(pattern as number[]);
}

export function PhoneApp({ embedded = false, speakDefault = true, initialLang = "en" }: PhoneAppProps) {
  const [listening, setListening] = useState(true);
  const [prefs, setPrefs] = useState<Prefs>(() => loadPrefs(initialLang, speakDefault, embedded));
  const [alerts, setAlerts] = useState<AlertEvent[]>([]);
  const [pkts, setPkts] = useState(0);
  const [live, setLive] = useState(false);
  const [flash, setFlash] = useState(0);
  const [twoWay, setTwoWay] = useState(false);       // opt-in, off by default
  const [sending, setSending] = useState(false);
  const [voiceOk, setVoiceOk] = useState<boolean | null>(() => hasVoice(prefs.lang));
  const bcRef = useRef<BroadcastChannel | null>(null);
  const rx = useRef(new Receiver({ fleet_key: TEST_FLEET_KEY, infra_announce_dist_m: 8 }));
  const st = useRef({ listening, prefs, voiceOk });
  st.current = { listening, prefs, voiceOk };

  const update = (p: Partial<Prefs>) => setPrefs((old) => {
    const n = { ...old, ...p };
    if (!embedded) try { localStorage.setItem(PREF_KEY, JSON.stringify(n)); } catch { /* private mode */ }
    return n;
  });

  useEffect(() => {
    setVoiceOk(hasVoice(prefs.lang));
    if (typeof speechSynthesis === "undefined") return;
    const f = () => setVoiceOk(hasVoice(st.current.prefs.lang));
    speechSynthesis.addEventListener?.("voiceschanged", f);
    return () => speechSynthesis.removeEventListener?.("voiceschanged", f);
  }, [prefs.lang]);

  useEffect(() => {
    if (typeof BroadcastChannel === "undefined") return;
    const bc = new BroadcastChannel("hearme-radio");
    bcRef.current = bc;
    let count = 0, lastSeen = 0;
    const timer = window.setInterval(() => { setPkts(count); setLive(performance.now() - lastSeen < 1500); }, 400);
    bc.onmessage = (m: MessageEvent) => {
      const d = m.data;
      lastSeen = performance.now();
      if (d.k === "reset") { rx.current = new Receiver({ fleet_key: TEST_FLEET_KEY, infra_announce_dist_m: 8, use_position: d.receiverMode !== "rssi" }); return; }
      if (d.k === "pose") { rx.current.setPose(d.lat, d.lon, d.heading); return; }
      if (d.k === "tick") { rx.current.tick(d.t); return; }
      if (d.k === "pedtx") { setTwoWay(!!d.twoWay); setSending(!!d.on); return; }
      if (d.k === "twoway") { setTwoWay(!!d.on); return; }
      if (d.k !== "pkt" || !st.current.listening) return;
      count++;
      const ev = rx.current.processPayload(d.t, d.rssi, hexToBytes(d.hex));
      const { prefs: p, voiceOk: vok } = st.current;
      for (const a of ev) {
        setAlerts((prev) => [a, ...prev].slice(0, 6));
        setFlash((f) => f + 1);
        if (p.vibOnly) {
          const pat = vibOnlyPattern(a, p.vib);
          if (pat) vibrate(pat, embedded);
          continue;                                   // no sound at all
        }
        vibrate(hapticFor(a), embedded);
        if (p.speak && vok !== false && a.kind !== "vehicle_aware" && typeof speechSynthesis !== "undefined") {
          const u = new SpeechSynthesisUtterance(alertText(a, p.lang));
          u.lang = SPEECH_TAG[p.lang];
          if (a.kind === "vehicle_urgent") speechSynthesis.cancel();
          speechSynthesis.speak(u);
        }
      }
    };
    return () => { bc.close(); clearInterval(timer); };
  }, [embedded]);

  const t = T[prefs.lang];
  const rtl = LANGS.find((l) => l.id === prefs.lang)!.rtl;
  const last = alerts[0];
  const text = (a: AlertEvent) => alertText(a, prefs.lang);
  const lvl = last ? (last.kind === "vehicle_urgent" ? "urgent" : last.kind === "vehicle_warn" ? "warn" : last.kind === "bus_arriving" ? "bus" : "info") : "none";
  const presetIds = Object.keys(VIB_PRESETS) as VibPreset[];

  return (
    <div className={`hm-phone ${embedded ? "embedded" : ""}`} dir={rtl ? "rtl" : "ltr"} lang={prefs.lang}>
      <header className="hm-top">
        <h1>{t.title}</h1>
        <label className="hm-lang-l">
          <span className="hm-sr">{t.language}</span>
          <select className="hm-lang" value={prefs.lang} onChange={(e) => update({ lang: e.target.value as Lang })}>
            {LANGS.map((l) => <option key={l.id} value={l.id} lang={l.id}>{l.name}</option>)}
          </select>
        </label>
      </header>
      <button className={`hm-listen ${listening ? "on" : "off"}`} aria-pressed={listening} onClick={() => setListening(!listening)}>
        <span className="hm-ring" aria-hidden="true" key={flash} />
        <span className="hm-listen-label">{listening ? t.listening : t.paused}</span>{" "}
        <span className="hm-listen-sub">{listening ? t.tapStop : t.tapStart}</span>
      </button>
      <section className={`hm-alert lvl-${lvl}`} aria-live="assertive" aria-atomic="true">
        <div className="hm-alert-cap">{t.last}</div>
        <div className="hm-alert-text">{last ? text(last) : t.none}</div>
      </section>
      {!prefs.vibOnly && prefs.speak && voiceOk === false && <div className="hm-novoice" role="status">{t.noVoice}</div>}
      <section className="hm-twoway" aria-label={t.twoWay}>
        <label className="hm-toggle"><input type="checkbox" checked={twoWay}
          onChange={(e) => { setTwoWay(e.target.checked); bcRef.current?.postMessage({ k: "twoway", on: e.target.checked }); }} /> {t.twoWay}</label>
        <button className="hm-cross" disabled={!twoWay} onClick={() => bcRef.current?.postMessage({ k: "crossing" })}>{t.crossing}</button>
        <div className={`hm-twstat ${sending ? "on" : ""}`} role="status">{!twoWay ? t.twOff : sending ? t.twSending : t.twIdle}</div>
      </section>
      <section className="hm-history" aria-label={t.history}>
        <h2>{t.history}</h2>
        <ul>{alerts.slice(1, 5).map((a, i) => <li key={i + a.t}>{text(a)}</li>)}</ul>
      </section>
      <footer className="hm-foot">
        <label className="hm-toggle"><input type="checkbox" checked={prefs.vibOnly} onChange={(e) => update({ vibOnly: e.target.checked })} /> {t.vibOnly}</label>
        {!prefs.vibOnly && <label className="hm-toggle"><input type="checkbox" checked={prefs.speak} onChange={(e) => update({ speak: e.target.checked })} /> {t.speak}</label>}
        <details className="hm-vib">
          <summary>{t.vibCustom}</summary>
          {(["left", "right", "urgent", "other"] as const).map((k) => (
            <div className="hm-vib-row" key={k}>
              <label>{t[k]}{" "}
                <select value={prefs.vib[k]} onChange={(e) => update({ vib: { ...prefs.vib, [k]: e.target.value as VibPreset } })}>
                  {presetIds.map((id) => <option key={id} value={id}>{t.presets[id]}</option>)}
                </select>
              </label>
              <button type="button" onClick={() => vibrate(VIB_PRESETS[prefs.vib[k]], embedded)}>{t.test} <span className="hm-sr">{t[k]}</span></button>
            </div>
          ))}
        </details>
        <div className={`hm-src ${live ? "live" : ""}`}>{live ? t.source : t.noSource} · {pkts} {t.packets}</div>
      </footer>
    </div>
  );
}
export default PhoneApp;
