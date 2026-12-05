"""1:1 A4 drawings of small STL parts: top, side and bottom view, one page per part.
python3 stl_views_a4.py out.pdf part1.stl "Title 1" [part2.stl "Title 2" ...]

The views are hidden-line drawings rendered from a depth buffer: outline in bold,
visible edges (depth steps and creases) in thin lines, on a light grey fill."""
import sys, struct, datetime
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.backends.backend_pdf import PdfPages
from scipy import ndimage
from skimage import measure, morphology

RES = 0.025                     # mm per pixel of the depth buffer (~1000 dpi)


def load(path):
    raw = open(path, "rb").read()
    n = struct.unpack("<I", raw[80:84])[0]
    rec = np.frombuffer(raw[84:84 + n * 50], dtype=[("n", "<f4", 3), ("v", "<f4", (3, 3)), ("a", "<u2")])
    return rec["v"].astype(float)


def render(T, u_ax, v_ax, d_ax, u_sign=1, d_sign=1):
    """Orthographic depth buffer. Screen u = u_sign * axis u_ax, v = axis v_ax,
    depth = d_sign * axis d_ax (smaller = nearer the viewer)."""
    U = u_sign * T[:, :, u_ax]; V = T[:, :, v_ax]; D = d_sign * T[:, :, d_ax]
    u0, v0 = U.min() - 1, V.min() - 1
    nu = int(np.ceil((U.max() + 1 - u0) / RES)); nv = int(np.ceil((V.max() + 1 - v0) / RES))
    zb = np.full(nv * nu, np.inf)
    nb = np.zeros((nv * nu, 3))
    nrm = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0])
    nrm /= np.linalg.norm(nrm, axis=1, keepdims=True) + 1e-12
    pu = (U - u0) / RES - 0.5; pv = (V - v0) / RES - 0.5          # pixel-centre coordinates
    i0 = np.floor(pu.min(1)).astype(int); i1 = np.ceil(pu.max(1)).astype(int)
    j0 = np.floor(pv.min(1)).astype(int); j1 = np.ceil(pv.max(1)).astype(int)
    a, b, c = np.stack([pu[:, 0], pv[:, 0]], 1), np.stack([pu[:, 1], pv[:, 1]], 1), np.stack([pu[:, 2], pv[:, 2]], 1)
    den = (b[:, 1] - c[:, 1]) * (a[:, 0] - c[:, 0]) + (c[:, 0] - b[:, 0]) * (a[:, 1] - c[:, 1])
    ok = np.abs(den) > 1e-12
    W = int((i1 - i0).max()) + 1; H = int((j1 - j0).max()) + 1
    for di in range(W):
        for dj in range(H):
            x = i0 + di; y = j0 + dj
            m = ok & (x <= i1) & (y <= j1)
            l1 = ((b[:, 1] - c[:, 1]) * (x - c[:, 0]) + (c[:, 0] - b[:, 0]) * (y - c[:, 1])) / np.where(ok, den, 1)
            l2 = ((c[:, 1] - a[:, 1]) * (x - c[:, 0]) + (a[:, 0] - c[:, 0]) * (y - c[:, 1])) / np.where(ok, den, 1)
            l3 = 1 - l1 - l2
            m &= (l1 >= -1e-9) & (l2 >= -1e-9) & (l3 >= -1e-9)
            if not m.any():
                continue
            z = l1 * D[:, 0] + l2 * D[:, 1] + l3 * D[:, 2]
            idx = (y * nu + x)[m]; zz = z[m]
            order = np.argsort(-zz)                                   # far first, near last wins
            idx, zz, nn = idx[order], zz[order], nrm[m][order]
            better = zz < zb[idx]
            zb[idx[better]] = zz[better]; nb[idx[better]] = nn[better]
            # duplicates inside one batch: the last write (nearest) wins thanks to the sort
    zb = zb.reshape(nv, nu); nb = nb.reshape(nv, nu, 3)
    return zb, nb, u0, v0


def edges(zb, nb):
    solid = np.isfinite(zb)
    solid = ndimage.binary_closing(solid, iterations=2) & ndimage.binary_fill_holes(solid) | solid
    z = np.where(np.isfinite(zb), zb, np.nan)
    zc = np.nan_to_num(z, nan=np.nanmax(z) + 50)
    step = np.zeros_like(solid)
    for sh in ((0, 1), (1, 0)):
        d = np.abs(zc - np.roll(zc, sh, (0, 1)))
        step |= d > 0.25
    # creases: normal angle between neighbours
    n = nb / (np.linalg.norm(nb, axis=2, keepdims=True) + 1e-12)
    n = ndimage.uniform_filter(n, size=(3, 3, 1))
    n /= np.linalg.norm(n, axis=2, keepdims=True) + 1e-12
    crease = np.zeros_like(solid)
    for sh in ((0, 2), (2, 0)):
        dot = (n * np.roll(n, sh, (0, 1))).sum(2)
        crease |= dot < np.cos(np.radians(28))
    inner = (step | crease) & ndimage.binary_erosion(solid, iterations=2)
    inner = morphology.skeletonize(inner)
    lab, k = ndimage.label(inner, structure=np.ones((3, 3)))       # 8-connected, so diagonal lines stay whole
    keep = np.bincount(lab.ravel(), minlength=k + 1) >= 60; keep[0] = False
    inner = keep[lab]
    outline = solid & ~ndimage.binary_erosion(solid)
    return solid, inner, outline


def draw_view(ax, T, spec, ox, oy, label):
    zb, nb, u0, v0 = render(T, *spec)
    solid, inner, outline = edges(zb, nb)
    nv, nu = solid.shape
    img = np.ones((nv, nu, 4)); img[..., 3] = 0
    img[solid] = (0.9, 0.9, 0.9, 1)
    thin = ndimage.binary_dilation(inner, iterations=3)          # ~0.15 mm lines
    img[thin] = (0, 0, 0, 1)
    bold = ndimage.binary_dilation(outline, iterations=6)         # ~0.3 mm lines
    img[bold] = (0, 0, 0, 1)
    jj, ii = np.nonzero(solid)
    um0, um1 = u0 + ii.min() * RES, u0 + (ii.max() + 1) * RES
    vm0, vm1 = v0 + jj.min() * RES, v0 + (jj.max() + 1) * RES
    # place so the part's bounding box starts at (ox, oy)
    sx, sy = ox - um0, oy - vm0
    ax.imshow(img, origin="lower", extent=(u0 + sx, u0 + nu * RES + sx, v0 + sy, v0 + nv * RES + sy),
              interpolation="nearest", zorder=2)
    w, h = um1 - um0, vm1 - vm0
    K = dict(color="black")
    ax.text(ox, oy + h + 3.0, label, fontsize=8, weight="bold")
    # overall dimensions
    yb = oy - 5
    ax.plot([ox, ox], [oy - 0.8, yb - 1], lw=0.3, **K); ax.plot([ox + w, ox + w], [oy - 0.8, yb - 1], lw=0.3, **K)
    ax.annotate("", (ox, yb), (ox + w, yb), arrowprops=dict(arrowstyle="<->", lw=0.6, shrinkA=0, shrinkB=0, color="black"))
    ax.text(ox + w / 2, yb - 3.2, f"{w:.1f}", ha="center", fontsize=7)
    xr = ox + w + 5
    ax.plot([ox + w + 0.8, xr + 1], [oy, oy], lw=0.3, **K); ax.plot([ox + w + 0.8, xr + 1], [oy + h, oy + h], lw=0.3, **K)
    ax.annotate("", (xr, oy), (xr, oy + h), arrowprops=dict(arrowstyle="<->", lw=0.6, shrinkA=0, shrinkB=0, color="black"))
    ax.text(xr + 1.2, oy + h / 2, f"{h:.1f}", va="center", fontsize=7, rotation=90)
    return w, h


def page(pdf, path, title):
    T = load(path)
    T -= T.reshape(-1, 3).min(0)            # bed corner at the origin, z = 0 on the bed
    size = np.ptp(T.reshape(-1, 3), 0)
    fig = plt.figure(figsize=(210 / 25.4, 297 / 25.4))
    ax = fig.add_axes([0, 0, 1, 1]); ax.set_xlim(0, 210); ax.set_ylim(0, 297); ax.set_aspect("equal"); ax.axis("off")
    ax.text(105, 284, title, ha="center", fontsize=13, weight="bold")
    ax.text(105, 278, f"{path.split('/')[-1]}  -  scale 1:1  -  mm  -  part {size[0]:.1f} x {size[1]:.1f} x {size[2]:.1f} "
            "(X x Y x height as printed)", ha="center", fontsize=7.5)
    views = [  # (screen u axis, v axis, depth axis, u sign, depth sign), label
        ((0, 1, 2, 1, -1), "TOP VIEW  (as printed, looking down on it)"),
        ((0, 2, 1, 1, 1), "SIDE VIEW  (looking along +Y; the bed is at the bottom)"),
        ((0, 1, 2, -1, 1), "BOTTOM VIEW  (the face on the print bed, seen from below)"),
    ]
    ox = (210 - size[0]) / 2 - 5
    y = 262
    for spec, label in views:
        h = size[1] if spec[1] == 1 else size[2]
        y -= h + 4
        draw_view(ax, T, spec, ox, y, label)
        y -= 16
    # scale check
    sb = 30
    ax.text(20, sb + 6, "SCALE CHECK: this bar must measure exactly 100 mm", fontsize=7, weight="bold")
    ax.plot([20, 120], [sb, sb], lw=1.0, color="black")
    for k in range(11):
        ax.plot([20 + 10 * k, 20 + 10 * k], [sb, sb + (3 if k % 5 == 0 else 1.8)], lw=0.6, color="black")
    ax.add_patch(plt.Rectangle((150, sb - 8), 40, 40, fill=False, lw=0.8))
    ax.text(170, sb + 12, "40 x 40 mm", ha="center", va="center", fontsize=7)
    ax.text(20, 12, "Print at 100 % / 'Actual size' (no 'Fit to page'); check the bar and the square.\n"
            "Bold: outline of the part in that view.  Thin: visible edges.  Hidden edges are not drawn.",
            fontsize=6.5, va="bottom")
    ax.text(190, 12, datetime.date.today().isoformat(), ha="right", fontsize=6.5)
    pdf.savefig(fig); plt.close(fig)


if __name__ == "__main__":
    out = sys.argv[1]; args = sys.argv[2:]
    with PdfPages(out) as pdf:
        for i in range(0, len(args), 2):
            page(pdf, args[i], args[i + 1])
    print("written", out)
