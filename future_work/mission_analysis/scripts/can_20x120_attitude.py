#!/usr/bin/env python3
"""Ø20 x 120 mm winged can: turning with several emitters, and coming down on purpose.

Body axes: z along the can (velocity in normal flight), x along the wings (orbit normal,
also the magnetic field near the equator), y up.  Pitch is the turn about x.

  torque    torques the emitters can make, against the ones that disturb the craft,
            and how long the turns take: pitch 90 deg (wings broadside), yaw 180 deg (to
            brake; a pitch of 180 deg would leave the cells facing the Earth)
  deorbit   time from 500 km to 200 km, edge-on / tumbling / wings broadside, with and
            without braking thrust; same orbit data and method as can_20x120_life.py
  passive   the same for a dead craft stuck edge-on, one flight per start year

Drag of a tilted craft: free-molecular flat facets (sigma_n 1, sigma_t 0.9, wall 300 K, air
1000 K, oxygen), no shadowing between can and wings.

  python future_work/mission_analysis/scripts/can_20x120_attitude.py torque
  python future_work/mission_analysis/scripts/can_20x120_attitude.py deorbit 2024     # minutes
  python future_work/mission_analysis/scripts/can_20x120_attitude.py passive 2005 2007
"""
import math
import sys
from datetime import datetime, timedelta

import numpy as np

import can_10x90_life as L
import can_10x90_power as C
import can_20x120_life as B
import simple_model as S

R_CAN, LEN, SPAN, WING = 0.010, 0.120, 0.060, B.WING_CM2 * 1e-4     # m; SPAN = one wing; m2
M_WING = B.MASS - B.MASS_CAN
A500 = S.R_EARTH + 500e3
N_ORB = math.sqrt(S.MU_EARTH / A500**3)
SPEED_RATIO = math.sqrt(S.MU_EARTH / A500) / math.sqrt(2 * S.KB * 1000.0 / (16 * 1.66054e-27))
B_FIELD = 30e-6                                                     # T
ARM_CAP, ARM_SIDE = 0.007, 0.055                                    # m, emitter lever arms
OFFSET = 0.005                                                      # m, centre of mass ahead of centre (assumed)


def inertia():
    """(pitch x, yaw y, roll z) kg m2: uniform solid can, thin flat wings."""
    can_t, can_z = B.MASS_CAN * (3 * R_CAN**2 + LEN**2) / 12, B.MASS_CAN * R_CAN**2 / 2
    chord, span = M_WING * LEN**2 / 12, M_WING * ((R_CAN + SPAN / 2) ** 2 + SPAN**2 / 12)
    return can_t + chord, can_t + chord + span, can_z + span


def facets():
    """Centres, outward normals, areas (m, m2)."""
    c, n, a = [], [], []
    for s in (1, -1):
        c += [(0, 0, s * LEN / 2), (0, 0, 0)]
        n += [(0, 0, s), (0, s, 0)]
        a += [math.pi * R_CAN**2, WING]
    for t in (np.arange(72) + 0.5) * 2 * math.pi / 72:
        c.append((R_CAN * math.cos(t), R_CAN * math.sin(t), 0))
        n.append((math.cos(t), math.sin(t), 0))
        a.append(2 * math.pi * R_CAN * LEN / 72)
    # leading, trailing edge of the wings (the tips cancel the wing root, as in spacecraft.py)
    for s in (1, -1):
        c.append((0, 0, s * LEN / 2)), n.append((0, 0, s)), a.append(2 * SPAN * 0.45e-3)
    return tuple(np.array(v, float) for v in (c, n, a))


CEN, NOR, AREA = facets()
ERF = np.vectorize(math.erf)


def aero(u):
    """Force/q and torque/q about the centre of mass, for motion along the unit vector u (body axes)."""
    s, g = SPEED_RATIO, NOR @ u
    gs, e = g * s, np.exp(-(g * s) ** 2)
    er, tw = 1 + ERF(gs), math.sqrt(300.0 / 1000.0)
    cp = ((gs / math.sqrt(math.pi) + tw / 2) * e + ((0.5 + gs**2) + tw / 2 * math.sqrt(math.pi) * gs) * er) / s**2
    ct = 0.9 / (s * math.sqrt(math.pi)) * (e + math.sqrt(math.pi) * gs * er)
    tang = u - g[:, None] * NOR                                     # length = cos of the grazing angle
    f = -(cp[:, None] * NOR + ct[:, None] * tang) * AREA[:, None]
    return f.sum(0), np.cross(CEN - [0, 0, OFFSET], f).sum(0)


def pitch_dir(deg):
    """Velocity in body axes after a nose-up pitch (torque about -x raises the nose)."""
    t = math.radians(deg)
    return np.array([0.0, -math.sin(t), math.cos(t)])


def drag_area(u):
    """Cd x area along the motion, m2."""
    return -aero(u)[0] @ u


def drag_factors():
    """Drag / edge-on drag: wings broadside, and averaged over all directions (tumbling)."""
    k = np.arange(4000) + 0.5
    z, az = 1 - 2 * k / 4000, k * math.pi * (1 + 5**0.5)
    w = np.sqrt(1 - z**2)
    mean = np.mean([drag_area(np.array(v)) for v in zip(w * np.cos(az), w * np.sin(az), z)])
    edge = drag_area(pitch_dir(0))
    return drag_area(pitch_dir(90)) / edge, mean / edge


def sun_broadside():
    """Orbit-average sunlight on cells facing along the velocity / facing zenith (Sun 0 to 23 deg off plane)."""
    u = (np.arange(20000) + 0.5) * 2 * math.pi / 20000
    k, out = S.R_EARTH / A500, []
    for b in np.radians((0, 8, 16, 23)):
        sr, sv = math.cos(b) * np.cos(u), math.cos(b) * np.sin(u)
        lit = ~((sr < 0) & (1 - sr**2 < k * k))
        out.append((np.maximum(sv, 0) * lit).mean() / (np.maximum(sr, 0) * lit).mean())
    return float(np.mean(out))


def turn(target, limit, q):
    """Seconds to pitch from 0 to `target` deg and stay within 5 deg (PD law, torque limit N m); None if never."""
    Ix, Iy, Iz = inertia()
    grid = np.arange(-90, 361.0)
    table = np.array([-q * aero(pitch_dir(d))[1][0] for d in grid])       # nose-up torque
    th, om, t, dt, inside = 0.0, 0.0, 0.0, 2.0, None
    goal, w = math.radians(target), 0.006
    while t < 6 * 3600:
        err = goal - th
        rate = math.copysign(min(w * abs(err) / 2, math.sqrt(limit / Ix * abs(err))), err)
        free = 1.5 * N_ORB**2 * (Iy - Iz) * math.sin(2 * th) + np.interp(math.degrees(th), grid, table)
        tau = np.clip(2 * w * Ix * (rate - om) - free, -limit, limit)
        om += (free + tau) / Ix * dt
        th += om * dt
        t += dt
        inside = (inside or t) if abs(goal - th) < math.radians(5) else None
        if inside and t - inside > 1800:
            return inside
        if abs(th) > 2 * math.pi:
            return None
    return None


def torque():
    Ix, Iy, Iz = inertia()
    print(f"inertia pitch / yaw / roll: {Ix*1e5:.1f} / {Iy*1e5:.1f} / {Iz*1e5:.1f} e-5 kg m2")
    edge = drag_area(pitch_dir(0))
    print(f"edge-on Cd x area {edge*1e4:.1f} cm2 (life script: {2.2*B.S_REF:.1f}); "
          "drag factor broadside {:.1f}, tumbling {:.1f}".format(*drag_factors()) + f"; sunlight broadside {sun_broadside():.2f}")
    envs = {}
    for year in (2024, 2019):
        env = L.Env(year, B.S_REF / B.S_REF_10X90)
        F, n, Te = (np.concatenate(x) for x in zip(*(env.at(o, 500.0) for o in env.orbits)))
        q = F.mean() * 1e-9 / (2.2 * B.S_REF * 1e-4)
        envs[year] = q
        print(f"\n{year}, 500 km: drag {F.mean():.0f} nN, q = {q:.2e} Pa.  Pitch torques, nN m:")
        print(f"  gravity gradient, largest (45 deg) {1.5*N_ORB**2*(Iy-Iz)*1e9:.2f}")
        for d in (3, 10, 45, 90):
            f, t = aero(pitch_dir(d))
            print(f"  air, {d:2d} deg off, mass {OFFSET*1e3:.0f} mm ahead: {-t[0]*q*1e9:+.2f}   (drag x{-f @ pitch_dir(d)/edge:.2f})")
        law, some = B.collection(), slice(None, None, 7)
        base = S.operating_point(law, np.full(n[some].shape, max(F.mean(), 1.0)), n[some], Te[some], C.R, 500.0)["P_mW"]
        for f in (10, 20, 50, 100):
            P = S.operating_point(law, np.full(n[some].shape, float(f)), n[some], Te[some], C.R, 500.0)["P_mW"]
            Q = S.operating_point(law, np.full(n[some].shape, F.mean() + f), n[some], Te[some], C.R, 500.0)["P_mW"]
            print(f"  emitter {f:3d} nN: {np.nanmedian(P):4.0f} mW alone, {np.nanmedian(Q - base):4.0f} mW on top of the thrust "
                  f"(median); torque on the side {f*ARM_SIDE:.2f}, on the cap {f*ARM_CAP:.2f}")
    print(f"\nsunlight on the wings, {OFFSET*1e3:.0f} mm arm: {1361/2.998e8*1.3*WING*OFFSET*1e9:.2f} nN m")
    print(f"3 mA flowing down the can in {B_FIELD*1e6:.0f} uT: {3e-3*B_FIELD*LEN**2/12*1e9:.2f} nN m")
    print(f"stray magnetic moment, per mA m2 (yaw and roll): {1e-3*B_FIELD*1e9:.0f} nN m")
    for year, q in envs.items():
        for name, lim in (("cap, 100 nN", 100e-9 * ARM_CAP), ("side, 20 nN", 20e-9 * ARM_SIDE),
                          ("side, 100 nN", 100e-9 * ARM_SIDE), ("side, 200 nN", 200e-9 * ARM_SIDE)):
            t = turn(90, lim, q)
            print(f"{year} pitch 90 deg, {name} ({lim*1e9:.1f} nN m): " + (f"{t/60:.0f} min" if t else "not held"))
    # yaw keeps the wings edge-on, so there is almost no air torque: full torque, then full brake
    for name, lim in (("left / right cap emitters, 100 nN", 100e-9 * ARM_CAP), ("coil, 1 mA m2", 1e-3 * B_FIELD)):
        print(f"yaw 180 deg, {name} ({lim*1e9:.1f} nN m): {2*math.sqrt(math.pi*Iy/lim)/60:.0f} min")


def passive(first, last):
    L.f107(first)
    for year in range(first, last + 1):
        h = 500.0
        for y in range(year, 2026):
            t = L.fly(L.Env(y, B.S_REF / B.S_REF_10X90), None, 0.0, B.MASS, h)
            h = t[-1, 1]
            if h < 200:
                break
        print(f"{year}: " + (f"200 km after {y - year + t[-1, 0] / 365.25:.1f} yr" if h < 200 else f"still at {h:.0f} km"), flush=True)


def deorbit(year, only=None):
    broad, tumble = drag_factors()
    full = B.supply()
    side = (full / C.CONV + C.P_HK) * sun_broadside() * C.CONV - C.P_HK * C.CONV
    cases = {"edge-on, off": (1, 0), "edge-on, braking": (1, full), "tumbling, off": (tumble, 0),
             "broadside, off": (broad, 0), "broadside, braking": (broad, side)}
    law = B.collection()
    L.f107(year)
    for name, (k, P) in cases.items():
        if only and only != name:
            continue
        h, when, marks = 500.0, None, {}
        for y in range(year, 2026):
            t = L.fly(L.Env(y, k * B.S_REF / B.S_REF_10X90), law, P, B.MASS, h, top=0.0, brake=True)
            for level in (450, 400, 300):
                if level not in marks and t[-1, 1] < level:
                    marks[level] = datetime(y, 1, 1) + timedelta(days=float(t[t[:, 1] < level][0, 0]))
            h, when = t[-1, 1], datetime(y, 1, 1) + timedelta(days=float(t[-1, 0]))
            if h < 200:
                break
        days = (when - datetime(year, 1, 1)).days
        print(f"{year} {name:19s} (drag x{k:.1f}, {P:4.0f} mW): " + (f"200 km on {when:%Y-%m-%d}, {days} days" if h < 200
              else f"still at {h:.0f} km on {when:%Y-%m-%d}") + "; below " + ", ".join(
              f"{l}: {(d - datetime(year, 1, 1)).days} d" for l, d in marks.items()), flush=True)


if __name__ == "__main__":
    if sys.argv[1:2] == ["torque"]:
        torque()
    elif sys.argv[1:2] == ["deorbit"]:
        deorbit(int(sys.argv[2]), *sys.argv[3:])
    elif sys.argv[1:2] == ["passive"]:
        passive(*map(int, sys.argv[2:4]))
    else:
        sys.exit(__doc__)
