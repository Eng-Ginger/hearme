// HearMe pilot corridor map (/pilot.html): real OpenStreetMap data around Ajman University (analysis/pilot_osm.py).
import { useEffect, useRef } from "react";
import L from "leaflet";
import "leaflet/dist/leaflet.css";
import data from "./sites.json";

interface Site { type: string; beacon: boolean; signalled?: boolean; osm_kind?: string; name?: string; lat: number; lon: number; near_school?: string[]; osm_ids: string[] }
const sites = data.sites as Site[];
const COLOR: Record<string, string> = { crossing: "#d32f2f", bus_stop: "#1565c0", school_gate: "#6a1b9a", campus_gate: "#ffd400" };
const label = (s: Site) => s.type === "crossing" ? (s.signalled ? "Signalled crossing (no beacon)" : `Unsignalled crossing (OSM: crossing=${s.osm_kind})`)
  : s.type === "school_gate" ? `School gate: ${s.name}` : s.type === "bus_stop" ? `Bus stop: ${s.name}` : "Ajman University gate";

export function PilotPage() {
  const el = useRef<HTMLDivElement>(null);
  useEffect(() => {
    if (!el.current) return;
    const map = L.map(el.current, { scrollWheelZoom: false });
    L.tileLayer("https://tile.openstreetmap.org/{z}/{x}/{y}.png", { maxZoom: 19,
      attribution: '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors' }).addTo(map);
    const lines = data.road_lines as [number, number][][];
    const poly = L.polyline(lines, { color: "#ffb000", weight: 9, opacity: 0.6 }).addTo(map);
    sites.forEach((s, i) => {
      L.circleMarker([s.lat, s.lon], { radius: s.type === "crossing" ? 8 : 10, color: "#111", weight: 1, fillOpacity: 0.95,
        fillColor: s.type === "crossing" && s.signalled ? "#2e7d32" : COLOR[s.type] })
        .bindPopup(`<b>${i + 1}. ${label(s)}</b><br>Beacon: ${s.beacon ? "yes" : "no"}<br>${s.lat}, ${s.lon}<br>` +
          s.osm_ids.map((id) => `<a href="https://www.openstreetmap.org/${id}" target="_blank" rel="noopener">OSM ${id}</a>`).join(" "))
        .addTo(map);
    });
    map.fitBounds(poly.getBounds().pad(0.15));
    return () => { map.remove(); };
  }, []);
  const c = data.corridor, k = data.cost, a = data.area;
  return (
    <main className="pl">
      <a className="pl-brand" href="/">Hear<span>Me</span></a>
      <h1>Pilot corridor: {c.road}, Ajman</h1>
      <p className="pl-warn" role="note"><b>OpenStreetMap data can be incomplete or out of date.</b> Every site must be checked on foot before a beacon is ordered.
        OSM has <b>no bus stops</b> mapped here and only {a.crossings_signalled} signalled crossings in 3.5 km, so some “unsignalled” crossings may have signals.</p>
      <div className="pl-stats">
        <div><b>{(c.length_m / 1000).toFixed(1)} km</b> corridor, passes the campus gate</div>
        <div><b>{c.unsignalled}</b> unsignalled crossings ({c.unsignalled_near_school_or_stop} near a school), {c.signalled} signalled</div>
        <div><b>{c.schools}</b> schools within 300 m · <b>{c.bus_stops}</b> bus stops in OSM</div>
        <div><b>{k.fixed_beacons}</b> fixed beacons (${k.fixed_line_usd[0]}–{k.fixed_line_usd[1]}) + 50 vehicle beacons. Pilot total <b>${k.total_usd[0].toLocaleString()}–{k.total_usd[1].toLocaleString()}</b> (estimate, incl. 15 % contingency)</div>
      </div>
      <div ref={el} className="pl-map" role="region" aria-label="Map of the pilot corridor. The same sites are listed in the table below." />
      <p className="pl-legend"><span style={{ background: "#ffb000" }} /> corridor <span style={{ background: COLOR.crossing }} /> unsignalled crossing
        <span style={{ background: "#2e7d32" }} /> signalled <span style={{ background: COLOR.school_gate }} /> school gate <span style={{ background: COLOR.campus_gate }} /> campus gate</p>
      <h2>Sites</h2>
      <div className="pl-table">
        <table>
          <thead><tr><th scope="col">#</th><th scope="col">Site</th><th scope="col">Beacon</th><th scope="col">Lat, lon</th><th scope="col">Near school</th></tr></thead>
          <tbody>{sites.map((s, i) => <tr key={i}><td>{i + 1}</td><td>{label(s)}</td><td>{s.beacon ? "yes" : "no"}</td><td>{s.lat}, {s.lon}</td><td>{(s.near_school ?? []).join(", ")}</td></tr>)}</tbody>
        </table>
      </div>
      <p className="pl-small">Chosen as the 2.5 km stretch of a main road through a campus gate with the most unsignalled crossings near schools and stops.
        Method and full table: <code>docs/pilot/pilot_plan.md</code>, script <code>analysis/pilot_osm.py</code>. OSM extract {a.osm_timestamp?.slice(0, 10)}. {data.attribution}.</p>
    </main>
  );
}
