"""Export the assembled parts for the 3D viewer: viewer/assembly.json.
Meshes are in physical coordinates (design x mirrored) converted to three.js
axes: X = x, Y = z (up), Z = -y (the panel is at Z = 0, the front faces -Z).
Parts A, B and the horn are exported at the contact pose; the viewer turns
them about the servo axis."""
import base64
import json
import os
import numpy as np
import geometry as g
from meshing import box_mesh, mc_mesh, sdf_mesh, rounded_box_mesh

OUT = os.path.join(g.OUT_DIR, "viewer")
os.makedirs(OUT, exist_ok=True)


def to_three(t):
    t = np.asarray(t, float).copy()
    t[:, :, 0] *= -1                     # mirror to the physical part
    t = t[:, [0, 2, 1]]                  # fix winding after the mirror
    x, y, z = t[..., 0], t[..., 1], t[..., 2]
    return np.stack([x, z, -y], axis=-1)


def pack(t):
    v = np.round(t.reshape(-1, 3) * 100).astype(np.int32)       # 0.01 mm
    uniq, idx = np.unique(v, axis=0, return_inverse=True)
    idx = idx.reshape(-1).astype(np.uint32)
    assert np.abs(uniq).max() < 32767
    return dict(pos=base64.b64encode(uniq.astype(np.int16).tobytes()).decode(),
                idx=base64.b64encode(idx.tobytes()).decode(), n=int(len(uniq)), tris=int(len(idx) // 3))


def boxes_fn(adds, cuts=()):
    return lambda X, Y, Z: g.boxes_in(X, Y, Z, adds) & ~g.boxes_in(X, Y, Z, list(cuts))


def cyl_fn(axis, c, r, a0, a1):
    """Cylinder along 'y' or 'z' (design frame); c = centre of the other two axes."""
    def f(X, Y, Z):
        if axis == "y":
            return ((X - c[0]) ** 2 + (Z - c[1]) ** 2 <= r * r) & (Y >= a0) & (Y <= a1)
        if axis == "z":
            return ((X - c[0]) ** 2 + (Y - c[1]) ** 2 <= r * r) & (Z >= a0) & (Z <= a1)
        return ((Y - c[0]) ** 2 + (Z - c[1]) ** 2 <= r * r) & (X >= a0) & (X <= a1)
    return f


parts = []


def add(name, label, group, color, t, opacity=1.0, metal=0.0):
    p = pack(to_three(t))
    p.update(name=name, label=label, group=group, color=color, opacity=opacity, metal=metal)
    parts.append(p)
    print(f"{name:14s} {p['tris']:7d} tris")


R = max(g.A_REACH, g.R_TIP) + 3
# enclosure
for laptop, name in ((False, "base_panel"), (True, "base_laptop")):
    a, c = g.base_boxes(laptop)
    add(name, "Base (laptop, desk foot)" if laptop else "Base (panel)", "static", "#c9c6bd", rounded_box_mesh(a, c, g.base_round_spec(laptop)))
add("lid", "Lid", "static", "#aeb6c9", rounded_box_mesh(g.lid_boxes(), g.lid_cuts(), g.lid_round_spec()))
# pusher
add("part_a", "Part A (on horn)", "A", "#ef8a4a",
    sdf_mesh(lambda X, Y, Z: g.part_a_sdf(X, Y, Z, 0.0), (g.X_SHAFT_END - 0.5, g.YC - R, g.ZC - R), (g.X_A1 + 0.5, g.YC + R, g.ZC + R), 0.24))
add("part_b", "Part B (finger)", "B", "#7b6ff0",
    sdf_mesh(lambda X, Y, Z: g.part_b_sdf(X, Y, Z, 0.0), (g.X_B0 - 0.5, g.YC - R, g.ZC - R), (g.X_A0 + g.CH_D, g.YC + R, g.ZC + R), 0.22))
add("horn", "Servo horn (cut)", "A", "#f4f4f2", sdf_mesh(g.horn_sdf, (g.X_A1 - 2, g.YC - 15, g.ZC - 15), (g.X_TOWER, g.YC + 15, g.ZC + 15), 0.2))
# ---- simple shapes built in the browser (design-frame boxes / cylinders) ----
prims = []


def box(name, label, group, color, x0, x1, y0, y1, z0, z1, opacity=1.0, metal=0.0):
    # design (x, y, z) -> physical x mirrored -> three (X, Y, Z) = (x, z, -y)
    cx, cy, cz = -(x0 + x1) / 2, (z0 + z1) / 2, -(y0 + y1) / 2
    prims.append(dict(kind="box", name=name, label=label, group=group, color=color, opacity=opacity, metal=metal,
                      c=[cx, cy, cz], s=[x1 - x0, z1 - z0, y1 - y0]))


def cyl(name, label, group, color, axis, c, r, a0, a1, opacity=1.0, metal=0.0):
    if axis == "y":       # design y -> three Z
        cen, ax = [-c[0], c[1], -(a0 + a1) / 2], "z"
    elif axis == "z":     # design z -> three Y
        cen, ax = [-c[0], (a0 + a1) / 2, -c[1]], "y"
    else:                 # design x -> three X
        cen, ax = [-(a0 + a1) / 2, c[1], -c[0]], "x"
    prims.append(dict(kind="cyl", name=name, label=label, group=group, color=color, opacity=opacity, metal=metal,
                      c=cen, axis=ax, r=r, h=a1 - a0))


# SG90 (static)
box("servo", "SG90 servo", "static", "#2f56c8", g.X_CASE_TOP, g.X_SV_BOTTOM, g.SV_Y0, g.SV_Y1, g.SV_Z0, g.SV_Z1)
box("servo", "SG90 servo", "static", "#2f56c8", g.X_TAB_TOP, g.X_TAB_TOP + g.TAB_T, g.SV_Y0, g.SV_Y1, g.TAB_Z0, g.TAB_Z1)
cyl("servo", "SG90 servo", "static", "#2f56c8", "x", (g.YC, g.ZC), g.SV_W / 2 - 0.1, g.X_TOWER, g.X_CASE_TOP)
cyl("servo", "SG90 servo", "static", "#e9e9e6", "x", (g.YC, g.ZC), 2.35, g.X_A1, g.X_TOWER)
box("servo", "SG90 servo", "static", "#d18a2c", g.X_SV_BOTTOM - 4, g.X_SV_BOTTOM - 1, g.SV_Y0 + 3, g.SV_Y0 + 6, g.SV_Z0 - 4, g.SV_Z0)
# D1 mini, mounted flipped: ESP-12F, USB and reset button face the back plate
mz = (g.D1_Z0 + g.D1_Z1) / 2
P0, P1 = g.D1_PCB_Y, g.D1_PCB_Y + g.D1_PCB_T
TALL = g.VARIANT == "tall"
if g.VARIANT == "upright":   # standing, turned over: ESP-12F toward the lid; USB (top), CH340, reset (right) toward the back plate
    xc = (g.D1_X0 + g.D1_X1) / 2
    box("d1", "WeMos D1 mini (upright, turned over)", "static", "#1f6a8f", g.D1_X0, g.D1_X1, P0, P1, g.D1_Z0, g.D1_Z1 - g.D1_NOTCH_L)
    box("d1", "WeMos D1 mini (upright, turned over)", "static", "#1f6a8f", g.D1_X0, g.D1_X1 - g.D1_NOTCH_D, P0, P1, g.D1_Z1 - g.D1_NOTCH_L, g.D1_Z1)
    box("d1", "ESP-12F (faces the lid)", "static", "#b9bec4", g.D1_X0 + 4.8, g.D1_X0 + 20.8, P1, P1 + 3.2, g.D1_Z0 + 11, g.D1_Z0 + 27, metal=0.6)
    box("d1", "ESP-12F antenna", "static", "#3c4a3a", g.D1_X0 + 4.8, g.D1_X0 + 20.8, P1, P1 + 0.8, g.D1_Z0 + 3, g.D1_Z0 + 11)
    box("d1", "micro-USB (through the top wall)", "static", "#8d9096", xc - 4, xc + 4, P0 - 3, P0, g.D1_Z1 - 5.5, g.D1_Z1 + 0.5, metal=0.6)
    box("d1", "Reset button, in the PCB notch (push through the right-wall slot)", "static", "#111111", g.D1_X1 - g.D1_NOTCH_D - 1.5, g.D1_X1,
        P0 - g.D1_RST_T, P0, g.RST_Z - g.D1_RST_W / 2, g.RST_Z + g.D1_RST_W / 2)
    box("d1", "CH340 (faces the back plate)", "static", "#222222", g.D1_X0 + 8, g.D1_X0 + 18, P0 - 1.6, P0, g.D1_Z0 + 12, g.D1_Z0 + 22)
    for i in range(8):
        for xx in (g.D1_X0 + g.D1_PIN_IN, g.D1_X1 - g.D1_PIN_IN):
            cyl("d1", "WeMos D1 mini pin", "static", "#d4af37", "y", (xx, g.D1_Z0 + g.D1_PIN0 + i * 2.54), 0.7, P0 - 0.05, P1 + 0.05, metal=0.8)
else:
    name = "WeMos D1 mini (flipped)" if TALL else "WeMos D1 mini"
    box("d1", name, "static", "#1f6a8f", g.D1_X0, g.D1_X1 - g.D1_NOTCH_L, P0, P1, g.D1_Z0, g.D1_Z1)
    box("d1", name, "static", "#1f6a8f", g.D1_X1 - g.D1_NOTCH_L, g.D1_X1, P0, P1, g.D1_Z0, g.D1_Z1 - g.D1_NOTCH_D)
    box("d1", "ESP-12F (faces the back plate)", "static", "#b9bec4", g.D1_X0 + 11, g.D1_X0 + 27, P0 - 3.2, P0, g.D1_Z0 + 4.8, g.D1_Z0 + 20.8, metal=0.6)
    box("d1", "ESP-12F antenna (antenna end, left)", "static", "#3c4a3a", g.D1_X0 + 3, g.D1_X0 + 11, P0 - 0.8, P0, g.D1_Z0 + 4.8, g.D1_Z0 + 20.8)
    uy = (P0 - 3, P0) if TALL else (P1, P1 + 3)        # tall: USB toward the back plate; wide: toward the lid
    box("d1", "micro-USB", "static", "#8d9096", g.D1_X1 - 5.5, g.D1_X1 + 0.5, *uy, mz - 4, mz + 4, metal=0.6)
    box("d1", "Reset button, in the PCB notch (push through the top-wall slot)", "static", "#111111", g.RST_X - g.D1_RST_W / 2, g.RST_X + g.D1_RST_W / 2,
        *((P0 - g.D1_RST_T, P0) if TALL else (P1, P1 + g.D1_RST_T)), g.D1_Z1 - g.D1_NOTCH_D - 1.5, g.D1_Z1)
    box("d1", "CH340 (faces the lid)", "static", "#222222", g.D1_X0 + 10, g.D1_X0 + 20, P1, P1 + 1.6, g.D1_Z0 + 8, g.D1_Z0 + 14)
    for i in range(8):
        for zz in (g.D1_Z0 + g.D1_PIN_IN, g.D1_Z1 - g.D1_PIN_IN):
            cyl("d1", "WeMos D1 mini pin", "static", "#d4af37", "y", (g.D1_X0 + g.D1_PIN0 + i * 2.54, zz), 0.7, P0 - 0.05, P1 + 0.05, metal=0.8)
# photoresistor, C1, PTC, wires hint
cyl("ldr", "Photoresistor", "static", "#d9b24a", "y", (g.LED_DX, 0.0), 2.5, g.PLATE, g.PLATE + 3.5)
for dx in (-1.2, 1.2):
    cyl("ldr", "Photoresistor", "static", "#cfcfcf", "y", (g.LED_DX + dx, 0.0), 0.25, g.PLATE + 3.5, g.PLATE + 14, metal=0.7)
c1y = g.PLATE + 1 + 5
cyl("c1", "C1 470-1000 uF", "static", "#2b2b2b", "z", (g.C1_X, c1y), 5.0, g.C1_Z0 + 1.5, g.C1_Z0 + 18.5)
cyl("c1", "C1 470-1000 uF", "static", "#c9c9c9", "z", (g.C1_X, c1y), 4.2, g.C1_Z0 + 18.5, g.C1_Z0 + 18.9, metal=0.6)
if TALL:
    box("ptc", "F1 PTC", "static", "#e0b12a", g.C1_X - 3.5, g.C1_X + 3.5, g.PLATE + 2, g.PLATE + 5, g.C1_Z1 + 3, g.C1_Z1 + 10)
else:   # above the servo, where the wide box has room
    box("ptc", "F1 PTC", "static", "#e0b12a", g.X_SV_BOTTOM - 12, g.X_SV_BOTTOM - 5, g.PLATE + 1, g.PLATE + 4, g.SV_Z1 + 1.5, g.SV_Z1 + 8.5)
# PC front panel, tape, button, LED
box("pc", "PC front panel", "pc", "#3a3a3d", g.X_OUT0 - 25, g.X_OUT1 + 25, -5.0, -1.0, g.Z_OUT0 - 20, g.Z_OUT1 + 15, opacity=0.55)
box("pc", "PC front panel", "pc", "#e8dcb4", g.X_OUT0, g.X_OUT1, -1.0, -0.05, g.Z_OUT0, g.Z_OUT1, opacity=0.45)
cyl("pc", "PC front panel", "pc", "#5a5d63", "y", (0.0, 0.0), 4.4, -1.0, 0.0, metal=0.4)
cyl("pc", "PC front panel", "pc", "#7fd0ff", "y", (g.LED_DX, 0.0), 0.9, -1.6, -0.9)

meta = dict(
    pivot=[0.0, g.ZC, -g.YC],
    spring=dict(x=-(g.X_A0 + g.CH_D / 2), r=g.R_S, od=g.SPRING_OD, wire=g.SPRING_WIRE, free=g.SPRING_L,
                tab1=g.TAB1, e1=g.E1, preload=g.PRELOAD, coils=7),
    rest=g.REST_ANGLE, push=g.PUSH_ANGLE, rest_to_contact=g.REST_TO_CONTACT, overtravel=g.OVERTRAVEL,
    r_tip=g.R_TIP, tip_gap_rest=round(float(9.3), 1),
    size=[round(g.X_OUT1 - g.X_OUT0, 1), round(g.Z_OUT1 - g.Z_OUT0, 1), round(g.DEPTH + g.LID_T, 1)],
    depth=g.DEPTH, foot=g.FOOT_LEN, above_lid=round(max(0.0, g.YC + g.A_REACH - g.DEPTH - g.LID_T), 1),
)
with open(os.path.join(OUT, "assembly.json"), "w") as f:
    json.dump(dict(meta=meta, parts=parts, prims=prims), f, separators=(",", ":"))
print("assembly.json", round(os.path.getsize(os.path.join(OUT, "assembly.json")) / 1e6, 2), "MB")
