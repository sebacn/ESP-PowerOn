# Rack-and-pinion pusher enclosure

A 3D-printed housing for the SG90 that is glued around the PC power button. The servo turns a pinion, the pinion drives a rack straight down, and a spring-loaded plunger inside the rack presses the button. The rack lands on two hard-stop ledges, so the force on the button is set by the spring, not by the servo.

![Parts](images/render_parts.png)

![Rest and pressed](images/render_assembly.png)

![Exploded view](images/render_exploded.png)

## How it matches the firmware

`make_pusher.py` reads `kDefaultRestAngle` and `kDefaultPushAngle` from [`include/config.h`](../../include/config.h). With the defaults (20° rest, 70° push) the 12-tooth module-1 pinion (6 mm pitch radius) moves the rack 6 × 50° in radians = **5.24 mm**:

| Position | Servo angle | Rack | Plunger tip |
| --- | --- | --- | --- |
| Rest | `restAngle` (20°) | 5.24 mm above the stops | about 2.7 mm above the button |
| Pressed | `pushAngle` (70°) | on the hard-stop ledges | spring compressed 2.5 mm against the button |

Increasing the angle moves the rack down when the servo turns counter-clockwise for a longer pulse, seen from the shaft side, which is the usual SG90 direction. If yours runs the other way, swap the two angles on the Settings page. **Enable PC** holds the push angle for the hold time, so set the push angle where the rack just touches the ledges. Do not keep the servo stalled against them; a stall draws up to about 650 mA (see the main README).

If you change the default angles in `config.h`, re-run the script. It stops with an error if the travel leaves less than 1 mm between the plunger and the button at rest.

## Parts

| File | Qty | Notes |
| --- | --- | --- |
| `stl/1_housing_glue_on.stl` | 1 | One piece: floor, servo plate, rack guide, hard stops, button window. 26 × 41 × 36.5 mm |
| `stl/2_rack.stl` | 1 | Slides in the guide. Hollow for the spring and plunger |
| `stl/3_pinion.stl` | 1 | 12 teeth, module 1, 20°. 4.7 mm spline socket and M2 horn-screw hole |
| `stl/4_rack_cap.stl` | 1 | Press-fit plug that closes the spring bore |
| `stl/5_plunger_button_Xmm.stl` | 1 | Pick the length for the button top height above the glued surface: 0, 1, 2 or 3 mm |

Also needed: the SG90, its two M2 self-tapping mounting screws and horn screw, and a ballpoint-pen spring (outer diameter 4.2 mm or less) cut to 16–18 mm.

## Print

PETG or PLA, 0.4 mm nozzle, 3–4 walls, no supports. Use 0.12–0.16 mm layers for the rack and pinion.

| Part | Orientation |
| --- | --- |
| Housing | Floor on the bed |
| Rack | Upright, plunger hole down |
| Pinion | Flat |
| Plunger | Shoulder down |
| Cap | Head down |

The pinion socket presses onto the SG90 spline. If it is loose, glue it, or set `SPLINE_D = 4.6` and regenerate.

## Assemble

1. Flash the firmware and let it move the servo to the rest angle.
2. Slide the SG90 in behind the plate so the case top passes through the window and the tabs sit on the back of the plate. Screw the tabs.
3. Put the plunger (stem down) into the rack, then the spring, then press in the cap. Add a drop of glue if the cap backs out.
4. Drop the rack into the guide from the top, teeth toward the servo shaft, and let it rest on the ledges.
5. On the Settings page set the hold time to 30 s, press **Enable PC**, and while the servo holds the push angle, push the pinion onto the spline so it meshes with the rack. Fix it with the horn screw.
6. Set the hold time back (1 s default) and check rest and push. The rack should just reach the ledges at the push angle.
7. Glue the housing around the button with thin double-sided tape, hot glue or CA. The plunger axis is 6.3 mm from the rack-side outer wall and 7.8 mm from the front outer wall. The button window is 12 × 7.6 mm.

## Force

Button force ≈ spring rate × 2.5 mm. Pen springs are about 0.1–0.5 N/mm, so about 0.3–1.2 N. A stiffer spring gives more force. `COMPRESSION` in the script changes the compression.

## Regenerate

```bash
python3 -m pip install numpy scipy scikit-image matplotlib
python3 hardware/pusher/make_pusher.py   # STL files
python3 hardware/pusher/check_fit.py     # collisions at rest and pressed, gear mesh over the servo travel
python3 hardware/pusher/render.py        # images/
```

SG90 clones differ. Measure yours and edit the `PARAMETERS` block, especially `TAB_TOP_TO_TOWER` (tab top face to top of the gear tower, 8.7 mm here), `SV_SHAFT_FROM_END` and `SPLINE_D`. The rack is 2 mm wider than the pinion so it tolerates about ±1.5 mm of error in the tab-to-tower height.

`check_fit.py` checks a nominal SG90 model (body, tabs, gear tower) against the housing, rack and pinion in both positions, and rolls the pinion against the rack over the full servo travel. The design has not been test-printed yet.
