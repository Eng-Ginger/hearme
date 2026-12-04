// Tour overlay: caption bar (aria-live), Pause/Play, Skip step, Exit (Esc), results and end cards.
import { useEffect, useRef } from "react";
import { useUI } from "../state/store";
import { TOUR_STEPS, exitTour, skipTourStep, toggleTourPause } from "../tour/tour";

export function TourOverlay({ onExplore, onExit }: { onExplore: () => void; onExit: () => void }) {
  const tour = useUI((s) => s.tour);
  const step = useUI((s) => s.tourStep);
  const caption = useUI((s) => s.tourCaption);
  const card = useUI((s) => s.tourCard);
  const paused = useUI((s) => s.paused);
  const mode = useUI((s) => s.tourMode);
  const pauseRef = useRef<HTMLButtonElement>(null);
  const endRef = useRef<HTMLButtonElement>(null);

  useEffect(() => { if (tour) pauseRef.current?.focus(); }, [tour]);
  useEffect(() => { if (card === "end") endRef.current?.focus(); }, [card]);
  useEffect(() => {
    if (!tour) return;
    const k = (e: KeyboardEvent) => {
      if (e.key === "Escape") { e.preventDefault(); exitTour(); onExit(); }
      else if (e.key === " " && mode === "slides") { e.preventDefault(); toggleTourPause(); }
    };
    window.addEventListener("keydown", k);
    return () => window.removeEventListener("keydown", k);
  }, [tour, mode, onExit]);

  if (!tour) return null;
  const st = TOUR_STEPS[step];
  const last = step >= TOUR_STEPS.length - 1;
  return (
    <div className={`tour ${mode}`} data-testid="tour">
      <div className="tour-badge">Simulated street, radio and traffic</div>
      {mode === "slides" && card === "none" && st && <div className="tour-slide" aria-hidden="true">{st.slide}</div>}
      {card === "results" && (
        <div className="tour-card" role="region" aria-label="Results">
          <div className="tour-card-tag">Simulated + real test</div>
          <dl>
            <div><dt>Close calls per 1,000 crossings</dt><dd>193 → 10.0</dd><p>Simulated, with radio values calibrated from our real two-phone test</p></div>
            <div><dt>Real test range</dt><dd>≈ 70 m</dd><p>Android phone to iPhone, on campus</p></div>
            <div><dt>Cost per protected person</dt><dd>≈ $1.17</dd><p>Dubai, impact calculator defaults (an estimate)</p></div>
          </dl>
        </div>
      )}
      {card === "end" && (
        <div className="tour-card tour-end" role="region" aria-label="End of tour">
          <div className="l-logo">Hear<span>Me</span></div>
          <div className="tour-end-btns">
            <button ref={endRef} className="l-start" onClick={() => { exitTour(); onExplore(); }}>Explore the Lab yourself</button>
            <a className="tour-btn-link" href="/impact.html">Impact calculator</a>
            <a className="tour-btn-link" href="/phone.html">Phone app</a>
          </div>
        </div>
      )}
      <div className="tour-bar">
        <p className="tour-cap" role="status" aria-live="polite" aria-atomic="true" data-testid="tour-caption">{caption}</p>
        <div className="tour-ctrl" role="group" aria-label="Tour controls">
          <span className="tour-step">Step {step + 1} of {TOUR_STEPS.length}{paused ? " · paused" : ""}</span>
          <button ref={pauseRef} onClick={toggleTourPause} aria-pressed={paused}>{paused ? "▶ Play" : "❚❚ Pause"}</button>
          <button onClick={skipTourStep} disabled={last}>Skip step ⏭</button>
          <button onClick={() => { exitTour(); onExit(); }}>Exit (Esc)</button>
        </div>
      </div>
    </div>
  );
}
