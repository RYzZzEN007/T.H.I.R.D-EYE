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
def ti_solid(h,thick,x,y,z):
    polys,_,_=ti_outlines(h); s=None
    for p in polys:
        w=cq.Workplane("XY",origin=(x,y,z)).polyline([(a,b) for a,b in p]).close().extrude(thick)
        s=w if s is None else s.union(w)
    return s
NAMES=[("Dhruv Choudhary","102319057"),("Krish Khajuria","102317023"),
       ("Vinayak Bhat","102317293"),("Keshav Kundra","102317027")]

# ---------------------------------------------------------------- shared frame
BW,BH,BD = 130.0,100.0,70.0          # depth 56 -> 70 per Dhruv
W2,FL    = 2.0,2.4
DT       = 3.5                        # door plate thickness
ENG      = 0.7

# hinge: axis sits 7 mm outboard of the left wall, in the plane of the door plate.
# both parts derive every hinge feature from these three numbers.
AX       = -(BW/2+7.0)                # -72
KN_T     = 7.6                        # knuckle thickness
AZ       = BD + DT - KN_T/2           # 69.7 - knuckle FLUSH with the door's
                                      # outer face so the door lies flat to print
KN_X0    = -79.0                      # knuckle outboard end
KN_XI    = -68.0                      # knuckle inboard end: must stay left of the
                                      # box wall (x=-65) or it clips the corner on
                                      # opening. checked against the swept radius.
PIN_D    = 3.4
BOX_KN   = [(-46.0,-30.0),(30.0,46.0)]   # box lugs, outer pair
DOOR_KN  = (-28.0,28.0)                  # door knuckle, inner, runs between them

# strike: bolt travels along +z into a boss on the door's inner face
SOL_C    = (38.0,-8.0)
STRIKE_D = 7.0
BOSS_D   = 28.0
BOSS_H   = 10.0                       # boss reaches from z=BD back to BD-10

ESP_C=(-32.0,10.0); REL_C=(-32.0,-30.0); BUZ_C=(52.0,36.0)
TANG_D   = 18.0
PITCH,HEXD = 11.0,10.2

# ================================================================= B1 box
b = cq.Workplane("XY").rect(BW,BH).extrude(BD).edges("|Z").fillet(6)
b = b.cut(cq.Workplane("XY",origin=(0,0,FL)).rect(BW-2*W2,BH-2*W2).extrude(BD).edges("|Z").fillet(4))

def pad(cx,cy,w,d,h=3.0):
    p=box(cx-w/2,cx+w/2,cy-d/2,cy+d/2,FL,FL+h)
    for sx in (-1,1):
        for sy in (-1,1):
            p=p.cut(box(cx+sx*w/2-sx*9-1.6,cx+sx*w/2-sx*9+1.6,
                        cy+sy*d/2-sy*11,cy+sy*d/2-sy*5,FL-1,FL+h+1))
    return p
b = b.union(pad(*ESP_C,62,38))
b = b.union(pad(*REL_C,60,36))
for sx in (-1,1):
    b = b.cut(box(ESP_C[0]-24,ESP_C[0]+24,ESP_C[1]+sx*11-2.2,ESP_C[1]+sx*11+2.2,-1,FL+4))

# ---- solenoid cradle: a U channel open toward +y (which is UP once the box
# stands on its y=-50 face for the demo). Two side plates plus a bottom saddle.
# All three are plates in the print's vertical direction, so none needs support.
# The body is NOT trapped along z - it slides and is zip tied, because the
# solenoid's actual length is unmeasured and the bolt must stop ~2 mm short of
# the strike boss. Position is set at assembly, not baked into the print.
CR_GAP, CR_T, CR_H = 36.0, 3.0, 48.0
CR_Y0 = SOL_C[1]-14.0                        # saddle the body rests on
CR_Y1 = SOL_C[1]+22.0
for sx in (-1,1):                            # side plates
    xi = SOL_C[0]+sx*CR_GAP/2
    b = b.union(box(min(xi,xi+sx*CR_T),max(xi,xi+sx*CR_T),CR_Y0,CR_Y1,FL,FL+CR_H))
b = b.union(box(SOL_C[0]-CR_GAP/2-CR_T, SOL_C[0]+CR_GAP/2+CR_T,
                CR_Y0, CR_Y0+CR_T, FL, FL+CR_H))              # saddle
for zt in (FL+10.0, FL+32.0):                # zip tie slots through both plates
    for sx in (-1,1):
        xi = SOL_C[0]+sx*CR_GAP/2
        b = b.cut(box(xi-CR_T-1,xi+CR_T+1,CR_Y1-4.0,CR_Y1+1,zt,zt+3.0))
        b = b.cut(box(xi-CR_T-1,xi+CR_T+1,CR_Y0-1,CR_Y0+CR_T+1,zt,zt+3.0))

b = b.union(cq.Workplane("XY",origin=(*BUZ_C,FL)).circle(12.5).extrude(8))
b = b.cut(cq.Workplane("XY",origin=(*BUZ_C,FL)).circle(10.6).extrude(8))
for gx in range(-2,3):
    for gz in range(2):
        b = b.cut(cq.Workplane("XZ",origin=(-40+gx*7,-BH/2-3,20+gz*10)).circle(1.5).extrude(8))
b = b.cut(cq.Workplane("XZ",origin=(10,-BH/2-3,34)).circle(4.3).extrude(8))
b = b.cut(box(30,46,-BH/2-3,-BH/2+W2+1,24,42))

# nameplate socket: three 20 mm slots, not one 70 mm bridge
b = b.union(box(-41,41,BH/2-TANG_D-2,BH/2,FL,FL+9.0))
for cx in (-27.0,0.0,27.0):
    b = b.cut(box(cx-10.4,cx+10.4,BH/2-TANG_D-4,BH/2+3,FL+2.6,FL+6.2))

# honeycomb in the two side walls
wall_pts=[]
for r in range(-3,4):
    for q in range(-5,6):
        cy=r*PITCH*0.866
        cz=BD/2+q*PITCH+(PITCH/2 if r%2 else 0)
        if abs(cy)<BH/2-14 and 12<cz<BD-12: wall_pts.append((cy,cz))
for sx in (-1,1):
    b = b.cut(cq.Workplane("YZ",origin=(sx*(BW/2+3),0,0)).pushPoints(wall_pts)
              .polygon(6,HEXD).extrude(-10))

# ---- hinge lugs. the outboard block carries the pin at full knuckle thickness;
# the inboard stem stops BELOW z=BD so the closed door plate can sit over it.
# a 45 deg gusset under the outboard block keeps it off support.
for (y0,y1) in BOX_KN:
    b = b.union(box(KN_X0,KN_XI,y0,y1,AZ-KN_T/2,AZ+KN_T/2))
    b = b.union(box(KN_XI,-BW/2+2,y0,y1,AZ-KN_T/2,BD))          # stem into the wall
    run = (KN_XI+1)-(KN_X0-1)
    wedge = (cq.Workplane("XZ",origin=(0,y1+1,0))
             .polyline([(KN_X0-1,AZ-KN_T/2),(KN_XI+1,AZ-KN_T/2),
                        (KN_X0-1,AZ-KN_T/2-run)]).close()
             .extrude(y1-y0+2))
    b = b.cut(wedge)
    b = b.cut(cq.Workplane("XZ",origin=(AX,y1+2,AZ)).circle(PIN_D/2).extrude(y1-y0+4))
exporters.export(b,f"{OUT}/B1_demo_box.stl",tolerance=0.05); print("B1 ok")

# ================================================================= B2 door
# modelled IN PLACE in box coordinates, then laid flat for printing.
d = (cq.Workplane("XY",origin=(0,0,BD)).rect(BW,BH).extrude(DT).edges("|Z").fillet(6))
# strike boss on the inner face, bolt enters along +z
d = d.union(cq.Workplane("XY",origin=(*SOL_C,BD-BOSS_H+DT)).circle(BOSS_D/2).extrude(BOSS_H))
d = d.cut(cq.Workplane("XY",origin=(*SOL_C,BD-BOSS_H-1)).circle(STRIKE_D/2).extrude(BOSS_H+DT+2))
# hinge side: a flush tab carries the plate out over the axis, then the knuckle
# thickens downward from the outer face. nothing protrudes past the outer face,
# so the door still lies flat on the bed.
d = d.union(box(AX,-BW/2+2,DOOR_KN[0],DOOR_KN[1],BD,BD+DT))
d = d.union(box(KN_X0,KN_XI,DOOR_KN[0],DOOR_KN[1],AZ-KN_T/2,AZ+KN_T/2))
d = d.cut(cq.Workplane("XZ",origin=(AX,DOOR_KN[1]+2,AZ)).circle(PIN_D/2).extrude(DOOR_KN[1]-DOOR_KN[0]+4))

PITCH2,HEXD2 = 10.5,9.8
BX,BY = BW/2-7, BH/2-7
pts=[]
for r in range(-2,4):
    cy=-16.0+r*PITCH2*0.866
    cx=-BX+((PITCH2/2) if r%2 else 0.0)
    while cx<BX:
        R=HEXD2/2+1.0
        ok=(abs(cx)+R<BX and -17<cy<15 and cy-R>-BY and cy+R<BY)
        if ok and math.hypot(cx-SOL_C[0],cy-SOL_C[1])<BOSS_D/2+4+R: ok=False
        if ok and cx<-30: ok=False
        if ok: pts.append((cx,cy))
        cx+=PITCH2
print("door hex cells:",len(pts))
d = d.cut(cq.Workplane("XY",origin=(0,0,BD)).pushPoints(pts).polygon(6,HEXD2).extrude(DT+1))

# text ENGRAVED into the outer face (z = BD+DT), so it prints face down on the bed
def eng(t,sz,x,y,bo=True,h=ENG):
    return (cq.Workplane("XY",origin=(x,y,BD+DT-h))
            .text(t,sz,h+0.2,kind="bold" if bo else "regular",halign="center",valign="center"))
for t,sz,x,y,bo in [("T.H.I.R.D. EYE",13.0,6,38,True),
                    ("SMART LOCK MODULE",5.0,6,28,False),
                    ("CPG 69",7.0,-46,-34,True),
                    ("Mentor  Dr. Shivendra Shivani",5.0,14,-34,True),
                    ("THAPAR INSTITUTE OF ENGINEERING & TECHNOLOGY",3.4,0,-43,False)]:
    d = d.cut(eng(t,sz,x,y,bo))
d = d.cut(ti_solid(20.0,ENG,-46,28,BD+DT-ENG))

# lay flat: outer (engraved) face down on the bed. derive the drop from the
# actual bounding box rather than assuming it, so a geometry change cannot
# silently leave the part floating above the bed.
dr = d.rotate((0,0,0),(1,0,0),180)
bb = dr.val().BoundingBox()
dp = dr.translate((0,0,-bb.zmin))
bb2 = dp.val().BoundingBox()
print(f"door laid flat: z {bb2.zmin:.2f} .. {bb2.zmax:.2f}")
assert abs(bb2.zmin) < 1e-6, "door is not sitting on the bed"
exporters.export(dp,f"{OUT}/B2_demo_door.stl",tolerance=0.05); print("B2 ok")
exporters.export(d,f"{OUT}/_door_inplace.stl",tolerance=0.05)   # for assembly renders only

# ================================================================= C1 nameplate
NW,NH,NT = 150.0,100.0,2.8
p = cq.Workplane("XY").rect(NW,NH).extrude(NT).edges("|Z").fillet(7)
for cx in (-27.0,0.0,27.0):
    p = p.union(box(cx-9.6,cx+9.6,-NH/2-TANG_D+2,-NH/2+2,0,NT))
p = p.union(box(-41,41,-NH/2-4,-NH/2+2,0,NT))
p = p.union(cq.Workplane("XY",origin=(0,0,NT)).rect(NW-8,NH-8).extrude(1.2).edges("|Z").fillet(5))
p = p.cut(cq.Workplane("XY",origin=(0,0,NT)).rect(NW-15,NH-15).extrude(1.2).edges("|Z").fillet(4))
def rz(t,sz,x,y,bo=True,h=1.0):
    return (cq.Workplane("XY",origin=(x,y,NT))
            .text(t,sz,h,kind="bold" if bo else "regular",halign="center",valign="center"))
p = p.union(rz("T.H.I.R.D. EYE",13.0,12,34,True,1.2))
p = p.union(rz("THERMAL HAZARD IDENTIFICATION & RESPONSE DEVICE",3.6,12,21,False))
p = p.union(ti_solid(20.0,1.2,-56,30,NT))
for i,(nm,rl) in enumerate(NAMES):
    p = p.union(rz(nm,6.0,-34,6-i*10,True))
    p = p.union(rz(rl,5.0,46,6-i*10,False))
p = p.union(rz("CPG 69",7.0,-46,-32,True))
p = p.union(rz("Mentor  Dr. Shivendra Shivani",5.0,22,-31,True))
p = p.union(rz("THAPAR INSTITUTE OF ENGINEERING & TECHNOLOGY  PATIALA",3.4,0,-39,False))
exporters.export(p,f"{OUT}/C1_nameplate.stl",tolerance=0.05); print("C1 ok")

# ============================================= assembly check, in place
print("\n--- assembly check (box coords) ---")
print(f"hinge axis            x={AX:.2f}  z={AZ:.2f}")
import numpy as np
def holes(solid,name):
    # every cylindrical face whose axis is along y, with its radius and centre
    out=[]
    for f in solid.faces().vals():
        try:
            s=f._geomAdaptor()
        except Exception:
            continue
        if f.geomType()!="CYLINDER": continue
        cyl=f._geomAdaptor().Cylinder()
        ax=cyl.Axis().Direction(); loc=cyl.Axis().Location()
        if abs(abs(ax.Y())-1.0)<1e-6:
            out.append((round(cyl.Radius(),2),round(loc.X(),2),round(loc.Z(),2)))
    return sorted(set(out))
print("B1   y-axis bores (r, x, z):", holes(b,"B1"))
print("door y-axis bores (r, x, z):", holes(d,"B2"))
dz=[]
for f in d.faces().vals():
    if f.geomType()!="CYLINDER": continue
    cyl=f._geomAdaptor().Cylinder(); ax=cyl.Axis().Direction(); loc=cyl.Axis().Location()
    if abs(abs(ax.Z())-1.0)<1e-6: dz.append((round(cyl.Radius(),2),round(loc.X(),2),round(loc.Y(),2)))
print("door z-axis bores (r, x, y):", sorted(set(dz)))
print(f"solenoid bolt axis    x={SOL_C[0]:.1f}  y={SOL_C[1]:.1f}")
# swing clearance: nothing on the door that reaches further from the axis than
# the box's front-left corner may also sit inboard of the wall.
corner_r = math.hypot(-BW/2-AX, BD-AZ)
kn_r     = math.hypot(KN_XI-AX, KN_T/2)
print(f"box front-left corner  r={corner_r:.2f} from axis")
print(f"door knuckle inboard   r={kn_r:.2f} from axis   "
      f"{'CLEAR' if kn_r < corner_r-0.4 else 'COLLIDES'}")
assert kn_r < corner_r-0.4, "door knuckle will clip the box corner on opening"
print(f"cradle floor          z={FL+4:.1f}   ribs to z={FL+CR_H:.1f}")
print(f"strike hole spans     z={BD-BOSS_H:.1f} .. {BD+DT:.1f}")
