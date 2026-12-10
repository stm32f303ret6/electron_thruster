# Flights with ion drag, converter efficiency and a current factor (1986–1992)

Copied from the working scratchpad on 2026-12-09 so the numbers in `../../iss_probe/REPORT.md` can be rerun.
Exploratory scripts, not a registered stage. They reuse `../../mission_analysis/scripts/` (absolute
path in `d30.py`, line 6) and exec `../../mission_analysis/results/can_20x120_w60/ionfly.py`.

- `d30.py`: any D × L can with wings: sheath-area collection law, power supply, mass.
- `ion30.py`: one flight from 1986 to 1992 with extra ion drag `x` × the shortcut ion-drag area (scaled by
  the sheath silhouette from the Ø20 can), 450 km, or 500 km when the 81-day F10.7 > 80.
- `ion_cur.py`: adds the converter efficiency `conv` and a factor `f` on the collected current.
  Job = (can (D, wing, L) in cm, guns, x, conv, f).
- `ion_low.py`: the low-current cases of the report (f = 0.5–0.85).

Run with the orbit environment: `/home/rsc/miniforge3/envs/tudat-sk/bin/python ion_low.py`.
Output per job: "in orbit" or "FALLS <date>", then the lowest altitude per year from 1989.
