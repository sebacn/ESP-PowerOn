# Enclosure and spring pusher

A 3D-printed box for the whole device: a WeMos D1 mini, an SG90 servo, a two-part spring pusher, and the photoresistor. The back of the box is taped to the PC front panel over the power button. The photoresistor looks through a hole at the power LED, 10 mm left of the button.

**[Interactive 3D view](https://sebacn.github.io/ESP-PowerOn/hardware/enclosure/viewer/)**

![Layout, facing the PC](images/enclosure_layout.png)

![Assembly, rest and pressed](images/render_assembly.png)

## Variants

| Variant | D1 mini | Outside with lid | Files |
| --- | --- | --- | --- |
| Tall (this folder) | above the servo, mounted flipped | 63.7 × 72.5 × 18.1 mm | `stl/`, `images/`, `viewer/` |
| [Wide](variant_wide/README.md) | right of the servo, 5 mm gap, not flipped | 102.5 × 41.9 × 18.1 mm | `variant_wide/` |
| [Upright](variant_upright/README.md) | right of the servo standing upright, USB through the top wall, reset through the right wall | 95.7 × 41.9 × 18.1 mm | `variant_upright/` |

The scripts build the tall variant by default; set `ENCLOSURE_VARIANT=wide` or `ENCLOSURE_VARIANT=upright` for the others. `stl_to_a4.py` makes a 1:1 A4 drawing of a base STL for a paper fit check.

## How the pusher works

The pusher works like the spring drive in a clock wheel. **Part A** is fixed to the servo horn and has a curved channel holding one pen spring. **Part B** turns freely on A's boss and carries the finger. A tab on B sits in A's channel:

1. **Rest to contact:** the spring pushes B's tab against A's end wall E2, so A and B turn together and the finger swings toward the button.
2. **Contact to pressed:** the button stops B. A keeps turning and compresses the spring, so the button force comes from the spring, not from the servo's 1.8 kg·cm.
3. **Release:** A turns back, and its end wall E2 pulls B and the finger away from the button.

![Pusher section at rest, contact and pressed](images/pusher_mechanism.png)

| | Servo angle | Finger | Spring |
| --- | --- | --- | --- |
| Rest | 70° (`kDefaultRestAngle`) | 9.3 mm from the button | 2.0 mm preload |
| Contact | 45° | touches the button | 2.0 mm |
| Pressed | 20° (`kDefaultPushAngle`) | held on the button | 6.4 mm compressed, 8.6 mm long |

The finger presses when the servo turns clockwise as seen from the horn. On a typical SG90 that is a smaller angle, so `include/config.h` sets rest 70° and push 20°. If **Enable PC** moves the finger away from the button, your servo turns the other way: swap the two angles on the Settings page.

### Spring and force

The default spring is **0.5 × 6 × 15 mm** from the MACSEO 240-piece set (wire × outer diameter × free length). The channel is 6.6 mm wide and sits at a 10 mm radius. The finger tip is 21.9 mm from the shaft, so:

button force ≈ spring rate × compression × 10 / 21.9

A 0.5 × 6 × 15 spring is roughly 0.4–0.7 N/mm, which gives about 1.2–2 N on the button when pressed (6.4 mm compression). That is enough for a typical PC tact switch; the spring-rate figures are estimates, so try it.

| Want | Change in `geometry.py` |
| --- | --- |
| More force | `SPRING_L = 10.0` (a stiffer 0.5 × 6 × 10 spring), or a larger `OVERTRAVEL` |
| Less force | 0.4 × 5 springs: `SPRING_WIRE = 0.4`, `SPRING_OD = 5.0` |
| Longer finger travel | larger difference between the two angles in `include/config.h` |

`check_fit.py` reports the pressed spring length; keep it well above the spring's solid length.

## Parts

| File | Qty | Print |
| --- | --- | --- |
| `stl/1_base_panel.stl` | 1 | For a flat front panel (mini-PC). Back plate on the bed |
| `stl/1_base_laptop.stl` | 1 | Instead of the panel base, for a laptop side edge. Same box with a 50 mm foot taped to the desk |
| `stl/2_lid.stl` | 1 | Snap-fit lid with the pusher opening, outer face on the bed |
| `drawings/base_panel_tall_1to1_A4.pdf` | - | 1:1 A4 top view of the panel base for a paper fit check: print at 100 % |
| `drawings/pusher_parts_1to1_A4.pdf` | `stl_views_a4.py` | 1:1 A4 top, side and bottom views of pusher parts A and B (the same in every variant): print at 100 % |
| `stl/3_pusher_part_A.stl` | 1 | Horn-pocket face on the bed |
| `stl/4_pusher_part_B.stl` | 1 | Flat face on the bed, tab up |

PETG or PLA, 0.4 mm nozzle, 0.16–0.2 mm layers. The side, top and bottom walls, the back plate and the lid plate are 1.6 mm thick (`WALL`, `PLATE`, `LID_T`), which is 4 perimeters with a 0.4 mm nozzle. No supports are needed (the USB opening and the screw pilots bridge). Parts A and B are meshed from exact distance fields, so their curved and flat faces are smooth, with no voxel steps.

Bought parts:

- WeMos D1 mini (ESP8266, ESP-12F). Pinout below
- SG90 servo with its **single-arm horn** (arm cut to 13 mm from the hub centre), horn screw, and two mounting screws
- GL5528-class photoresistor (5 mm head), R1 10 kΩ, C1 470–1000 µF (up to Ø10 × 17 mm), C2 100 nF, F1 MF-R050 PTC: the main README's hardware table
- One 0.5 × 6 × 15 mm compression spring
- 3M VHB or other double-sided foam tape, about 1 mm thick

![WeMos D1 mini pinout](../../docs/d1-mini-pinout.png)

## Layout

| | Position |
| --- | --- |
| Outside | 63.7 × 72.5 mm, 18.1 mm deep with the lid (laptop base: 50 mm deep foot). Parts A and B stand up to 5.7 mm out of the lid opening |
| Outer edges | Rounded R1 (`EDGE_R` in `geometry.py`): around the taped back face, the four corners, the lid's outer face and the bottom front edge; the laptop foot's top edges R0.6. The base/lid seam stays square, so the closed box reads as one block |
| Button | Centre 5 mm above the bottom face. Window in the back plate 14 × 10 mm (fits a Ø9 round or 13 × 4 oblong button) |
| LED / photoresistor | 10 mm left of the button centre. Ø3 hole, LDR pocket for a 5 mm head behind it |
| D1 mini | Top right, mounted **flipped**: ESP-12F, micro-USB and reset button face the back plate, USB still through the right wall. PCB 8 mm off the back plate on three corner supports (none at the reset-button notch). The reset button sits in the board's notch on the top edge, under a 5.5 × 2.4 mm slot in the top wall: press it with a toothpick or paper clip |
| D1 mini holders | Checked against the KiCad footprint `WEMOS_D1_mini_light` (see below). Corner supports and lid pins sit at the two antenna-end corners and the USB-end corner of the 5V side, none at the reset-button notch |
| Pin rows | The D1 mini's pin rows run along its top and bottom edges. 2 mm free above the top row (to the top wall) and 5.7 mm below the bottom row, and the lid's lip is cut away beside them, so wires can pass with the lid on |
| SG90 | Bottom right, shaft pointing left, tabs screwed to a mount plate, held by a lid pin |
| Pusher | Over the button. A Ø3 × 4.5 mm stub shaft on A's boss runs in a slot in the bearing wall left of B, so A and B turn on two bearings (servo spline and shaft). The wall's right face keeps B on A's boss (0.3 mm play); the slot is open toward the lid so the servo still drops in from the front, and a tongue on the lid closes it over the shaft. The lid has an opening the pusher swings through, so the box is only as deep as the servo |
| C1 | Cradle in the bottom left. C2, F1, R1 and the wires are soldered on wires in the free space |


## D1 mini footprint and holders

The holders were checked against the KiCad library footprint `WEMOS_D1_mini_light` (the WEMOS dimension PDF is a drawing with no readable text). All three variants use these numbers:

| | D1 mini | Holders |
| --- | --- | --- |
| Board | 34.2 × 25.6 mm, antenna-end corners rounded R2 | Corner supports 2.2 × 2.2 mm under the PCB |
| Pin rows | 8 pins at 2.54 mm, 1.37 mm in from the long edges, centred along the board: first and last pin 8.21 mm from the ends | Nothing within 1.2 mm of any pin on either face; on the narrow side the lid's lip is cut away beside the whole row |
| Antenna end | No-copper antenna strip 6.8 mm deep across the board | Only plastic there: two corner supports, locators 5.5 mm long on the straight part of the long edges (the first 2 mm are the rounded corner), and two lid pins 1.5 mm in from the end so they press on the PCB, not past the rounded corner |
| Reset button | Sits in a 2.54 × 6.9 mm notch at the USB-end corner of the RST/3V3 side | No support, locator or lid pin at that corner, since there is no PCB there. The stick slot is 5.5 mm long, 1.0–6.5 mm from the USB end, so it covers the button wherever it sits in the notch |

Clone boards vary by about 0.5 mm. If yours has no notch, or the button is somewhere else, the slot still lines up as long as the button is within 6.5 mm of the USB end.

## Assemble

1. **Firmware first.** Flash the firmware and power it from USB. The servo goes to the rest angle (70°).
2. **Horn.** Cut the single-arm horn's arm 13 mm from the hub centre with side cutters, so it fits inside part A's disc. With the servo at rest, press it on the spline pointing toward where the lid will be (away from the back plate), tilted about 25° up. Screw it.
3. **Part A.** Push A onto the horn so the arm sits in A's tapered pocket and the hub in the round recess. A drop of CA glue keeps it from sliding off.
4. **Spring and part B.** Lay the spring in A's channel against the far end wall E1. Put B on A's boss with the tab in the channel, push the tab against the spring, and turn B until the tab sits against the near end wall E2. The spring is now preloaded by 2 mm.
5. **Servo into the base.** Slide the servo with A and B into the mount-plate slot from the open front, so A's stub shaft drops into the slot in the bearing wall. The tabs sit behind the plate. Screw both tabs to the plate with a short screwdriver.
6. **Photoresistor.** Push the photoresistor into the pocket next to the button window, head toward the back plate, leads toward the front.
7. **Wiring** (main README and the D1 mini drawing): servo signal to D5, servo + through F1 to 5V, servo − to G, C1 and C2 across servo 5 V and GND close to the servo, LDR from 3V3 to A0, 10 kΩ from A0 to G. C1 lies between the left wall and the bearing wall, on two bars.
8. **D1 mini.** Turn the D1 mini over (ESP-12F toward the back plate) and lay it on its corner supports with the micro-USB in the right-wall opening and the reset button on the top edge, under the top-wall slot. Solder the wires on the side that faces you.
9. **Lid.** Snap it on; parts A and B come through its opening, and its tongue closes the shaft slot. Its pins hold the D1 mini and the servo down. The lip has gaps where the servo and the finger come close to the walls.
10. **Mount.** Cut the tape out around the button window and the LED hole.
    - Panel base: stick the back plate to the front panel with the button centred in the window.
    - Laptop base: stick the foot to the desk, with the back plate against the laptop edge and the button in the window. A thin strip of tape on the edge helps.
11. **Calibrate.** Check rest and push on the Settings page. At the push angle the finger should be pressing and the spring compressed, without the servo straining. Set the LED threshold as the main README describes.

## Regenerate

```bash
python3 -m pip install numpy scipy scikit-image matplotlib
cd hardware/enclosure
python3 make_stl.py        # STL files in stl/
python3 check_fit.py       # interference check over the servo travel
python3 render.py          # images/
python3 export_viewer.py   # viewer/assembly.json for the 3D viewer
```

`viewer/index.html` ([open it on GitHub Pages](https://sebacn.github.io/ESP-PowerOn/hardware/enclosure/viewer/)) is an interactive 3D view of the assembly: rotate, hide parts, see-through walls, a section cut, an exploded view, and a servo slider that shows the spring pusher working. Serve the folder (`python3 -m http.server -d hardware/enclosure/viewer`) and open http://localhost:8000; it loads three.js from a CDN.

Everything is set in the `PARAMETERS` block of `geometry.py`: LED offset, button window, button height above the bottom face, spring size, pivot position, and the SG90 dimensions. `make_stl.py` reads the servo angles from `include/config.h`.

The servo and horn sizes were measured from photos of a TowerPro SG90 and its single-arm horn against a ruler, so check them with calipers: `TAB_TO_TOWER` (mounting-tab top face to the top of the gear tower, 9.6 mm), `TOWER_H` (5.6 mm), `HORN_CUT` (13 mm) and the pocket widths, and `HORN_HUB_ABOVE` (how far the horn's spline sleeve stands below the arm, 2.4 mm). A taller horn moves A and B toward the rib, which leaves 1.5 mm of room. The enclosure depth follows from the horn length; `make_stl.py` stops if the cut horn would stick out of part A.

`check_fit.py` voxel-checks a nominal SG90 and D1 mini against the base and lid, and part A and part B against everything at 11 servo angles from rest to pushed. The current design reports all clear. It has not been test-printed.
