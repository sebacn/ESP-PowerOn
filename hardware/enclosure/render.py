"""Images for the README: 3D renders, pusher mechanism section, enclosure layout.
python3 render.py  ->  images/*.png"""
import os
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, Circle, FancyArrowPatch
from mpl_toolkits.mplot3d.art3d import Poly3DCollection
import geometry as g
from meshing import mc_mesh, sdf_mesh

IMG = os.path.join(g.OUT_DIR, "images")
os.makedirs(IMG, exist_ok=True)
COL = dict(base=(0.80, 0.80, 0.76), lid=(0.70, 0.72, 0.80), A=(0.97, 0.55, 0.32), B=(0.55, 0.50, 0.92),
           servo=(0.30, 0.45, 0.85), d1=(0.15, 0.55, 0.45), spring=(0.75, 0.2, 0.2))
LIGHT = np.array([0.35, -0.55, 0.75]); LIGHT /= np.linalg.norm(LIGHT)
alpha_rest = g.REST_TO_CONTACT


def shade(t, col, a):
    n = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]); n /= np.linalg.norm(n, axis=1, keepdims=True) + 1e-9
    k = 0.35 + 0.65 * np.clip(n @ LIGHT, 0, 1)
    c = np.clip(np.array(col)[None] * k[:, None], 0, 1)
    return np.hstack([c, np.full((len(t), 1), a)])


def draw3d(ax, parts, lims, view, title):
    T = np.concatenate([p[0] for p in parts]); C = np.concatenate([shade(*p) for p in parts])
    ax.add_collection3d(Poly3DCollection(T, facecolors=C, linewidths=0))
    (x0, x1), (y0, y1), (z0, z1) = lims
    ax.set_xlim(x0, x1); ax.set_ylim(y0, y1); ax.set_zlim(z0, z1); ax.set_box_aspect((x1 - x0, y1 - y0, z1 - z0))
    ax.view_init(*view); ax.set_axis_off(); ax.set_title(title, fontsize=11)


def mesh(fn, lo, hi, res):
    t = mc_mesh(fn, lo, hi, res)
    t[:, :, 0] *= -1                       # physical part = mirror of the design frame
    return t[:, [0, 2, 1]]


def base_fn(laptop):
    adds, cuts = g.base_boxes(laptop)
    return lambda X, Y, Z: g.boxes_in(X, Y, Z, adds) & ~g.boxes_in(X, Y, Z, cuts)


BOX_LO = (g.X_OUT0, 0, g.Z_OUT0)
BOX_HI = (g.X_OUT1, g.DEPTH + g.LID_T, g.Z_OUT1)
print("meshing for renders...")
M = {}
def rounded(fn, spec):
    return lambda X, Y, Z: fn(X, Y, Z) & g.round_mask(X, Y, Z, spec)


M["base"] = mesh(rounded(base_fn(False), g.base_round_spec(False)), BOX_LO, BOX_HI, 0.3)
M["base_laptop"] = mesh(rounded(base_fn(True), g.base_round_spec(True)), BOX_LO, (g.X_OUT1, g.FOOT_LEN, g.Z_OUT1), 0.3)
M["lid"] = mesh(rounded(lambda X, Y, Z: g.boxes_in(X, Y, Z, g.lid_boxes()) & ~g.boxes_in(X, Y, Z, g.lid_cuts()),
                        g.lid_round_spec()), BOX_LO, BOX_HI, 0.3)
M["servo"] = mesh(g.servo_model, (g.X_A1, g.SV_Y0, g.TAB_Z0), (g.X_SV_BOTTOM, g.SV_Y1, g.TAB_Z1), 0.4)
M["d1"] = mesh(g.d1_model, (g.D1_X0, g.D1_PCB_Y - 3, g.D1_Z0), (g.D1_X1 + 0.5, g.D1_PCB_Y + 4.5, g.D1_Z1), 0.3)
R = max(g.A_REACH, g.R_TIP) + 3


def smesh(fn, lo, hi, res):
    t = sdf_mesh(fn, lo, hi, res)
    t[:, :, 0] *= -1
    return t[:, [0, 2, 1]]


def mesh_a(alpha, res=0.25):
    return smesh(lambda X, Y, Z: g.part_a_sdf(X, Y, Z, alpha), (g.X_SHAFT_END - 0.5, g.YC - R, g.ZC - R), (g.X_A1 + 0.5, g.YC + R, g.ZC + R), res)


def mesh_b(beta, res=0.25):
    return smesh(lambda X, Y, Z: g.part_b_sdf(X, Y, Z, beta), (g.X_B0 - 0.5, g.YC - R, g.ZC - R), (g.X_A0 + g.CH_D, g.YC + R, g.ZC + R), res)


M["A_rest"], M["B_rest"] = mesh_a(alpha_rest), mesh_b(alpha_rest)
M["A_press"], M["B_press"] = mesh_a(-g.OVERTRAVEL), mesh_b(0)

XL = (-g.X_OUT1 - 2, -g.X_OUT0 + 2)      # physical x range


def solo(t):
    v = t.reshape(-1, 3); return t - v.min(0)


def lims_of(t, pad=1):
    v = t.reshape(-1, 3); lo = v.min(0) - pad; hi = v.max(0) + pad; c = (lo + hi) / 2; s = (hi - lo).max() / 2
    return [(c[i] - s, c[i] + s) for i in range(3)]


# ---------------- parts sheet ----------------
# printed sizes from the exact box geometry (the voxel render meshes are a little fuzzy)
_bb = lambda bs: np.ptp(np.array([[b[0], b[2], b[4]] for b in bs] + [[b[1], b[3], b[5]] for b in bs]), 0)
EXACT = {"base": _bb(g.base_boxes(False)[0]), "base_laptop": _bb(g.base_boxes(True)[0]), "lid": _bb(g.lid_boxes())}
fig = plt.figure(figsize=(13, 8.5), dpi=130)
items = [("1  Base, panel (open front shown)", M["base"], "base", (22, 70)),
         ("1  Base, laptop (desk foot)", M["base_laptop"], "base", (25, 60)),
         ("2  Snap lid (inside shown)", M["lid"], "lid", (22, -110)),
         ("3  Pusher part A (on servo horn)", mesh_a(0, 0.15), "A", (15, -20)),
         ("4  Pusher part B (finger, tab behind)", mesh_b(0, 0.15), "B", (15, -30)),
         ("SG90 + D1 mini (bought)", np.concatenate([M["servo"], M["d1"]]), "servo", (20, 70))]
for i, (tt, t, c, v) in enumerate(items):
    ax = fig.add_subplot(2, 3, i + 1, projection="3d")
    t = solo(t)
    draw3d(ax, [(t, COL[c], 1.0)], lims_of(t), v, tt)
    sz = EXACT[("base", "base_laptop", "lid")[i]] if i < 3 else np.ptp(t.reshape(-1, 3), 0)
    ax.text2D(0.5, 0.02, f"{sz[0]:.1f} x {sz[1]:.1f} x {sz[2]:.1f} mm", transform=ax.transAxes, ha="center", fontsize=9, color="0.3")
plt.tight_layout(); plt.savefig(os.path.join(IMG, "render_parts.png")); plt.close()

# ---------------- assembly (lid hidden), rest and pressed ----------------
fig = plt.figure(figsize=(14, 7.5), dpi=130)
for i, (tt, a, b) in enumerate([("Lid removed - rest", "A_rest", "B_rest"),
                                 ("Lid on, pressed - the pusher stands out of the lid opening", "A_press", "B_press")]):
    ax = fig.add_subplot(1, 2, i + 1, projection="3d")
    parts = [(M["base"], COL["base"], 0.45), (M["servo"], COL["servo"], 0.85), (M["d1"], COL["d1"], 0.95),
             (M[a], COL["A"], 1.0), (M[b], COL["B"], 1.0)] + ([(M["lid"], COL["lid"], 0.55)] if i else [])
    draw3d(ax, parts, [XL, (-2, g.DEPTH + 15), (g.Z_OUT0 - 2, g.Z_OUT1 + 2)], (18, 72), tt)
plt.tight_layout(); plt.savefig(os.path.join(IMG, "render_assembly.png")); plt.close()

# ---------------- exploded ----------------
fig = plt.figure(figsize=(10, 9), dpi=130); ax = fig.add_subplot(111, projection="3d")
off = lambda t, d: t + np.array(d)
parts = [(M["base_laptop"], COL["base"], 0.5),
         (off(M["servo"], (0, 40, 0)), COL["servo"], 0.9),
         (off(M["d1"], (0, 55, 0)), COL["d1"], 0.95),
         (off(M["A_rest"], (4, 40, 0)), COL["A"], 1.0),
         (off(M["B_rest"], (12, 40, 0)), COL["B"], 1.0),
         (off(M["lid"], (0, 75, 0)), COL["lid"], 0.35)]
draw3d(ax, parts, [(XL[0], XL[1] + 14), (-2, 105), (g.Z_OUT0 - 2, g.Z_OUT1 + 8)], (18, 62),
       "Exploded: servo + part A (on horn) + part B slide into the base from the front,\nD1 mini drops onto its supports, lid snaps on")
plt.tight_layout(); plt.savefig(os.path.join(IMG, "render_exploded.png")); plt.close()


# ---------------- 2D pusher mechanism (section in the pusher plane) ----------------
def section(fn, x, pose, res=0.08):
    ys = np.arange(-4, g.YC + R, res); zs = np.arange(g.Z_OUT0 - 1, g.ZC + R, res)
    Yg, Zg = np.meshgrid(ys, zs, indexing="ij")
    return ys, zs, fn(np.full_like(Yg, x), Yg, Zg, pose)


def spring_path(alpha, beta):
    """Zigzag along the arc from E1 (part A) to the tab (part B)."""
    a0 = np.radians(g.TAB1 + beta)              # tab end in world angle
    a1 = np.radians(g.E1 + alpha)               # E1 in world angle
    n = 9
    t = np.linspace(0, 1, 2 * n + 1)
    ang = a0 + (a1 - a0) * t
    rr = g.R_S + np.where(np.arange(len(t)) % 2 == 0, 0, 1) * (np.where((np.arange(len(t)) // 2) % 2 == 0, 1, -1)) * (g.SPRING_OD / 2 - 0.4)
    rr[0] = rr[-1] = g.R_S
    return g.YC + rr * np.cos(ang), g.ZC + rr * np.sin(ang)


poses = [("Rest (servo %d deg)" % g.servo_angle_at(alpha_rest), alpha_rest, alpha_rest),
         ("Contact (servo %d deg)" % g.servo_angle_at(0), 0.0, 0.0),
         ("Pressed (servo %d deg)" % g.servo_angle_at(-g.OVERTRAVEL), -g.OVERTRAVEL, 0.0)]
fig, axs = plt.subplots(1, 3, figsize=(15, 6.6), dpi=130)
for ax, (tt, al, be) in zip(axs, poses):
    # panel, tape, button, back plate, floor
    ax.add_patch(Rectangle((-4, g.Z_OUT0 - 1), 3.0, g.ZC + R - g.Z_OUT0 + 1, color="0.35"))
    ax.add_patch(Rectangle((-1.0, g.Z_OUT0 - 1), 1.0, g.ZC + R - g.Z_OUT0 + 1, color="#d9c38a"))
    ax.add_patch(Rectangle((-1.0, -2.5), 1.0, 5, color="0.15"))
    ax.add_patch(Rectangle((0, g.WIN_H / 2), g.PLATE, g.ZC + R, color="0.7"))
    ax.add_patch(Rectangle((0, g.Z_OUT0), g.PLATE, -g.WIN_H / 2 - g.Z_OUT0, color="0.7"))
    ax.add_patch(Rectangle((13.0, g.Z_OUT0), g.DEPTH + g.LID_T - 13.0, g.WALL, color="0.7"))
    top = g.ZC + R
    ax.add_patch(Rectangle((g.DEPTH, g.Z_IN0), g.LID_T, g.ZC - g.OPEN_H - g.Z_IN0, color="#9aa3b8"))
    ax.add_patch(Rectangle((g.DEPTH, g.ZC + g.OPEN_H), g.LID_T, top - g.ZC - g.OPEN_H, color="#9aa3b8"))
    ys, zs, b = section(g.part_b, 0.0, be)
    ax.contourf(ys, zs, b.T.astype(float), levels=[0.5, 1.5], colors=[COL["B"]], alpha=0.45)
    ax.contour(ys, zs, b.T.astype(float), levels=[0.5], colors=["#4b3fb0"], linewidths=1.0)
    ys, zs, a = section(g.part_a, g.X_A0 + g.CH_D / 2, al)
    ax.contourf(ys, zs, a.T.astype(float), levels=[0.5, 1.5], colors=[COL["A"]], alpha=0.8)
    ys, zs, tab = section(g.part_b, g.X_A0 + g.CH_D / 2, be)
    ax.contourf(ys, zs, tab.T.astype(float), levels=[0.5, 1.5], colors=["#4b3fb0"])
    sy, sz = spring_path(al, be)
    ax.plot(sy, sz, color=COL["spring"], lw=1.6)
    ax.add_patch(Circle((g.YC, g.ZC), 1.2, color="k"))
    comp = g.PRELOAD + g.R_S * np.radians(be - al)
    ax.set_title(f"{tt}\nspring compressed {comp:.1f} mm", fontsize=11)
    ax.set_aspect("equal"); ax.set_xlim(-4, g.YC + R); ax.set_ylim(g.Z_OUT0 - 1, g.ZC + R)
    ax.set_xlabel("distance from panel (mm)"); ax.grid(alpha=0.2)
axs[0].set_ylabel("height above button centre (mm)")
axs[0].annotate("panel", (-2.5, g.ZC + 8), rotation=90, color="w", fontsize=9, ha="center")
axs[0].annotate("3M tape", (-0.5, g.ZC + 8), rotation=90, fontsize=8, ha="center")
axs[0].annotate("button", (-0.5, 3.2), fontsize=8, ha="center")
axs[0].annotate("part A (on horn)", (g.YC + 10, g.ZC + 15), color="#c0562a", fontsize=9, weight="bold")
axs[0].annotate("part B (finger)", (g.YC + 4, g.ZC - 15), color="#4b3fb0", fontsize=9, weight="bold")
axs[0].annotate("tab of B", (g.YC + 13, g.ZC - 9), color="#4b3fb0", fontsize=8)
axs[0].annotate("spring", (g.YC + 13, g.ZC + 3), color=COL["spring"], fontsize=9, weight="bold")
axs[0].annotate("lid", (g.DEPTH + g.LID_T + 0.5, g.ZC + g.OPEN_H + 8), color="#5b6580", fontsize=9)
axs[0].annotate("lid opening", (g.DEPTH + g.LID_T + 0.5, g.ZC - g.OPEN_H + 1), color="#5b6580", fontsize=8)
fig.suptitle("Two-part spring pusher, side section seen from the horn side (A cut through the spring channel, B outline in purple)", fontsize=12)
plt.subplots_adjust(top=0.85)
plt.tight_layout(); plt.savefig(os.path.join(IMG, "pusher_mechanism.png")); plt.close()

# ---------------- enclosure layout drawing (front view, lid off) ----------------
fig, ax = plt.subplots(figsize=(9, 10), dpi=130)
def rect(x0, x1, z0, z1, **kw):
    ax.add_patch(Rectangle((x0, z0), x1 - x0, z1 - z0, **kw))
rect(g.X_OUT0, g.X_OUT1, g.Z_OUT0, g.Z_OUT1, fc="0.93", ec="k", lw=1.5)
rect(g.X_IN0, g.X_IN1, g.Z_IN0, g.Z_IN1, fc="white", ec="0.4", lw=0.8)
rect(g.D1_X0, g.D1_X1, g.D1_Z0, g.D1_Z1, fc="#cfe8dc", ec=COL["d1"], lw=1.5)
for i in range(8):   # header pins
    for a, b in (((g.D1_PIN0 + i * 2.54), g.D1_PIN_IN), ((g.D1_PIN0 + i * 2.54), g.D1_W - g.D1_PIN_IN)):
        px, pz = (g.D1_X0 + b, g.D1_Z0 + a) if g.VARIANT == "upright" else (g.D1_X0 + a, g.D1_Z0 + b)
        ax.add_patch(plt.Circle((px, pz), 0.5, fc="#d4af37", ec="none"))
if g.VARIANT == "upright":
    rect(g.D1_X1 - g.D1_NOTCH_D, g.D1_X1, g.D1_Z1 - g.D1_NOTCH_L, g.D1_Z1, fc="white", ec=COL["d1"], lw=1.0)   # reset notch
else:
    rect(g.D1_X1 - g.D1_NOTCH_L, g.D1_X1, g.D1_Z1 - g.D1_NOTCH_D, g.D1_Z1, fc="white", ec=COL["d1"], lw=1.0)
if g.VARIANT == "upright":
    xc = (g.D1_X0 + g.D1_X1) / 2
    rect(g.D1_X0 + 4.8, g.D1_X0 + 20.8, g.D1_Z0 + 3, g.D1_Z0 + 27, fc="none", ec="0.4", lw=0.8, ls="--")
    ax.text(xc, g.D1_Z0 + 13, "WeMos D1 mini\nupright, turned over\n(ESP-12F faces the lid)", ha="center", va="center", fontsize=8)
    rect(g.D1_X1 - g.D1_NOTCH_D - 1.5, g.D1_X1, g.RST_Z - g.D1_RST_W / 2, g.RST_Z + g.D1_RST_W / 2, fc="#222", ec="k")
    rect(g.X_IN1, g.X_OUT1, g.RST_Z - g.RST_SLOT / 2, g.RST_Z + g.RST_SLOT / 2, fc="white", ec="k", lw=0.8)
    ax.annotate("reset: push with a stick\nthrough the right-wall slot", (g.X_OUT1, g.RST_Z), (g.X_OUT1 + 4, g.RST_Z - 14),
                arrowprops=dict(arrowstyle="->"), fontsize=9, ha="left")
    rect(xc - 4, xc + 4, g.D1_Z1 - 5, g.Z_OUT1, fc="0.6", ec="k")
    ax.annotate("USB", (xc, g.Z_OUT1), (xc + 10, g.Z_OUT1 + 6), arrowprops=dict(arrowstyle="->"), fontsize=10)
else:
    rect(g.D1_X0 + 3, g.D1_X0 + 27, g.D1_Z0 + 4.8, g.D1_Z0 + 20.8, fc="none", ec="0.4", lw=0.8, ls="--")
    ax.text(g.D1_X0 + 15, g.D1_Z0 + 13, "WeMos D1 mini, flipped\n(ESP-12F faces the back plate)" if g.VARIANT == "tall"
            else "WeMos D1 mini\n(CH340, USB, reset\nface the lid)", ha="center", va="center", fontsize=9)
    rect(g.RST_X - g.D1_RST_W / 2, g.RST_X + g.D1_RST_W / 2, g.D1_Z1 - g.D1_NOTCH_D - 1.5, g.D1_Z1, fc="#222", ec="k")
    rect(g.RST_X - g.RST_SLOT / 2, g.RST_X + g.RST_SLOT / 2, g.Z_IN1, g.Z_OUT1, fc="white", ec="k", lw=0.8)
    ax.annotate("reset: push with a stick\nthrough the top-wall slot", (g.RST_X, g.Z_OUT1), (g.RST_X - 22, g.Z_OUT1 + 5),
                arrowprops=dict(arrowstyle="->"), fontsize=9, ha="center")
    rect(g.D1_X1 - 5, g.X_OUT1, (g.D1_Z0 + g.D1_Z1) / 2 - 4, (g.D1_Z0 + g.D1_Z1) / 2 + 4, fc="0.6", ec="k")
    ax.annotate("USB", (g.X_OUT1, (g.D1_Z0 + g.D1_Z1) / 2), (g.X_OUT1 + 6, (g.D1_Z0 + g.D1_Z1) / 2 + 6), arrowprops=dict(arrowstyle="->"), fontsize=10)
rect(g.X_CASE_TOP, g.X_SV_BOTTOM, g.SV_Z0, g.SV_Z1, fc="#c9d3f2", ec=COL["servo"], lw=1.5)
rect(g.X_TAB_TOP, g.X_TAB_TOP + g.TAB_T, g.TAB_Z0, g.TAB_Z1, fc="#c9d3f2", ec=COL["servo"], lw=1.2)
rect(g.X_TAB_TOP - 3, g.X_TAB_TOP, g.Z_IN0, g.SV_Z0 - 0.2, fc="0.75", ec="0.4")
rect(g.X_TAB_TOP - 3, g.X_TAB_TOP, g.SV_Z1 + 0.2, g.TAB_Z1 + 2, fc="0.75", ec="0.4")
rect(g.X_TOWER, g.X_CASE_TOP, g.ZC - 3, g.ZC + 3, fc="#c9d3f2", ec=COL["servo"])
ax.text((g.X_TAB_TOP + g.X_SV_BOTTOM) / 2 + 1, (g.SV_Z0 + g.SV_Z1) / 2, "SG90", ha="center", va="center", fontsize=12)
rect(g.X_A0, g.X_A1, g.ZC - g.A_R, g.ZC + g.A_R, fc="#fbd0b8", ec=COL["A"], lw=1.2)
rect(g.X_B0, g.X_B1, -2, g.ZC + g.A_R, fc="#d3cef7", ec=COL["B"], lw=1.2)
if g.VARIANT == "tall":
    ax.text(g.X_A0 + 5, g.ZC + g.A_R + 1.5, "pusher A + B", ha="center", fontsize=9)
else:
    ax.text(g.OPEN_X1 + 0.8, g.ZC + 4, "pusher\nA + B", fontsize=8)
rect(g.OPEN_X0, g.OPEN_X1, g.ZC - g.OPEN_H, g.ZC + g.OPEN_H, fc="none", ec="#e2672b", lw=1.4, ls="--")
ax.text(g.OPEN_X1 + 0.8, g.ZC - g.OPEN_H + 0.5, "lid\nopening", fontsize=8, color="#e2672b")
rect(-g.WIN_W / 2, g.WIN_W / 2, -g.WIN_H / 2, g.WIN_H / 2, fc="none", ec="k", ls="--")
ax.add_patch(Circle((0, 0), 4.5, fc="0.3", ec="k")); ax.text(g.WIN_W / 2 + 1, -3.5, "button\n(window 14x10)", fontsize=8)
o = g.LDR_POCKET / 2 + 1
rect(g.LED_DX - o, g.LED_DX + o, -o, o, fc="0.8", ec="k")
ax.add_patch(Circle((g.LED_DX, 0), 2.5, fc="#f2e3a0", ec="k"))
ax.annotate("photoresistor\nover LED hole", (g.LED_DX - 2.5, 0), (g.X_OUT0 - 2, 12) if g.VARIANT == "tall" else (g.LED_DX - 4, g.Z_OUT0 - 12),
            arrowprops=dict(arrowstyle="->"), fontsize=9, ha="right" if g.VARIANT == "tall" else "center")
rect(g.C1_X - 5, g.C1_X + 5, g.C1_Z0 + 1, g.C1_Z1 - 1, fc="#e9e9e9", ec="0.3", ls=":")
ax.text(g.C1_X, (g.C1_Z0 + g.C1_Z1) / 2, "C1\n470-1000 uF\n(cradle)", ha="center", va="center", fontsize=8)
if g.VARIANT == "tall":
    ax.text(g.X_IN0 + 1.5, g.D1_Z0 + 4, "free space:\nwires, C2,\nF1, R1", fontsize=8, color="0.3")
else:
    ax.text(g.X_SV_BOTTOM - 8, g.Z_IN1 - 2.6, "free space: wires, C2, F1, R1", fontsize=7, color="0.3", ha="center")
# dimensions
def dim(p0, p1, txt, off, horiz=True):
    if horiz:
        y = off; ax.annotate("", (p0, y), (p1, y), arrowprops=dict(arrowstyle="<->", lw=0.8))
        ax.text((p0 + p1) / 2, y - 3.2, txt, ha="center", fontsize=9)
    else:
        x = off; ax.annotate("", (x, p0), (x, p1), arrowprops=dict(arrowstyle="<->", lw=0.8))
        ax.text(x - 1, (p0 + p1) / 2, txt, ha="right", va="center", fontsize=9, rotation=90)
dim(g.X_OUT0, g.X_OUT1, f"{g.X_OUT1 - g.X_OUT0:.1f}", g.Z_OUT0 - 15)
dim(g.Z_OUT0, g.Z_OUT1, f"{g.Z_OUT1 - g.Z_OUT0:.1f}", g.X_OUT0 - 6, horiz=False)
dim(g.LED_DX, 0, f"{-g.LED_DX:.0f}", -10.5 if g.VARIANT == "tall" else g.Z_OUT0 - 4)
dim(g.Z_OUT0, 0, f"{-g.Z_OUT0:.0f}", g.X_OUT1 + 4, horiz=False)
ax.set_aspect("equal"); ax.set_xlim(g.X_OUT0 - 22, g.X_OUT1 + 16); ax.set_ylim(g.Z_OUT0 - 18, g.Z_OUT1 + 14)
ax.set_title(f"Enclosure layout, facing the PC, lid off (mm; depth {g.DEPTH + g.LID_T:.0f} mm)", fontsize=12)
ax.axis("off")
plt.tight_layout(); plt.savefig(os.path.join(IMG, "enclosure_layout.png")); plt.close()
print("done")
