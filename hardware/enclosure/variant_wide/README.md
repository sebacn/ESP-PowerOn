# Wide variant: D1 mini beside the servo

The same pusher, servo, photoresistor and lid opening as the [main enclosure](../README.md), with the WeMos D1 mini moved from above the servo to its right. That makes the box much lower and wider:

| | Main (tall) | Wide |
| --- | --- | --- |
| Outside, with lid | 63.7 × 72.5 × 18.1 mm | **102.5 × 41.9 × 18.1 mm** |
| D1 mini | above the servo, mounted flipped | right of the servo with 5 mm free space, 5 mm below the top wall, not flipped |

**[Interactive 3D view](https://sebacn.github.io/ESP-PowerOn/hardware/enclosure/variant_wide/viewer/)**

![Layout, facing the PC](images/enclosure_layout.png)

![Assembly](images/render_assembly.png)

## What is different

- **D1 mini:** 5 mm right of the servo body and 5 mm below the inner top wall (measured from the PCB's top edge; the reset button sits in the board's notch, inside that edge), micro-USB through the right wall. It is not flipped: the ESP-12F faces the back plate, and the CH340, micro-USB and reset button face the lid, as on a board lying face-up on the desk. The PCB sits 6.5 mm off the back plate on three corner supports and three lid pins hold it down; the reset-button corner is notched, so it has none.
- **Reset button:** under a 5.5 × 2.4 mm slot in the top wall, 2.8–8.3 mm from the right outer edge, as in the main variant. The button is up to about 7.5 mm below the wall, in the board's notch; use a toothpick or a straightened paper clip.
- **Pin rows:** along the D1 mini's top and bottom edges, with 5 mm free above (to the top wall) and 6.6 mm below; the lid's lip is cut away beside them, so wires can pass with the lid on.
- **F1 PTC:** fits in the free space above the servo.
- **Lid lip:** besides the gaps by the servo and the finger, it has no lip over the pusher at the top, where the top wall is close to part A.

Parts A and B, the spring, the horn cut, the servo angles (rest 70°, push 20°), and the button window and LED hole positions are the same as in the main enclosure. `check_fit.py` reports all clear over the whole servo travel for this variant too.

## Files

| File | Notes |
| --- | --- |
| `stl/1_base_panel.stl` | Base for a flat front panel |
| `stl/1_base_laptop.stl` | Base with a 50 mm desk foot for a laptop edge |
| `stl/2_lid.stl` | Snap lid with the pusher opening |
| `stl/3_pusher_part_A.stl`, `stl/4_pusher_part_B.stl` | Same as the main enclosure |
| `drawings/base_panel_wide_1to1_A4.pdf` | 1:1 A4 top view of the panel base for a paper fit check: print at 100 % |
| `images/` | Layout, mechanism, renders |
| `viewer/` | Interactive 3D view |

Print and assemble as in the [main README](../README.md), except that the D1 mini goes in face-up next to the servo.

## Regenerate

From `hardware/enclosure`:

```bash
export ENCLOSURE_VARIANT=wide
python3 make_stl.py && python3 check_fit.py && python3 render.py && python3 export_viewer.py
python3 stl_to_a4.py variant_wide/stl/1_base_panel.stl variant_wide/drawings/base_panel_wide_1to1_A4.pdf "ESP-PowerOn wide enclosure: base for a flat front panel"
```

`export_viewer.py` writes `viewer/assembly.json`; `viewer/index.html` is a copy of the main viewer with this variant's title and notes.
