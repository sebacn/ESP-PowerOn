# Upright variant: D1 mini standing beside the servo

The [wide variant](../variant_wide/README.md) with the WeMos D1 mini stood upright. The board is turned 90° counter-clockwise and turned over, so its micro-USB comes out through the **top wall** and its reset button faces the **right wall**. Everything else (pusher, servo, photoresistor, C1, lid opening, button window and LED hole) is the same as the wide variant, and so is the height.

| | Wide | Upright |
| --- | --- | --- |
| Outside, with lid | 102.5 × 41.9 × 18.1 mm | **95.7 × 41.9 × 18.1 mm** |
| D1 mini | lying, USB on the right | standing, USB on top, reset button on the right |
| Gaps | 5 mm to the servo | 5 mm to the servo, 2 mm from the board's right edge to the right wall |
| Walls, back plate, lid | 1.6 mm | 1.6 mm |

**[Interactive 3D view](https://sebacn.github.io/ESP-PowerOn/hardware/enclosure/variant_upright/viewer/)**

![Layout, facing the PC](images/enclosure_layout.png)

![Assembly](images/render_assembly.png)

## What is different

- **D1 mini:** stands upright 5 mm right of the servo, 25.6 mm wide and 34.2 mm tall, with its USB end 0.2 mm under the top wall. It is turned over compared with the wide variant: the ESP-12F faces the lid, and the CH340, micro-USB and reset button face the back plate. The PCB sits 7.5 mm off the back plate on three corner supports, so a USB plug has room above the back plate, and three lid pins hold it down; the reset-button corner is notched, so it has none. The pin edges are kept open for soldering and wires: 5 mm free on the left (to the servo) and 2 mm on the right (to the wall), from the back plate to the lid, along the whole pin row; the lid's lip is cut away beside the right pin row. Short tabs only below the pin rows (5.5 mm long, past the rounded antenna corners) and above the left pin row keep the board from sliding sideways.
- **Micro-USB opening:** in the top wall, 12 mm wide × 10.9 mm (1.6–12.5 mm from the back face), centred 16.4 mm in from the right outer edge.
- **Reset button:** in the board's notch on the right edge, 1–6.5 mm below the top edge, behind a 5.5 × 2.4 mm slot in the right wall: 33.6–39.1 mm above the bottom face, centred 6.6 mm from the back face. The button is up to about 4.5 mm inside the wall; press it with a toothpick.
- **Lid lip:** the same gaps as the wide variant (servo, finger, and none over the pusher at the top).

`check_fit.py` reports all clear over the whole servo travel for this variant.

## Files

| File | Notes |
| --- | --- |
| `stl/1_base_panel.stl` | Base for a flat front panel |
| `stl/1_base_laptop.stl` | Base with a 50 mm desk foot for a laptop edge |
| `stl/2_lid.stl` | Snap lid with the pusher opening |
| `stl/3_pusher_part_A.stl`, `stl/4_pusher_part_B.stl` | Same as the other variants |
| `drawings/base_panel_upright_1to1_A4.pdf` | 1:1 A4 top view of the panel base for a paper fit check: print at 100 % |
| `images/` | Layout, mechanism, renders |
| `viewer/` | Interactive 3D view |

Print and assemble as in the [main README](../README.md). The D1 mini goes in standing, ESP-12F toward you (the lid side) and the USB connector up into the top-wall opening.

## Regenerate

From `hardware/enclosure`:

```bash
export ENCLOSURE_VARIANT=upright
python3 make_stl.py && python3 check_fit.py && python3 render.py && python3 export_viewer.py
python3 stl_to_a4.py variant_upright/stl/1_base_panel.stl variant_upright/drawings/base_panel_upright_1to1_A4.pdf "ESP-PowerOn upright enclosure: base for a flat front panel"
```

`export_viewer.py` writes `viewer/assembly.json`; `viewer/index.html` is a copy of the main viewer with this variant's title and notes.
