// Shown instead of the 3D street on phones and weak devices (nothing 3D is downloaded).
// The judge tour runs here as a slideshow: poster + the same captions and cards.
import { useEffect, useState } from "react";
import { TourOverlay } from "./Tour";
import { startTour } from "../tour/tour";

/** Phone / tablet, or a device with little memory or few cores, or no WebGL. `?full=1` forces 3D. */
export function isWeakDevice(): boolean {
  const q = new URLSearchParams(location.search);
  if (q.get("full") === "1" || q.get("director") === "1" || q.get("autostart") === "1") return false;
  if (q.get("lite") === "1") return true;
  const nav = navigator as Navigator & { deviceMemory?: number };
  const touchSmall = matchMedia("(pointer: coarse)").matches && Math.min(screen.width, screen.height) < 820;
  const lowMem = nav.deviceMemory !== undefined && nav.deviceMemory < 4;
  const fewCores = (nav.hardwareConcurrency ?? 8) < 4;
  let webgl = false;
  try { const c = document.createElement("canvas"); webgl = !!(c.getContext("webgl2") || c.getContext("webgl")); } catch { webgl = false; }
  return touchSmall || lowMem || fewCores || !webgl;
}

export function Fallback({ onTry }: { onTry: () => void }) {
  const [touring, setTouring] = useState(() => new URLSearchParams(location.search).get("tour") === "1");
  useEffect(() => { if (touring) startTour("slides"); }, [touring]);
  if (touring) return (
    <main className="fallback fb-tour">
      <img className="fb-poster" src="/og.jpg" alt="HearMe Lab: a blind pedestrian at a crossing is warned about a silent e-bike from the left" width={1200} height={630} />
      <TourOverlay onExplore={onTry} onExit={() => setTouring(false)} />
    </main>
  );
  return (
    <main className="fallback">
      <img className="fb-poster" src="/og.jpg" alt="HearMe Lab: a blind pedestrian at a crossing is warned about a silent e-bike from the left" width={1200} height={630} />
      <div className="fb-inner">
        <div className="l-logo">Hear<span>Me</span></div>
        <p className="l-tag">Electric vehicles are silent. We made them speak.</p>
        <p className="fb-text">The HearMe Lab is a 3D street with spatial sound. It is heavy for phones, so we show this picture instead.
          Best on a laptop with headphones.</p>
        <button className="l-tour" onClick={() => setTouring(true)}>▶ 60-second tour for judges <span>(slideshow)</span></button>
        <button className="l-start" onClick={onTry}>Try anyway</button>
        <p className="l-small"><a href="/phone.html">Phone app</a> · <a href="/dashboard/">City dashboard</a> · <a href="/impact.html">Impact calculator</a> · <a href="/listen.html">Listening test</a> · <a href="/credits.html">Credits</a></p>
      </div>
    </main>
  );
}
