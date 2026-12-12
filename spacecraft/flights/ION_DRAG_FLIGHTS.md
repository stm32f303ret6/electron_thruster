# Flights with ion drag and a current factor (Ø D × L winged cans)

Exploratory scripts, not a registered stage. They rerun the flight numbers of the ISS probe report
(`../collection/iss_probe/REPORT.md`, appendix A) and of the flow-and-field can runs (`../collection/wings_flow_field/README.md`).

| Script in `scripts/` | What it does |
|---|---|
| `d30.py` | any D × L can with wings: sheath-area collection law, power supply, mass |
| `ionfly.py` | the flight with extra ion drag, for the Ø20 × 120 and Ø10 × 90 mm cans |
| `ion30.py` | the same flight for any can, 1986 to 1992: ion drag `x` scaled by the sheath silhouette from the Ø20 can; 450 km, or 500 km when the 81-day F10.7 > 80 |
| `ion_cur.py` | adds the converter efficiency `conv` and a factor `f` on the collected current; job = (can (D, wing, L) in cm, guns, x, conv, f) |
| `ion_low.py` | the low-current cases of the report (f = 0.5 to 0.85) |
| `fly_ideal.py` | 1986 to 2025 with an ideal converter; job = (current factor f, ion drag x) |

- **Converter:** ideal since 2026-12-10 (`CONV = 1` in `can_10x90_power.py`). The 0.7 and 0.8 jobs in `ion_cur.py`
  and `ion_low.py` are kept as the record of the earlier runs.
- **Ion drag:** drag area = x × 4.45 cm² per volt for the Ø20 can. The 4.45 is the winged can's drag area from a ray
  trace through no-flow 3D potential maps, which are not in the repository.
  - x = 0.69 comes from the 3D run at 14 V. There the 4.45 cancels: the run measures the product.
  - x = 0.36 is the 2D drag area over the 2D ray trace (38 of 105 cm² at 40 V; the committed 2D run gives 34 cm²).
    This estimate does depend on the 4.45.
- **Run** from the repository root, in the orbit environment (`tudat-sk`), for example
  `python spacecraft/flights/scripts/fly_ideal.py`. They need the 1986–2025 orbit runs of
  `scripts/solar_cycle_runs.py`.
- **Output** per job: "in orbit" or "FALLS <date>", then the lowest altitude per year.
