// HearMe Impact Calculator: pure maths (no UI). See docs/impact.md.
export type Sev = "fatal" | "serious" | "slight";
export const SEVS: Sev[] = ["fatal", "serious", "slight"];

export interface Inputs {
  injuries: Record<Sev, number>;            // pedestrian casualties per year
  vehicles: { shared: number | null; delivery: number | null; private: number | null };
  fleetPct: number;                         // % of shared + delivery vehicles with HearMe
  privatePct: number;                       // % of private e-scooters / e-bikes with HearMe
  population: number;
  blindPct: number;                         // blind and low-vision people, % of population (all are receivers)
  appPct: number;                           // other people using the free phone app, % of population ($0)
  noPhonePct: number;                       // % of blind / low-vision people without a smartphone -> wristband
  effectivenessPct: number;                 // real-world effectiveness, max 94
  beaconCost: number;                       // $ per beacon (delivery bikes use the phone SDK: $0)
  wristbandCost: number;                    // $ per wristband
  years: number;                            // years of use
  value: Record<Sev, number>;               // $ value of preventing one casualty
}

export interface Results {
  vehicleAdoption: number;                  // 0..1, weighted by vehicle counts
  receivers: number;                        // people carrying a receiver
  receiverShare: number;                    // receivers / population
  avoided: Record<Sev, number>;             // per year
  avoidedTotal: number;                     // per year
  beaconCostTotal: number;
  wristbandCostTotal: number;
  upfrontCost: number;
  costPerYear: number;                      // upfront cost / years
  costPerInjuryAvoided: number | null;      // upfront cost / injuries avoided over the years
  costPerProtectedPerson: number | null;    // upfront cost / receivers
  yearlyBenefit: number;
  totalBenefit: number;                     // yearly benefit x years
  bcr: number | null;                       // total benefit over the years / upfront cost
}

/** null when no vehicle numbers are entered: the vehicle side cannot be estimated. */
export function calculate(i: Inputs): Results | null {
  const sh = i.vehicles.shared ?? 0, de = i.vehicles.delivery ?? 0, pr = i.vehicles.private ?? 0;
  const total = sh + de + pr;
  if (!(total > 0)) return null;
  const fleet = i.fleetPct / 100, priv = i.privatePct / 100;
  const vehicleAdoption = ((sh + de) * fleet + pr * priv) / total;
  const blind = i.population * (i.blindPct / 100);
  const receivers = blind + i.population * (i.appPct / 100);
  const receiverShare = i.population > 0 ? receivers / i.population : 0;
  const k = vehicleAdoption * receiverShare * (i.effectivenessPct / 100);
  const avoided = { fatal: i.injuries.fatal * k, serious: i.injuries.serious * k, slight: i.injuries.slight * k };
  const avoidedTotal = avoided.fatal + avoided.serious + avoided.slight;
  // delivery bikes broadcast from the rider's phone (SDK): no beacon hardware
  const beaconCostTotal = (sh * fleet + pr * priv) * i.beaconCost;
  // wristbands only for blind / low-vision people without a smartphone; app users cost nothing
  const wristbandCostTotal = blind * (i.noPhonePct / 100) * i.wristbandCost;
  const upfrontCost = beaconCostTotal + wristbandCostTotal;
  const years = Math.max(1, i.years);
  const yearlyBenefit = SEVS.reduce((s, v) => s + avoided[v] * i.value[v], 0);
  const totalBenefit = yearlyBenefit * years;
  return {
    vehicleAdoption, receivers, receiverShare, avoided, avoidedTotal, beaconCostTotal, wristbandCostTotal, upfrontCost,
    costPerYear: upfrontCost / years,
    costPerInjuryAvoided: avoidedTotal > 0 ? upfrontCost / (avoidedTotal * years) : null,
    costPerProtectedPerson: receivers > 0 ? upfrontCost / receivers : null,
    yearlyBenefit, totalBenefit,
    bcr: upfrontCost > 0 ? totalBenefit / upfrontCost : null,
  };
}

export const usd = (x: number): string =>
  x >= 1e6 ? `$${(x / 1e6).toFixed(2)}M` : x >= 1e4 ? `$${Math.round(x / 1e3)}k` : x >= 100 ? `$${Math.round(x).toLocaleString("en-US")}` : `$${x.toFixed(2)}`;
