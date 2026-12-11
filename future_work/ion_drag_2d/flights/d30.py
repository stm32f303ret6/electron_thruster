"""Ø D x L winged can: sheath-area estimate of collection, then power or flight with the repo's method.
Collected area at each bias = surface of the convex hull of can+wings grown by s (Steiner formula).
s is solved from the 3D runs of D10x90 and D20x120. low: s of D20. high: s keeps growing with size as D10->D20."""
import argparse, math, sys
from datetime import datetime, timedelta
sys.path.insert(0, "/home/rsc/Desktop/repos/warpequisd/electron_thruster_3/future_work/mission_analysis/scripts")
import numpy as np
import can_10x90_life as L, can_10x90_power as C, can_20x120_life as B, simple_model as S

J = 1.47e-3  # mA/cm2 at the anchor plasma (cancels out between bodies to first order)
def hull(D, W, Lc):   # cm: p, a
    r, w = D/2, D/2 + W
    t, th = math.sqrt(w*w - r*r), math.asin(r/w)
    return 4*(t + r*th), 2*(r*t + r*r*th)
def area(D, W, Lc, s):
    p, a = hull(D, W, Lc)
    return p*Lc + 2*a + 2*s*(math.pi*Lc + math.pi*p/2) + 4*math.pi*s*s
def solve(D, W, Lc, I):
    lo, hi = 0., 50.
    for _ in range(60):
        m = (lo+hi)/2
        lo, hi = (m, hi) if J*area(D, W, Lc, m) < I else (lo, m)
    return lo
D10, D20 = (1., 3.333, 9.), (2., 6., 12.)
s10 = {14: solve(*D10, 1.1946), 40: solve(*D10, 2.155)}
s20 = {v: solve(*D20, i) for v, i in B.I3D.items()}
size = lambda b: math.sqrt(area(*b, 0))
def current(b, guess):
    out = {}
    for v in (14, 40, 80):
        g = math.log(s20[min(v,40)]/s10[min(v,40)])/math.log(size(D20)/size(D10))
        out[v] = J*area(*b, s20[v]*((size(b)/size(D20))**g if guess == "high" else 1.0))
    return out
def law(b, guess, f=1.0):
    I = current(b, guess)
    al = math.log(I[80]/I[14])/math.log((1+B.CHI_80V)/(1+C.CHI_14V))
    return C.Measured(S.Collection(), f*I[14]*B.CAN_RZ/B.CAN_3D/0.6542, al)
def sref(b):
    D, W, Lc = b
    return math.pi*D*D/4 + 2*W*0.045 + B.FRICTION*(math.pi*D*Lc + 4*W*Lc)
def supply(b, conv=None):          # conv None: the mission model's C.CONV (ideal)
    return (136.1*0.30*C.SUN["flat"]*0.90*2*b[1]*b[2] - C.P_HK)*(C.CONV if conv is None else conv)
def mass(b):
    return 0.055*(b[0]**2*b[2])/(4*12) + 0.15e-3*2*b[1]*b[2]
def power(b, guess, year, h, env=None):
    env = env or L.Env(year, sref(b)/B.S_REF_10X90)
    F, n, Te = (np.concatenate(x) for x in zip(*(env.at(o, h) for o in env.orbits)))
    la = law(b, guess); first = env.orbits[0][0]
    Fl, Il = S.capability(la, n, Te, C.R)
    T, _ = S.schedule(F, Fl, [(x-first, y-first) for x, y in env.orbits])
    op = S.fly(la, T, Il, n, Te, C.R)
    return F.mean(), op["P_mW"].mean(), 100*T.sum()/F.sum(), np.median(op["I_mA"]), np.percentile(op["I_mA"],99), np.median(op["phi_V"])
if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("cmd"); p.add_argument("--D", type=float); p.add_argument("--W", type=float); p.add_argument("--L", type=float)
    p.add_argument("--guess", default="low"); p.add_argument("--guns", type=int, default=1)
    p.add_argument("--conv", type=float, default=None); p.add_argument("--high", type=float, default=500.)
    p.add_argument("--last", type=int, default=1992); p.add_argument("--year", type=int, default=1986)
    p.add_argument("--current", type=float, default=1.0); p.add_argument("--power", type=float, default=1.0)
    a = p.parse_args(); b = (a.D, a.W, a.L)
    S.K_EMIT *= a.guns
    if a.guns > 1:
        L.I_MA = np.geomspace(3e-3, 11.0*a.guns, 190)[:, None]
        S.I_GRID_MA = np.geomspace(1e-3, 11.0*a.guns, 3000)
    tag = f"D{a.D*10:.0f}x{a.L*10:.0f} W{a.W*10:.0f} {a.guess} g{a.guns}"
    if a.cmd == "info":
        print("s10", s10, "s20", s20); 
        print(tag, "S_ref %.1f cm2, mass %.0f g, supply %.0f mW, can %.0f cm3" % (sref(b), mass(b)*1e3, supply(b), math.pi/4*a.D**2*a.L), {k: round(v,2) for k,v in current(b, a.guess).items()})
    elif a.cmd == "power":
        for y in (2024, 1989):
            F, P, imp, I, I99, phi = power(b, a.guess, y, a.high)
            print(f"{tag} conv{a.conv} {y} {a.high:.0f}km: S {sref(b):.1f} drag {F:.0f} nN need {P:.0f} have {supply(b,a.conv):.0f} ratio {supply(b,a.conv)/P:.2f} impulse {imp:.1f}% I med/99 {I:.1f}/{I99:.1f} phi {phi:.0f}", flush=True)
    else:
        h, rule, la = 450., L.solar_rule(), law(b, a.guess, a.current); L.f107(1986); out = []
        for y in range(a.year, a.last+1):
            d0 = datetime(y, 1, 1)
            top = lambda day: a.high if rule(d0+timedelta(days=int(day))) == 500. else 450.
            t = L.fly(L.Env(y, sref(b)/B.S_REF_10X90), la, a.power*supply(b, a.conv), mass(b), h, top=top, brake=True)
            h = t[-1, 1]; out.append(f"{y}:{t[:,1].min():.0f}/{h:.0f}")
            if h < 200: out.append(f"FALLS {d0+timedelta(days=float(t[-1,0])):%Y-%m}"); break
        print(tag, f"conv{a.conv} high{a.high:.0f} cur{a.current} pow{a.power} m{mass(b)*1e3:.0f}g lowest/last", " ".join(out), flush=True)
