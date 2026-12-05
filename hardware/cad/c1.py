import cadquery as cq
from cadquery import exporters
import os, sys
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

NW,NH,NT = 150.0,100.0,2.8
TANG_D   = 18.0
# nothing may stray outside the raised border
LIM_X, LIM_Y = NW/2-7.5, NH/2-7.5          # 67.5, 42.5
MIN_SZ = 5.0                                # FDM floor for raised text at 0.4 mm

p = cq.Workplane("XY").rect(NW,NH).extrude(NT).edges("|Z").fillet(7)
for cx in (-27.0,0.0,27.0):
    p = p.union(box(cx-9.6,cx+9.6,-NH/2-TANG_D+2,-NH/2+2,0,NT))
p = p.union(box(-41,41,-NH/2-4,-NH/2+2,0,NT))
p = p.union(cq.Workplane("XY",origin=(0,0,NT)).rect(NW-8,NH-8).extrude(1.2).edges("|Z").fillet(5))
p = p.cut(cq.Workplane("XY",origin=(0,0,NT)).rect(NW-15,NH-15).extrude(1.2).edges("|Z").fillet(4))

bands=[]
def rz(t,sz,x,y,bo=True,h=1.0):
    assert sz >= MIN_SZ, f"{t!r} at {sz} mm is below the {MIN_SZ} mm FDM floor"
    w=(cq.Workplane("XY",origin=(x,y,NT))
       .text(t,sz,h,kind="bold" if bo else "regular",halign="center",valign="center"))
    bb=w.val().BoundingBox()
    bands.append((t[:34],sz,bb.xmin,bb.xmax,bb.ymin,bb.ymax))
    return w

# ---- layout. y bands, top down, kept from colliding by construction.
p = p.union(ti_solid(20.0,1.2,-56,30,NT))                      # logo  x -63..-49, y 20..40
p = p.union(rz("T.H.I.R.D. EYE",13.0,14,35,True,1.2))
p = p.union(rz("THERMAL HAZARD IDENTIFICATION",5.2,14,24,False))
p = p.union(rz("& RESPONSE DEVICE",5.2,14,16.5,False))
for i,(nm,rl) in enumerate(NAMES):
    yy = 7.0 - i*9.5
    p = p.union(rz(nm,6.0,-34,yy,True))
    p = p.union(rz(rl,5.0,46,yy,False))
p = p.union(rz("CPG 69",7.0,-47,-31,True))
p = p.union(rz("Mentor  Dr. Shivendra Shivani",5.0,22,-30.5,True))
p = p.union(rz("THAPAR INSTITUTE OF ENGINEERING & TECHNOLOGY",5.0,0,-39.5,False))

exporters.export(p,f"{OUT}/C1_nameplate.stl",tolerance=0.05)

print(f"{'text':36s} {'sz':>4}  {'x range':>16} {'y range':>16}")
bad=0
for t,sz,x0,x1,y0,y1 in bands:
    flag=""
    if x0 < -LIM_X or x1 > LIM_X or y0 < -LIM_Y or y1 > LIM_Y: flag=" <-- OUTSIDE BORDER"; bad+=1
    print(f"{t:36s} {sz:4.1f}  {x0:7.1f}..{x1:6.1f} {y0:7.1f}..{y1:6.1f}{flag}")
# logo occupies x -63..-49, y 20..40
for t,sz,x0,x1,y0,y1 in bands:
    if x0 < -49 and x1 > -63 and y0 < 40 and y1 > 20:
        print(f"  !! {t!r} overlaps the TI logo"); bad+=1
print(f"\nborder is x +-{LIM_X}, y +-{LIM_Y}   smallest text {min(b[1] for b in bands)} mm")
assert bad==0, f"{bad} layout problem(s)"
print("C1 ok, layout clean")
