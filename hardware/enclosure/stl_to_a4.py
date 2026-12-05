"""1:1 A4 black-and-white top-view drawing of an enclosure base STL, for a fit check on the PC panel.
python3 stl_to_a4.py in.stl out.pdf ["title"]"""
import sys, struct, datetime
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle
from scipy import ndimage
from skimage import measure
from matplotlib.path import Path

src, out = sys.argv[1], sys.argv[2]
TITLE = sys.argv[3] if len(sys.argv) > 3 else "ESP-PowerOn enclosure: base for a flat front panel"
raw = open(src, "rb").read()
n = struct.unpack("<I", raw[80:84])[0]
rec = np.frombuffer(raw[84:84 + n * 50], dtype=[("n", "<f4", 3), ("v", "<f4", (3, 3)), ("a", "<u2")])
T = rec["v"].astype(float)
lo, hi = T.reshape(-1, 3).min(0), T.reshape(-1, 3).max(0)

# Turn 180 deg about the vertical axis so the view matches the PC seen from the front
# (button at the bottom, LED to its left). A rotation, not a mirror.
T[:, :, 0] = hi[0] + lo[0] - T[:, :, 0]
T[:, :, 1] = hi[1] + lo[1] - T[:, :, 1]
x0, y0 = lo[0], lo[1]
W, H = hi[0] - lo[0], hi[1] - lo[1]

# ---- contact face: triangles lying on the bed (z = 0) facing down = the face taped to the panel
nrm = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0])
nz = nrm[:, 2] / (np.linalg.norm(nrm, axis=1) + 1e-12)
bottom = T[(np.abs(T[:, :, 2]).max(1) < 1e-3) & (nz < -0.9)]
RES = 0.05
gx = np.arange(x0 - 1, x0 + W + 1, RES); gy = np.arange(y0 - 1, y0 + H + 1, RES)
mask = np.zeros((len(gy), len(gx)), bool)
for tri in bottom:
    t2 = tri[:, :2]
    if (t2[1, 0] - t2[0, 0]) * (t2[2, 1] - t2[0, 1]) - (t2[2, 0] - t2[0, 0]) * (t2[1, 1] - t2[0, 1]) < 0:
        t2 = t2[::-1]                                   # counter-clockwise, so a positive radius grows it
    p = Path(t2)
    i0, i1 = np.searchsorted(gx, [tri[:, 0].min() - RES, tri[:, 0].max() + RES])
    j0, j1 = np.searchsorted(gy, [tri[:, 1].min() - RES, tri[:, 1].max() + RES])
    XX, YY = np.meshgrid(gx[i0:i1], gy[j0:j1])
    inside = p.contains_points(np.c_[XX.ravel(), YY.ravel()], radius=RES * 0.6).reshape(XX.shape)
    mask[j0:j1, i0:i1] |= inside
mask = ndimage.binary_closing(mask, iterations=2)
contours = [measure.approximate_polygon(c, 0.03) for c in measure.find_contours(mask.astype(float), 0.5)]
contours = [c for c in contours if np.ptp(c, axis=0).max() * RES > 0.5]           # drop raster specks
to_mm = lambda c: np.c_[gx[0] + c[:, 1] * RES, gy[0] + c[:, 0] * RES]

# openings in the contact face (inside the outer outline), incl. notches open to an edge
# The outer edges may be rounded, so the contact face can stop short of the outline by the
# fillet radius: look for openings only inside that inset, and snap notches back to the outline.
bx_, by_ = bottom[:, :, 0], bottom[:, :, 1]
INS = max(bx_.min() - x0, x0 + W - bx_.max(), by_.min() - y0, y0 + H - by_.max(), 0.0) + 0.1
outer = np.zeros_like(mask)
outer[np.searchsorted(gy, y0 + INS):np.searchsorted(gy, y0 + H - INS), np.searchsorted(gx, x0 + INS):np.searchsorted(gx, x0 + W - INS)] = True
holes, k = ndimage.label(outer & ~mask)
XS = np.unique(np.r_[np.round(bx_, 4).ravel(), x0, x0 + W])         # true edge positions
YS = np.unique(np.r_[np.round(by_, 4).ravel(), y0, y0 + H])
openings = []
for i in range(1, k + 1):
    jj, ii = np.nonzero(holes == i)
    bx0, bx1 = gx[ii.min()], gx[ii.max()] + RES
    by0, by1 = gy[jj.min()], gy[jj.max()] + RES
    if len(jj) * RES * RES < 1.0 or min(bx1 - bx0, by1 - by0) < 0.5:
        continue
    snap = lambda v, vals: vals[np.argmin(np.abs(vals - v))] if np.abs(vals - v).min() < 0.15 else v
    edge = lambda v, a, b: a if abs(v - a) < INS + 0.15 else (b if abs(v - b) < INS + 0.15 else None)
    bx0, bx1 = [edge(v, x0, x0 + W) if edge(v, x0, x0 + W) is not None else snap(v, XS) for v in (bx0, bx1)]
    by0, by1 = [edge(v, y0, y0 + H) if edge(v, y0, y0 + H) is not None else snap(v, YS) for v in (by0, by1)]
    openings.append(dict(x0=bx0, x1=bx1, y0=by0, y1=by1, area=len(jj) * RES * RES))
openings.sort(key=lambda o: -o["area"])

# ---- top view lines: height map of every upward face, contoured where the height steps
RH = 0.08
hx = np.arange(x0 - 1, x0 + W + 1, RH); hy = np.arange(y0 - 1, y0 + H + 1, RH)
hm = np.full((len(hy), len(hx)), -1.0)  # -1 = nothing below
up = T[nz > 0.9]
for tri in up[np.argsort(up[:, :, 2].mean(1))]:                      # low faces first, high ones overwrite
    i0, i1 = np.searchsorted(hx, [tri[:, 0].min(), tri[:, 0].max()])
    j0, j1 = np.searchsorted(hy, [tri[:, 1].min(), tri[:, 1].max()])
    if i1 <= i0 or j1 <= j0:
        continue
    XX, YY = np.meshgrid(hx[i0:i1], hy[j0:j1])
    inside = Path(tri[:, :2]).contains_points(np.c_[XX.ravel(), YY.ravel()], radius=1e-6).reshape(XX.shape)
    blk = hm[j0:j1, i0:i1]
    blk[inside] = np.maximum(blk[inside], tri[0, 2])
hm = ndimage.grey_closing(hm, size=(3, 3))                           # close 1-pixel gaps on shared triangle edges
thin = []
for lev in np.unique(np.round(hm[hm >= 0], 1)):
    for c in measure.find_contours((hm >= lev - 0.05).astype(float), 0.5):
        c = measure.approximate_polygon(c, 0.05)
        if len(c) > 1 and np.ptp(c, axis=0).max() * RH > 0.5:      # drop raster specks
            thin.append(np.c_[hx[0] + c[:, 1] * RH, hy[0] + c[:, 0] * RH])

# ---- page: A4 portrait, 1 data unit = 1 mm
fig = plt.figure(figsize=(210 / 25.4, 297 / 25.4))
ax = fig.add_axes([0, 0, 1, 1]); ax.set_xlim(0, 210); ax.set_ylim(0, 297); ax.set_aspect("equal"); ax.axis("off")
OX, OY = (210 - W) / 2 - x0, 150 - y0          # drawing origin on the page
K = dict(color="black")
# thin: everything visible from the top of the open box
from matplotlib.collections import LineCollection
ax.add_collection(LineCollection([c + [OX, OY] for c in thin], colors="black", linewidths=0.25))
# bold: outline of the face that touches the panel, and its openings
for c in contours:
    m = to_mm(c); ax.plot(m[:, 0] + OX, m[:, 1] + OY, lw=1.2, **K)
for o in openings:
    ax.add_patch(Rectangle((o["x0"] + OX, o["y0"] + OY), o["x1"] - o["x0"], o["y1"] - o["y0"], fill=False, hatch="////", lw=0, ec="black"))

def cross(cx, cy, s=4):
    ax.plot([cx - s, cx + s], [cy, cy], lw=0.5, **K); ax.plot([cx, cx], [cy - s, cy + s], lw=0.5, **K)
def hdim(xa, xb, y, txt, up=True):
    ax.annotate("", (xa, y), (xb, y), arrowprops=dict(arrowstyle="<->", lw=0.6, shrinkA=0, shrinkB=0, color="black"))
    ax.text((xa + xb) / 2, y + (1.2 if up else -3.4), txt, ha="center", fontsize=7)
def vdim(ya, yb, x, txt):
    ax.annotate("", (x, ya), (x, yb), arrowprops=dict(arrowstyle="<->", lw=0.6, shrinkA=0, shrinkB=0, color="black"))
    ax.text(x - 1.2, (ya + yb) / 2, txt, ha="right", va="center", fontsize=7, rotation=90)
def ext(x1, y1, x2, y2):
    ax.plot([x1, x2], [y1, y2], lw=0.3, **K)

L, R, B, Tp = x0 + OX, x0 + W + OX, y0 + OY, y0 + H + OY
# identify the button window (largest, open to the bottom edge) and the LED hole (small, square)
win = next(o for o in openings if abs(o["y0"] - y0) < 0.2)
led = min((o for o in openings if o is not win), key=lambda o: o["area"])
bx = (win["x0"] + win["x1"]) / 2 + OX
by = y0 + OY + 5.0                                           # button centre 5 mm above the bottom face
lx, ly = (led["x0"] + led["x1"]) / 2 + OX, (led["y0"] + led["y1"]) / 2 + OY
cross(bx, by, 6); cross(lx, ly, 4)
ax.annotate("BUTTON centre", (bx, by), (L - 16, B + 4), fontsize=7, ha="right",
            arrowprops=dict(arrowstyle="-", lw=0.4, color="black"))
ax.annotate("power LED /\nphotoresistor hole", (lx, ly), (L - 16, B + 14), fontsize=7, ha="right",
            arrowprops=dict(arrowstyle="-", lw=0.4, color="black"))

# dimensions
ext(L, B, L, B - 16); ext(R, B, R, B - 16)
hdim(L, R, B - 14, f"{W:.1f}", up=False)
ext(L, Tp, L - 14, Tp); ext(L, B, L - 14, B)
vdim(B, Tp, L - 12, f"{H:.1f}")
ext(lx, ly, lx, B - 8); ext(bx, by, bx, B - 8)
hdim(lx, bx, B - 7, f"{bx - lx:.1f}", up=False)
hdim(L, lx, B - 7, f"{lx - L:.1f}", up=False)
hdim(bx, R, B - 7, f"{R - bx:.1f}", up=False)
ext(R, by, R + 10, by); ext(R, B, R + 10, B)
vdim(B, by, R + 9, f"{by - B:.1f}")
ax.text(bx, Tp + 3, f"button window {win['x1'] - win['x0']:.1f} x {win['y1'] - win['y0']:.1f} (open to the bottom edge)   LED hole {led['x1'] - led['x0']:.1f} x {led['y1'] - led['y0']:.1f}",
        ha="center", fontsize=7)

# title, scale check, notes
ax.text(105, 280, TITLE, ha="center", fontsize=13, weight="bold")
ax.text(105, 273, f"{src.split('/')[-1]}  -  top view, turned to match the PC seen from the front  -  scale 1:1  -  mm",
        ha="center", fontsize=8)
ax.plot([20, 120], [40, 40], lw=1.2, **K)
for xx in range(20, 121, 10):
    ax.plot([xx, xx], [40, 42.5 if xx % 50 else 44], lw=0.8, **K)
ax.text(20, 46, "SCALE CHECK: this bar must measure exactly 100 mm", fontsize=8, weight="bold")
ax.add_patch(Rectangle((150, 30), 40, 40, fill=False, lw=1.0, ec="black"))
ax.text(170, 50, "40 x 40 mm", ha="center", va="center", fontsize=8)
notes = ["Print at 100 % / 'Actual size' (no 'Fit to page'); check the bar and the square.",
         "Bold outline: the back face that is taped to the panel. Hatched: openings in it.",
         "Thin lines: walls and inner parts seen from above (for orientation only).",
         "Fit check: cut out the outline and the hatched openings, lay the sheet on the panel,",
         "button centred on the BUTTON cross and the power LED under the LED hole."]
for i, t in enumerate(notes):
    ax.text(20, 22 - i * 4, t, fontsize=7.5)
ax.text(190, 8, datetime.date.today().isoformat(), ha="right", fontsize=7)
fig.savefig(out, format="pdf")
print("written", out, "W", round(W, 2), "H", round(H, 2), "openings", [(round(o['x1'] - o['x0'], 2), round(o['y1'] - o['y0'], 2)) for o in openings],
      "button->LED", round(bx - lx, 2), "button height", round(by - B, 2))
