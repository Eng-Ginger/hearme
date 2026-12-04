import { useId, useMemo, useState } from "react";
import data from "./presets.json";
import { calculate, usd, SEVS, type Inputs, type Sev } from "./calc";

type PresetId = keyof typeof data.presets;
const VOP = data.value_of_prevention_usd;
const SEV_LABEL: Record<Sev, string> = { fatal: "Fatal", serious: "Serious", slight: "Slight" };
const r2 = (x: number) => Math.round(x * 100) / 100;

export function fromPreset(id: PresetId): Inputs {
  const p = data.presets[id];
  const sh = p.pedestrian_share.value;
  return {
    injuries: { fatal: r2(p.casualties.fatal * sh), serious: r2(p.casualties.serious * sh), slight: r2(p.casualties.slight * sh) },
    vehicles: { shared: p.vehicles.shared.value, delivery: p.vehicles.delivery.value, private: p.vehicles.private.value },
    fleetPct: 80, privatePct: 30, effectivenessPct: 50,
    population: p.population.value, blindPct: 1, appPct: 0, noPhonePct: 20,
    beaconCost: 1, wristbandCost: 4, years: 5,
    value: { fatal: VOP.fatal, serious: VOP.serious, slight: VOP.slight },
  };
}

/** Slider + number box sharing one label. `nullable`: an empty box means "not set". */
function Field(props: { label: string; value: number | null; min: number; max: number; step: number; unit?: string;
  note?: string; nullable?: boolean; onChange: (v: number | null) => void }) {
  const id = useId();
  const { label, value, min, max, step, unit, note, nullable, onChange } = props;
  const clamp = (v: number) => Math.min(max, Math.max(min, v));
  return (
    <div className="im-field">
      <label htmlFor={id + "n"} id={id + "l"}>{label}{unit ? <span className="im-unit"> ({unit})</span> : null}</label>
      <div className="im-row">
        <input type="range" min={min} max={max} step={step} value={value ?? 0} aria-labelledby={id + "l"}
          aria-describedby={note ? id + "d" : undefined} onChange={(e) => onChange(Number(e.target.value))} />
        <input type="number" id={id + "n"} min={min} max={max} step={step} inputMode="decimal"
          value={value === null ? "" : value} placeholder={nullable ? "not set" : undefined}
          aria-describedby={note ? id + "d" : undefined}
          onChange={(e) => { const t = e.target.value; if (t === "") { onChange(nullable ? null : min); return; }
            const v = Number(t); if (Number.isFinite(v)) onChange(clamp(v)); }} />
      </div>
      {note && <p className="im-note" id={id + "d"}>{note}</p>}
    </div>
  );
}

function Src({ href }: { href: string | null | undefined }) {
  if (!href) return null;
  return <> <a href={href} target="_blank" rel="noopener">source</a></>;
}

export function ImpactPage() {
  const [preset, setPreset] = useState<PresetId | null>("dubai");
  const [inp, setInp] = useState<Inputs>(() => fromPreset("dubai"));
  const res = useMemo(() => calculate(inp), [inp]);
  const set = (patch: Partial<Inputs>) => { setInp((s) => ({ ...s, ...patch })); setPreset(null); };
  const load = (id: PresetId) => { setInp(fromPreset(id)); setPreset(id); };
  const p = data.presets[preset ?? "dubai"];
  const fmtN = (x: number) => x.toLocaleString("en-US", { maximumFractionDigits: 2, minimumFractionDigits: 2 });

  return (
    <div className="im">
      <header className="im-head">
        <a className="im-brand" href="/">Hear<span>Me</span></a>
        <nav aria-label="Site"><a href="/?tour=1">60-second tour</a> · <a href="/">Lab</a> · <a href="/phone.html">Phone app</a> · <a href="/dashboard/">City dashboard</a> · <a href="/credits.html">Credits</a></nav>
      </header>
      <main>
        <h1>Impact calculator</h1>
        <p className="im-big" role="note">Estimate, not a prediction</p>
        <p className="im-lead">How many pedestrian injuries could HearMe avoid in a city each year, and what would it cost? Pick a city, then change any number.</p>

        <div className="im-presets" role="group" aria-label="City presets">
          <button aria-pressed={preset === "dubai"} onClick={() => load("dubai")}>Dubai</button>
          <button aria-pressed={preset === "gb"} onClick={() => load("gb")}>Great Britain</button>
        </div>

        <div className="im-grid">
          <section className="im-inputs" aria-labelledby="h-in">
            <h2 id="h-in">Inputs</h2>
            <fieldset><legend>1. Pedestrian injuries per year in crashes with e-scooters / e-bikes</legend>
              {SEVS.map((s) => <Field key={s} label={SEV_LABEL[s]} value={inp.injuries[s]} min={0} max={s === "slight" ? 2000 : s === "serious" ? 500 : 50} step={0.01}
                onChange={(v) => set({ injuries: { ...inp.injuries, [s]: v ?? 0 } })} />)}
            </fieldset>
            <fieldset><legend>2. Vehicles in the city</legend>
              {!res && <p className="im-warn">Enter your city's vehicle numbers: none are published for this preset, so there are no results yet.</p>}
              <Field label="Shared e-scooters" value={inp.vehicles.shared} min={0} max={200000} step={100} nullable onChange={(v) => set({ vehicles: { ...inp.vehicles, shared: v } })} />
              <Field label="Delivery bikes" value={inp.vehicles.delivery} min={0} max={200000} step={500} nullable note="Rider-phone SDK: no beacon hardware, $0" onChange={(v) => set({ vehicles: { ...inp.vehicles, delivery: v } })} />
              <Field label="Private e-scooters / e-bikes" value={inp.vehicles.private} min={0} max={2000000} step={1000} nullable onChange={(v) => set({ vehicles: { ...inp.vehicles, private: v } })} />
            </fieldset>
            <fieldset><legend>3. Vehicles carrying HearMe</legend>
              <Field label="Fleets (shared + delivery)" unit="%" value={inp.fleetPct} min={0} max={100} step={1} onChange={(v) => set({ fleetPct: v ?? 0 })} />
              <Field label="Private" unit="%" value={inp.privatePct} min={0} max={100} step={1} onChange={(v) => set({ privatePct: v ?? 0 })} />
            </fieldset>
            <fieldset><legend>4. Pedestrians carrying a HearMe receiver</legend>
              <Field label="Population" value={inp.population} min={0} max={100000000} step={10000} onChange={(v) => set({ population: v ?? 0 })} />
              <Field label="Blind and low-vision people" unit="% of population" value={inp.blindPct} min={0} max={10} step={0.1}
                note="ASSUMPTION: 1%. All of them count as receivers. Context: 6.3% of Dubai residents aged 40+ have some vision impairment, 2.1% moderate or blind (PMC9078847)."
                onChange={(v) => set({ blindPct: v ?? 0 })} />
              <Field label="Other people using the free app" unit="% of population" value={inp.appPct} min={0} max={25} step={0.5}
                note="Phone app, $0." onChange={(v) => set({ appPct: v ?? 0 })} />
              <div className="im-quick" role="group" aria-label="Receiver quick choices">
                <button onClick={() => set({ appPct: 0 })}>Blind and low-vision only</button>
                <button onClick={() => set({ appPct: 25 })}>Offered to everyone (25% app)</button>
              </div>
            </fieldset>
            <fieldset><legend>5. Real-world effectiveness</legend>
              <Field label="Effectiveness" unit="%" value={inp.effectivenessPct} min={0} max={94} step={1}
                note="Max 94% is our simulation result. The default is 50% because real streets are worse: phones in pockets and bags, missed packets, people who do not react in time or ignore a warning, riders who do not yield, and our real phone test (more scatter, shorter range) already raised simulated conflicts."
                onChange={(v) => set({ effectivenessPct: v ?? 0 })} />
            </fieldset>
            <fieldset><legend>6. Costs</legend>
              <Field label="Beacon (shared and private vehicles)" unit="$" value={inp.beaconCost} min={0} max={20} step={0.5} onChange={(v) => set({ beaconCost: v ?? 0 })} />
              <Field label="Wristband" unit="$" value={inp.wristbandCost} min={0} max={50} step={0.5} onChange={(v) => set({ wristbandCost: v ?? 0 })} />
              <Field label="Blind and low-vision people without a smartphone" unit="%" value={inp.noPhonePct} min={0} max={100} step={1}
                note="Only they get a wristband. Everyone else uses the free phone app." onChange={(v) => set({ noPhonePct: v ?? 0 })} />
              <Field label="Years of use" value={inp.years} min={1} max={15} step={1} onChange={(v) => set({ years: v ?? 1 })} />
            </fieldset>
            <fieldset><legend>7. Value of preventing one casualty</legend>
              {SEVS.map((s) => <Field key={s} label={SEV_LABEL[s]} unit="$" value={inp.value[s]} min={0} max={s === "fatal" ? 10000000 : s === "serious" ? 1000000 : 100000} step={1000}
                onChange={(v) => set({ value: { ...inp.value, [s]: v ?? 0 } })} />)}
              <p className="im-note">{VOP.label}.<Src href={VOP.source} /></p>
            </fieldset>
          </section>

          <section className="im-results" aria-labelledby="h-out">
            <h2 id="h-out">Results</h2>
            <div aria-live="polite" aria-atomic="true" className="im-live" data-testid="results">
              {!res ? <p className="im-warn im-empty" data-k="empty">Enter vehicle numbers to see results.</p> : <dl>
                <div><dt>Injuries avoided per year</dt><dd data-k="avoided">{fmtN(res.avoidedTotal)}</dd></div>
                <div className="im-sub"><dt>Fatal / serious / slight</dt><dd data-k="bysev">{SEVS.map((s) => fmtN(res.avoided[s])).join(" / ")}</dd></div>
                <div><dt>Yearly benefit</dt><dd data-k="benefit">{usd(res.yearlyBenefit)}</dd></div>
                <div><dt>Total benefit over {inp.years} years</dt><dd data-k="total">{usd(res.totalBenefit)}</dd></div>
                <div><dt>Upfront cost</dt><dd data-k="cost">{usd(res.upfrontCost)}</dd></div>
                <div className="im-sub"><dt>Beacons / wristbands</dt><dd data-k="costsplit">{usd(res.beaconCostTotal)} / {usd(res.wristbandCostTotal)}</dd></div>
                <div><dt>Cost per year ({inp.years} years)</dt><dd data-k="peryear">{usd(res.costPerYear)}</dd></div>
                <div><dt>Cost per injury avoided ({inp.years} years)</dt><dd data-k="cpi">{res.costPerInjuryAvoided === null ? "n/a" : usd(res.costPerInjuryAvoided)}</dd></div>
                <div><dt>Benefit-to-cost ratio ({inp.years}-year benefit ÷ upfront cost)</dt><dd data-k="bcr">{res.bcr === null ? "n/a" : res.bcr.toFixed(2)}</dd></div>
                <div className="im-sub"><dt>Cost per protected person ({Math.round(res.receivers).toLocaleString("en-US")} receivers)</dt><dd data-k="cpp">{res.costPerProtectedPerson === null ? "n/a" : usd(res.costPerProtectedPerson)}</dd></div>
              </dl>}
            </div>
            <div className="im-formula">
              <h3>How it is calculated</h3>
              <p>Injuries avoided = injuries per year × share of vehicles carrying HearMe × share of pedestrians carrying a receiver × real-world effectiveness, for each severity.</p>
              <p>Share of vehicles carrying HearMe = fleet % for shared and delivery vehicles and private % for private ones, weighted by their numbers{res ? <>: <b>{(res.vehicleAdoption * 100).toFixed(1)}%</b></> : null}. Share of pedestrians with a receiver = (blind and low-vision people + app users) ÷ population{res ? <>: <b>{(res.receiverShare * 100).toFixed(1)}%</b></> : null}.</p>
              <p>Upfront cost = beacons for shared and private vehicles (delivery bikes use the rider-phone SDK, $0) + wristbands for blind and low-vision people without a smartphone. App users cost nothing. Yearly benefit = injuries avoided × value of preventing each casualty. Benefit-to-cost ratio = yearly benefit × years of use ÷ upfront cost. Cost per year = upfront cost ÷ years. Cost per injury avoided = upfront cost ÷ injuries avoided over the years. Cost per protected person = upfront cost ÷ receivers.</p>
              <p>Running costs, the phone app, installation and maintenance are not counted. Both sides (vehicle and pedestrian) must carry HearMe, so low adoption on either side cuts the effect a lot.</p>
            </div>
          </section>
        </div>

        <section className="im-sources" aria-labelledby="h-src">
          <h2 id="h-src">Sources ({p.name} preset)</h2>
          <ul>
            <li>{p.casualties.label}{"slight_note" in p.casualties ? ` (${p.casualties.slight_note})` : ""}.<Src href={p.casualties.source} /></li>
            <li>{p.pedestrian_share.assumption ? <b>Assumption: </b> : null}{p.pedestrian_share.label}.<Src href={p.pedestrian_share.source} /></li>
            {(["shared", "delivery", "private"] as const).map((k) => <li key={k}>{k[0].toUpperCase() + k.slice(1)}: {p.vehicles[k].label}.<Src href={p.vehicles[k].source} /></li>)}
            <li>Population: {p.population.label}.<Src href={p.population.source} />{"source2" in p.population ? <Src href={(p.population as { source2: string }).source2} /> : null}</li>
            <li>{VOP.label}.<Src href={VOP.source} /></li>
            {p.context.map((c) => <li key={c.source}>Context: {c.label}<Src href={c.source} /></li>)}
          </ul>
          <p className="im-note">Method and assumptions: <a href="https://github.com/Eng-Ginger/hearme/blob/main/docs/impact.md" target="_blank" rel="noopener">docs/impact.md</a>.</p>
        </section>
      </main>
    </div>
  );
}
