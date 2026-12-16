"""Streamlit front end for the PSLV feasibility model.

Run locally:  streamlit run streamlit_app.py
"""
import streamlit as st
import pandas as pd

import pslv_feasibility as f

st.set_page_config(page_title="PSLV feasibility calculator", layout="centered")
st.title("Will it fly on PSLV?")
st.caption(
    "Capacity curves fitted to ISRO's published figures and checked against 46 past PSLV flights. "
    "A screening tool, not a launch contract."
)

PRESETS = {
    "Custom": None,
    "SSO 500 km": dict(per=500, apo=500, sso=True, inc=None),
    "SSO 750 km": dict(per=750, apo=750, sso=True, inc=None),
    "LEO 550 km, 37°": dict(per=550, apo=550, sso=False, inc=37.0),
    "Near-equatorial 600 km, 6°": dict(per=600, apo=600, sso=False, inc=6.0),
    "Sub-GTO 284 × 20,650 km": dict(per=284, apo=20650, sso=False, inc=19.2),
    "HEO 600 × 60,000 km, 59°": dict(per=600, apo=60000, sso=False, inc=59.0),
}
preset = PRESETS[st.selectbox("Preset orbit", list(PRESETS))]

mass = st.number_input("Total mass on the flight (kg)", min_value=1.0, value=1500.0, step=10.0,
                       help="For a rideshare, include every satellite on the flight.")
c1, c2 = st.columns(2)
per = c1.number_input("Perigee altitude (km)", min_value=150.0,
                      value=float(preset["per"]) if preset else 500.0, step=10.0)
apo = c2.number_input("Apogee altitude (km)", min_value=150.0,
                      value=float(preset["apo"]) if preset else 500.0, step=10.0)
sso = st.checkbox("Sun-synchronous (set inclination for me)", value=preset["sso"] if preset else True)
inc = None
if not sso:
    inc = st.number_input("Inclination (°)", min_value=0.0, max_value=180.0,
                          value=float(preset["inc"]) if preset and preset["inc"] is not None else 45.0, step=0.5)

apo = max(apo, per)
res = f.assess(mass, per, apo, inc)

m1, m2, m3 = st.columns(3)
m1.metric("Inclination", f"{res['inclination_deg']:.1f}°")
m2.metric("Velocity needed", f"{res['dv_required_km_s']:.2f} km/s")
best = next((o for o in res["options"] if o["verdict"] == "GO"), None) or \
       next((o for o in res["options"] if o["verdict"] == "MARGINAL"), None)
m3.metric("Smallest variant that works", best["variant"] if best else "None")

ICON = {"GO": "🟢 Go", "MARGINAL": "🟡 Marginal", "NO-GO": "🔴 No-go"}
df = pd.DataFrame([{
    "Variant": o["variant"],
    "Capacity (kg)": o["capacity_kg"],
    "Margin": f"{o['margin_pct']:+.1f}%",
    "Verdict": ICON[o["verdict"]],
    "Proven by": ", ".join(o["proven_by"]) or "—",
} for o in res["options"]])
st.dataframe(df, hide_index=True, use_container_width=True)

chart = pd.DataFrame({"Capacity (kg)": [o["capacity_kg"] for o in res["options"]]},
                     index=[o["variant"] for o in res["options"]])
st.bar_chart(chart, horizontal=True)
st.caption(f"Your mass: {mass:,.0f} kg. Go < 90% of capacity; Marginal 90–105% or proven by a past flight; No-go > 105%.")

notes = sorted({n for o in res["options"] for n in o["notes"]})
for n in notes:
    st.info(n)

with st.expander("How it works and what it doesn't check"):
    st.markdown(
        "- The orbit is turned into the velocity the rocket must supply from Sriharikota: energy to reach it, "
        "minus Earth's spin, plus a penalty below 13.7° inclination.\n"
        "- Capacity falls exponentially with that velocity; sun-synchronous orbits use their own curve.\n"
        "- Not checked: fairing size, loads, adapter mass, range safety. DL and QL rest on one published figure each.\n"
        "- PSLV-C61 (May 2025) and C62 (Jan 2026) both failed at the third stage; whether PSLV is flying again is a separate question."
    )
