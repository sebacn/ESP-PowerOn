"""
ESP-PowerOn enclosure and two-part spring pusher: shared geometry.

Units: mm.  Design frame, as seen standing in front of the PC:
  x       horizontal, +x to YOUR right (USB side)
  y = 0   back face of the enclosure, taped to the PC front panel; +y toward you
  z       vertical, z = 0 at the button centre
This frame is left-handed, so make_stl.py mirrors x when it writes the STL
files; drawings in the design frame are what you see facing the PC.
The button is at (x, z) = (0, 0); the power LED is LED_DX to its left.

The SG90 sits right of the pusher with its shaft pointing left, parallel to
the panel.  Part A is fixed to the servo horn.  Part B carries the finger and
turns on A's boss.  One pen spring sits in an arc channel in A, between A's
end wall E1 and B's tab; A's other end wall E2 drags B back on release.
In the pusher plane (u, v) = (y - YC, z - ZC) the finger presses when the
parts turn clockwise as seen from the horn side.  A typical SG90 turns
counter-clockwise for a larger angle, so the firmware defaults are rest 70,
push 20 (include/config.h).

Everything below PARAMETERS can be changed and the parts regenerated.
"""
import os
import re
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))

# Enclosure variant, chosen with the ENCLOSURE_VARIANT environment variable:
#   tall  (default)  D1 mini above the servo, mounted flipped; outputs in this folder
#   wide             D1 mini to the right of the servo, not flipped (CH340, micro-USB and
#                    reset button toward the lid); outputs in variant_wide/
#   upright          as wide, but the D1 mini stands upright: turned 90 deg counter-clockwise
#                    and turned over, so the micro-USB is on the top edge (through the top
#                    wall) and the reset button on the right edge (through the right wall);
#                    ESP-12F toward the lid; outputs in variant_upright/
VARIANT = os.environ.get("ENCLOSURE_VARIANT", "tall")
assert VARIANT in ("tall", "wide", "upright"), "ENCLOSURE_VARIANT must be tall, wide or upright"
OUT_DIR = HERE if VARIANT == "tall" else os.path.join(HERE, "variant_" + VARIANT)


def firmware_angles():
    """kDefaultRestAngle / kDefaultPushAngle from include/config.h (fallback 70 / 20)."""
    path = os.path.join(HERE, "..", "..", "include", "config.h")
    try:
        txt = open(path).read()
        rest = int(re.search(r"kDefaultRestAngle\s*=\s*(\d+)", txt).group(1))
        push = int(re.search(r"kDefaultPushAngle\s*=\s*(\d+)", txt).group(1))
        return rest, push
    except (OSError, AttributeError):
        return 70, 20


# ============================ PARAMETERS ============================
CL = 0.3                 # general clearance
PLATE = 1.6              # back plate
WALL = 1.6               # side, top and bottom walls
# DEPTH (base walls end, lid starts) follows from the horn length, below
LID_T = 1.6

# panel / button / LED
LED_DX = -10.0           # LED centre relative to button centre
BTN_TOP_Y = 0.0          # button top relative to the enclosure back face
                         # (tape ~1 mm thick, button sticks out ~1 mm -> 0)
WIN_W, WIN_H = 14.0, 10.0  # back-plate window around the button (fits Ø9 round and 13x4 oblong)
BTN_ABOVE_FLOOR = 5.0    # button centre above the enclosure bottom face (laptop: above the desk)
LED_HOLE = 3.0
LDR_POCKET = 5.4         # GL5528 head Ø5

# pivot (servo shaft) in the pusher plane
YC, ZC = 9.0, 20.0

# spring: MACSEO set, wire x OD x free length
SPRING_WIRE, SPRING_OD, SPRING_L = 0.5, 6.0, 15.0
PRELOAD = 2.0            # spring compression at rest
R_S = 10.0               # arc channel mean radius
CH_W = SPRING_OD + 0.6   # channel radial width
CH_D = SPRING_OD + 0.8   # channel depth (axial)
END_WALL_DEG = 12.0
TAB_MM = 4.0             # tab length along the arc

# servo travel split: last OVERTRAVEL degrees compress the spring
REST_ANGLE, PUSH_ANGLE = firmware_angles()
OVERTRAVEL = 25.0

# parts
B_T = 3.0                # part B plate thickness (x)
A_T = 10.0               # part A thickness (x)
BOSS_D = 6.0
SHAFT_D, SHAFT_L = 3.0, 4.5   # stub shaft on part A's boss, into the bearing wall (left of part B)
SHAFT_CL = 0.2           # radial clearance of the shaft in the bearing slot and under the lid tongue
# SG90 single-arm horn (measured from a photo against a ruler): 16.8 mm hub
# centre to tip, ~5.6 mm wide at the hub and ~3.6 mm at the tip. Cut the arm
# to HORN_CUT from the hub centre so it stays inside part A's disc.
HORN_CUT = 13.0          # cut the horn arm here, measured from the hub centre
HORN_L = HORN_CUT + 0.4  # pocket length from the hub centre
HORN_W_HUB = 6.0         # pocket width at the hub (arm 5.6 + clearance)
HORN_W_TIP = 4.5         # pocket width at the cut (arm ~4.1 there + clearance)
HORN_T = 1.8             # pocket depth (arm thickness ~1.6)
HORN_HUB_D = 7.8         # hub Ø ~7.4
HORN_HUB_ABOVE = 2.4     # horn hub (spline sleeve) below the arm, toward the servo
HORN_WALL = 1.2          # part A wall beyond the end of the arm
FINGER_L, BAR_W = 4.5, 4.0

# SG90 TowerPro (measured from a photo against a ruler; measure yours)
SV_W, SV_L = 12.2, 23.0
SV_SHAFT_FROM_END = 5.9
SV_TAB_EXT = 4.7
TOWER_H = 5.6            # case top -> gear tower top
TAB_TO_TOWER = 9.6       # tab top face -> gear tower top
TAB_T = 2.5
SV_DEPTH = 28.7          # case bottom -> gear tower top

# WeMos D1 mini
D1_L, D1_W = 34.2, 25.6
D1_PCB_Y = 8.0           # back face of the PCB above the enclosure back face
D1_PCB_T = 1.0
# The module is mounted flipped: ESP-12F, micro-USB and the reset button face the
# back plate, USB still on the right, and the reset button (a side-press switch on
# the long edge next to the USB) is on the top edge, reached through a hole in the
# top wall with a stick.
# Board outline and pins from the KiCad library footprint WEMOS_D1_mini_light (Fab layer):
# 34.2 x 25.6 mm, antenna-end corners rounded R2, the two 8-pin rows 22.86 mm apart
# (pin centres 1.37 mm in from the long edges) and centred along the board (first and
# last pin 8.21 mm from the ends), a no-copper antenna strip 6.8 mm deep at the antenna
# end, and a 2.54 x 6.9 mm notch at the USB-end corner of the RST/3V3 side, where the
# reset button sits. There is no PCB under that corner, so it gets no holder.
D1_PIN0 = (D1_L - 7 * 2.54) / 2   # 8.21: first header pin centre from the antenna end
D1_PIN_IN = 1.37         # pin centres from the long edges
D1_ANT_R = 2.0           # antenna-end corner radius
D1_ANT_KEEP = 6.8        # antenna (no copper) strip from the antenna end
D1_NOTCH_L, D1_NOTCH_D = 6.9, 2.54   # reset-button notch: length from the USB end, depth from the edge
D1_RST_FROM_USB = 3.75   # reset button centre from the USB end (inside the notch)
D1_RST_W, D1_RST_T = 3.5, 1.8   # button length along the edge, height off the PCB
RST_SLOT = 5.5           # stick slot along the edge: 1.0-6.5 mm from the USB end, the whole notch
D1_TALL_TOP_GAP = 2.0    # tall variant: free space between the D1 mini's top (pin) edge and the top wall
RST_HOLE = 2.4           # stick slot height (across the edge)
# The lid has an opening the pusher swings through, so the box only has to be as
# deep as the servo; parts A and B stand out of the lid.
LID_OPENING = True
D1_GAP = 5.0             # wide variant: free space between the servo and the D1 mini
D1_TOP_GAP = 5.0         # wide variant: free space between the D1 mini's top edge and the top wall
if VARIANT == "wide":
    D1_PCB_Y = 6.5       # ESP-12F (3.2 mm) toward the back plate, so the PCB sits a bit lower
D1_RIGHT_GAP = 2.0       # upright variant: free space between the D1 mini's right edge and the right wall
if VARIANT == "upright":
    D1_PCB_Y = 7.5       # USB, CH340 and reset toward the back plate; leaves room for the USB plug

# rounded outer edges of the base and lid (the base/lid seam stays square, so the
# closed box reads as one block)
EDGE_R = 1.0
FOOT_TOP_R = 0.6         # laptop foot: its top edges (the foot plate is only 1.6 mm thick)

# laptop foot
FOOT_LEN = 50.0
# ====================================================================

TRAVEL = abs(PUSH_ANGLE - REST_ANGLE)
SERVO_DIR = 1 if PUSH_ANGLE > REST_ANGLE else -1


def servo_angle_at(alpha):
    """Servo angle for part A pose alpha (rest = REST_TO_CONTACT, contact = 0)."""
    return REST_ANGLE + SERVO_DIR * (REST_TO_CONTACT - alpha)
REST_TO_CONTACT = TRAVEL - OVERTRAVEL
assert REST_TO_CONTACT >= 15, "servo travel too small for the overtravel"

# ---- derived pusher layout ----
X_B0, X_B1 = -B_T / 2, B_T / 2
X_A0 = X_B1 + CL
X_A1 = X_A0 + A_T
A_R = R_S + CH_W / 2 + 1.5
A_REACH = max(A_R, HORN_L + HORN_WALL)                       # part A incl. any horn lobe
assert HORN_L + HORN_WALL <= A_R + 1e-9, "cut the horn shorter: it would stick out of part A"
# DEPTH is set below, once the servo and D1 mini are placed
PUSHER_PLATE = 2.0       # back-plate thickness the pusher parts were sized for (a thinner plate only adds clearance)
HUB_R = YC - PUSHER_PLATE - CL - 0.3
TAB_DEG = np.degrees(TAB_MM / R_S)
SPRING_DEG = np.degrees((SPRING_L - PRELOAD) / R_S)
SPAN = 2 * END_WALL_DEG + TAB_DEG + SPRING_DEG
LIM = np.degrees(np.arccos(-(YC - PUSHER_PLATE - CL) / A_R))       # |phi| allowed for radius A_R
_c = (OVERTRAVEL - REST_TO_CONTACT) / 2
PHI1 = _c - SPAN / 2                                         # A sector, contact pose
PHI2 = _c + SPAN / 2
assert PHI1 - OVERTRAVEL >= -LIM and PHI2 + REST_TO_CONTACT <= LIM, "spring sector does not fit"
TAB0 = PHI1 + END_WALL_DEG + 0.5
TAB1 = PHI1 + END_WALL_DEG + TAB_DEG
E1 = PHI2 - END_WALL_DEG
HORN_DIR = (PHI1 + PHI2) / 2
COVER0, COVER1 = PHI1 - OVERTRAVEL - 5, PHI2 + 3

# contact geometry: finger tip touches the button top
TIP = np.array([BTN_TOP_Y - YC, 0.0 - ZC])
P_ELBOW = TIP + np.array([FINGER_L, 0.0])
R_TIP = float(np.hypot(*TIP))

SPRING_MAX_COMP = PRELOAD + R_S * np.radians(OVERTRAVEL)
SPRING_MIN_LEN = SPRING_L - SPRING_MAX_COMP

# ---- servo placement ----
X_TOWER = X_A1 + HORN_HUB_ABOVE
X_CASE_TOP = X_TOWER + TOWER_H
X_TAB_TOP = X_TOWER + TAB_TO_TOWER
X_SV_BOTTOM = X_TOWER + SV_DEPTH
SV_Y0, SV_Y1 = YC - SV_W / 2, YC + SV_W / 2
SV_Z1 = ZC + SV_SHAFT_FROM_END
SV_Z0 = SV_Z1 - SV_L
TAB_Z0, TAB_Z1 = SV_Z0 - SV_TAB_EXT, SV_Z1 + SV_TAB_EXT

# ---- enclosure box ----
Z_OUT0 = -BTN_ABOVE_FLOOR
Z_IN0 = Z_OUT0 + WALL
X_IN0 = LED_DX - 7.0
if VARIANT == "tall":
    X_IN1 = X_SV_BOTTOM + 0.6
    D1_X1 = X_IN1 - 0.2
    D1_X0 = D1_X1 - D1_L
    D1_Z0 = max(ZC + A_R, TAB_Z1) + 3.5
    D1_Z1 = D1_Z0 + D1_W
    Z_IN1 = D1_Z1 + D1_TALL_TOP_GAP                          # free space above the top pin row
    RST_Y = D1_PCB_Y - D1_RST_T / 2                          # reset button faces the back plate
elif VARIANT == "upright":
    # board stands upright: 25.6 mm wide (x), 34.2 mm tall (z), USB on the top edge
    D1_X0 = X_SV_BOTTOM + D1_GAP
    D1_X1 = D1_X0 + D1_W
    X_IN1 = D1_X1 + D1_RIGHT_GAP
    Z_IN1 = max(ZC + A_R + 0.5, TAB_Z1 + 2.5)                # same height as the wide variant
    D1_Z1 = Z_IN1 - 0.2                                      # USB end against the top wall
    D1_Z0 = D1_Z1 - D1_L
    assert D1_Z0 > Z_IN0 + 1.0, "the upright D1 mini does not fit in the box height"
    RST_Y = D1_PCB_Y - D1_RST_T / 2                          # reset button faces the back plate
else:
    D1_X0 = X_SV_BOTTOM + D1_GAP                             # right of the servo, USB on the right
    D1_X1 = D1_X0 + D1_L
    X_IN1 = D1_X1 + 0.2
    Z_IN1 = max(ZC + A_R + 0.5, TAB_Z1 + 2.5)                # set by the pusher disc and the servo mount
    D1_Z1 = Z_IN1 - D1_TOP_GAP                               # D1 mini up near the top wall
    D1_Z0 = D1_Z1 - D1_W
    assert D1_Z0 > Z_IN0 + 1.0, "the D1 mini does not fit under the top wall"
    RST_Y = D1_PCB_Y + D1_PCB_T + D1_RST_T / 2               # reset button faces the lid
RST_X = D1_X1 - D1_RST_FROM_USB                              # tall / wide: button on the top edge
RST_Z = D1_Z1 - D1_RST_FROM_USB                              # upright: button on the right edge
X_OUT0, X_OUT1 = X_IN0 - WALL, X_IN1 + WALL
Z_OUT1 = Z_IN1 + WALL
assert TAB_Z0 > Z_IN0 + 0.2, "servo tab hits the floor"

# bearing wall left of part B: part A's stub shaft runs in a slot in it (open toward the lid,
# closed by a tongue on the lid), and its right face keeps part B on A's boss
X_BOSS_END = X_B0 - 0.1                       # A's boss ends just past B's outer face
X_SHAFT_END = X_BOSS_END - SHAFT_L
X_BW1 = X_B0 - 0.3                            # bearing wall right face: 0.3 mm from part B
X_BW0 = X_SHAFT_END - 0.35                    # left face, just past the shaft tip
BW_Y1 = YC + 4.0                              # wall height (slot from YC - SLOT/2 up to here)
SLOT = SHAFT_D + 2 * SHAFT_CL

# C1 cradle (Ø10 x 17 capacitor lying along z), between the left wall and the bearing wall
C1_X = X_BW0 - 0.2 - 5.0
C1_Z0, C1_Z1 = 8.0, 30.0
assert C1_X - 5.0 >= X_IN0 + 0.3, "no room for C1 between the left wall and the bearing wall"

# micro-USB opening in the right wall (y range): the connector's side of the PCB
USB_Y = (PLATE, D1_PCB_Y + 5.0) if VARIANT in ("tall", "upright") else (D1_PCB_Y - 1.5, D1_PCB_Y + D1_PCB_T + 7.0)

# depth: whatever must stay inside, plus clearance under the lid
INSIDE_TOP = max(SV_Y1, D1_PCB_Y + D1_PCB_T + 3.5, PLATE + 1 + 10.0)
DEPTH = float(np.ceil((INSIDE_TOP + 1.2) * 2) / 2)
if not LID_OPENING:
    DEPTH = max(DEPTH, float(np.ceil((YC + A_REACH + 1.0) * 2) / 2))
# lid opening around everything the pusher sweeps above the lid's inner face
_u = DEPTH - 0.4 - YC
OPEN_H = float(np.sqrt(max(A_REACH ** 2 - _u ** 2, 0.0))) + 0.8 if YC + A_REACH > DEPTH - 0.4 else 0.0
OPEN_X0, OPEN_X1 = X_B0 - 0.8, X_A1 + 0.8


def boxes_in(X, Y, Z, bs):
    m = np.zeros(np.broadcast(X, Y, Z).shape, bool)
    for b in bs:
        m |= (X > b[0]) & (X < b[1]) & (Y > b[2]) & (Y < b[3]) & (Z > b[4]) & (Z < b[5])
    return m


# ============================ BASE ============================
def base_boxes(laptop=False):
    adds = [
        (X_OUT0, X_OUT1, 0, PLATE, Z_OUT0, Z_OUT1),                    # back plate
        (X_OUT0, X_IN0, 0, DEPTH, Z_OUT0, Z_OUT1),                     # left wall
        (X_IN1, X_OUT1, 0, DEPTH, Z_OUT0, Z_OUT1),                     # right wall
        (X_OUT0, X_OUT1, 0, DEPTH + LID_T, Z_OUT0, Z_IN0),             # floor (lid sits on its front edge)
        (X_OUT0, X_OUT1, 0, DEPTH, Z_IN1, Z_OUT1),                     # top
    ]
    # servo mount plate: two blocks above / below the servo body, tabs bear on +x face
    px0, px1 = X_TAB_TOP - 3.0, X_TAB_TOP
    py1 = min(20.0, DEPTH - 4.4)                                    # stays under the lid lip
    adds += [(px0, px1, PLATE, py1, Z_IN0, SV_Z0 - 0.2),
             (px0, px1, PLATE, py1, SV_Z1 + 0.2, TAB_Z1 + 2.0)]
    # bearing wall: carries part A's stub shaft and keeps part B on A's boss; also C1's right side
    adds += [(X_BW0, X_BW1, PLATE, BW_Y1, C1_Z0 + 1.5, C1_Z1 - 1.5)]
    # LDR pocket over the LED hole
    o = LDR_POCKET / 2 + 1.0
    adds += [(LED_DX - o, LED_DX + o, PLATE, 9.0, -o, o)]
    # D1 mini: corner supports (PCB rests on them) and edge locators
    # No holder at the USB-end corner of the reset side: the PCB is notched there for the button.
    # The antenna-end corners are rounded (R2), so the locators there run 5.5 mm along the
    # straight edge instead of 2.2 mm; they and the supports are plastic only, no metal near the antenna.
    s = 2.2
    for cx, sx in ((D1_X0, 1), (D1_X1, -1)):
        for cz, sz in ((D1_Z0, 1), (D1_Z1, -1)):
            if (cx, cz) == (D1_X1, D1_Z1):
                continue
            xs = sorted((cx, cx + sx * s)); zs = sorted((cz, cz + sz * s))
            adds.append((xs[0], xs[1], PLATE, D1_PCB_Y, zs[0], zs[1]))
            ant = cz == D1_Z0 if VARIANT == "upright" else cx == D1_X0
            lx = sorted((cx, cx + sx * (5.5 if ant else s)))
            lz = sorted((cz - sz * 0.3, cz - sz * 1.8))           # locator outside the z edge
            adds.append((lx[0], lx[1], PLATE, D1_PCB_Y + D1_PCB_T + 1.5, lz[0], lz[1]))
    ly1 = D1_PCB_Y + D1_PCB_T + 1.5
    if VARIANT == "upright":
        # The pin rows run along the left and right edges: keep those edges open for soldering and
        # wires, and locate the board sideways with short tabs outside the pin zone instead.
        pz0, pz1 = D1_Z0 + D1_PIN0 - 1.6, D1_Z0 + D1_PIN0 + 7 * 2.54 + 1.6
        for x0, x1 in ((D1_X0 - 1.8, D1_X0 - 0.3), (D1_X1 + 0.3, D1_X1 + 1.8)):
            adds.append((x0, x1, PLATE, ly1, D1_Z0 + 0.3, min(D1_Z0 + 5.5, pz0)))          # below the pins
        adds.append((D1_X0 - 1.8, D1_X0 - 0.3, PLATE, ly1, pz1 + 1.0, D1_Z1 - 0.5))        # above them, left
    else:
        lx = sorted((D1_X0 - 0.3, D1_X0 - 1.8))                     # locator outside the left edge
        adds.append((lx[0], lx[1], PLATE, ly1, D1_Z0 + 6, D1_Z1 - 6))
    # C1 cradle: the left wall and the bearing wall hold it sideways, two bars lift it off the plate
    for zc in (C1_Z0 + 3, C1_Z1 - 3):
        adds += [(X_IN0, X_BW0, PLATE, PLATE + 1, zc - 1.5, zc + 1.5)]
    if laptop:
        adds += [(X_OUT0, X_OUT1, 0, FOOT_LEN, Z_OUT0, Z_IN0)]       # desk foot
    cuts = [
        (-WIN_W / 2, WIN_W / 2, -1, PLATE + 0.01, -WIN_H / 2, WIN_H / 2),        # button window
        (-3.5, 3.5, PLATE - 0.01, 13.0, Z_OUT0 - 1, Z_IN0 + 0.01),             # finger slot in floor
        (LED_DX - LED_HOLE / 2, LED_DX + LED_HOLE / 2, -1, PLATE + 0.01, -LED_HOLE / 2, LED_HOLE / 2),
        (LED_DX - LDR_POCKET / 2, LED_DX + LDR_POCKET / 2, PLATE - 0.01, 10, -LDR_POCKET / 2, LDR_POCKET / 2),
        *d1_openings(),
        # slot for part A's stub shaft, open toward the lid
        (X_BW0 - 0.01, X_BW1 + 0.01, YC - SLOT / 2, BW_Y1 + 0.01, ZC - SLOT / 2, ZC + SLOT / 2),
        # servo tab screw pilots (through the mount plate along x)
        (X_TAB_TOP - 3.1, X_TAB_TOP + 0.1, YC - 0.8, YC + 0.8, (SV_Z0 + TAB_Z0) / 2 - 0.8, (SV_Z0 + TAB_Z0) / 2 + 0.8),
        (X_TAB_TOP - 3.1, X_TAB_TOP + 0.1, YC - 0.8, YC + 0.8, (SV_Z1 + TAB_Z1) / 2 - 0.8, (SV_Z1 + TAB_Z1) / 2 + 0.8),
    ]
    cuts += snap_grooves()
    return adds, cuts


def base_round_spec(laptop=False):
    """Fillets on the base's outer edges: around the back face, the four corners and the
    floor's front edge (or the foot's far end). The wall rims that meet the lid stay square."""
    r = EDGE_R
    y1 = FOOT_LEN if laptop else DEPTH + LID_T
    spec = [dict(lo=(X_OUT0, 0, Z_OUT0), hi=(X_OUT1, y1, Z_OUT1), r_lo=(r, r, r), r_hi=(r, r, r))]
    if laptop:   # the foot's top edges, from 1 mm past the lid onwards
        yf = DEPTH + LID_T + 1.0
        spec[0]["where"] = lambda v: v[:, 1] < yf - 1e-6
        spec.append(dict(lo=(X_OUT0, 0, Z_OUT0), hi=(X_OUT1, FOOT_LEN, Z_IN0), r_lo=(r, 0, r),
                         r_hi=(r, r, FOOT_TOP_R), where=lambda v: v[:, 1] >= yf - 1e-6, planes=((), (yf,), ())))
    return spec


def round_mask(X, Y, Z, spec):
    """True where a point is inside the fillets of spec (for voxel renders)."""
    P = np.stack(np.broadcast_arrays(X, Y, Z), -1).astype(float)
    ok = np.ones(P.shape[:-1], bool)
    for z in spec:
        lo, hi, rl, rh = (np.asarray(z[k], float) for k in ("lo", "hi", "r_lo", "r_hi"))
        c = np.clip(P, np.where(rl > 0, lo + rl, -np.inf), np.where(rh > 0, hi - rh, np.inf))
        d = P - c
        e = d / np.where(d < 0, np.where(rl > 0, rl, 1.0), np.where(rh > 0, rh, 1.0))
        out = (np.linalg.norm(e, axis=-1) > 1.0) & (np.abs(e).max(-1) <= 1.0 + 1e-9)
        if "where" in z:
            out &= z["where"](P.reshape(-1, 3)).reshape(out.shape)
        ok &= ~out
    return ok


def lid_round_spec():
    """Fillets on the lid's outer face edges and its corners; the edge on the floor stays square."""
    r = EDGE_R
    return [dict(lo=(X_OUT0, DEPTH, Z_IN0), hi=(X_OUT1, DEPTH + LID_T, Z_OUT1), r_lo=(r, 0, 0), r_hi=(r, r, r))]


def d1_openings():
    """Micro-USB opening and the reset-button stick slot."""
    if VARIANT == "upright":
        xc = (D1_X0 + D1_X1) / 2
        return [(xc - 6, xc + 6, *USB_Y, Z_IN1 - 0.1, Z_OUT1 + 1),                       # USB, top wall
                (X_IN1 - 0.01, X_OUT1 + 1, RST_Y - RST_HOLE / 2, RST_Y + RST_HOLE / 2,
                 RST_Z - RST_SLOT / 2, RST_Z + RST_SLOT / 2)]                            # reset, right wall
    zc = (D1_Z0 + D1_Z1) / 2
    return [(X_IN1 - 0.1, X_OUT1 + 1, *USB_Y, zc - 6, zc + 6),                           # USB, right wall
            (RST_X - RST_SLOT / 2, RST_X + RST_SLOT / 2, RST_Y - RST_HOLE / 2, RST_Y + RST_HOLE / 2,
             Z_IN1 - 0.01, Z_OUT1 + 1)]                                                  # reset, top wall


def snap_grooves():
    g = []
    y0, y1 = DEPTH - 3.2, DEPTH - 1.6
    zm = (Z_IN0 + Z_IN1) / 2
    xm = (X_IN0 + X_IN1) / 2
    for zc in (zm - 15, zm + 15):
        g += [(X_IN0 - 0.6, X_IN0 + 0.01, y0, y1, zc - 5, zc + 5),
              (X_IN1 - 0.01, X_IN1 + 0.6, y0, y1, zc - 5, zc + 5)]
    for xc in (xm - 15, xm + 15):
        g += [(xc - 5, xc + 5, y0, y1, Z_IN0 - 0.6, Z_IN0 + 0.01),
              (xc - 5, xc + 5, y0, y1, Z_IN1 - 0.01, Z_IN1 + 0.6)]
    return g


# ============================ LID ============================
def lid_boxes():
    t, ins = 1.2, 0.25
    li0, li1, lz0, lz1 = X_IN0 + ins, X_IN1 - ins, Z_IN0 + ins, Z_IN1 - ins
    ly0 = DEPTH - 4.0
    adds = [(X_OUT0, X_OUT1, DEPTH, DEPTH + LID_T, Z_IN0, Z_OUT1),
            (li0, li0 + t, ly0, DEPTH, lz0, lz1), (li1 - t, li1, ly0, DEPTH, lz0, lz1),
            (li0, li1, ly0, DEPTH, lz0, lz0 + t), (li0, li1, ly0, DEPTH, lz1 - t, lz1)]
    # snap bumps on the outside of the lip
    yb0, yb1 = DEPTH - 3.0, DEPTH - 1.8
    zm = (Z_IN0 + Z_IN1) / 2; xm = (X_IN0 + X_IN1) / 2
    for zc in (zm - 15, zm + 15):
        adds += [(li0 - 0.45, li0, yb0, yb1, zc - 4, zc + 4), (li1, li1 + 0.45, yb0, yb1, zc - 4, zc + 4)]
    for xc in (xm - 15, xm + 15):
        adds += [(xc - 4, xc + 4, yb0, yb1, lz0 - 0.45, lz0), (xc - 4, xc + 4, yb0, yb1, lz1, lz1 + 0.45)]
    # hold-down pins: D1 mini corners and servo body
    # (none over the reset-button notch; 1.5 mm in from the rounded antenna end so they sit on the PCB)
    s = 2.0
    up = VARIANT == "upright"
    for cx in (D1_X0 + (0.3 if up else 1.5), D1_X1 - 0.3 - s):
        for cz in (D1_Z0 + (1.5 if up else 0.3), D1_Z1 - 0.3 - s):
            if cx > D1_X0 + 5 and cz > D1_Z0 + 5:
                continue
            adds.append((cx, cx + s, D1_PCB_Y + D1_PCB_T + 0.1, DEPTH, cz, cz + s))
    sx = (X_TAB_TOP + TAB_T + X_SV_BOTTOM) / 2
    adds.append((sx - 1.5, sx + 1.5, SV_Y1 + 0.2, DEPTH, SV_Z0 + 4, SV_Z0 + 7))
    # tongue down into the bearing-wall slot: closes it over part A's shaft
    tw = SHAFT_D / 2
    adds.append((X_BW0 + 0.2, min(X_BW1, OPEN_X0) - 0.05, YC + SHAFT_D / 2 + SHAFT_CL, DEPTH, ZC - tw, ZC + tw))
    return adds


def lid_cuts():
    """Opening for the pusher, which stands out of the lid, and gaps in the lid's lip
    where the servo and the finger come close to the walls."""
    lip = DEPTH - 0.001
    sx1 = X_OUT1 + 1 if VARIANT == "tall" else X_SV_BOTTOM + 0.5
    cuts = [(X_CASE_TOP - 0.5, sx1, DEPTH - 5, lip, TAB_Z0 - 0.5, TAB_Z1 + 0.5),          # servo
            (-4.0, 4.0, DEPTH - 5, lip, Z_OUT0 - 1, Z_IN0 + 3.0)]                        # finger at rest
    # no lip beside the D1 mini's pin rows, so wires can pass there with the lid on
    p0, p1 = D1_PIN0 - 2.1, D1_PIN0 + 7 * 2.54 + 2.1             # pin zone plus 0.5 mm
    if VARIANT == "upright":                                  # pins on the left/right edges: right wall
        cuts.append((D1_X1 + 0.01, X_OUT1 + 1, DEPTH - 5, lip, D1_Z0 + p0, D1_Z0 + p1))
    else:                                                     # pins on the top/bottom edges: top wall
        cuts.append((D1_X0 + p0, D1_X0 + p1, DEPTH - 5, lip, D1_Z1 + 0.01, Z_OUT1 + 1))
    if VARIANT in ("wide", "upright"):   # the top wall is close above the pusher disc: no lip there
        cuts.append((OPEN_X0, OPEN_X1, DEPTH - 5, lip, Z_IN1 - 3.0, Z_OUT1 + 1))
    if OPEN_H > 0:
        cuts.append((OPEN_X0, OPEN_X1, DEPTH - 5, DEPTH + LID_T + 1, ZC - OPEN_H, ZC + OPEN_H))
    return cuts


# ============================ PART A / PART B ============================
def _polar(Y, Z, angle_deg):
    """(u, v) of world points in a part frame rotated by angle (CCW in u, v)."""
    a = np.radians(angle_deg)
    u, v = Y - YC, Z - ZC
    c, s = np.cos(a), np.sin(a)
    ur, vr = c * u + s * v, -s * u + c * v
    return ur, vr, np.hypot(ur, vr), np.degrees(np.arctan2(vr, ur))


# ---- signed distance fields: negative inside, in mm. Smooth surfaces for the STL. ----
def _wedge(u, v, a0, a1):
    """Wedge between angles a0 and a1 (degrees, CCW, span < 180)."""
    d0, d1 = np.radians(a0), np.radians(a1)
    s0 = -(np.cos(d0) * v - np.sin(d0) * u)        # >0 when clockwise of a0 (outside)
    s1 = np.cos(d1) * v - np.sin(d1) * u           # >0 when counter-clockwise of a1 (outside)
    return np.maximum(s0, s1)


def _slab(X, x0, x1):
    return np.maximum(x0 - X, X - x1)


def _segment(u, v, p, q, rad):
    p, q = np.asarray(p, float), np.asarray(q, float)
    d = q - p
    t = np.clip(((u - p[0]) * d[0] + (v - p[1]) * d[1]) / (d @ d), 0, 1)
    return np.hypot(u - p[0] - t * d[0], v - p[1] - t * d[1]) - rad


def _horn_shape(u, v, r, grow=0.0):
    """Hub circle plus the tapered arm, grown by 'grow' mm (2D)."""
    hd = np.radians(HORN_DIR)
    along = u * np.cos(hd) + v * np.sin(hd)
    perp = -u * np.sin(hd) + v * np.cos(hd)
    hw = (HORN_W_HUB + (HORN_W_TIP - HORN_W_HUB) * np.clip(along / HORN_L, 0, 1)) / 2
    arm = np.maximum.reduce([-along, along - HORN_L - grow, np.abs(perp) - hw - grow])
    return np.minimum(r - HORN_HUB_D / 2 - grow, arm)


def part_a_sdf(X, Y, Z, alpha=0.0):
    u, v, r, phi = _polar(Y, Z, alpha)
    body2d = np.minimum(r - HUB_R, np.maximum(r - A_R, _wedge(u, v, PHI1, PHI2)))
    body2d = np.minimum(body2d, _horn_shape(u, v, r, HORN_WALL))
    body = np.maximum(body2d, _slab(X, X_A0, X_A1))
    chan = np.maximum.reduce([np.abs(r - R_S) - CH_W / 2, _wedge(u, v, PHI1 + END_WALL_DEG, E1), X - (X_A0 + CH_D)])
    horn = np.maximum(X_A1 - HORN_T - X, _horn_shape(u, v, r))
    screw = np.maximum(X_A1 - 3.2 - X, r - 2.6)
    boss = np.maximum(_slab(X, X_BOSS_END, X_A0 + 0.5), r - BOSS_D / 2)
    # stub shaft on the axis, 0.4 mm chamfer at its tip
    shaft = np.maximum(_slab(X, X_SHAFT_END, X_BOSS_END + 0.5),
                       r - SHAFT_D / 2 + np.maximum(0.0, X_SHAFT_END + 0.4 - X))
    return np.minimum.reduce([np.maximum.reduce([body, -chan, -horn, -screw]), boss, shaft])


def part_b_sdf(X, Y, Z, beta=0.0):
    u, v, r, phi = _polar(Y, Z, beta)
    plate = np.minimum(r - (HUB_R + 0.3), np.maximum(r - A_R, _wedge(u, v, COVER0, COVER1)))
    arm = np.minimum(_segment(u, v, (0, 0), P_ELBOW, BAR_W / 2),
                     _segment(u, v, P_ELBOW, TIP + [BAR_W / 2, 0], BAR_W / 2))
    b = np.maximum.reduce([np.minimum(plate, arm), _slab(X, X_B0, X_B1), (BOSS_D / 2 + 0.2) - r])
    tab = np.maximum.reduce([_slab(X, X_B1 - 0.5, X_A0 + CH_D - 0.4), np.abs(r - R_S) - (CH_W / 2 - 0.35),
                             _wedge(u, v, TAB0, TAB1)])
    return np.minimum(b, tab)


def horn_sdf(X, Y, Z, alpha=0.0):
    """The cut single-arm horn, for drawings: arm in A's pocket, sleeve down to the servo."""
    u, v, r, phi = _polar(Y, Z, alpha)
    arm = np.maximum(_slab(X, X_A1 - 1.6, X_A1), _horn_shape(u, v, r, -0.2))
    hub = np.maximum(_slab(X, X_A1 - 1.6, X_TOWER - 0.1), r - 3.6)
    return np.minimum(arm, hub)


def part_a(X, Y, Z, alpha=0.0):
    return part_a_sdf(X, Y, Z, alpha) <= 0


def part_b(X, Y, Z, beta=0.0):
    return part_b_sdf(X, Y, Z, beta) <= 0


# ============================ MODELS (fit check / renders) ============================
def servo_model(X, Y, Z):
    yb = (Y > SV_Y0) & (Y < SV_Y1)
    body = yb & (X > X_CASE_TOP) & (X < X_SV_BOTTOM) & (Z > SV_Z0) & (Z < SV_Z1)
    tabs = yb & (X > X_TAB_TOP) & (X < X_TAB_TOP + TAB_T) & (Z > TAB_Z0) & (Z < TAB_Z1)
    tower = (X > X_TOWER) & (X <= X_CASE_TOP) & (((Y - YC) ** 2 + (Z - ZC) ** 2) < (SV_W / 2) ** 2)
    hub = (X > X_A1) & (X <= X_TOWER) & (((Y - YC) ** 2 + (Z - ZC) ** 2) < (HORN_HUB_D / 2 - 0.2) ** 2)
    return body | tabs | tower | hub


def d1_model(X, Y, Z):
    if VARIANT == "upright":
        return _d1_upright(X, Y, Z)
    """D1 mini mounted flipped: ESP-12F, USB and reset button toward the back plate."""
    inb = (X > D1_X0) & (X < D1_X1) & (Z > D1_Z0) & (Z < D1_Z1) & \
          ~((X > D1_X1 - D1_NOTCH_L) & (Z > D1_Z1 - D1_NOTCH_D))                   # reset notch
    pcb = inb & (Y > D1_PCB_Y) & (Y < D1_PCB_Y + D1_PCB_T)
    esp = (X > D1_X0 + 3) & (X < D1_X0 + 27) & (Z > D1_Z0 + 4.8) & (Z < D1_Z0 + 20.8) & \
          (Y > D1_PCB_Y - 3.2) & (Y <= D1_PCB_Y)
    if VARIANT == "tall":   # USB and reset on the back-plate side
        uy0, uy1, ry0, ry1 = D1_PCB_Y - 3.0, D1_PCB_Y, D1_PCB_Y - D1_RST_T, D1_PCB_Y
    else:                   # USB and reset on the lid side, with the CH340
        top = D1_PCB_Y + D1_PCB_T
        uy0, uy1, ry0, ry1 = top, top + 3.0, top, top + D1_RST_T
    usb = (X > D1_X1 - 5.5) & (X < D1_X1 + 0.5) & (np.abs(Z - (D1_Z0 + D1_Z1) / 2) < 4) & (Y > uy0) & (Y <= uy1)
    rst = (np.abs(X - RST_X) < D1_RST_W / 2) & (Z > D1_Z1 - D1_NOTCH_D - 1.5) & (Z < D1_Z1) & (Y >= ry0) & (Y < ry1)
    back = (X > D1_X0 + 6) & (X < D1_X1 - 8) & (Z > D1_Z0 + 6) & (Z < D1_Z1 - 6) & \
           (Y >= D1_PCB_Y + D1_PCB_T) & (Y < D1_PCB_Y + D1_PCB_T + 1.8)          # CH340 side, toward the lid
    return pcb | esp | usb | rst | back


def _d1_upright(X, Y, Z):
    """Upright, turned over: ESP-12F toward the lid; USB (top edge), CH340, reset (right edge) toward the back plate."""
    inb = (X > D1_X0) & (X < D1_X1) & (Z > D1_Z0) & (Z < D1_Z1) & \
          ~((Z > D1_Z1 - D1_NOTCH_L) & (X > D1_X1 - D1_NOTCH_D))                   # reset notch
    pcb = inb & (Y > D1_PCB_Y) & (Y < D1_PCB_Y + D1_PCB_T)
    top = D1_PCB_Y + D1_PCB_T
    esp = (X > D1_X0 + 4.8) & (X < D1_X0 + 20.8) & (Z > D1_Z0 + 3) & (Z < D1_Z0 + 27) & (Y >= top) & (Y < top + 3.2)
    xc = (D1_X0 + D1_X1) / 2
    usb = (np.abs(X - xc) < 4) & (Z > D1_Z1 - 5.5) & (Z < D1_Z1 + 0.5) & (Y > D1_PCB_Y - 3.0) & (Y <= D1_PCB_Y)
    rst = (X > D1_X1 - D1_NOTCH_D - 1.5) & (X < D1_X1) & (np.abs(Z - RST_Z) < D1_RST_W / 2) & \
          (Y > D1_PCB_Y - D1_RST_T) & (Y <= D1_PCB_Y)
    ch = (X > D1_X0 + 8) & (X < D1_X0 + 18) & (Z > D1_Z0 + 12) & (Z < D1_Z0 + 22) & (Y > D1_PCB_Y - 1.6) & (Y <= D1_PCB_Y)
    return pcb | esp | usb | rst | ch


def summary():
    return dict(variant=VARIANT,
        rest_angle=REST_ANGLE, push_angle=PUSH_ANGLE, travel=TRAVEL,
        rest_to_contact=REST_TO_CONTACT, overtravel=OVERTRAVEL,
        spring=f"{SPRING_WIRE}x{SPRING_OD}x{SPRING_L}", preload=PRELOAD,
        spring_max_comp=round(SPRING_MAX_COMP, 2), spring_min_len=round(SPRING_MIN_LEN, 2),
        r_spring=R_S, r_tip=round(R_TIP, 2),
        size_xyz=(round(X_OUT1 - X_OUT0, 1), round(DEPTH + LID_T, 1), round(Z_OUT1 - Z_OUT0, 1)),
        pusher_above_lid=round(max(0.0, YC + A_REACH - DEPTH - LID_T), 1),
    )
