import os
import numpy as np, matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from mpl_toolkits.mplot3d.art3d import Poly3DCollection
HERE=os.path.dirname(os.path.abspath(__file__))
src=open(os.path.join(HERE,"make_pusher.py")).read().split("# ======================= WRITE")[0]
for a,b in [("pinion = mc_mesh(pinion_fn, lo_p, hi_p, res_p)","pinion=None"),
            ("pinion = pinion[:, :, [0, 2, 1]]; pinion = pinion[:, [0, 2, 1]]",""),
            ("rack = mc_mesh(","rack = None and mc_mesh("),("rack -= np.array([x_tip, y_rack0, 0])",""),
            ("cap = mc_mesh(","cap = None and mc_mesh("),("housing = box_mesh(adds, cuts, adds_after)","")]:
    src=src.replace(a,b)
g={"__file__":os.path.join(HERE,"make_pusher.py")}; exec(src,g)
mc=g['mc_mesh']; zs=g['Z_SHAFT']; yp=g['Y_PLATE']
def boxes(X,Y,Z,bs):
    m=np.zeros(X.shape,bool)
    for b in bs: m|=(X>b[0])&(X<b[1])&(Y>b[2])&(Y<b[3])&(Z>b[4])&(Z<b[5])
    return m
hfn=lambda X,Y,Z:(boxes(X,Y,Z,g['adds'])&~boxes(X,Y,Z,g['cuts']))|boxes(X,Y,Z,g['adds_after'])
H=mc(hfn,(g['XL'],0,0),(g['XR'],g['YF'],g['TOP']),0.25)
def rackm(zb,res=0.15): return mc(lambda X,Y,Z:g['rack_fn'](X,Y,Z-zb),(g['x_tip'],g['y_rack0'],zb),(g['x_rack_back'],g['y_rack1'],zb+22),res)
def pinm(dy=0,res=0.12): return mc(lambda X,Y,Z:g['pinion_fn'](X,Y-g['y_pin0']-dy,Z-zs),(-7.2,g['y_pin0']+dy,zs-7.2),(7.2,g['y_pin0']+6+dy,zs+7.2),res)
def capm(x,y,z,res=0.12):
    t=mc(g['cap_fn'],(-3.5,-3.5,0),(3.5,3.5,4.2),res); t=t.copy(); t[:,:,2]*=-1; t=t[:,[0,2,1]]; return t+[x,y,z]
P0=g['Z_STOP']+g['COMPRESSION']-1
def plungm(x,y,z,res=0.1):
    stem=g['BOTTOM_WALL']+P0; tot=g['SHOULDER_H']+stem
    def fn(X,Y,Z):
        c=lambda d:(X**2+Y**2)<=(d/2)**2
        return (c(4.2)&(Z>=0)&(Z<=1.5))|(c(3)&(Z>=0)&(Z<=tot-0.8))|((X**2+Y**2+(Z-(tot-1.5))**2<=2.25)&(Z>=tot-1.5))|(c(2)&(Z<=0)&(Z>=-2))
    t=mc(fn,(-2.2,-2.2,-2),(2.2,2.2,tot),res); t=t.copy(); t[:,:,2]*=-1; t=t[:,[0,2,1]]
    return t+[x,y,z]
def boxtris(x0,x1,y0,y1,z0,z1,n=4):
    return mc(lambda X,Y,Z:(X>x0)&(X<x1)&(Y>y0)&(Y<y1)&(Z>z0)&(Z<z1),(x0,y0,z0),(x1,y1,z1),0.6)
servo=np.concatenate([boxtris(-6.05,6.05,yp-18.4,yp+4.3,zs-5.9,zs+16.9),boxtris(-6.05,6.05,yp-2.5,yp,zs-10.6,zs+21.6)])
LIGHT=np.array([0.3,-0.5,0.8]);LIGHT/=np.linalg.norm(LIGHT)
COL=dict(h=(0.78,0.78,0.74),r=(0.55,0.5,0.92),p=(0.97,0.55,0.32),c=(0.35,0.75,0.6),pl=(0.2,0.65,0.85),s=(0.3,0.45,0.85))
def draw(ax,parts,lims,view,title,alpha=None):
    T=[];C=[]
    for t,col,a in parts:
        n=np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0]);n/=np.linalg.norm(n,axis=1,keepdims=True)+1e-9
        k=0.35+0.65*np.clip(n@LIGHT,0,1)+0.1*np.clip(-n@LIGHT,0,1)
        c=np.clip(np.array(col)[None]*k[:,None],0,1); c=np.hstack([c,np.full((len(t),1),a)])
        T.append(t);C.append(c)
    T=np.concatenate(T);C=np.concatenate(C)
    ax.add_collection3d(Poly3DCollection(T,facecolors=C,linewidths=0))
    (x0,x1),(y0,y1),(z0,z1)=lims
    ax.set_xlim(x0,x1);ax.set_ylim(y0,y1);ax.set_zlim(z0,z1);ax.set_box_aspect((x1-x0,y1-y0,z1-z0))
    ax.view_init(*view);ax.set_title(title,fontsize=11);ax.set_axis_off()
def lims_of(t,pad=1):
    v=t.reshape(-1,3);lo=v.min(0)-pad;hi=v.max(0)+pad;c=(lo+hi)/2;s=(hi-lo).max()/2
    return [(c[i]-s,c[i]+s) for i in range(3)]
def solo(t): v=t.reshape(-1,3); return t-v.min(0)

# ---------- parts sheet ----------
fig=plt.figure(figsize=(12,8.5),dpi=130)
items=[("1  Housing (glue-on, one piece)",solo(H),'h',(28,-50)),
       ("2  Rack",solo(rackm(0,0.1)),'r',(20,-130)),
       ("3  Pinion 12T m1",solo(pinm(0,0.08)),'p',(35,-60)),
       ("4  Rack cap",solo(capm(0,0,0,0.08)),'c',(30,-50)),
       ("5  Plunger (1 mm button version)",solo(plungm(0,0,0,0.07)),'pl',(15,-50)),
       ("SG90 servo (bought)",solo(servo),'s',(25,-50))]
for i,(tt,t,c,v) in enumerate(items):
    ax=fig.add_subplot(2,3,i+1,projection='3d')
    draw(ax,[(t,COL[c],1.0)],lims_of(t),v,tt)
    sz=np.ptp(t.reshape(-1,3),0)
    ax.text2D(0.5,0.02,f"{sz[0]:.1f} x {sz[1]:.1f} x {sz[2]:.1f} mm",transform=ax.transAxes,ha='center',fontsize=9,color='0.3')
plt.tight_layout();plt.savefig(os.path.join(HERE,"images","render_parts.png"));plt.close()

# ---------- assembly: rest & pressed ----------
fig=plt.figure(figsize=(13,7),dpi=130)
L=[(-12,22),(0,42),(-2,38)]
for i,(tt,zb) in enumerate([("Assembled - rest",g['Z_STOP']+g['STROKE']),("Assembled - pressed (rack on hard stop)",g['Z_STOP'])]):
    ax=fig.add_subplot(1,2,i+1,projection='3d')
    plz=zb+g['BOTTOM_WALL']+g['SHOULDER_H']  # shoulder top at rest on bottom wall
    parts=[(H,COL['h'],0.35),(servo,COL['s'],0.5),(rackm(zb),COL['r'],1),(pinm(),COL['p'],1),
           (plungm(g['bore_x'],g['bore_y'],plz),COL['pl'],1),(capm(g['bore_x'],g['bore_y'],zb+22+1.2),COL['c'],1)]
    draw(ax,parts,L,(18,-62),tt)
plt.tight_layout();plt.savefig(os.path.join(HERE,"images","render_assembly.png"));plt.close()

# ---------- exploded ----------
fig=plt.figure(figsize=(9,9),dpi=130);ax=fig.add_subplot(111,projection='3d')
zb=g['Z_STOP']+g['STROKE']
parts=[(H,COL['h'],0.45),(servo-[0,14,0],COL['s'],0.6),(rackm(zb+22),COL['r'],1),(pinm(dy=20),COL['p'],1),
       (plungm(g['bore_x'],g['bore_y'],zb+22+22+18),COL['pl'],1),(capm(g['bore_x'],g['bore_y'],zb+22+22+30),COL['c'],1)]
draw(ax,parts,[(-15,30),(-14,62),(0,95)],(16,-58),"Exploded view: servo slides in from behind, rack + plunger + spring + cap drop in from top,\npinion pushes onto servo spline")
plt.tight_layout();plt.savefig(os.path.join(HERE,"images","render_exploded.png"));plt.close()
print("done")
