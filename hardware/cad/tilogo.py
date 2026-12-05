import re, math
import os as _os
SVG=_os.path.join(_os.path.dirname(_os.path.abspath(__file__)),"thapar_logo.svg")

def first_path_d(txt):
    m=re.search(r'<path[^>]*d="([^"]+)"', txt, re.S)
    return m.group(1)

def parse_subpaths(d, steps=16):
    toks=re.findall(r'([MCzZ])|(-?\d*\.?\d+)', d)
    cmds=[]; nums=[]
    for c,n in toks:
        if c: cmds.append((c,len(nums)))
        else: nums.append(float(n))
    subs=[]; cur=None; pt=(0.0,0.0)
    for i,(c,ni) in enumerate(cmds):
        end = cmds[i+1][1] if i+1<len(cmds) else len(nums)
        args = nums[ni:end]
        if c=='M':
            if cur: subs.append(cur)
            pt=(args[0],args[1]); cur=[pt]
            for k in range(2,len(args),2):
                pt=(args[k],args[k+1]); cur.append(pt)
        elif c=='C':
            for k in range(0,len(args),6):
                p0=pt; p1=(args[k],args[k+1]); p2=(args[k+2],args[k+3]); p3=(args[k+4],args[k+5])
                for s in range(1,steps+1):
                    t=s/steps; u=1-t
                    x=u**3*p0[0]+3*u*u*t*p1[0]+3*u*t*t*p2[0]+t**3*p3[0]
                    y=u**3*p0[1]+3*u*u*t*p1[1]+3*u*t*t*p2[1]+t**3*p3[1]
                    cur.append((x,y))
                pt=p3
        elif c in 'zZ':
            if cur: subs.append(cur); cur=None
    if cur: subs.append(cur)
    return subs

def ti_outlines(target_h=20.0):
    """the ti mark as a list of closed polygons, y up, centred on the origin"""
    subs = parse_subpaths(first_path_d(open(SVG).read()))
    subs = [s for s in subs if len(s)>8]
    # drop the outer frame: it is the one whose bbox covers nearly the whole viewbox
    keep=[]
    for s in subs:
        xs=[p[0] for p in s]; ys=[p[1] for p in s]
        if (max(xs)-min(xs))>180 and (max(ys)-min(ys))>200: continue
        keep.append(s)
    allx=[p[0] for s in keep for p in s]; ally=[p[1] for s in keep for p in s]
    w=max(allx)-min(allx); h=max(ally)-min(ally)
    k=target_h/h
    cx=(max(allx)+min(allx))/2; cy=(max(ally)+min(ally))/2
    out=[[((x-cx)*k, -(y-cy)*k) for x,y in s] for s in keep]   # flip y for CAD
    return out, w*k, h*k

if __name__=="__main__":
    polys,w,h = ti_outlines(20.0)
    print(f"{len(polys)} outlines, {w:.1f} x {h:.1f} mm")
    for p in polys:
        xs=[q[0] for q in p]; ys=[q[1] for q in p]
        print(f"   {len(p):4d} pts  x {min(xs):6.1f}..{max(xs):6.1f}  y {min(ys):6.1f}..{max(ys):6.1f}")
    import matplotlib; matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig,ax=plt.subplots(figsize=(4,5),facecolor="#0a0c10"); ax.set_facecolor("#0a0c10")
    for p in polys:
        ax.fill([q[0] for q in p],[q[1] for q in p],color="#C51A20")
    ax.set_aspect("equal"); ax.set_axis_off()
    fig.savefig("/home/claude/ti_check.png",dpi=150,facecolor="#0a0c10",bbox_inches="tight")
    print("wrote /home/claude/ti_check.png")
