"""Hourly thruster command for GMAT (CallPythonFunction), replacing the external
force (thruster_force.py), whose GMAT R2026a plugin leaks memory per call
(GMAT processes grew to ~5 GB in half an hour; 12-year runs cannot fit).

GMAT fires a FiniteBurn of constant thrust F_ref (the case's maximum
capability) for `command()` seconds at the start of each hour and coasts the
rest, so the hour's mean thrust equals the commanded capability
(pulse-width modulation; one Python call per simulated hour).

Control law as thruster_force.py: a running mean of the hourly altitude
samples (time constant TAU_H hours) below the target -> fire at the full
capability F_cap(h_mean, F10.7_81) at the case's power; otherwise coast.

Environment: PQT_TABLE, PQT_VARIANT, PQT_TARGET_KM, PQT_FREF_N, PQT_LOG, PQT_OFF, PQT_CSSI.
"""
import math
import os

import thruster_force as tf          # table, F10.7 and capability helpers (no GMAT state used)

TAU_H = 3.0
FREF = float(os.environ["PQT_FREF_N"])
_st = dict(h=None, day=None, n=0, n_on=0, hsum=0.0, F=0.0)
_log = open(os.environ["PQT_LOG"], "w", buffering=1) if os.environ.get("PQT_LOG") else None
if _log:
    _log.write("date,h_mean_km,duty,F_cap_nN,f107_81\n")


def command(t, h):
    """Burn seconds for the next hour, given the A1 ModJulian epoch and altitude [km]."""
    t, h = float(t), float(h)
    st = _st
    st["h"] = h if st["h"] is None else st["h"] + (1.0 - math.exp(-1.0 / TAU_H)) * (h - st["h"])
    on = (not tf.OFF) and st["h"] < tf.TARGET
    F = tf._fcap_N(st["h"], tf._f107(t))
    day = int(math.floor(t))
    if st["day"] is None:
        st["day"] = day
    if day != st["day"]:
        if _log and st["n"]:
            date = tf._dt.date.fromordinal(tf._J2000_ORD + int(math.floor(st["day"] + 2430000.0 - 2451544.5)))
            _log.write(f"{date},{st['hsum']/st['n']:.3f},{st['n_on']/st['n']:.4f},"
                       f"{st['F']*1e9:.2f},{tf._f107(st['day']):.1f}\n")
        st.update(day=day, n=0, n_on=0, hsum=0.0)
    st["n"] += 1
    st["n_on"] += on
    st["hsum"] += st["h"]
    st["F"] = F
    return min(3600.0, 3600.0 * F / FREF) if on else 0.0
