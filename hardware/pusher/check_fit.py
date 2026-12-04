import os
import numpy as np, importlib.util, sys
spec=importlib.util.spec_from_file_location("m","make_pusher.py")
# re-use functions without re-writing files: exec selected defs
HERE=os.path.dirname(os.path.abspath(__file__))
src=open(os.path.join(HERE,"make_pusher.py")).read().split("# ======================= WRITE")[0]
g={"__file__":os.path.join(HERE,"make_pusher.py")}; exec(src,g)
res=0.1
ax=[np.arange(-10,20,res),np.arange(-1,42,res),np.arange(-1,38,res)]
X,Y,Z=np.meshgrid(*ax,indexing="ij")
def boxes(bs):
    m=np.zeros(X.shape,bool)
    for b in bs: m|=(X>b[0])&(X<b[1])&(Y>b[2])&(Y<b[3])&(Z>b[4])&(Z<b[5])
    return m
H=(boxes(g['adds'])&~boxes(g['cuts']))|boxes(g['adds_after'])
# servo model (nominal SG90): body, tabs, tower
zs=g['Z_SHAFT']; yp=g['Y_PLATE']
body=(abs(X)<6.05)&(Z>zs-5.9)&(Z<zs-5.9+22.8)&(Y>yp-18.4)&(Y<yp+4.3)
tabs=(abs(X)<6.05)&(Z>zs-5.9-4.7)&(Z<zs-5.9+22.8+4.7)&(Y>yp-2.5)&(Y<yp)
tower=((X**2+(Z-zs)**2)<5.9**2)&(Y>=yp+4.3)&(Y<yp+8.7)
servo=body|tabs|tower
print("servo vs housing voxels:",(servo&H).sum())
pin=((X**2+(Z-zs)**2)<g['ra']**2)&(Y>g['y_pin0'])&(Y<g['y_pin0']+g['PIN_T'])
print("pinion vs housing:",(pin&H).sum(), " pinion vs servo:",(pin&servo).sum())
for name,zb in [("pressed",g['Z_STOP']),("rest",g['Z_STOP']+g['STROKE'])]:
    R=g['rack_fn'](X,Y,Z-zb)
    print(name,"rack vs housing:",(R&H).sum()," rack vs servo:",(R&servo).sum(),
          " rack vs pinion-envelope(depth):", (R&((X**2+(Z-zs)**2)<(g['rf']-0.05)**2)).sum())
    # rack touching ledges?
    below=g['rack_fn'](X,Y,Z-zb+0.15)&H
    print("   rack resting contact voxels (shift 0.15 down):",below.sum())

# gear mesh: roll the pinion through the full servo travel against the rack
res2=0.03;X2,Z2=np.meshgrid(np.arange(-8,9,res2),np.arange(-8,8,res2),indexing='ij')
ax2=g['axes'];rp_=g['res_p']
def prof_at(phi):
    c,s=np.cos(-phi),np.sin(-phi);xr=c*X2-s*Z2;zr=s*X2+c*Z2
    ix=np.clip(np.round((xr-ax2[0][0])/rp_).astype(int),0,len(ax2[0])-1)
    iz=np.clip(np.round((zr-ax2[2][0])/rp_).astype(int),0,len(ax2[2])-1)
    return g['prof'][ix,iz]&(np.hypot(xr,zr)<=g['ra'])
Y2=np.full_like(X2,g['y_rack0']+1)
offs=np.linspace(0,np.pi,90)
o=offs[int(np.argmin([(prof_at(0)&g['rack_fn'](X2,Y2,Z2+o)).sum() for o in offs]))]
travel=np.radians(abs(g['PUSH_ANGLE']-g['REST_ANGLE']))
ov=[(prof_at(p)&g['rack_fn'](X2,Y2,Z2+o-g['rp']*p)).sum()*res2*res2 for p in np.linspace(0,travel,11)]
print("gear interference over servo travel (mm^2, want 0):",np.round(ov,3))
