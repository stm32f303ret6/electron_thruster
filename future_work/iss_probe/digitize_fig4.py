#!/usr/bin/env python3
"""Digitize Barjatya et al. 2009 (Rev. Sci. Instrum. 80, 041301) Fig. 4, left panel: WLP current vs sweep voltage.

How wlp_fig4_digitized.txt was made (2026-12-09):
    source: the author manuscript of the paper, M09-0412.pdf, 26 A4 pages (SHA1 5735139f2c77bf3d6b5b35bbd2451dd0f32ca9cb)
    pdftoppm -f 8 -l 8 -r 300 -png M09-0412.pdf pg8          # page 8 -> pg8-000.png, 2481 x 3508 px
    python -c "from PIL import Image; Image.open('pg8-000.png').crop((250,250,1300,1050)).save('wlp_crop.png')"
    python digitize_fig4.py wlp_crop.png wlp_fig4_digitized.txt

Axis calibration (pixels of wlp_crop.png, read from the tick marks): column 306 = 0 V, 6.75 px per volt;
row 533.6 = 0 mA, 216.6 px per mA.  Green trace = 06:58:26 UTC, black trace = 12:20:45 UTC (median,
lowest and highest dark pixel per column, because the black trace is noisy and thick).  Columns near
-20 V pick up the axis and are junk; nothing there is used.
"""
import sys

import numpy as np
from PIL import Image

a=np.asarray(Image.open(sys.argv[1]).convert('RGB')).astype(int)
R,G,B=a[...,0],a[...,1],a[...,2]
dark=(R<90)&(G<90)&(B<90); green=(G>150)&(R<120)&(B<120)
dark[105:220,180:410]=False; green[105:220,180:410]=False      # legend
dark[:,160:170]=False; dark[636:,:]=False                         # frame
V=lambda c:(c-306)/6.75; I=lambda r:(533.6-r)/216.6
out=[]
for c in range(172,850):
    g=np.where(green[95:640,c])[0]+95; k=np.where(dark[95:640,c])[0]+95
    out.append((V(c), I(np.median(g)) if g.size else np.nan, I(np.median(k)) if k.size else np.nan,
                I(k.max()) if k.size else np.nan, I(k.min()) if k.size else np.nan))
o=np.array(out); np.savetxt(sys.argv[2],o,fmt="%.4f",header="V_skin I_0658_mA I_1220_med I_1220_lo I_1220_hi")
def at(v,col,w=1.5):
    m=(abs(o[:,0]-v)<=w); return np.nanmean(o[m,col])
print(" V   06:58  12:20(med)  12:20 lo-hi")
for v in [5,8,10,11,12,13,14,15,16,17,18,20,25,30,35,40,45,50,55,60,65,70,75,79]:
    print(f"{v:3d}  {at(v,1):.3f}   {at(v,2):.3f}   {at(v,3):.3f}-{at(v,4):.3f}")
