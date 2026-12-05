"""Write the enclosure and pusher STL files to stl/.  python3 make_stl.py"""
import os
import numpy as np
import geometry as g
from meshing import rounded_box_mesh, sdf_mesh, write_stl, check_manifold

OUT = os.path.join(g.OUT_DIR, "stl")
os.makedirs(OUT, exist_ok=True)


def rot_x(t, deg):
    a = np.radians(deg); c, s = np.cos(a), np.sin(a)
    m = np.array([[1, 0, 0], [0, c, -s], [0, s, c]])
    return t @ m.T


def rot_y(t, deg):
    a = np.radians(deg); c, s = np.cos(a), np.sin(a)
    m = np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]])
    return t @ m.T


def mirror_x(t):
    """Design frame -> physical part. The design frame has +x to the right as seen
    facing the PC, which is left-handed; negate x (and fix the winding)."""
    t = t.copy(); t[:, :, 0] *= -1
    return t[:, [0, 2, 1]]


def to_bed(t):
    v = t.reshape(-1, 3)
    lo, hi = v.min(0), v.max(0)
    return t - np.array([(lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2, lo[2]])


def part_a_mesh(res=0.14):
    lo = (g.X_SHAFT_END - 0.5, g.YC - g.A_REACH - 0.5, g.ZC - g.A_REACH - 0.5)
    hi = (g.X_A1 + 0.5, g.YC + g.A_REACH + 0.5, g.ZC + g.A_REACH + 0.5)
    return sdf_mesh(lambda X, Y, Z: g.part_a_sdf(X, Y, Z, 0.0), lo, hi, res)


def part_b_mesh(res=0.14):
    reach = max(g.A_R, g.R_TIP) + 2.5
    lo = (g.X_B0 - 0.5, g.YC - reach, g.ZC - reach)
    hi = (g.X_A0 + g.CH_D, g.YC + g.A_R + 0.5, g.ZC + g.A_R + 0.5)
    return sdf_mesh(lambda X, Y, Z: g.part_b_sdf(X, Y, Z, 0.0), lo, hi, res)


def main():
    parts = {}
    for name, laptop in (("1_base_panel.stl", False), ("1_base_laptop.stl", True)):
        adds, cuts = g.base_boxes(laptop)
        parts[name] = to_bed(rot_x(mirror_x(rounded_box_mesh(adds, cuts, g.base_round_spec(laptop))), 90))       # back plate on the bed
    parts["2_lid.stl"] = to_bed(rot_x(mirror_x(rounded_box_mesh(g.lid_boxes(), g.lid_cuts(), g.lid_round_spec())), -90))  # outer face on the bed
    parts["3_pusher_part_A.stl"] = to_bed(rot_y(mirror_x(part_a_mesh()), -90))     # horn-pocket face on the bed
    parts["4_pusher_part_B.stl"] = to_bed(rot_y(mirror_x(part_b_mesh()), 90))    # flat face on the bed
    for name, t in parts.items():
        n = write_stl(os.path.join(OUT, name), t)
        size = np.ptp(t.reshape(-1, 3), axis=0)
        print(f"{name:26s} tris={n:7d} open_edges={check_manifold(t):3d} size={np.round(size, 1)}")
    print(g.summary())


if __name__ == "__main__":
    main()
