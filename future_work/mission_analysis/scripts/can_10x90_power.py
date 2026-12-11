#!/usr/bin/env python3
"""Can can_10x90_winged hold 450 km on its own wings?  Beam power needed vs solar supply.

Reads the two 450 km station_keeping.csv runs and flies them with the laws and
the 500 V schedule of model/simple_model.py.  Collection:

  no wings       measured RZ curve, pic_sims/collection_model/can_10x90_curve (4.4/14/40 V)
  insulated      that curve x 0.663: 3D runs at 14 V, future_work/winged_can_3d
  bare           that curve x 1.614 at 14 V, exponent 0.565 from the 14 and 40 V 3D runs

The 2024 medians float above 40 V, so those rows are extrapolated; the insulated
factor was measured only at 14 V.

Supply: 136.1 mW/cm2 x cells x sun factor x 90 % packing, minus 20 mW
housekeeping (assumed), ideal HV converter (CONV = 1; converter losses are out of scope), orbit average
(ideal battery).

  python future_work/mission_analysis/scripts/can_10x90_power.py    # ~1 min
"""
import sys
from pathlib import Path

import numpy as np

REPO = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(REPO / "model"))
import simple_model as S  # noqa: E402

R, WING_CM2, P_HK = 5e-3, 60.0, 20.0                         # m, cm2, mW
CONV = 1.0                    # HV converter efficiency: ideal (out of scope, decided 2026-12-10; was 0.80)
X_ANCHOR, BETA_A, ALPHA = 2.54, 18.618e-4, 0.6583            # can_10x90_curve fit
CHI_14V, CHI_40V = 14.0 / 0.11365, 40.0 / 0.11365
I3D = {"can": 0.7402, "insulated": 0.4909, "bare": 1.1946}   # mA at 14 V, winged_can_3d
BARE_40V = 2.155                                             # mA at 40 V, same deck
SUN = {"flat": 0.305, "rolling": 0.39}


class Measured(S.Collection):
    """The measured can, times `gain` at 14 V, with exponent `alpha_anchor` at the anchor plasma."""

    def __init__(self, base, gain=1.0, alpha_anchor=ALPHA):
        self.__dict__.update(base.__dict__)
        self.betaA = BETA_A * gain * (1.0 + CHI_14V) ** (ALPHA - alpha_anchor)
        self.f = alpha_anchor / float(base.alpha(X_ANCHOR))

    def alpha(self, x):
        return self.f * super().alpha(x)


def supply(cells, f_sun):
    return (136.1 * cells * f_sun * 0.90 * WING_CM2 - P_HK) * CONV    # mW, beam


def load(year):
    path = (REPO / "orbit_sims/validation_cases/can_10x90_winged"
            / f"450km_station_keeping_{year}/results/station_keeping.csv")
    d = np.genfromtxt(path, delimiter=",", names=True, usecols=(2, 4, 5, 7))
    return d["drag_N"] * 1e9, d["electron_density_m3"], d["electron_temperature_K"], d["latitude_deg"]


def laws():
    base = S.Collection()
    a_bare = np.log(BARE_40V / I3D["bare"]) / np.log((1.0 + CHI_40V) / (1.0 + CHI_14V))    # 0.565
    return {"no wings": Measured(base), "insulated": Measured(base, I3D["insulated"] / I3D["can"]),
            "bare": Measured(base, I3D["bare"] / I3D["can"], a_bare)}


def main():
    sup = {f"{k} {e:.0%}": supply(e, f) for e in (0.30, 0.27) for k, f in SUN.items()}
    print("supply: " + ", ".join(f"{k} {p:.0f} mW" for k, p in sup.items()))
    for year in (2024, 2019):
        F, n, Te, lat = load(year)
        print(f"\n{year}, 450 km: drag mean / max {F.mean():.1f} / {F.max():.1f} nN")
        for name, law in laws().items():
            F_lim, I_lim = S.capability(law, n, Te, R)
            T, _ = S.schedule(F, F_lim, S.orbit_segments(lat))
            op = S.fly(law, T, I_lim, n, Te, R)
            P = op["P_mW"]
            print(f"  {name:15s} P mean {P.mean():5.1f}  worst month "
                  f"{max(p.mean() for p in np.array_split(P, 12)):5.0f} mW  "
                  f"float median {np.median(op['phi_V']):3.0f} V  impulse {100*T.sum()/F.sum():.1f} %  "
                  "covered: " + ", ".join(f"{k} {100*p/P.mean():.0f} %" for k, p in sup.items()), flush=True)


if __name__ == "__main__":
    main()
