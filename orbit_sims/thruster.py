r"""thruster.py — power-capped thruster with altitude feedback (mission.thruster "capped").

The "cancel" mode is an ideal thruster: thrust equals drag at every instant.
This mode flies a thruster that can only deliver what its power supply allows,
and integrates the consequences (plan step 8, M5):

* capability F_cap at an orbit-average power P (thruster.power_W), for the
  body's settled collection law;
* control: a running mean of the altitude over about one orbit
  (thruster.mean_tau_s), updated every thruster.update_s of simulated time.
  Below thruster.target_altitude_km the thruster fires at F_cap along the
  air-relative velocity; otherwise it is off;
* drag acts throughout, with spacecraft.drag_model (dria_shape by default).

Capability sources (thruster.capability):
  "table"  orbit-averaged F_cap(h, F10.7_81) = exp(a(h) + b(h) ln F10.7_81),
           fitted per altitude to monthly means of the per-row capability
           along IRI orbits of 2019 and 2024
           (future_work/gmat_verification/thruster/build_capability_table.py).
           F10.7_81 is the observed (then predicted) 81-day centred value from
           Tudat's space-weather file, so any date the file covers works
           (predictions to 2041).  Key: "<collecting>_<power_W>W".
  "iri"    F_cap computed at each update from IRI n_e and Te at the vehicle,
           with the committed thrust law (model/mission_model.py) and the
           collection law in thruster.collection.  This needs IRI index
           coverage, which ends in mid-2026 in the installed iricore.

Both use as many guns as needed (no emission ceiling), as in the mission
analyses (future_work/pocketqube_pic_stages/mission_rough/).
"""

import bisect
import datetime as _dt
import json
import math
import os
from pathlib import Path

import numpy as np
from tudatpy.astro import time_representation as tr

import config as config_mod
import environment as env_mod

ORBIT_ROOT = Path(__file__).resolve().parent
OMEGA_E = 7.292115e-5
EPS0, QE, KB, ME = 8.8541878128e-12, 1.602176634e-19, 1.380649e-23, 9.1093837015e-31


# ---------------------------------------------------------------- F10.7
def load_f107_ctr81(path):
    """{date: observed 81-day centred F10.7} from a CSSI space-weather file,
    all sections; monthly predictions are interpolated to days."""
    pts = []
    with open(path) as fh:
        for line in fh:
            f = line.split()
            if len(f) >= 12 and f[0].isdigit() and len(f[0]) == 4:     # daily lines and monthly predictions
                try:
                    pts.append((_dt.date(int(f[0]), int(f[1]), int(f[2])).toordinal(), float(f[-2])))
                except ValueError:
                    pass
    pts.sort()
    day = {}
    for (d0, v0), (d1, v1) in zip(pts[:-1], pts[1:]):
        for k in range(d1 - d0):
            day[d0 + k] = v0 + (v1 - v0) * k / (d1 - d0)
    day[pts[-1][0]] = pts[-1][1]
    return day


def default_space_weather_file():
    return os.path.expanduser("~/.tudat/resource/space_weather/sw19571001.txt")


# ---------------------------------------------------------------- capability
class TableCapability:
    def __init__(self, table_file, key):
        tab = json.load(open(table_file))
        if key not in tab["variants"]:
            raise SystemExit(f"thruster table {table_file} has no variant {key!r}; "
                             f"available: {sorted(tab['variants'])}")
        fits = tab["variants"][key]["fits"]
        self.h = [f["alt_km"] for f in fits]
        self.a = [f["a"] for f in fits]
        self.b = [f["b"] for f in fits]

    def __call__(self, h_km, f107, **_):
        h = min(max(h_km, self.h[0]), self.h[-1])
        i = min(max(bisect.bisect_right(self.h, h) - 1, 0), len(self.h) - 2)
        w = (h - self.h[i]) / (self.h[i + 1] - self.h[i])
        a = self.a[i] + w * (self.a[i + 1] - self.a[i])
        b = self.b[i] + w * (self.b[i + 1] - self.b[i])
        return math.exp(a + b * math.log(f107)) * 1e-9          # N


class IriCapability:
    """F_cap at power P from local n_e, Te: max over V >= 100 V of
    c_F (P/V) sqrt(kappa (V - phi)), phi from the collection law
    I_esc = beta(x) A j_the (1+chi)^alpha(x), x = ln(r / lambda_D)."""

    def __init__(self, power_W, collection, radius_m, area_m2):
        import sys
        sys.path.insert(0, str(ORBIT_ROOT.parent / "model"))
        import mission_model as mm
        self.cal = mm.Calibration()
        self.P = power_W
        self.anchors = sorted(collection["anchors"])          # [a/lambda_D, alpha, beta]
        self.area = area_m2 * collection.get("area_fraction", 1.0)
        self.r = radius_m
        self.V = np.geomspace(100.0, 6000.0, 72)
        self.esc = np.array([float(self.cal.esc_of_V(v)) for v in self.V])

    def __call__(self, h_km, f107, n_e=None, Te=None, **_):
        lam = math.sqrt(EPS0 * KB * Te / (n_e * QE ** 2))
        x = math.log(self.r / lam)
        (x0, a0, b0), (x1, a1, b1) = [(math.log(p[0]), p[1], p[2]) for p in (self.anchors[0], self.anchors[-1])]
        w = min(max((x - x0) / (x1 - x0), 0.0), 1.0)
        alpha, beta = a0 + w * (a1 - a0), b0 + w * (b1 - b0)
        jth = QE * n_e * math.sqrt(KB * Te / (2.0 * math.pi * ME))
        I = self.P / self.V                                     # A
        ratio = np.maximum(self.esc * I / (beta * self.area * jth), 1e-12)
        phi = np.maximum(ratio ** (1.0 / alpha) - 1.0, 0.0) * (Te * KB / QE)
        dV = self.V - phi
        F = np.where(dV >= 1.0, self.cal.cF * I * 1e3 * np.sqrt(self.cal.kappa * np.maximum(dV, 1e-9)), 0.0)
        return float(F.max()) * 1e-9                            # N


def make_capability(cfg, craft):
    t = cfg.thruster
    if t.capability == "table":
        key = f"{t.collecting}_{t.power_W:g}W"
        path = Path(t.table_file)
        if not path.is_absolute():
            path = ORBIT_ROOT / path
        return TableCapability(path, key)
    if t.capability == "iri":
        return IriCapability(t.power_W, t.collection, craft.radius_m, craft.external_area_m2)
    raise SystemExit(f"thruster.capability must be 'table' or 'iri', got {t.capability!r}")


# ---------------------------------------------------------------- the acceleration
class CappedThruster:
    def __init__(self, cfg, bodies, craft):
        t = cfg.thruster
        self.bodies, self.mass = bodies, craft.mass_kg
        self.target = (t.target_altitude_km if t.target_altitude_km is not None
                       else cfg.orbit.initial_altitude_km)
        self.update_s, self.tau_s = t.update_s, t.mean_tau_s
        self.capability = make_capability(cfg, craft)
        self.iri = t.capability == "iri"
        sw = t.space_weather_file or cfg.orbit.space_weather_file
        self.f107 = load_f107_ctr81(str(config_mod.resolve_path(sw)) if sw else default_space_weather_file())
        self.h_mean = None
        self.t_last = None
        self.on = False
        self.F = 0.0

    def checkpoint_state(self):
        return dict(h_mean=self.h_mean, t_last=self.t_last, on=self.on, F=self.F)

    def restore_state(self, s):
        self.h_mean, self.t_last, self.on, self.F = s["h_mean"], s["t_last"], s["on"], s["F"]

    def _f107_at(self, dt):
        try:
            return self.f107[dt.date().toordinal()]
        except KeyError:
            raise SystemExit(f"thruster: no F10.7 for {dt.date()} in the space-weather file") from None

    def _update(self, time):
        veh = self.bodies.get("Vehicle")
        fc = veh.flight_conditions
        h = fc.altitude / 1e3
        if self.h_mean is None:
            self.h_mean = h
        else:
            self.h_mean += (1.0 - math.exp(-(time - self.t_last) / self.tau_s)) * (h - self.h_mean)
        self.t_last = time
        self.on = self.h_mean < self.target
        if self.on:
            dt = tr.date_time_from_epoch(float(time)).to_python_datetime()
            kw = {}
            if self.iri:
                ne, te, _ = env_mod.evaluate_iri([dt], np.array([math.degrees(fc.geodetic_latitude)]),
                                                 np.array([math.degrees(fc.longitude)]), np.array([h]))
                kw = dict(n_e=float(ne[0]), Te=float(te[0]))
            self.F = self.capability(self.h_mean, self._f107_at(dt), **kw)
        else:
            self.F = 0.0

    def acceleration(self, time):
        if self.t_last is None or time >= self.t_last + self.update_s:
            self._update(time)
        if self.F <= 0.0:
            return np.zeros(3)
        veh = self.bodies.get("Vehicle")
        r_rel = veh.position - self.bodies.get("Earth").position
        v_air = veh.velocity - np.cross([0.0, 0.0, OMEGA_E], r_rel)
        speed = np.linalg.norm(v_air)
        return (self.F / self.mass) * v_air / speed if speed > 0.0 else np.zeros(3)
