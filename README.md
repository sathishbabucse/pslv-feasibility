# PSLV feasibility

Can a satellite be launched on ISRO's Polar Satellite Launch Vehicle (PSLV)?
This repo has a launch-history dataset, a capacity model fitted to published figures, and two front ends.

**Live calculator:** https://sathishbabucse.github.io/pslv-feasibility/ (once GitHub Pages is on)

![Capacity curves vs past flights](pslv_capacity_curves.png)

## What's here

| File | What it is |
|---|---|
| `index.html` | Self-contained web calculator (served by GitHub Pages) |
| `streamlit_app.py` | The same calculator as a Streamlit app |
| `pslv_feasibility.py` | The model, usable as a library or from the command line |
| `pslv_launches.csv` | All 64 PSLV flights (D1, 1993 to C62, Jan 2026) with mass, orbit, outcome and sources |
| `data/PSLV_launch_history.xlsx` | Same data plus variant capacity reference and column notes |

## Use the model

```bash
python pslv_feasibility.py 1500 500 500 sso      # 1,500 kg to 500 km sun-synchronous
python pslv_feasibility.py 1400 284 20650 19.2   # sub-GTO
```

```python
import pslv_feasibility as f
f.assess(mass_kg=1500, perigee_km=500)            # SSO when incl_deg is omitted
```

## Run the Streamlit app

```bash
pip install -r requirements.txt
streamlit run streamlit_app.py
```

## How it works

1. The target orbit becomes one number: the velocity PSLV must supply from Sriharikota
   (orbital energy from the surface, minus Earth-rotation help, plus a plane-change penalty below 13.7° inclination).
2. Capacity = K × exp(−Δv / C). C ≈ 2.04 km/s is fitted from PSLV-XL's published LEO and sub-GTO figures;
   K is fitted per variant from ISRO's published capacities. Sun-synchronous orbits have their own curve.
3. Verdict: **GO** under 90% of capacity, **MARGINAL** 90–105% (or a past flight already did it), **NO-GO** above 105%.

Backtest: the heaviest successful flights sit at 97–105% of predicted capacity.

## Limits

- No fairing-size, loads, adapter or range-safety checks.
- PSLV-DL and PSLV-QL each rest on one published capacity figure.
- Low-inclination (< 13.7°) penalty is a heuristic.
- Total payload mass is missing for 9 flights and orbit for 5; see `notes` and source columns in the CSV.
- PSLV-C61 (May 2025) and C62 (Jan 2026) both failed at the third stage.

Data compiled 16 Dec 2026 from ISRO mission pages and brochures, Wikipedia, NASA NSSDC and news coverage. Not affiliated with ISRO.
