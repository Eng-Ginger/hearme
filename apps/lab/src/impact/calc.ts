// HearMe Impact Calculator: pure maths (no UI). See docs/impact.md.
export type Sev = "fatal" | "serious" | "slight";
export const SEVS: Sev[] = ["fatal", "serious", "slight"];

export interface Inputs {
  injuries: Record<Sev, number>;            // pedestrian casualties per year
  vehicles: { shared: number | null; delivery: number | null; private: number | null };
  fleetPct: number;                         // % of shared + delivery vehicles with HearMe
  privatePct: number;                       // % of private e-scooters / e-bikes with HearMe
  receiverPct: number;                      // % of pedestrians with a receiver
  effectivenessPct: number;                 // real-world effectiveness, max 94
  population: number;                       // pedestrians who could carry a receiver
  beaconCost: number;                       // $ per beacon (delivery bikes use the phone SDK: $0)
  wristbandCost: number;                    // $ per wristband
  wristbandPct: number;                     // % of receivers that need a wristband (rest use their phone)
  value: Record<Sev, number>;               // $ value of preventing one casualty
}

export interface Results {
  vehicleAdoption: number;                  // 0..1, weighted by vehicle counts
  adoptionFromCounts: boolean;              // false: no counts entered, private % used
  avoided: Record<Sev, number>;
  avoidedTotal: number;
  beaconCostTotal: number;
  wristbandCostTotal: number;
  upfrontCost: number;
  costPerInjuryAvoided: number | null;
  yearlyBenefit: number;
  bcr: number | null;                       // yearly benefit / upfront cost
}

export function calculate(i: Inputs): Results {
  const sh = i.vehicles.shared ?? 0, de = i.vehicles.delivery ?? 0, pr = i.vehicles.private ?? 0;
  const total = sh + de + pr;
  const fleet = i.fleetPct / 100, priv = i.privatePct / 100;
  const adoptionFromCounts = total > 0;
  const vehicleAdoption = adoptionFromCounts ? ((sh + de) * fleet + pr * priv) / total : priv;
  const k = vehicleAdoption * (i.receiverPct / 100) * (i.effectivenessPct / 100);
  const avoided = { fatal: i.injuries.fatal * k, serious: i.injuries.serious * k, slight: i.injuries.slight * k };
  const avoidedTotal = avoided.fatal + avoided.serious + avoided.slight;
  // delivery bikes broadcast from the rider's phone (SDK): no beacon hardware
  const beaconCostTotal = (sh * fleet + pr * priv) * i.beaconCost;
  const wristbandCostTotal = i.population * (i.receiverPct / 100) * (i.wristbandPct / 100) * i.wristbandCost;
  const upfrontCost = beaconCostTotal + wristbandCostTotal;
  const yearlyBenefit = SEVS.reduce((s, v) => s + avoided[v] * i.value[v], 0);
  return {
    vehicleAdoption, adoptionFromCounts, avoided, avoidedTotal, beaconCostTotal, wristbandCostTotal, upfrontCost,
    costPerInjuryAvoided: avoidedTotal > 0 ? upfrontCost / avoidedTotal : null,
    yearlyBenefit,
    bcr: upfrontCost > 0 ? yearlyBenefit / upfrontCost : null,
  };
}

export const usd = (x: number): string =>
  x >= 1e6 ? `$${(x / 1e6).toFixed(2)}M` : x >= 1e4 ? `$${Math.round(x / 1e3)}k` : `$${Math.round(x).toLocaleString("en-US")}`;
