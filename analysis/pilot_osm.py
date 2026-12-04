"""Real pilot corridor from OpenStreetMap around Ajman University.

  python analysis/pilot_osm.py            # uses the cached OSM extract docs/pilot/osm_raw.json
  python analysis/pilot_osm.py --refresh  # geocode with Nominatim + re-download from the Overpass API

Outputs: docs/pilot/sites.json, docs/pilot/pilot_plan.md, docs/pilot/pilot_map.png, apps/lab/src/pilot/sites.json.
Data (c) OpenStreetMap contributors, ODbL. OSM can be incomplete or out of date: every site must be checked on site.
"""
import json, math, sys, urllib.parse, urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "docs" / "pilot"
RAW = OUT / "osm_raw.json"
UA = {"User-Agent": "hearme-pilot-planner/1.0 (open-source hackathon prototype)", "Accept-Language": "en"}
UNI_WAY = 195723604            # Ajman University campus (OSM way), found with Nominatim
LAT0, LON0, RADIUS = 25.4127618, 55.5063537, 3500
CORRIDOR_LEN = 2500.0          # m (brief: a 2-3 km corridor)
BUFFER = 60.0                  # m: a crossing / stop belongs to the corridor if this close to the corridor road
NEAR = 300.0                   # m: "near a school or a bus stop"
MERGE = 40.0                   # m: crossing nodes closer than this are one crossing (both carriageways of a divided road)
SIGNAL_R = 30.0                # m: a crossing this close to a highway=traffic_signals node counts as signalled
# Pilot budget of the written submission (USD ranges, ESTIMATES). The fixed-beacon line scales with the corridor count.
BUDGET = [("Retrofit vehicle beacons with GPS", 50, (12.0, 24.0)),
          ("Stop / crossing / gate beacons with enclosures", None, (30.0, 60.0)),   # count = fixed beacons from OSM
          ("Wristbands", 20, (10.0, 19.0)),
          ("Android test phones", 4, (150.0, 150.0)),
          ("Fitting and mounting", 1, (1000.0, 1000.0)),
          ("Ethics approval, permits and insurance", 1, (1000.0, 1000.0)),
          ("Compensation for 20 participants", 1, (2000.0, 2000.0)),
          ("Orientation-and-mobility instructors and sighted guides", 1, (1500.0, 1500.0))]
CONTINGENCY = 0.15
FIXED_VOLUME = (3.0, 10.0)   # docs/bom.md, infrastructure beacon at volume


def refresh():
    q = urllib.parse.urlencode({"q": "Ajman University, Ajman, United Arab Emirates", "format": "jsonv2", "limit": 1})
    g = json.load(urllib.request.urlopen(urllib.request.Request("https://nominatim.openstreetmap.org/search?" + q, headers=UA), timeout=60))[0]
    lat, lon = float(g["lat"]), float(g["lon"])
    ql = f"""[out:json][timeout:120];
(node(around:{RADIUS},{lat},{lon})[highway=crossing]; node(around:{RADIUS},{lat},{lon})[highway=traffic_signals];
 node(around:{RADIUS},{lat},{lon})[highway=bus_stop]; node(around:{RADIUS},{lat},{lon})[public_transport=platform][bus=yes];
 nwr(around:{RADIUS},{lat},{lon})[amenity~"^(school|kindergarten)$"];
 node(around:400,{lat},{lon})[entrance]; node(around:400,{lat},{lon})[barrier~"^(gate|lift_gate)$"];)->.p;
.p out center tags;
way(around:{RADIUS},{lat},{lon})[highway~"^(trunk|primary|secondary|tertiary)$"]; out geom tags;
way({UNI_WAY}); out geom tags;"""
    d = urllib.request.urlopen(urllib.request.Request("https://overpass-api.de/api/interpreter",
                               data=urllib.parse.urlencode({"data": ql}).encode(), headers=UA), timeout=200).read()
    RAW.write_bytes(d)
    print("refreshed", RAW, len(d), "bytes; geocoded", lat, lon)


def main():
    if "--refresh" in sys.argv or not RAW.exists():
        refresh()
    j = json.loads(RAW.read_text(encoding="utf-8"))
    kx, ky = 111320 * math.cos(math.radians(LAT0)), 110540
    P = lambda la, lo: ((lo - LON0) * kx, (la - LAT0) * ky)
    ll = lambda x, y: (LAT0 + y / ky, LON0 + x / kx)
    els = j["elements"]
    pos = lambda e: (e["lat"], e["lon"]) if "lat" in e else (e["center"]["lat"], e["center"]["lon"])

    signals = [P(*pos(e)) for e in els if e.get("tags", {}).get("highway") == "traffic_signals"]
    uni = next(e for e in els if e["type"] == "way" and e["id"] == UNI_WAY)
    uni_poly = [P(g["lat"], g["lon"]) for g in uni["geometry"]]

    def seg_d(p, a, b):
        ax, ay = a; bx, by = b; dx, dy = bx - ax, by - ay
        t = 0.0 if dx == dy == 0 else max(0.0, min(1.0, ((p[0] - ax) * dx + (p[1] - ay) * dy) / (dx * dx + dy * dy)))
        return math.dist(p, (ax + t * dx, ay + t * dy))
    poly_d = lambda p, pts: min(seg_d(p, a, b) for a, b in zip(pts, pts[1:]))

    # ---- crossings, merged per physical crossing, signalled vs unsignalled
    raw = []
    for e in els:
        t = e.get("tags", {})
        if t.get("highway") != "crossing":
            continue
        p = P(*pos(e))
        sig = t.get("crossing") == "traffic_signals" or t.get("crossing:signals") == "yes" or any(math.dist(p, s) <= SIGNAL_R for s in signals)
        raw.append(dict(p=p, sig=sig, kind=t.get("crossing", "not tagged"), ids=[f"{e['type']}/{e['id']}"]))
    crossings = []
    for c in raw:
        m = next((k for k in crossings if math.dist(k["p"], c["p"]) <= MERGE), None)
        if m:
            m["ids"] += c["ids"]; m["sig"] = m["sig"] or c["sig"]
            if m["kind"] == "not tagged": m["kind"] = c["kind"]
        else:
            crossings.append(c)
    stops = [dict(p=P(*pos(e)), name=e.get("tags", {}).get("name:en") or e.get("tags", {}).get("name", ""), ids=[f"{e['type']}/{e['id']}"])
             for e in els if e.get("tags", {}).get("highway") == "bus_stop" or (e.get("tags", {}).get("public_transport") == "platform")]
    schools = [dict(p=P(*pos(e)), name=e["tags"].get("name:en") or e["tags"].get("name", "(unnamed school)"), kind=e["tags"]["amenity"], ids=[f"{e['type']}/{e['id']}"])
               for e in els if e.get("tags", {}).get("amenity") in ("school", "kindergarten")]
    gates = [dict(p=P(*pos(e)), id=e["id"], main=e["tags"].get("entrance") == "main") for e in els
             if e["type"] == "node" and (e.get("tags", {}).get("barrier") in ("gate", "lift_gate") or "entrance" in e.get("tags", {}))]
    gates = [g for g in gates if poly_d(g["p"], uni_poly) <= 15]          # on the campus fence

    # ---- roads grouped by name
    roads = {}
    for e in els:
        t = e.get("tags", {})
        if e["type"] != "way" or t.get("highway") not in ("primary", "secondary", "tertiary"):
            continue
        nm = t.get("name:en") or t.get("name")
        if nm:
            roads.setdefault(nm, []).append([P(g["lat"], g["lon"]) for g in e["geometry"]])

    # ---- candidate corridors: a 2.5 km window along one named road that passes a campus gate
    def axis(lines):
        pts = [p for l in lines for p in l]
        mx, my = sum(p[0] for p in pts) / len(pts), sum(p[1] for p in pts) / len(pts)
        sxx = sum((p[0] - mx) ** 2 for p in pts); syy = sum((p[1] - my) ** 2 for p in pts); sxy = sum((p[0] - mx) * (p[1] - my) for p in pts)
        a = 0.5 * math.atan2(2 * sxy, sxx - syy)
        return (mx, my), (math.cos(a), math.sin(a))
    cands = []
    for nm, lines in roads.items():
        (mx, my), (ux, uy) = axis(lines)
        s = lambda p: (p[0] - mx) * ux + (p[1] - my) * uy
        near_gates = [g for g in gates if min(poly_d(g["p"], l) for l in lines if len(l) > 1) <= 250]
        if not near_gates:
            continue
        g_s = [s(g["p"]) for g in near_gates]
        lo_all = min(s(p) for l in lines for p in l); hi_all = max(s(p) for l in lines for p in l)
        start = lo_all
        while start <= hi_all - CORRIDOR_LEN * 0.6:
            a, b = start, start + CORRIDOR_LEN
            if any(a <= v <= b for v in g_s):
                segs = [(p, q) for l in lines for p, q in zip(l, l[1:]) if a - 50 <= s(p) <= b + 50 or a - 50 <= s(q) <= b + 50]
                d = lambda p: min(seg_d(p, *sg) for sg in segs) if segs else 1e9
                inside = lambda p: d(p) <= BUFFER and a - BUFFER <= s(p) <= b + BUFFER
                cx = [c for c in crossings if inside(c["p"])]
                st = [x for x in stops if inside(x["p"])]
                sc = [x for x in schools if d(x["p"]) <= NEAR and a - NEAR <= s(x["p"]) <= b + NEAR]
                uns = [c for c in cx if not c["sig"]]
                hot = [c for c in uns if any(math.dist(c["p"], x["p"]) <= NEAR for x in sc + st)]
                cands.append(dict(road=nm, a=a, b=b, axis=((mx, my), (ux, uy)), segs=segs, crossings=cx, unsig=uns, hot=hot,
                                  stops=st, schools=sc, gate=min(near_gates, key=lambda g: d(g["p"]))))
            start += 100.0
    cands.sort(key=lambda c: (len(c["hot"]), len(c["unsig"]), len(c["schools"])), reverse=True)
    best = cands[0]
    per_road = {}
    for c in cands:
        per_road.setdefault(c["road"], c)

    # ---- sites and cost
    sites = []
    for c in sorted(best["crossings"], key=lambda c: (c["p"][0] - best["axis"][0][0]) * best["axis"][1][0] + (c["p"][1] - best["axis"][0][1]) * best["axis"][1][1]):
        la, lo = ll(*c["p"])
        near = [x["name"] for x in best["schools"] if math.dist(c["p"], x["p"]) <= NEAR]
        sites.append(dict(type="crossing", signalled=c["sig"], beacon=not c["sig"], osm_kind=c["kind"], lat=round(la, 6), lon=round(lo, 6),
                          near_school=near[:2], osm_ids=c["ids"]))
    for x in best["stops"]:
        la, lo = ll(*x["p"]); sites.append(dict(type="bus_stop", beacon=True, name=x["name"], lat=round(la, 6), lon=round(lo, 6), osm_ids=x["ids"]))
    for x in best["schools"]:
        la, lo = ll(*x["p"]); sites.append(dict(type="school_gate", beacon=True, name=x["name"], kind=x["kind"], lat=round(la, 6), lon=round(lo, 6), osm_ids=x["ids"]))
    g = best["gate"]; la, lo = ll(*g["p"])
    sites.append(dict(type="campus_gate", beacon=True, name="Ajman University gate", lat=round(la, 6), lon=round(lo, 6), osm_ids=[f"node/{g['id']}"]))
    n_unsig, n_sig = len(best["unsig"]), len(best["crossings"]) - len(best["unsig"])
    n_fixed = n_unsig + len(best["stops"]) + len(best["schools"]) + 1
    junctions = []                     # unsignalled crossings within 80 m of each other (the arms of one junction)
    for c in best["unsig"]:
        m = next((k for k in junctions if any(math.dist(c["p"], x["p"]) <= 80 for x in k)), None)
        (m.append(c) if m is not None else junctions.append([c]))
    n_fixed_junction = len(junctions) + len(best["stops"]) + len(best["schools"]) + 1
    cost = dict(fixed_beacons=n_fixed, fixed_beacons_one_per_junction=n_fixed_junction, unsignalled_junctions=len(junctions), fixed_volume_usd=[n_fixed * FIXED_VOLUME[0], n_fixed * FIXED_VOLUME[1]])
    lines = []
    for name, qty, (lo_, hi_) in BUDGET:
        q = n_fixed if qty is None else qty
        lines.append(dict(item=name, qty=q, unit_usd=[lo_, hi_], total_usd=[q * lo_, q * hi_]))
    sub = [sum(l["total_usd"][i] for l in lines) for i in (0, 1)]
    cost.update(budget_lines=lines, subtotal_usd=sub, contingency_usd=[int(CONTINGENCY * x + 0.5) for x in sub],   # half-up rounding
                total_usd=[int(x * (1 + CONTINGENCY) + 0.5) for x in sub],
                fixed_line_usd=lines[1]["total_usd"], vehicle_line_usd=lines[0]["total_usd"])
    (a0, b0) = best["a"], best["b"]; (mx, my), (ux, uy) = best["axis"]
    ends = [ll(mx + ux * v, my + uy * v) for v in (a0, b0)]
    area = dict(osm_timestamp=j.get("osm3s", {}).get("timestamp_osm_base"), radius_m=RADIUS,
                crossings=len(crossings), crossings_signalled=sum(c["sig"] for c in crossings), crossing_nodes=len(raw),
                bus_stops=len(stops), schools=len(schools), campus_gates=len(gates))
    summary = dict(corridor=dict(road=best["road"], length_m=CORRIDOR_LEN, buffer_m=BUFFER, ends=[[round(a, 6), round(b, 6)] for a, b in ends],
                                 crossings=len(best["crossings"]), unsignalled=n_unsig, signalled=n_sig,
                                 unsignalled_near_school_or_stop=len(best["hot"]), bus_stops=len(best["stops"]), schools=len(best["schools"])),
                   alternatives=[dict(road=r, unsignalled=len(c["unsig"]), unsignalled_near_school_or_stop=len(c["hot"]), schools=len(c["schools"]))
                                 for r, c in per_road.items()],
                   area=area, cost=cost, sites=sites,
                   road_lines=[[list(ll(*p)) for p in sg] for sg in best["segs"]],
                   attribution="Data © OpenStreetMap contributors, ODbL")
    (OUT / "sites.json").write_text(json.dumps(summary, indent=1), encoding="utf-8")
    lab = ROOT / "apps" / "lab" / "src" / "pilot"; lab.mkdir(parents=True, exist_ok=True)
    (lab / "sites.json").write_text(json.dumps(summary), encoding="utf-8")

    # ---- static map from the OSM vectors (no tiles)
    import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
    fig, ax = plt.subplots(figsize=(10, 10), dpi=130)
    for e in els:
        if e["type"] == "way" and e.get("tags", {}).get("highway") in ("trunk", "primary", "secondary", "tertiary"):
            xs, ys = zip(*[P(g["lat"], g["lon"]) for g in e["geometry"]])
            ax.plot(xs, ys, color="#c9c4b8", lw={"trunk": 2.4, "primary": 2.0, "secondary": 1.6}.get(e["tags"]["highway"], 1.0), zorder=1)
    for p, q in best["segs"]:
        ax.plot([p[0], q[0]], [p[1], q[1]], color="#ffb000", lw=5, alpha=.55, zorder=2, solid_capstyle="round")
    ax.fill(*zip(*uni_poly), color="#8fd0ff", alpha=.35, zorder=2)
    for c in crossings:
        ax.scatter(*c["p"], s=6, color="#999", zorder=3)
    for c in best["crossings"]:
        ax.scatter(*c["p"], s=60, marker="o", color="#2e7d32" if c["sig"] else "#d32f2f", edgecolor="k", lw=.5, zorder=5)
    for x in schools:
        ax.scatter(*x["p"], s=40, marker="s", color="#6a1b9a" if x in best["schools"] else "#ccb", edgecolor="k", lw=.4, zorder=4)
    ax.scatter(*g["p"], s=160, marker="*", color="#ffd400", edgecolor="k", zorder=6)
    from matplotlib.lines import Line2D
    ax.legend(handles=[Line2D([], [], color="#ffb000", lw=5, alpha=.6, label=f"Pilot corridor: {best['road']} (2.5 km)"),
                       Line2D([], [], marker="o", ls="", color="#d32f2f", mec="k", label=f"Unsignalled crossing ({n_unsig}, beacon)"),
                       Line2D([], [], marker="o", ls="", color="#2e7d32", mec="k", label=f"Signalled crossing ({n_sig})"),
                       Line2D([], [], marker="s", ls="", color="#6a1b9a", mec="k", label=f"School in corridor ({len(best['schools'])}, gate beacon)"),
                       Line2D([], [], marker="*", ls="", color="#ffd400", mec="k", ms=13, label="Ajman University gate (beacon)"),
                       Line2D([], [], marker="o", ls="", color="#999", ms=3, label="Other OSM crossings")], loc="upper left", fontsize=9, framealpha=.95)
    ax.set_aspect("equal"); ax.set_xlim(-2200, 2200); ax.set_ylim(-2200, 2200)
    ax.set_xticks([]); ax.set_yticks([])
    ax.set_title(f"HearMe pilot corridor near Ajman University: {n_fixed} fixed beacons (OSM {area['osm_timestamp'][:10]})", fontsize=11)
    ax.text(0.99, 0.01, "Data © OpenStreetMap contributors (ODbL). OSM may be incomplete: check every site on foot.", transform=ax.transAxes,
            ha="right", va="bottom", fontsize=8, bbox=dict(fc="white", ec="none", alpha=.85))
    ax.plot([1300, 1800], [-2050, -2050], color="k", lw=2); ax.text(1550, -2020, "500 m", ha="center", fontsize=8)
    fig.tight_layout(); fig.savefig(OUT / "pilot_map.png"); plt.close(fig)

    # ---- markdown plan
    L = ["# Pilot corridor plan from OpenStreetMap (Ajman University)", "",
         "**OSM data can be incomplete or out of date. Every site below must be checked on foot before any beacon is ordered.**",
         f"Data © OpenStreetMap contributors (ODbL), extract of {area['osm_timestamp']}. Re-run: `python analysis/pilot_osm.py --refresh`.",
         "Interactive map: https://hearme-lab.vercel.app/pilot.html. Static map: `docs/pilot/pilot_map.png`.", "",
         "## What OSM has within 3.5 km of the campus", "",
         "| Feature | Count |", "|---|---|",
         f"| Pedestrian crossings (OSM nodes merged within {MERGE:.0f} m, so a divided road counts once) | {area['crossings']} (from {area['crossing_nodes']} nodes) |",
         f"| of which signalled (tagged, or within {SIGNAL_R:.0f} m of a traffic-signal node) | {area['crossings_signalled']} |",
         f"| Bus stops | **{area['bus_stops']}** (none mapped; Ajman has bus routes, so stops must be surveyed) |",
         f"| Schools and kindergartens | {area['schools']} |", f"| Gates and entrances on the campus fence | {area['campus_gates']} |", "",
         "Only 4 traffic-signal nodes are mapped in the whole area, and 269 crossing nodes carry no crossing type, so "
         "\"unsignalled\" below means *not mapped as signalled*. Some will turn out to have signals.", "",
         "## Corridor choice", "",
         f"Rule: a {CORRIDOR_LEN/1000:.1f} km stretch of one named main road that passes a campus gate, scored by (1) unsignalled crossings within "
         f"{NEAR:.0f} m of a school or bus stop, then (2) all unsignalled crossings, then (3) schools. Every road near a gate was tried with "
         "the window moved in 100 m steps.", "",
         "| Road (best window) | Unsignalled crossings | of which near a school/stop | Schools within 300 m |", "|---|---|---|---|"]
    for r in summary["alternatives"]:
        L.append(f"| {'**' + r['road'] + '** (chosen)' if r['road'] == best['road'] else r['road']} | {r['unsignalled']} | {r['unsignalled_near_school_or_stop']} | {r['schools']} |")
    L += ["", f"**Chosen: {best['road']}**, {CORRIDOR_LEN/1000:.1f} km, from {ends[0][0]:.5f}, {ends[0][1]:.5f} to {ends[1][0]:.5f}, {ends[1][1]:.5f}. "
          f"It has the most unsignalled crossings near schools ({len(best['hot'])}), {n_unsig} unsignalled crossings in all, "
          f"{len(best['schools'])} schools within {NEAR:.0f} m, and passes the campus gate.", "",
          "## Beacons", "", "| Item | Count |", "|---|---|",
          f"| Unsignalled crossings | {n_unsig} |", f"| Bus stops (none in OSM) | {len(best['stops'])} |",
          f"| School gates | {len(best['schools'])} |", "| Campus gate | 1 |", f"| **Fixed beacons** | **{n_fixed}** |", "",
          f"The {n_unsig} unsignalled crossings sit at {len(junctions)} junctions. One beacon per junction (BLE range ≥ 40 m, R12) would need "
          f"only {n_fixed_junction} fixed beacons; the count above keeps one beacon per crossing arm. Signalled crossings get no beacon.", "",
          "## Pilot budget (ESTIMATE, USD; same table as `docs/pilot_budget.md` and the written submission)", "",
          "| Item | Qty | Unit | Total |", "|---|---|---|---|"]
    for l in cost["budget_lines"]:
        u = l["unit_usd"]; t = l["total_usd"]
        rng = (lambda v: f"${v[0]:,.0f}" if v[0] == v[1] else f"${v[0]:,.0f}–{v[1]:,.0f}")
        L.append(f"| {l['item']} | {l['qty']} | {rng(u)} | {rng(t)} |")
    L += [f"| Subtotal | | | ${cost['subtotal_usd'][0]:,.0f}–{cost['subtotal_usd'][1]:,.0f} |",
          f"| Contingency 15 % | | | ${cost['contingency_usd'][0]:,.0f}–{cost['contingency_usd'][1]:,.0f} |",
          f"| **Total** | | | **${cost['total_usd'][0]:,}–{cost['total_usd'][1]:,}** |", "",
          f"At volume the fixed beacons would cost ${cost['fixed_volume_usd'][0]:,.0f}–{cost['fixed_volume_usd'][1]:,.0f} (`docs/bom.md`). "
          "Prices are estimates, not quotes.", "",
          "## Sites (check each on site)", "", "| # | Type | Beacon | Lat, lon | OSM tag / name | Near school |", "|---|---|---|---|---|---|"]
    for i, s_ in enumerate(sites, 1):
        what = s_.get("name") or ("signalled" if s_.get("signalled") else f"crossing={s_['osm_kind']}")
        L.append(f"| {i} | {s_['type'].replace('_', ' ')} | {'yes' if s_['beacon'] else 'no'} | {s_['lat']}, {s_['lon']} | {what} | {', '.join(s_.get('near_school', []))} |")
    (OUT / "pilot_plan.md").write_text("\n".join(L) + "\n", encoding="utf-8")
    print(json.dumps(dict(corridor=summary["corridor"], cost=cost, area=area, alternatives=summary["alternatives"]), indent=1))


if __name__ == "__main__":
    main()
