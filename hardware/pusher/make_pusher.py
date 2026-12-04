"""
Compact SG90 rack-and-pinion button pusher - STL generator.
Only numpy / scipy / scikit-image needed.  Units: mm.

Coordinate system (assembled):
  Z up, z=0 = surface the housing is glued to.
  Y = servo shaft axis (servo top face points +Y).
  X = horizontal; rack sits at +X of the pinion.
Edit the PARAMETERS block and re-run:  python3 make_pusher.py

The servo travel is read from include/config.h (kDefaultRestAngle,
kDefaultPushAngle), so the printed mechanism matches the firmware defaults.
"""
import numpy as np, struct, os, re
from scipy import ndimage
from skimage import measure

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "stl")
os.makedirs(OUT, exist_ok=True)


def firmware_angles():
    """Rest/push angles from include/config.h, falling back to 20/70."""
    path = os.path.join(HERE, "..", "..", "include", "config.h")
    try:
        txt = open(path).read()
        rest = int(re.search(r"kDefaultRestAngle\s*=\s*(\d+)", txt).group(1))
        push = int(re.search(r"kDefaultPushAngle\s*=\s*(\d+)", txt).group(1))
        return rest, push
    except (OSError, AttributeError):
        return 20, 70

# ---------------- PARAMETERS ----------------
CL = 0.3            # sliding clearance
Z_SHAFT = 13.1      # servo shaft height above surface
Y_PLATE = 19.4      # servo tab top face rests against plate here
PLATE_T = 3.0
# SG90 (measure yours!)
SV_W, SV_L = 12.2, 23.0          # body width (X), length (Z)
SV_SHAFT_FROM_END = 5.9          # shaft centre from body end
SV_TAB_SPAN = 32.4
TAB_TOP_TO_TOWER = 8.7           # tab top face -> top of gear tower
SPLINE_D, SPLINE_LEN = 4.7, 3.0
# gear
MOD, NTEETH, PA = 1.0, 12, 20.0
BACKLASH = 0.08                  # removed from each flank
PIN_T = 6.0
# rack
RACK_LEN = 22.0
RACK_BODY_T = 8.0                # X thickness behind tooth root
RACK_TEETH_W = 8.0               # Y width of toothed section
RACK_RAIL_W = 2.0                # Y width of smooth guide rail
BORE_D = 4.6                     # spring bore (pen spring OD <= 4.2)
BOTTOM_WALL = 1.6
STEM_D = 3.0
SHOULDER_D, SHOULDER_H = 4.2, 1.5
CAP_PIN_L = 3.0
# servo travel (from firmware); increasing angle must move the rack DOWN
REST_ANGLE, PUSH_ANGLE = firmware_angles()
# force limit
Z_STOP = 5.0                     # hard-stop ledge height
COMPRESSION = 2.5                # spring compression at hard stop
BUTTON_HEIGHTS = [0, 1, 2, 3]    # plunger variants: button top above surface
WALL = 2.0
TOP = 36.5
# ---------------------------------------------

rp = MOD * NTEETH / 2
ra, rf = rp + MOD, rp - 1.25 * MOD
tanpa = np.tan(np.radians(PA))
pitch = np.pi * MOD
STROKE = rp * np.radians(abs(PUSH_ANGLE - REST_ANGLE))   # rack travel, rest -> pressed
GAP_AT_REST = STROKE - COMPRESSION                        # plunger tip above button at rest
assert GAP_AT_REST >= 1.0, f"servo travel too small: stroke {STROKE:.2f} mm"


# ---------- STL writing ----------
def write_stl(path, tris):
    tris = np.asarray(tris, dtype=np.float32)
    n = np.cross(tris[:, 1] - tris[:, 0], tris[:, 2] - tris[:, 0])
    ln = np.linalg.norm(n, axis=1, keepdims=True); ln[ln == 0] = 1
    n = (n / ln).astype(np.float32)
    with open(path, "wb") as f:
        f.write(b"compact sg90 button pusher".ljust(80, b" "))
        f.write(struct.pack("<I", len(tris)))
        data = np.zeros(len(tris), dtype=[("n", "<f4", 3), ("v", "<f4", (3, 3)), ("a", "<u2")])
        data["n"] = n; data["v"] = tris
        f.write(data.tobytes())
    return len(tris)


def check_manifold(tris, dec=4):
    v = np.round(np.asarray(tris).reshape(-1, 3), dec)
    _, idx = np.unique(v, axis=0, return_inverse=True)
    idx = idx.reshape(-1, 3)
    e = np.concatenate([idx[:, [0, 1]], idx[:, [1, 2]], idx[:, [2, 0]]])
    directed = {}
    for a, b in map(tuple, e):
        directed[(a, b)] = directed.get((a, b), 0) + 1
    bad = sum(1 for (a, b), c in directed.items() if c != 1 or directed.get((b, a), 0) != 1)
    return bad


# ---------- exact mesher for unions of axis-aligned boxes ----------
def box_mesh(adds, cuts, adds_after=()):
    allb = list(adds) + list(cuts) + list(adds_after)
    xs = sorted({b[i] for b in allb for i in (0, 1)})
    ys = sorted({b[i] for b in allb for i in (2, 3)})
    zs = sorted({b[i] for b in allb for i in (4, 5)})
    xs, ys, zs = map(np.array, (xs, ys, zs))
    cx, cy, cz = (xs[:-1] + xs[1:]) / 2, (ys[:-1] + ys[1:]) / 2, (zs[:-1] + zs[1:]) / 2
    X, Y, Z = np.meshgrid(cx, cy, cz, indexing="ij")

    def inside(bs):
        m = np.zeros(X.shape, bool)
        for b in bs:
            m |= (X > b[0]) & (X < b[1]) & (Y > b[2]) & (Y < b[3]) & (Z > b[4]) & (Z < b[5])
        return m
    solid = (inside(adds) & ~inside(cuts)) | inside(adds_after)
    pad = np.pad(solid, 1)
    tris = []
    nx, ny, nz = solid.shape
    for ax in range(3):
        a = np.diff(pad.astype(np.int8), axis=ax)  # +1: empty->solid, -1: solid->empty
        sl = [slice(1, -1)] * 3; sl[ax] = slice(None)
        a = a[tuple(sl)]
        for sgn in (1, -1):
            for (i, j, k) in np.argwhere(a == sgn):
                g = [i, j, k]
                lo = [i, j, k]; lo[ax] = g[ax]  # face index along ax
                p0 = [xs, ys, zs]
                c = [p0[0][lo[0]], p0[1][lo[1]], p0[2][lo[2]]]
                u, w = [(1, 2), (2, 0), (0, 1)][ax]
                hu = [p0[u][g[u]], p0[u][g[u] + 1]]
                hw = [p0[w][g[w]], p0[w][g[w] + 1]]
                def P(a_, b_):
                    q = list(c); q[u] = a_; q[w] = b_; return q
                q0, q1, q2, q3 = P(hu[0], hw[0]), P(hu[1], hw[0]), P(hu[1], hw[1]), P(hu[0], hw[1])
                if sgn == 1:   # solid on + side -> normal points -ax
                    tris += [[q0, q2, q1], [q0, q3, q2]]
                else:
                    tris += [[q0, q1, q2], [q0, q2, q3]]
    return np.array(tris)


# ---------- implicit (voxel + marching cubes) mesher ----------
def mc_mesh(fn, lo, hi, res=0.07):
    lo, hi = np.array(lo, float) - 3 * res, np.array(hi, float) + 3 * res
    axes = [np.arange(l, h + res, res) for l, h in zip(lo, hi)]
    X, Y, Z = np.meshgrid(*axes, indexing="ij")
    occ = fn(X, Y, Z).astype(np.float32)
    occ = ndimage.gaussian_filter(occ, 0.6)
    occ[0], occ[-1], occ[:, 0], occ[:, -1], occ[:, :, 0], occ[:, :, -1] = 0, 0, 0, 0, 0, 0
    v, f, _, _ = measure.marching_cubes(occ, 0.5, spacing=(res, res, res))
    v += lo
    t = v[f]
    t = t[:, [0, 2, 1]]  # skimage winding -> outward normals for "inside = high"
    return t


def cyl(X, Y, cx, cy, d):
    return (X - cx) ** 2 + (Y - cy) ** 2 <= (d / 2) ** 2


# ======================= HOUSING =======================
x_rack_root = rp + 1.25 * MOD                       # tooth root plane
x_rack_back = x_rack_root + RACK_BODY_T
x_tip = rp - MOD
y_pin0 = Y_PLATE + TAB_TOP_TO_TOWER + 0.6           # pinion lower face
y_rack0 = Y_PLATE + TAB_TOP_TO_TOWER + 0.3
y_teeth1 = y_rack0 + RACK_TEETH_W
y_rack1 = y_teeth1 + RACK_RAIL_W
bore_x = (x_rack_root + x_rack_back) / 2
bore_y = y_rack0 + RACK_TEETH_W / 2 + 0.5

z_body0 = Z_SHAFT - SV_SHAFT_FROM_END
z_body1 = z_body0 + SV_L
tab_ext = (SV_TAB_SPAN - SV_L) / 2
hole_z = [z_body0 - tab_ext / 2, z_body1 + tab_ext / 2]

XL = -SV_W / 2 - 0.2 - 2.1          # left outer edge
XR = x_rack_back + CL + WALL       # right outer edge
Y_INNER0 = y_rack0 - CL
Y_INNER1 = y_rack1 + CL
YF = Y_INNER1 + WALL
X_LIP0 = x_tip - CL - 1.3
X_SIDE0 = SV_W / 2 + 0.9            # -Y block starts clear of gear tower
y_servo_bottom = Y_PLATE - 18.4

adds = [
    (XL, XR, 0, YF, 0, 2),                                        # floor
    (XL, XR, Y_PLATE, Y_PLATE + PLATE_T, 0, TOP),                 # servo plate
    (X_SIDE0, XR, Y_PLATE, Y_INNER0, 0, TOP),                     # -Y guide block
    (x_rack_back + CL, XR, Y_INNER0, YF, 0, TOP),                 # back wall
    (X_LIP0, XR, Y_INNER1, YF, 0, TOP),                           # +Y wall
    (X_LIP0, x_tip - CL, y_teeth1 + CL, Y_INNER1, 0, TOP),        # front lip on rail
    (XL, -SV_W / 2 - 0.4, 0, Y_PLATE, 0, 22),                     # gusset L
    (x_rack_back + CL, XR, 0, Y_PLATE, 0, 22),                    # gusset R
]
ledge_y0 = Y_INNER0 + 1.5
ledge_y1 = Y_INNER1 - 1.5
adds_after = [
    (X_SIDE0, x_rack_back + CL, Y_INNER0, ledge_y0, 0, Z_STOP),   # hard stop -Y
    (X_LIP0, x_rack_back + CL, ledge_y1, Y_INNER1, 0, Z_STOP),    # hard stop +Y
]
cuts = [
    (X_LIP0, x_rack_back + CL, ledge_y0, ledge_y1, -1, 2.5),      # button window
    (-SV_W / 2 - 0.2, SV_W / 2 + 0.2, Y_PLATE - 1, Y_PLATE + PLATE_T + 1, z_body0 - 0.2, z_body1 + 0.2),
] + [(-0.9, 0.9, Y_PLATE - 1, Y_PLATE + PLATE_T + 1, hz - 1.3, hz + 1.3) for hz in hole_z]

housing = box_mesh(adds, cuts, adds_after)


# ======================= PINION =======================
def pinion_2d(X, Z):
    """Generate tooth form by rack-cutter envelope (gives correct undercut)."""
    r = np.hypot(X, Z); th = np.arctan2(Z, X)
    inside = r <= ra
    # rack cutter: tooth spaces of the gear = cutter teeth
    for phi in np.linspace(-1.2, 1.2, 241):
        c, s = np.cos(phi), np.sin(phi)
        # rotate point into cutter frame (gear rotated by phi, rack shifted rp*phi)
        xr = c * X - s * Z
        zr = s * X + c * Z - rp * phi
        # cutter tooth occupies x in [rp - 1.25m, rp + m] (tip deeper than gear dedendum)
        d = xr - rp                       # +outward
        hw = pitch / 4 + BACKLASH + d * tanpa      # cutter tooth narrows toward its tip
        zz = np.mod(zr + pitch / 2, pitch) - pitch / 2   # cutter teeth centred on 0
        cutter = (d >= -1.25 * MOD) & (np.abs(zz) <= hw)
        inside &= ~cutter
    inside |= r <= rf
    return inside

res_p = 0.09
lo_p, hi_p = (-ra, 0, -ra), (ra, PIN_T, ra)
axes = [np.arange(l - 3 * res_p, h + 4 * res_p, res_p) for l, h in zip(lo_p, hi_p)]
gx, gz = np.meshgrid(axes[0], axes[2], indexing="ij")
prof = pinion_2d(gx, gz)

def pinion_fn(X, Y, Z):
    ix = np.clip(np.round((X - axes[0][0]) / res_p).astype(int), 0, len(axes[0]) - 1)
    iz = np.clip(np.round((Z - axes[2][0]) / res_p).astype(int), 0, len(axes[2]) - 1)
    m = prof[ix, iz] & (Y >= 0) & (Y <= PIN_T)
    r2 = X ** 2 + Z ** 2
    m &= ~((r2 <= (SPLINE_D / 2) ** 2) & (Y <= SPLINE_LEN))          # spline socket
    m &= ~(r2 <= 1.15 ** 2)                                         # M2 screw
    m &= ~((r2 <= 2.15 ** 2) & (Y >= SPLINE_LEN + 1.0))             # counterbore
    return m

pinion = mc_mesh(pinion_fn, lo_p, hi_p, res_p)
# print flat: Y -> Z
pinion = pinion[:, :, [0, 2, 1]]; pinion = pinion[:, [0, 2, 1]]


# ======================= RACK (local: z=0 bottom) =======================
def rack_fn(X, Y, Z):
    zin = (Z >= 0) & (Z <= RACK_LEN)
    body = (X >= x_rack_root) & (X <= x_rack_back) & (Y >= y_rack0) & (Y <= y_rack1)
    rail = (X >= x_tip) & (X <= x_rack_root) & (Y >= y_teeth1) & (Y <= y_rack1)
    d = X - rp
    hw = pitch / 4 - BACKLASH + d * tanpa
    zz = np.mod(Z - 0.5 * pitch, pitch) - pitch / 2
    teeth = (X >= x_tip) & (X <= x_rack_root + 0.01) & (Y >= y_rack0) & (Y <= y_teeth1) & (np.abs(zz) <= hw)
    m = zin & (body | rail | teeth)
    m &= ~(cyl(X, Y, bore_x, bore_y, BORE_D) & (Z >= BOTTOM_WALL))
    m &= ~cyl(X, Y, bore_x, bore_y, STEM_D + 0.5)
    return m

rack = mc_mesh(rack_fn, (x_tip, y_rack0, 0), (x_rack_back, y_rack1, RACK_LEN), 0.12)
rack -= np.array([x_tip, y_rack0, 0])


# ======================= CAP =======================
def cap_fn(X, Y, Z):
    head = cyl(X, Y, 0, 0, 7.0) & (Z >= 0) & (Z <= 1.2) & (X <= 3.4) & (X >= -3.4)
    pin = cyl(X, Y, 0, 0, BORE_D - 0.2) & (Z >= 0) & (Z <= 1.2 + CAP_PIN_L)
    return head | pin
cap = mc_mesh(cap_fn, (-3.5, -3.5, 0), (3.5, 3.5, 1.2 + CAP_PIN_L), 0.1)


# ======================= PLUNGERS =======================
def make_plunger(P):
    stem_len = BOTTOM_WALL + P
    total = SHOULDER_H + stem_len
    def fn(X, Y, Z):
        sh = cyl(X, Y, 0, 0, SHOULDER_D) & (Z >= 0) & (Z <= SHOULDER_H)
        st = cyl(X, Y, 0, 0, STEM_D) & (Z >= 0) & (Z <= total - 0.8)
        tip = ((X ** 2 + Y ** 2 + (Z - (total - 1.5)) ** 2) <= 1.5 ** 2) & (Z >= total - 1.5)
        loc = cyl(X, Y, 0, 0, 2.0) & (Z <= 0) & (Z >= -2.0)     # spring locator
        return sh | st | tip | loc
    t = mc_mesh(fn, (-2.2, -2.2, -2.0), (2.2, 2.2, total), 0.09)
    t[:, :, 2] += 2.0
    return t


# ======================= WRITE =======================
results = {}
def save(name, t):
    t = np.asarray(t, float)
    t[:, :, 2] -= t[:, :, 2].min()
    n = write_stl(os.path.join(OUT, name), t)
    results[name] = (n, check_manifold(t), np.ptp(t.reshape(-1, 3), axis=0))

save("1_housing_glue_on.stl", housing)
save("2_rack.stl", rack)
save("3_pinion.stl", pinion)
save("4_rack_cap.stl", cap)
for h in BUTTON_HEIGHTS:
    P = Z_STOP + COMPRESSION - h
    save(f"5_plunger_button_{h}mm.stl", make_plunger(P))

for k, (n, bad, size) in results.items():
    print(f"{k:32s} tris={n:7d} open_edges={bad:4d} size={np.round(size, 1)}")

# geometry summary for README / preview
print(f"firmware angles rest={REST_ANGLE} push={PUSH_ANGLE} -> rack stroke {STROKE:.2f} mm, "
      f"plunger {GAP_AT_REST:.2f} mm above button at rest, {COMPRESSION} mm spring compression pressed")
