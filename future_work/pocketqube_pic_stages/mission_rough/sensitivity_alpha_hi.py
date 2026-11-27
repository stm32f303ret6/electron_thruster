#!/usr/bin/env python3
"""Sensitivity of the decisive cases to the collection exponent ABOVE the
measured range (chi > 352, i.e. floats above 40 V): alpha_hi replaces the
fitted alpha there, continuous at chi = 352.  Run: python sensitivity_alpha_hi.py"""
import numpy as np
import rough_mission as rm

CHI_M = rm.CHI_MEAS[1]


class LawHi(rm.Law):
    def __init__(self, *a, alpha_hi=None, **k):
        super().__init__(*a, **k)
        self.alpha_hi = alpha_hi

    def phi(self, Iesc_A):
        ratio = np.maximum(Iesc_A / (self.betaA * self.jth), 1e-12)
        if self.alpha_hi is None:
            chi = ratio**(1.0 / self.alpha) - 1.0
        else:
            r_m = (1.0 + CHI_M)**self.alpha
            chi = np.where(ratio <= r_m, ratio**(1.0 / self.alpha) - 1.0,
                           (1.0 + CHI_M) * (ratio / r_m)**(1.0 / self.alpha_hi) - 1.0)
        return np.maximum(chi, 0.0) * self.kTe


cal = rm.mm.Calibration()
vc = rm.REPO / "orbit_sims" / "validation_cases"
for case in ("500km_station_keeping_slender", "550km_station_keeping_slender",
             "400km_station_keeping_slender_2019"):
    n, Te, F = rm.read_case(vc / case / "results" / "station_keeping.csv", 4)
    for frac in (1.0, 2 / 3):
        out = []
        for ahi in (None, 0.4, 0.3):
            op = rm.operating_point(cal, F, LawHi("pq", n, Te, area_frac=frac, alpha_hi=ahi), None)
            P = op["P"][~op["no_solution"]]; ns = 100 * op["no_solution"].mean()
            out.append(f"alpha_hi {'fit' if ahi is None else ahi}: supply/demand {rm.SUPPLY_MW / P.mean():.2f}"
                       f" (phi median {np.nanmedian(op['phi']):.0f} V, no solution {ns:.1f} %)")
        print(f"{case.replace('_station_keeping_slender', ''):10s} skin {frac:.2f}: " + " | ".join(out))
