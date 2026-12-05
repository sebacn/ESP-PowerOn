"""Mesh helpers: binary STL writer, manifold check, exact mesher for unions of
axis-aligned boxes, and a voxel + marching-cubes mesher for curved parts."""
import struct
import numpy as np
from scipy import ndimage
from skimage import measure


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


def check_manifold(tris, dec=6):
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
def box_mesh(adds, cuts, adds_after=(), extra=((), (), ())):
    """Watertight mesh of union(adds) minus union(cuts), plus union(adds_after).
    extra: additional grid planes (xs, ys, zs) that subdivide the faces, e.g. for rounding."""
    rnd = lambda bs: [tuple(round(float(c), 5) for c in b) for b in bs]
    adds, cuts, adds_after = rnd(adds), rnd(cuts), rnd(adds_after)
    allb = list(adds) + list(cuts) + list(adds_after)
    ex = [{round(float(c), 5) for c in e} for e in extra]
    xs = sorted({b[i] for b in allb for i in (0, 1)} | ex[0])
    ys = sorted({b[i] for b in allb for i in (2, 3)} | ex[1])
    zs = sorted({b[i] for b in allb for i in (4, 5)} | ex[2])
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


# ---------- rounded outer edges ----------
ROUND_STEPS = 6   # facets per 45 degrees of a fillet


def fillet_planes(lo, hi, r_lo, r_hi, n=ROUND_STEPS):
    """Grid planes inside each fillet zone, spaced so the facets span equal angles."""
    out = ([], [], [])
    for a in range(3):
        for b, r, sgn in ((lo[a], r_lo[a], 1), (hi[a], r_hi[a], -1)):
            if r > 0:
                out[a].extend(b + sgn * (r - r * np.tan(np.radians(45.0 * k / n))) for k in range(n + 1))
    return out


def round_edges(tris, lo, hi, r_lo, r_hi, where=None):
    """Turn the edges of the outer box lo..hi into fillets by moving vertices.
    r_lo / r_hi: fillet radius on the low / high face of each axis (0 = leave square).
    Each corner square of the cross-section (concentric squares inside it) is mapped
    onto the quarter disc (concentric arcs), so cut-outs that cross the zone stay
    planar and the mesh keeps its topology (still watertight)."""
    v = tris.reshape(-1, 3).astype(float).copy()
    lo, hi, r_lo, r_hi = map(lambda a: np.asarray(a, float), (lo, hi, r_lo, r_hi))
    inner_lo = np.where(r_lo > 0, lo + r_lo, -np.inf)
    inner_hi = np.where(r_hi > 0, hi - r_hi, np.inf)
    c = np.clip(v, inner_lo, inner_hi)
    d = v - c
    rad = np.where(d < 0, np.where(r_lo > 0, r_lo, 1.0), np.where(r_hi > 0, r_hi, 1.0))
    e = d / rad
    m = np.abs(e).max(1)
    n = np.linalg.norm(e, axis=1)
    sel = (n > 1e-12) & np.all(v >= lo - 1e-6, 1) & np.all(v <= hi + 1e-6, 1)
    if where is not None:
        sel &= where(v)
    f = np.ones(len(v))
    f[sel] = m[sel] / n[sel]
    v = c + d * f[:, None]
    return v.reshape(tris.shape)


def rounded_box_mesh(adds, cuts, spec):
    """box_mesh plus fillets. spec: list of dicts with lo, hi, r_lo, r_hi and an optional
    vertex filter 'where'; their fillet planes are all added to the grid first."""
    extra = ([], [], [])
    for z in spec:
        for a, pl in enumerate(fillet_planes(z["lo"], z["hi"], z["r_lo"], z["r_hi"])):
            extra[a].extend(pl)
        for a, pl in enumerate(z.get("planes", ((), (), ()))):
            extra[a].extend(pl)
    t = box_mesh(adds, cuts, extra=extra)
    for z in spec:
        t = round_edges(t, z["lo"], z["hi"], z["r_lo"], z["r_hi"], z.get("where"))
    return t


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




def sdf_mesh(fn, lo, hi, res=0.1):
    """Smooth mesh of {fn <= 0} for a signed distance field fn(X, Y, Z) (mm, negative inside).
    Marching cubes on the distance itself puts each vertex on the true surface, so flat and
    curved faces come out smooth, without the voxel steps of an occupancy grid."""
    # shift the grid off round numbers so flat faces never pass exactly through grid nodes
    lo = np.array(lo, float) - 3 * res - res * np.array([0.3719, 0.4127, 0.2903])
    hi = np.array(hi, float) + 3 * res
    axes = [np.arange(l, h + res, res) for l, h in zip(lo, hi)]
    X, Y, Z = np.meshgrid(*axes, indexing="ij")
    field = -np.asarray(fn(X, Y, Z), dtype=np.float64)
    field[0], field[-1], field[:, 0], field[:, -1], field[:, :, 0], field[:, :, -1] = -1, -1, -1, -1, -1, -1
    v, f, _, _ = measure.marching_cubes(field, 0.0, spacing=(res, res, res))
    v += lo
    # weld vertices closer than 0.1 um and drop the slivers that collapse
    q = np.round(v / 1e-4).astype(np.int64)
    _, first, inv = np.unique(q, axis=0, return_index=True, return_inverse=True)
    f = inv.reshape(-1)[f]
    f = f[(f[:, 0] != f[:, 1]) & (f[:, 1] != f[:, 2]) & (f[:, 2] != f[:, 0])]
    t = v[first][f]
    return t[:, [0, 2, 1]]
