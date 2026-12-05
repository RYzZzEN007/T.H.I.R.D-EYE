import struct, numpy as np, sys, os, glob
# downward-facing faces steeper than 45 deg, ignoring the bed layer, with the
# widest unsupported span in each z band so a bridge can be told from a real
# overhang.
for p in sorted(glob.glob(sys.argv[1]+"/*.stl")):
    with open(p,"rb") as f:
        f.read(80); n=struct.unpack("<I",f.read(4))[0]
        d=np.frombuffer(f.read(n*50),dtype=np.uint8).reshape(n,50)
    t=d[:,12:48].copy().view("<f4").reshape(n,3,3)
    nz=d[:,0:12].copy().view("<f4").reshape(n,3)
    ln=np.linalg.norm(nz,axis=1); ln[ln==0]=1; nz=nz/ln[:,None]
    a=np.linalg.norm(np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0]),axis=1)/2
    zc=t[:,:,2].mean(1); zmin=t.reshape(-1,3)[:,2].min()
    bed=np.abs(zc-zmin)<0.6
    down=(nz[:,2]<-0.707)&(~bed)
    vol=abs(np.einsum('ij,ij->i',t[:,0],np.cross(t[:,1],t[:,2])).sum()/6.0)/1000
    mn=t.reshape(-1,3).min(0); mx=t.reshape(-1,3).max(0)
    print(f"{os.path.basename(p):26s} {mx[0]-mn[0]:5.0f}x{mx[1]-mn[1]:4.0f}x{mx[2]-mn[2]:4.0f}mm "
          f"vol {vol:6.1f}cm3  bed {a[bed].sum():7.0f}  overhang {a[down].sum():6.0f} mm2")
    if a[down].sum() < 25: print("        -> clean"); continue
    for lo,hi in [(0,1),(1,5),(5,15),(15,30),(30,45),(45,90)]:
        m=down&(zc>=lo)&(zc<hi)
        if a[m].sum()<10: continue
        xs=t[m][:,:,0]; ys=t[m][:,:,1]
        print(f"        z{lo:3d}-{hi:<3d} {a[m].sum():7.0f} mm2   "
              f"x span {xs.max()-xs.min():6.1f}   y span {ys.max()-ys.min():6.1f}")
