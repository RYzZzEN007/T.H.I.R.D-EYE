import numpy as np, struct, os, math
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from mpl_toolkits.mplot3d.art3d import Poly3DCollection

import os as _o
S=_o.path.join(_o.path.dirname(_o.path.abspath(__file__)),"stl")
def read_stl(p):
    with open(p,"rb") as f:
        f.read(80); n=struct.unpack("<I",f.read(4))[0]
        d=np.frombuffer(f.read(n*50),dtype=np.uint8).reshape(n,50)
    return d[:,12:48].copy().view("<f4").reshape(n,3,3), d[:,0:12].copy().view("<f4").reshape(n,3)

def rot_x(tri,nor,ang,ctr):
    c,s=math.cos(ang),math.sin(ang)
    R=np.array([[1,0,0],[0,c,-s],[0,s,c]])
    return (tri-ctr)@R.T+ctr, nor@R.T

def rot_y(tri,nor,ang,ctr):
    c,s=math.cos(ang),math.sin(ang)
    R=np.array([[c,0,s],[0,1,0],[-s,0,c]])
    return (tri-ctr)@R.T+ctr, nor@R.T

def draw(parts,out,elev,azim,title,sub=""):
    fig=plt.figure(figsize=(8,6.6),facecolor="#0a0c10")
    ax=fig.add_subplot(111,projection="3d",facecolor="#0a0c10")
    allt=[]
    L=np.array([0.4,-0.7,0.6]); L=L/np.linalg.norm(L)
    # matplotlib does not depth sort reliably, so cull back faces and paint
    # back to front ourselves along the actual view direction.
    e,az=math.radians(elev),math.radians(azim)
    V=np.array([math.cos(e)*math.cos(az),math.cos(e)*math.sin(az),math.sin(e)])
    keep_tri=[]; keep_col=[]
    for tri,nor,tint in parts:
        nn=nor/(np.linalg.norm(nor,axis=1,keepdims=True)+1e-9)
        front=(nn@V)>0.0
        tri=tri[front]; nn=nn[front]
        sh=np.clip(nn@L,0,1)*0.62+0.38
        cols=np.stack([sh*tint[0],sh*tint[1],sh*tint[2]],axis=1)
        keep_tri.append(tri); keep_col.append(cols)
        allt.append(tri.reshape(-1,3))
    T=np.concatenate(keep_tri); C=np.concatenate(keep_col)
    order=np.argsort(T.mean(1)@V)                 # far first
    ax.add_collection3d(Poly3DCollection(T[order],facecolors=C[order],
                                         edgecolors="none",shade=False))
    a=np.concatenate(allt); mn=a.min(0); mx=a.max(0)
    c=(mn+mx)/2; r=(mx-mn).max()/2*1.04
    ax.set_xlim(c[0]-r,c[0]+r); ax.set_ylim(c[1]-r,c[1]+r); ax.set_zlim(c[2]-r,c[2]+r)
    ax.set_box_aspect((1,1,1)); ax.view_init(elev=elev,azim=azim); ax.set_axis_off()
    ax.set_title(f"{title}\n{sub}",color="#e8ecf4",fontsize=11,pad=0)
    fig.savefig(out,dpi=135,facecolor="#0a0c10",bbox_inches="tight"); plt.close(fig)
    print("wrote",os.path.basename(out))

STEEL=(0.30,0.34,0.42); BRASS=(0.46,0.38,0.22)

b  = read_stl(f"{S}/B1_demo_box.stl")
dpl= read_stl(f"{S}/B2_demo_door.stl")

# recover the door in its assembled position by inverting the lay-flat transform
# that revf.py applied:  dp = Rx180 . d + (0,0,BD+DT).  Rx180 is its own inverse.
RX = np.diag([1.0,-1.0,-1.0])
BD_DT = 73.5
dip = ((dpl[0]-np.array([0,0,BD_DT]))@RX.T, dpl[1]@RX.T)

draw([(b[0],b[1],STEEL)], f"{S}/r_B1.png", 26,-120,
     "B1  demo lock box  (rev F, 70 mm deep)",
     "solenoid U-channel at right, nameplate socket top, hinge lugs left")
draw([(dpl[0],dpl[1],STEEL)], f"{S}/r_B2.png", 34,-118,
     "B2  demo door  (as it prints, engraved face down)",
     "strike boss and hinge knuckle both point up, plate flat on the bed")

AX,AZ=-72.0,69.7
ctr=np.array([AX,0.0,AZ])
for ang,tag in [(0,"closed"),(55,"open")]:
    t,n=rot_y(dip[0],dip[1],math.radians(-ang),ctr) if ang else (dip[0],dip[1])
    draw([(b[0],b[1],STEEL),(t,n,BRASS)], f"{S}/r_asm_{tag}.png", 22,-118,
         f"B1 + B2 assembled, door {tag}" + (f" {ang} deg" if ang else ""),
         "hinge axis x=-72  z=69.7   bolt axis x=38  y=-8")

draw([(b[0],b[1],STEEL)], f"{S}/r_B1_inside.png", 72,-90,
     "B1 interior, looking in through the open front",
     "solenoid U-channel right, ESP32 + relay pads left, nameplate socket top")
draw([(dip[0],dip[1],BRASS)], f"{S}/r_B2_inside.png", 70,-90,
     "B2 inner face (the side that faces into the box)",
     "strike boss with the 7 mm bolt hole, hinge knuckle at left")
