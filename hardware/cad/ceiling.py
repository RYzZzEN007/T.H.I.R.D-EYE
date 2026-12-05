# T.H.I.R.D. Eye - ceiling unit (A1 shell, A2 lid).
# Unchanged since rev E. The demo box, door and nameplate are in revf.py.
# Run both to regenerate the full five part set into ./stl

import cadquery as cq
from cadquery import exporters
import math, os, sys
HERE=os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0,HERE)
from tilogo import ti_outlines
OUT=os.path.join(HERE,"stl"); os.makedirs(OUT,exist_ok=True)

def box(x0,x1,y0,y1,z0,z1):
    return (cq.Workplane("XY",origin=(0,0,z0)).moveTo((x0+x1)/2,(y0+y1)/2)
            .rect(x1-x0,y1-y0).extrude(z1-z0))

def ti_solid(h, thick, x, y, z):
    """the ti mark as a solid, h mm tall, sitting on plane z"""
    polys,_,_ = ti_outlines(h)
    s=None
    for p in polys:
        w = cq.Workplane("XY",origin=(x,y,z)).polyline([(a,b) for a,b in p]).close().extrude(thick)
        s = w if s is None else s.union(w)
    return s

NAMES=[("Dhruv Choudhary","102319057"),("Krish Khajuria","102317023"),
       ("Vinayak Bhat","102317293"),("Keshav Kundra","102317027")]

# ============================================================ A1 ceiling shell
# prints FLOOR DOWN. face on the bed, open side up. zero support.
PI_BW,PI_BL,PI_H = 98.0, 68.0, 31.0
JUMP             = 15.0
PB_BW,PB_BL      = 111.0, 72.0
SEN_BW,SEN_BL    = 30.0, 25.0
WALL,FACE,RIB,RAD = 2.0, 2.2, 2.0, 9.0
DEPTH = PI_H + JUMP
BAND  = 30.0
ENG   = 0.7                      # engrave depth
IX = PB_BW + 2*RIB + 5
IY = PI_BL + BAND + PB_BL + 2*RIB + 4
OX,OY = IX+2*WALL, IY+2*WALL
H  = FACE + DEPTH
pi_y   = -IY/2 + 2 + PI_BL/2
band_y = -IY/2 + 2 + PI_BL + RIB + BAND/2
pb_y   =  IY/2 - 2 - PB_BL/2
print(f"A1 {OX:.0f} x {OY:.0f} x {H:.0f}")

s = cq.Workplane("XY").rect(OX,OY).extrude(H).edges("|Z").fillet(RAD)
s = s.cut(cq.Workplane("XY",origin=(0,0,FACE)).rect(IX,IY).extrude(DEPTH).edges("|Z").fillet(RAD-WALL))
c1 = -IY/2+2+PI_BL
c2 =  IY/2-2-PB_BL-RIB
s = s.union(box(-IX/2,IX/2,c1,c1+RIB,FACE,H))
s = s.union(box(-IX/2,IX/2,c2,c2+RIB,FACE,H))
for sx in (-1,1):
    s = s.union(box(sx*PI_BW/2,sx*(PI_BW/2+RIB),-IY/2,c1,FACE,H))
    s = s.union(box(sx*PB_BW/2,sx*(PB_BW/2+RIB),c2+RIB,IY/2,FACE,H))
# wire notches, open at the top of each rib
for cy in (c1,c2):
    s = s.cut(box(-14,14,cy-1,cy+RIB+1,H-20,H))
for sx in (-1,1):
    for wy in (pi_y-20,pi_y+20,pb_y-20,pb_y+20):
        s = s.cut(box(sx*(PI_BW/2-1),sx*(PB_BW/2+RIB+1),wy-8,wy+8,H-20,H))
# sensor: flush aperture, board sits in a pocket of 4 ribs. no bulge.
s = s.cut(cq.Workplane("XY",origin=(0,band_y,0)).circle(6.5).extrude(FACE))
for sx in (-1,1):
    s = s.union(box(sx*SEN_BW/2,sx*(SEN_BW/2+2),band_y-SEN_BL/2-2,band_y+SEN_BL/2+2,FACE,FACE+9))
    s = s.union(box(-SEN_BW/2-2,SEN_BW/2+2,band_y+sx*SEN_BL/2,band_y+sx*(SEN_BL/2+2),FACE,FACE+9))
# zip tie post
s = s.union(cq.Workplane("XY",origin=(0,pb_y+PB_BL/2-11,FACE)).circle(5.0).extrude(DEPTH-16))
s = s.cut(cq.Workplane("YZ",origin=(-9,pb_y+PB_BL/2-11,H-22)).circle(2.2).extrude(18))
# lid bosses
BPX,BPY = IX/2-6.5, IY/2-6.5
for sx in (-1,1):
    for sy in (-1,1):
        s = s.union(cq.Workplane("XY",origin=(sx*BPX,sy*BPY,FACE)).circle(4.3).extrude(DEPTH))
        s = s.cut(cq.Workplane("XY",origin=(sx*BPX,sy*BPY,H-20)).circle(1.35).extrude(20))
# one louvre set per side at the pi bay, high up. nothing through the face.
for sx in (-1,1):
    for k in (-1,0,1):
        s = s.cut(box(sx*(OX/2-4),sx*(OX/2+4), pi_y+k*17-8, pi_y+k*17+8, H-13, H-6))
s = s.cut(box(-8,8,OY/2-4,OY/2+4,H-14,H-4))
# ENGRAVED branding, reads from below, fill with a marker
def eng(t,sz,x,y,b=True):
    return (cq.Workplane("XY",origin=(x,y,0))
            .text(t,sz,ENG,kind="bold" if b else "regular",halign="center",valign="center"))
for t,sz,x,y,b in [("T.H.I.R.D. EYE",14.0,0,66,True),
                   ("CPG 69",9.0,0,48,True),
                   ("THERMAL HAZARD IDENTIFICATION",5.0,0,-56,False),
                   ("& RESPONSE DEVICE",5.0,0,-66,False)]:
    s = s.cut(eng(t,sz,x,y,b))
s = s.cut(ti_solid(22.0, ENG, 0, 10, 0))
exporters.export(s,f"{OUT}/A1_ceiling_shell.stl",tolerance=0.05); print("A1 ok")

# ============================================================ A2 ceiling lid
LT = 5.0
lid = cq.Workplane("XY").rect(OX,OY).extrude(LT).edges("|Z").fillet(RAD)
lid = lid.union(cq.Workplane("XY",origin=(0,0,LT)).rect(IX-0.5,IY-0.5).extrude(3.0)
                .edges("|Z").fillet(RAD-WALL))
lid = lid.cut(cq.Workplane("XY",origin=(0,0,LT)).rect(IX-0.5-4.0,IY-0.5-4.0).extrude(3.0)
              .edges("|Z").fillet(3))
lid = lid.cut(box(-34,34,pi_y-22,pi_y+22,LT-2.6,LT+3.0))      # gpio relief
lid = lid.cut(box(-44,44,pb_y-26,pb_y+26,LT-2.6,LT))          # lightening
SLIDE=11.0
for sx in (-1,1):
    for sy in (-1,1):
        kx,ky = sx*(OX/2-18), sy*(OY/2-24)
        lid = lid.cut(cq.Workplane("XY",origin=(kx,ky,0)).circle(5.0).extrude(LT))
        lid = lid.cut(box(kx-2.3,kx+2.3,ky,ky+SLIDE,0,LT))
        lid = lid.cut(cq.Workplane("XY",origin=(kx,ky+SLIDE,0)).circle(2.3).extrude(LT))
        lid = lid.cut(box(kx-4.75,kx+4.75,ky,ky+SLIDE,2.5,LT))
        lid = lid.cut(cq.Workplane("XY",origin=(kx,ky+SLIDE,2.5)).circle(4.75).extrude(LT-2.5))
for sx in (-1,1):
    for sy in (-1,1):
        lid = lid.cut(cq.Workplane("XY",origin=(sx*BPX,sy*BPY,0)).circle(1.75).extrude(LT+3))
        lid = lid.cut(cq.Workplane("XY",origin=(sx*BPX,sy*BPY,0)).circle(3.4).extrude(2.4))
lid = lid.cut(cq.Workplane("XY",origin=(0,0,0)).circle(2.0).extrude(LT))
lid = lid.cut(box(-8,8,OY/2-8,OY/2+2,0,LT+3))
exporters.export(lid,f"{OUT}/A2_ceiling_lid.stl",tolerance=0.05); print("A2 ok")
