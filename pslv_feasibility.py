"""
PSLV launch-feasibility model.

Idea: turn any target orbit into one number -- the ideal velocity the rocket
must supply from Sriharikota (dv_req) -- then compare the satellite mass with
the payload PSLV can carry to that dv, per variant.

Capacity curve:   cap = K[variant, regime] * exp(-dv_req / C)
  * C (km/s) is a vehicle "sensitivity" fitted from PSLV-XL's two published
    prograde anchors (3,800 kg to 200 km @30 deg, 1,425 kg to 284x20,650 km sub-GTO).
  * K is fitted per variant from ISRO's published capacity figures.
  * Two regimes: "prograde" (inclination < 90 deg: LEO, GTO, HEO, lunar...)
    and "polar/SSO" (inclination >= 90 deg), because SSO launches from
    Sriharikota pay an extra steering (dog-leg) penalty that dv alone misses.
  * Low inclinations (< Sriharikota's 13.7 deg latitude) pay a heuristic
    plane-change penalty.

Verdicts:  GO (<= 90% of capacity), MARGINAL (90-105%, or proven by a past
flight), NO-GO (> 105%).  Rideshare: pass the mass of everything on the flight.
"""
import math, csv, os

MU, RE = 398600.4418, 6378.137      # km^3/s^2, km
LAT_SHAR = 13.72                     # deg, Sriharikota
V_EQ_ROT = 0.4651                    # km/s, Earth surface speed at equator

def dv_required(perigee_km, apogee_km, incl_deg):
    """Ideal velocity from the pad: energy to reach the orbit, minus Earth-rotation
    help, plus a plane-change penalty for inclinations below the launch latitude."""
    a = RE + (perigee_km + apogee_km) / 2
    e_orbit = -MU / (2 * a)
    e_surface = -MU / RE
    v_energy = math.sqrt(2 * (e_orbit - e_surface))
    i_eff = max(incl_deg, LAT_SHAR) if incl_deg < 90 else incl_deg
    rot = V_EQ_ROT * math.cos(math.radians(i_eff))
    penalty = 0.0
    if incl_deg < LAT_SHAR:  # dog-leg to low inclination (heuristic, partial plane change)
        v_circ = math.sqrt(MU / (RE + perigee_km))
        penalty = 0.3 * v_circ * math.radians(LAT_SHAR - incl_deg)
    return v_energy - rot + penalty

def sso_inclination(alt_km):
    a = RE + alt_km; n = math.sqrt(MU / a**3)
    rate = 2 * math.pi / (365.2422 * 86400)
    return math.degrees(math.acos(-rate / (1.5 * n * 1.08262668e-3 * (RE / a)**2)))

# ---- published anchor points (kg) -------------------------------------------
ANCHORS = {   # variant: [(perigee, apogee, incl, kg, label)]
  "XL": [(200, 200, 30.0, 3800, "LEO 200 km @30"), (620, 620, None, 1750, "SSO 620 km"),
         (284, 20650, 19.2, 1425, "Sub-GTO")],
  "G":  [(200, 200, 30.0, 3200, "LEO 200 km @30"), (620, 620, None, 1600, "SSO 620 km")],
  "CA": [(200, 200, 30.0, 2100, "LEO 200 km @30"), (600, 600, None, 1019, "SSO 600 km (ISRO)")],
  "DL": [(600, 600, None, 1257, "SSO 600 km (ISRO)")],
  "QL": [(600, 600, None, 1523, "SSO 600 km")],
}
def _inc(p, a, i): return sso_inclination((p + a) / 2) if i is None else i

# fit C from XL prograde anchors
_x = ANCHORS["XL"]
_d1 = dv_required(*_x[0][:3]); _d2 = dv_required(*_x[2][:3])
C = (_d2 - _d1) / math.log(_x[0][3] / _x[2][3])

K = {}
for v, pts in ANCHORS.items():
    for p, a, i, kg, _ in pts:
        reg = "sso" if _inc(p, a, i) >= 90 else "pro"
        K[(v, reg)] = kg * math.exp(dv_required(p, a, _inc(p, a, i)) / C)
# variants with no prograde anchor: borrow the mean SSO->prograde ratio
_ratios = [K[(v, "pro")] / K[(v, "sso")] for v in ("XL", "G", "CA")]
SSO_TO_PRO = sum(_ratios) / len(_ratios)
for v in ("DL", "QL"):
    K[(v, "pro")] = K[(v, "sso")] * SSO_TO_PRO

VARIANTS = ["CA", "DL", "QL", "XL"]          # in production; G retired 2016

def capacity(variant, perigee_km, apogee_km, incl_deg):
    reg = "sso" if incl_deg >= 90 else "pro"
    return K[(variant, reg)] * math.exp(-dv_required(perigee_km, apogee_km, incl_deg) / C)

# ---- flight history (demonstrated performance) ------------------------------
def load_history(path=None):
    path = path or os.path.join(os.path.dirname(__file__), "pslv_launches.csv")
    out = []
    if not os.path.exists(path): return out
    for r in csv.DictReader(open(path)):
        if r["outcome"] != "Success" or not r["total_payload_kg"] or not r["perigee_km"] or not r["inclination_deg"]:
            continue
        out.append(dict(flight=r["flight"], variant=r["variant"].replace("PSLV-", ""),
                        mass=float(r["total_payload_kg"]),
                        dv=dv_required(float(r["perigee_km"]), float(r["apogee_km"]), float(r["inclination_deg"])),
                        sso=float(r["inclination_deg"]) >= 90))
    return out
HISTORY = load_history()

def assess(mass_kg, perigee_km, apogee_km=None, incl_deg=None, variant=None,
           diameter_m=None, height_m=None, fairing_envelope=None):
    """Return verdict(s). incl_deg=None means sun-synchronous at that altitude.
    fairing_envelope=(max_diameter_m, max_height_m) from the PSLV user manual, if you have it."""
    apogee_km = perigee_km if apogee_km is None else apogee_km
    if incl_deg is None: incl_deg = sso_inclination((perigee_km + apogee_km) / 2)
    dv = dv_required(perigee_km, apogee_km, incl_deg)
    results = []
    for v in ([variant] if variant else VARIANTS):
        cap = capacity(v, perigee_km, apogee_km, incl_deg)
        ratio = mass_kg / cap
        proven = [h["flight"] for h in HISTORY
                  if h["variant"] == v and h["sso"] == (incl_deg >= 90) and h["dv"] >= dv - 0.01 and h["mass"] >= mass_kg]
        if ratio <= 0.90: verdict = "GO"
        elif ratio <= 1.05 or proven: verdict = "MARGINAL"
        else: verdict = "NO-GO"
        notes = []
        if incl_deg < LAT_SHAR: notes.append("low-inclination dog-leg: penalty is a heuristic")
        if apogee_km > 40000: notes.append("beyond published anchors: extrapolated")
        if fairing_envelope and diameter_m and height_m:
            if diameter_m > fairing_envelope[0] or height_m > fairing_envelope[1]:
                verdict = "NO-GO"; notes.append("does not fit fairing")
        results.append(dict(variant="PSLV-" + v, capacity_kg=round(cap), margin_pct=round((1 - ratio) * 100, 1),
                            verdict=verdict, proven_by=proven[:3], notes=notes))
    return dict(dv_required_km_s=round(dv, 3), inclination_deg=round(incl_deg, 2), options=results)

if __name__ == "__main__":
    import sys, json
    if len(sys.argv) < 3:
        print("usage: python pslv_feasibility.py MASS_KG PERIGEE_KM [APOGEE_KM] [INCL_DEG|sso] [VARIANT]"); sys.exit(1)
    m, p = float(sys.argv[1]), float(sys.argv[2])
    a = float(sys.argv[3]) if len(sys.argv) > 3 else None
    i = None if len(sys.argv) <= 4 or sys.argv[4].lower() == "sso" else float(sys.argv[4])
    v = sys.argv[5].upper() if len(sys.argv) > 5 else None
    print(json.dumps(assess(m, p, a, i, v), indent=2))
