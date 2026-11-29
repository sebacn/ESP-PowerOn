#!/usr/bin/env python3
"""Draw the WeMos D1 mini (ESP-12F) wiring schematic.

The header is the standard D1 mini order with the micro-USB at the bottom
of the sheet: 3V3 and 5V are the pins next to the connector. Every D-pin is
labeled with its GPIO number. Only D5 (GPIO 14), A0, 3V3, 5V, and GND are
wired, matching include/config.h for ESP8266. The servo, photoresistor
divider, and external 5 V supply are the same circuit as the ESP32 sheet.

    python3 -m pip install -r docs/requirements.txt
    python3 docs/schematic_d1mini.py

Writes docs/schematic-d1mini.pdf and docs/schematic-d1mini.png.
"""

from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
matplotlib.rcParams["pdf.fonttype"] = 42
matplotlib.rcParams["ps.fonttype"] = 42

import schemdraw
import schemdraw.elements as elm

HERE = Path(__file__).resolve().parent
PDF_PATH = HERE / "schematic-d1mini.pdf"
PNG_PATH = HERE / "schematic-d1mini.png"

NONELECTRICAL = "#c2410c"
INK = "#1c1917"
MUTED = "#44403c"


def text(drawing: schemdraw.Drawing, body: str, xy: tuple[float, float], **kwargs):
    drawing.add(elm.Label().at(xy).label(body, **kwargs))


def unused(drawing: schemdraw.Drawing, anchor, to_the_right: bool) -> None:
    line = elm.Line().at(anchor).theta(0)
    drawing.add(line.right(0.4) if to_the_right else line.left(0.4))
    drawing.add(elm.NoConnect().theta(0))


def build() -> schemdraw.Drawing:
    drawing = schemdraw.Drawing(unit=2.05, fontsize=10, lw=1.45)
    drawing.config(inches_per_unit=0.46, color=INK)

    # Slot 8 is the top of the symbol, slot 1 the bottom. That puts the
    # micro-USB end (3V3 and 5V) at the bottom, matching the board.
    board = drawing.add(
        elm.Ic(
            size=(8.4, 10.4),
            edgepadH=0.38,
            leadlen=0.48,
            lsize=11,
            plblsize=8,
            pins=[
                elm.IcPin(name="RST", side="right", slot="8/8", anchorname="rst"),
                elm.IcPin(name="A0", side="right", slot="7/8", anchorname="adc"),
                elm.IcPin(name="D0", side="right", slot="6/8", anchorname="d0"),
                elm.IcPin(name="D5", side="right", slot="5/8", anchorname="pwm"),
                elm.IcPin(name="D6", side="right", slot="4/8", anchorname="d6"),
                elm.IcPin(name="D7", side="right", slot="3/8", anchorname="d7"),
                elm.IcPin(name="D8*", side="right", slot="2/8", anchorname="d8"),
                elm.IcPin(name="3V3", side="right", slot="1/8", anchorname="v3"),
                elm.IcPin(name="TX", side="left", slot="8/8", anchorname="tx"),
                elm.IcPin(name="RX", side="left", slot="7/8", anchorname="rx"),
                elm.IcPin(name="D1", side="left", slot="6/8", anchorname="d1"),
                elm.IcPin(name="D2", side="left", slot="5/8", anchorname="d2"),
                elm.IcPin(name="D3*", side="left", slot="4/8", anchorname="d3"),
                elm.IcPin(name="D4*", side="left", slot="3/8", anchorname="d4"),
                elm.IcPin(name="GND", side="left", slot="2/8", anchorname="gnd"),
                elm.IcPin(name="5V", side="left", slot="1/8", anchorname="v5"),
            ],
            label="U1\nWeMos D1 mini\nESP-12F\nESP8266",
        )
        .theta(0)
        .anchor("center")
    )

    def gpio(anchor, label, to_the_right):
        x = anchor[0] + (1.15 if to_the_right else -1.15)
        text(
            drawing,
            label,
            (x, anchor[1] + 0.24),
            fontsize=7,
            halign="left" if to_the_right else "right",
            color=MUTED,
        )

    for anchor in (board.rst, board.d0, board.d6, board.d7, board.d8):
        unused(drawing, anchor, True)
    for anchor in (board.d1, board.d2, board.d3, board.d4):
        unused(drawing, anchor, False)
    gpio(board.d0, "GPIO16", True)
    gpio(board.pwm, "GPIO14", True)
    gpio(board.d6, "GPIO12", True)
    gpio(board.d7, "GPIO13", True)
    gpio(board.d8, "GPIO15", True)
    gpio(board.adc, "ADC", True)
    gpio(board.tx, "GPIO1", False)
    gpio(board.rx, "GPIO3", False)
    gpio(board.d1, "GPIO5", False)
    gpio(board.d2, "GPIO4", False)
    gpio(board.d3, "GPIO0", False)
    gpio(board.d4, "GPIO2", False)

    drawing.add(elm.Line().at(board.tx).left(0.7))
    drawing.add(elm.Line().at(board.rx).left(0.7))
    text(
        drawing,
        "to CH340",
        (board.tx[0] - 1.7, (board.tx[1] + board.rx[1]) / 2),
        fontsize=8,
        halign="right",
        color=MUTED,
    )

    # Photoresistor divider on A0. 3V3 rises to the right of that column.
    drawing.add(elm.Line().at(board.adc).right(3.1))
    sense = drawing.here
    drawing.add(elm.Dot())
    drawing.push()
    drawing.add(elm.PhotoresistorIEEE().up().label("LDR1", loc="bot", ofst=(0.68, 0)))
    ldr_top = drawing.here
    drawing.add(elm.Dot())
    drawing.pop()
    drawing.add(elm.Resistor().at(sense).down().label("R1  10 kΩ", loc="bot", ofst=(0.58, 0)))
    sense_low = drawing.here
    drawing.add(elm.Dot())

    rise_x = sense[0] + 1.2
    drawing.add(elm.Line().at(board.v3).tox(rise_x))
    drawing.add(elm.Line().toy(ldr_top[1]))
    drawing.add(elm.Line().tox(ldr_top[0]))
    drawing.add(elm.Dot().at(ldr_top))

    # D5 steps up above the divider so the servo lead does not cross 3V3.
    lane_y = board.rst[1] + 1.15
    drawing.add(elm.Line().at(board.pwm).right(0.7))
    drawing.add(elm.Line().toy(lane_y))
    drawing.add(elm.Line().right(11.3))
    text(
        drawing,
        "D5 · GPIO 14 · 50 Hz · 500–2400 µs · 3.3 V",
        (board.pwm[0] + 4.6, lane_y + 0.32),
        fontsize=8,
        color=MUTED,
    )
    servo = drawing.add(
        elm.Ic(
            size=(4.2, 3.4),
            edgepadH=0.42,
            leadlen=0.4,
            lsize=11,
            pins=[
                elm.IcPin(name="SIG", side="left", slot="3/3", anchorname="sig"),
                elm.IcPin(name="+5 V", side="left", slot="2/3", anchorname="vcc"),
                elm.IcPin(name="GND", side="left", slot="1/3", anchorname="gnd"),
            ],
            label="M1\nservo",
        )
        .theta(0)
        .anchor("sig")
    )

    # One ground rail under the board, from the G pin to the servo and R1.
    drawing.add(elm.Line().at(board.gnd).down().toy(sense_low[1] - 1.35))
    rail = drawing.here
    drawing.add(elm.Dot())
    drawing.add(elm.Line().at(sense_low).toy(rail[1]))
    drawing.add(elm.Line().tox(rail[0]))
    drawing.add(elm.Line().at(servo.gnd).toy(rail[1]))
    drawing.add(elm.Dot())
    drawing.add(elm.Line().tox(sense_low[0]))
    drawing.add(elm.Ground().at((sense_low[0], rail[1])))

    supply_x = servo.vcc[0] - 4.9
    drawing.add(elm.Ground().at((supply_x, rail[1])))
    drawing.add(elm.Dot().at((supply_x, rail[1])))
    drawing.add(elm.SourceV().at((supply_x, rail[1])).up())
    plus = drawing.here
    text(drawing, "PS1", (supply_x - 0.3, (rail[1] + plus[1]) / 2), fontsize=9, halign="right")
    text(drawing, "external 5 V", (supply_x - 0.3, (rail[1] + plus[1]) / 2 - 0.32), fontsize=8, halign="right", color=MUTED)
    drawing.add(elm.Line().at(plus).toy(servo.vcc[1]))
    drawing.add(elm.Dot())
    drawing.add(elm.FuseIEC().right().length(1.3).label("F1  MF-R050, optional", loc="top", fontsize=7))
    c1_x = servo.vcc[0] - 1.5
    c2_x = c1_x - 1.1
    drawing.add(elm.Line().tox(c2_x))
    drawing.add(elm.Dot())
    drawing.add(elm.Line().tox(c1_x))
    drawing.add(elm.Dot())
    drawing.add(elm.Line().tox(servo.vcc[0]))
    drawing.add(elm.Dot().at(servo.vcc))
    drawing.add(elm.Capacitor(polar=True).at((c1_x, servo.vcc[1])).down().length(1.6).label("C1  470–1000 µF, 10 V+", loc="right", fontsize=7))
    drawing.add(elm.Line().toy(rail[1]))
    drawing.add(elm.Dot())
    drawing.add(elm.Capacitor().at((c2_x, servo.vcc[1])).down().length(1.05).label("C2  100 nF, optional", loc="left", fontsize=7))
    drawing.add(elm.Line().toy(rail[1]))
    drawing.add(elm.Dot())

    # micro-USB is the board's 5 V source. It is not tied to the servo.
    drawing.add(elm.Line().at(board.v5).left(2.4))
    usb = drawing.add(
        elm.Ic(
            size=(2.8, 2.15),
            edgepadH=0.28,
            leadlen=0.35,
            lsize=10,
            pins=[
                elm.IcPin(name="VBUS", side="right", slot="2/2", anchorname="vbus"),
                elm.IcPin(name="GND", side="right", slot="1/2", anchorname="gnd"),
            ],
            label="J1\nmicro-USB",
        )
        .theta(0)
        .anchor("vbus")
    )
    drawing.add(elm.Line().at(usb.gnd).toy(rail[1]))
    drawing.add(elm.Line().tox(rail[0]))
    text(drawing, "USB 5 V, can feed the servo", (board.v5[0] - 1.15, board.v5[1] + 0.55), fontsize=8, halign="right")
    text(
        drawing,
        "never in parallel with PS1",
        (board.v5[0] - 1.15, board.v5[1] + 0.22),
        fontsize=8,
        halign="right",
        color=NONELECTRICAL,
    )
    usb_box = usb.get_bbox(transform=True, includetext=False)
    text(
        drawing,
        "CH340 · Serial 115200",
        ((usb_box.xmin + usb_box.xmax) / 2, usb_box.ymin - 0.42),
        fontsize=8,
        color=MUTED,
    )

    servo_box = servo.get_bbox(transform=True, includetext=False)
    horn_y = servo.vcc[1]
    pc_x = servo_box.xmax + 2.3
    pc_w = 4.6
    pc_y = horn_y - 1.25
    pc_h = 4.15
    drawing.add(
        elm.Rect(corner1=(0, 0), corner2=(pc_w, pc_h), fill="#fff7ed", lw=1.2, ls="--", color=NONELECTRICAL)
        .theta(0)
        .at((pc_x, pc_y))
    )
    text(drawing, "PC case", (pc_x + pc_w / 2, horn_y + 2.45), fontsize=12, color=NONELECTRICAL)
    text(drawing, "not wired to this board", (pc_x + pc_w / 2, horn_y + 2.05), fontsize=8, color=NONELECTRICAL)
    drawing.add(elm.LED().theta(0).at((pc_x + 0.5, horn_y + 0.95)).right().color(NONELECTRICAL))
    text(drawing, "power LED", (pc_x + 2.75, horn_y + 0.95), fontsize=8, halign="left", color=NONELECTRICAL)
    button_at = (pc_x + 0.65, horn_y)
    drawing.add(elm.Button().theta(0).at(button_at).right().color(NONELECTRICAL))
    text(drawing, "power button", (pc_x + pc_w / 2, horn_y - 0.62), fontsize=8, color=NONELECTRICAL)
    drawing.add(elm.Line().at((servo_box.xmax, horn_y)).to(button_at).color(NONELECTRICAL).linestyle("--"))
    text(
        drawing,
        "horn\nmechanical only",
        ((servo_box.xmax + button_at[0]) / 2, horn_y + 0.55),
        fontsize=8,
        color=NONELECTRICAL,
    )

    sheet_left = usb_box.xmin - 0.2
    text(drawing, "ESP-PowerOn · D1 mini", (sheet_left, lane_y + 1.15), fontsize=16, halign="left")
    text(
        drawing,
        "D-pin is inside the box. GPIO number is beside the pin. An X is unused. * is a boot strap.",
        (sheet_left, lane_y + 0.72),
        fontsize=9,
        halign="left",
        color=MUTED,
    )

    notes = [
        "WeMos D1 mini, ESP-12F, micro-USB. Header order has the USB at the bottom of this sheet.",
        "Wired pins are the ESP8266 map in include/config.h: D5 / GPIO 14 servo, A0 photoresistor, 3V3, GND, and 5 V from USB.",
        "D3 / GPIO 0 and D4 / GPIO 2 must be high at boot. D8 / GPIO 15 must be low. They are open here. D4 also drives the onboard LED.",
        "TX / GPIO 1 and RX / GPIO 3 stay on the board, connected to the CH340. The product page names that USB-UART.",
        "M1 is the SG90-class servo. PS1 is a separate 5 V supply. The 5 V pin is USB 5 V and can feed one SG90 instead. Never tie PS1 to that pin.",
        "C1 is 470–1000 µF, 10 V or higher, across servo 5 V and GND near M1, plus toward 5 V. C2 is an optional 100 nF ceramic. F1 is an optional Bourns MF-R050 (0.50 A hold, 1.0 A trip, 60 V).",
        "LDR1 part is not named; a GL5528-class photoresistor is assumed. R1 is 10 kΩ because config.h says so.",
        "The D1 mini divides A0 before the chip (typical 220 kΩ series, 100 kΩ to ground). Those values are not on the product page.",
        "The ESP-12F ADC is 10-bit, 0–1 V at the die. Starting threshold in the sketch is 375. No relay, optocoupler, or transistor.",
    ]
    notes_top = rail[1] - 1.15
    for index, line in enumerate(notes):
        text(drawing, line, (sheet_left, notes_top - index * 0.42), fontsize=8, halign="left")

    return drawing


def main() -> None:
    drawing = build()
    drawing.draw(show=False)
    drawing.save(PDF_PATH, transparent=False, dpi=150)
    drawing.save(PNG_PATH, transparent=False, dpi=130)
    print(f"wrote {PDF_PATH}")
    print(f"wrote {PNG_PATH}")


if __name__ == "__main__":
    main()
