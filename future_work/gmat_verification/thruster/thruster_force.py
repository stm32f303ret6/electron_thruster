"""GMAT external force (libExternalForceModel_py312): the PocketQube thruster
under a power cap, added to GMAT's own gravity, drag (NRLMSISE-00) and SRP.

Control law (plan step 8, M5): an exponential running mean of the altitude
over about one orbit is compared with the target; below it the thruster fires
at its full capability at the power cap, along the air-relative velocity;
otherwise it is off.  The capability is the orbit-averaged value from
capability_table.json: F_cap(h, F10.7_81) = exp(a(h) + b(h) ln F10.7_81), with
the observed (then predicted) 81-day F10.7 of GMAT's own space-weather file.
Outside the table's altitude range it is held at its end values.

Configuration by environment variables (one GMAT process per case):
  PQT_TABLE    capability_table.json          PQT_VARIANT  pq | pq23
  PQT_TARGET_KM  target altitude              PQT_MASS     kg (0.25)
  PQT_FORCE_LOG  daily log CSV                PQT_OFF      1 = thruster disabled
  PQT_CSSI     space-weather file (default: GMAT's)
"""
import datetime as _dt
import json
import math
import os

R_E = 6378.137                      # km; the orbits are equatorial
OMEGA = 7.292115e-5                 # rad/s
TAU_S = 5700.0                      # running-mean time constant ~ one orbit
UPDATE_S = 60.0

_tab = json.load(open(os.environ["PQT_TABLE"]))
_fits = _tab["variants"][os.environ.get("PQT_VARIANT", "pq23_0.52W")]["fits"]
_H = [f["alt_km"] for f in _fits]
_A = [f["a"] for f in _fits]
_B = [f["b"] for f in _fits]
TARGET = float(os.environ["PQT_TARGET_KM"])
MASS = float(os.environ.get("PQT_MASS", "0.25"))
OFF = os.environ.get("PQT_OFF", "0") == "1"
_cssi = os.environ.get("PQT_CSSI", os.path.expanduser(
    "~/.local/share/gmat/GMAT/R2026a/data/atmosphere/earth/SpaceWeather-All-v1.2.txt"))


def _load_f107(path):
    pts = []
    for line in open(path):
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


_F107 = _load_f107(_cssi)
_J2000_ORD = _dt.date(2000, 1, 1).toordinal()


def _f107(t_a1mjd):
    days = t_a1mjd + 2430000.0 - 2451544.5          # days since 2000-01-01 00:00
    return _F107[_J2000_ORD + int(math.floor(days))]          # KeyError past the file, never a silent default


def _fcap_N(h, f107):
    if h <= _H[0]:
        a, b = _A[0], _B[0]
    elif h >= _H[-1]:
        a, b = _A[-1], _B[-1]
    else:
        i = max(k for k in range(len(_H) - 1) if _H[k] <= h)
        w = (h - _H[i]) / (_H[i + 1] - _H[i])
        a, b = _A[i] + w * (_A[i + 1] - _A[i]), _B[i] + w * (_B[i + 1] - _B[i])
    return math.exp(a + b * math.log(f107)) * 1e-9


_st = dict(h=TARGET, t=None, on=False, day=None, n=0, n_on=0, hsum=0.0, F=0.0)
_log = open(os.environ["PQT_FORCE_LOG"], "w", buffering=1) if os.environ.get("PQT_FORCE_LOG") else None
if _log:
    _log.write("date,h_mean_km,duty,F_cap_nN,f107_81\n")


def _update(t, h):
    st = _st
    if st["t"] is not None and t <= st["t"] + UPDATE_S / 86400.0:
        return
    if st["t"] is not None:
        w = 1.0 - math.exp(-(t - st["t"]) * 86400.0 / TAU_S)
        st["h"] += w * (h - st["h"])
    st["t"] = t
    st["on"] = (not OFF) and st["h"] < TARGET
    day = int(math.floor(t))
    if st["day"] is None:
        st["day"] = day
    if day != st["day"]:
        if _log and st["n"]:
            date = _dt.date.fromordinal(_J2000_ORD + int(math.floor(st["day"] + 2430000.0 - 2451544.5)))
            _log.write(f"{date},{st['hsum']/st['n']:.3f},{st['n_on']/st['n']:.4f},"
                       f"{st['F']*1e9:.2f},{_f107(st['day']):.1f}\n")
        st.update(day=day, n=0, n_on=0, hsum=0.0)
    st["n"] += 1
    st["n_on"] += st["on"]
    st["hsum"] += st["h"]
    st["F"] = _fcap_N(st["h"], _f107(t))


def GetDerivatives(s, t, d, o):
    x, y, z, vx, vy, vz = s[0], s[1], s[2], s[3], s[4], s[5]
    h = math.sqrt(x * x + y * y + z * z) - R_E
    _update(t, h)
    if not _st["on"]:
        return [0.0, 0.0, 0.0, 0.0, 0.0, 0.0]
    ax, ay, az = vx + OMEGA * y, vy - OMEGA * x, vz          # air-relative velocity, km/s
    va = math.sqrt(ax * ax + ay * ay + az * az)
    acc = _st["F"] / MASS / 1000.0                           # km/s^2
    return [0.0, 0.0, 0.0, acc * ax / va, acc * ay / va, acc * az / va]
