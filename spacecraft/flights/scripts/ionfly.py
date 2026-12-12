# flights with the extra ion drag of the positive craft: A = a*phi*(n/1.627e12)^-0.65 cm2, momentum flux n m v^2 (7.1 km/s, O+)
import math,numpy as np,can_10x90_life as L,can_10x90_power as C,can_20x120_life as B,simple_model as S
from datetime import datetime,timedelta
from multiprocessing import Pool
I=L.I_MA
def thrust(phi,kn,price):                      # net thrust = beam - ion drag
    F=price*S.C_THRUST**2*I/2; V=np.clip(phi+(F/(S.C_THRUST*I))**2,S.V_FLOOR,S.V_TESTED); ok=(V>phi)&(I<=S.K_EMIT*V**1.5)
    F=np.where(ok,S.C_THRUST*I*np.sqrt(np.maximum(V-phi,0)),0); P=np.where(ok,V*I,0); D=np.where(ok,kn*phi,0); g=price*(F-D)-P; j=g.argmax(0); r=np.arange(phi.shape[1]); good=g[j,r]>0
    return np.where(good,(F-D)[j,r],0),np.where(good,P[j,r],0),np.where(good,F[j,r],0),np.where(good,phi[j,r],0)
def flight(a):
    craft,start,h,mode,x,yend=a; big=craft==20; law=B.collection() if big else C.laws()['bare']; sup=B.supply() if big else C.supply(.3,C.SUN['flat']); mass=.077 if big else .039; area=x*(4.45 if big else 86/40); fac=B.S_REF/5.64 if big else 1.
    rule=L.solar_rule(); L.f107(start); out=[]; J=0.; st=[]
    for y in range(start,yend+1):
        e=L.Env(y,fac); d0=datetime(y,1,1); lo_,hi_=1e9,0; rec=[]
        for o in e.orbits:
            F,n,Te=e.at(o,h); A=S.R_EARTH+h*1e3; km=2*A/(mass*math.sqrt(S.MU_EARTH/A))*1e-9*L.STEP/1e3
            goal=float(mode) if mode.isdigit() else rule(d0+timedelta(days=int(o[0]*L.STEP/86400)))
            want=F.sum()+(goal-h)/km; s=1. if want>=0 else -1.; kn=1.339e-6*(n/1e12)*area*1e-4*(n/1.627e12)**-.65*1e9
            if s<0: kn=-kn                     # braking: ion drag helps
            phi=S._phi(I,*S._row_law(law,n,Te,C.R)); lo,hi=.05,200.
            for _ in range(20):
                mid=math.sqrt(lo*hi); T,P,G,f=thrust(phi,kn,mid); lo,hi=(mid,hi) if P.mean()<=sup and T.sum()<=abs(want) else (lo,mid)
            T,P,G,f=thrust(phi,kn,lo); h+=km*(s*T-F).sum(); J+=G.sum()*1e-9*L.STEP; rec.append((F.mean(),(G-T).mean(),P.mean(),np.median(f))); lo_,hi_=min(lo_,h),max(hi_,h)
            if h<200: break
        r=np.mean(rec,0); out.append(f'{y}:{lo_:.0f}-{hi_:.0f} (air {r[0]:.0f} ion {r[1]:.0f} nN, P {r[2]:.0f} mW, {r[3]:.0f} V)')
        if h<200: return a,f'FALLS {d0+timedelta(days=o[1]*L.STEP/86400):%Y-%m-%d}',f'impulse {J:.1f} Ns',' '.join(out)
    return a,f'in orbit {h:.0f} km',f'impulse {J:.1f} Ns',' '.join(out)
if __name__=='__main__':
    jobs=[(c,2024,500.,'500',x,2025) for c in (20,10) for x in (0.,.5,1.,2.)]+[(c,1986,450.,'brake',x,1993) for c in (20,10) for x in (.5,1.)]
    with Pool(12) as p:
        for r in p.imap_unordered(flight,jobs,chunksize=1): print(*r,sep='\n   ',flush=True)
