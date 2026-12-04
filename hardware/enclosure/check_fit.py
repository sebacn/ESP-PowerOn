"""Voxel interference check of the assembled enclosure over the servo travel.

Poses (servo angle from include/config.h):
  rest     servo at restAngle; spring preloaded, tab on end wall E2
  contact  finger touches the button top
  pressed  servo at pushAngle; B held by the button, A turned OVERTRAVEL further
Run: python3 check_fit.py
"""
import numpy as np
import geometry as g

RES = 0.2
ax = [np.arange(g.X_OUT0 - 1, g.X_OUT1 + 1, RES),
      np.arange(-1.5, max(g.DEPTH + g.LID_T, g.YC + g.A_REACH) + 1, RES),
      np.arange(g.Z_OUT0 - 1, g.Z_OUT1 + 1, RES)]
X, Y, Z = np.meshgrid(*ax, indexing="ij")

adds, cuts = g.base_boxes(laptop=False)
BASE = g.boxes_in(X, Y, Z, adds) & ~g.boxes_in(X, Y, Z, cuts)
LID = g.boxes_in(X, Y, Z, g.lid_boxes()) & ~g.boxes_in(X, Y, Z, g.lid_cuts())
SERVO = g.servo_model(X, Y, Z)
D1 = g.d1_model(X, Y, Z)
SOLIDS = {"base": BASE, "lid": LID, "servo": SERVO, "D1 mini": D1}

fails = 0


def report(name, n):
    global fails
    ok = n == 0
    fails += 0 if ok else 1
    print(f"  {'ok ' if ok else 'HIT'} {name}: {n} voxels")


print("static parts")
names = list(SOLIDS)
for i in range(len(names)):
    for j in range(i + 1, len(names)):
        report(f"{names[i]} vs {names[j]}", int((SOLIDS[names[i]] & SOLIDS[names[j]]).sum()))

# panel / button: anything moving must stay at y >= 0 except the finger through the window
PANEL = Y < 0
sweep = []
for f in np.linspace(0, 1, 11):
    alpha = g.REST_TO_CONTACT - f * g.TRAVEL              # part A pose (0 = contact)
    beta = max(alpha, 0.0)                                # B stops at the button
    sweep.append((round(float(g.servo_angle_at(alpha)), 1), alpha, beta))

print("moving parts over servo travel (servo angle, A pose, B pose)")
worst = 0
for s_angle, alpha, beta in sweep:
    A = g.part_a(X, Y, Z, alpha)
    B = g.part_b(X, Y, Z, beta)
    hits = {k: int(((A | B) & v).sum()) for k, v in SOLIDS.items()}
    hits["A vs B"] = int((A & B).sum())
    hits["panel"] = int(((A | B) & PANEL).sum())
    bad = {k: v for k, v in hits.items() if v}
    worst = max(worst, sum(hits.values()))
    print(f"  servo {s_angle:5.1f}  A {alpha:6.1f}  B {beta:6.1f}  ->", "clear" if not bad else bad)
    fails += bool(bad)

# finger reaches the button top at contact, and is clear of it at rest
tip_rest = g.TIP @ np.array([[np.cos(np.radians(g.REST_TO_CONTACT)), np.sin(np.radians(g.REST_TO_CONTACT))],
                             [-np.sin(np.radians(g.REST_TO_CONTACT)), np.cos(np.radians(g.REST_TO_CONTACT))]])
print(f"finger tip at rest: {tip_rest[0] + g.YC - g.BTN_TOP_Y:.1f} mm from the button top "
      f"(z = {tip_rest[1] + g.ZC:.1f}); floor bottom z = {g.Z_OUT0}")
print(f"spring {g.SPRING_WIRE}x{g.SPRING_OD}x{g.SPRING_L}: preload {g.PRELOAD} mm, "
      f"pressed length {g.SPRING_MIN_LEN:.1f} mm (solid length ~{g.SPRING_WIRE * (g.SPRING_L / (g.SPRING_OD / 2.5) + 2):.1f} mm)")
print("RESULT:", "all clear" if fails == 0 else f"{fails} problem(s)")
