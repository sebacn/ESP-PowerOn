#!/usr/bin/env python3
"""Draw the ESP-PowerOn wiring schematic.

The sheet follows include/config.h and src/device.cpp. A part the firmware
does not name is marked on the sheet as an assumption.

Regenerate from the repository root, or from anywhere:

    python3 -m pip install -r docs/requirements.txt
    python3 docs/schematic.py

Writes docs/schematic.pdf and docs/schematic-d1-mini.pdf, plus a PNG of each, beside this file.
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
PDF_PATH = HERE / "schematic.pdf"
PNG_PATH = HERE / "schematic.png"
D1_PDF_PATH = HERE / "schematic-d1-mini.pdf"
D1_PNG_PATH = HERE / "schematic-d1-mini.png"

# Dashed orange strokes are light and the servo horn, not copper.
NONELECTRICAL = "#c2410c"
INK = "#1c1917"
MUTED = "#44403c"


def text(drawing: schemdraw.Drawing, body: str, xy: tuple[float, float], **kwargs):
    drawing.add(elm.Label().at(xy).label(body, **kwargs))


class Sheet:
    def __init__(self, chip, pwm_pin, adc_pin, adc_note, pwm_note, usb_caption, notes):
        self.chip = chip
        self.pwm_pin = pwm_pin
        self.adc_pin = adc_pin
        self.adc_note = adc_note
        self.pwm_note = pwm_note
        self.usb_caption = usb_caption
        self.notes = notes


ESP32_SHEET = Sheet(
    chip="U1\nESP32 Dev Module\nesp32dev",
    pwm_pin="GPIO18",
    adc_pin="GPIO34",
    adc_note="ADC1 ch. 6 · 12-bit · 11 dB",
    pwm_note="50 Hz PWM · 500–2400 µs · 3.3 V logic",
    usb_caption="on the dev board · Serial 115200",
    notes=(
        "Wiring taken from include/config.h and src/device.cpp. Only those connections are drawn.",
        "U1   PlatformIO board esp32dev: Espressif ESP32 Dev Module, chip ESP32, 4 MB flash. That board is an ESP32-WROOM-32 class module.",
        "J1   USB socket on the dev board. It powers the board, programs it, and carries Serial at 115200. The USB-UART bridge is not named; CP2102, CH340, or similar is assumed.",
        "M1   Hobby servo. config.h says “SG90 or similar”. device.cpp: GPIO 18, 50 Hz, pulse 500–2400 µs. Wire colors in the README: signal orange or yellow, 5 V red, ground brown or black.",
        "PS1  External 5 V supply, the one the README recommends. Share its ground with U1. The board 5 V pin can feed the servo instead; do not connect it and PS1 at the same time.",
        "LDR1 Photoresistor aimed at the PC power LED. No part number in the firmware; a GL5528-class part is assumed. More light raises the GPIO 34 voltage.",
        "R1   10 kΩ, the value written in config.h, not a measured part. Divider: 3V3 — LDR1 — GPIO 34 — R1 — GND.",
        "GPIO 34 is input-only (ADC1 channel 6). The sketch sets a 12-bit reading and ADC_11db. No other GPIO is assigned.",
        "Not in this circuit: relay, optocoupler, transistor, series resistor on the servo signal, user button, or any sensor besides LDR1.",
    ),
)

D1_SHEET = Sheet(
    chip="U1\nD1 mini\nESP-12F",
    pwm_pin="GPIO14",
    adc_pin="A0",
    adc_note="A0 · 10-bit",
    pwm_note="D5 · 50 Hz PWM · 500–2400 µs · 3.3 V",
    usb_caption="micro-USB · CH340 · Serial 115200",
    notes=(
        "D1 mini variant. Wiring from include/config.h under ESP8266. Solid lines are wires. Dashed orange lines are not.",
        "U1   PlatformIO board d1_mini. ESP8266 in an ESP-12F, 4 MB flash, 80 MHz. Product: WeMos D1 mini with micro-USB.",
        "J1   micro-USB. The seller names the USB-UART as CH340. It powers the board, programs it, and carries Serial at 115200.",
        "M1   Same SG90-class servo. Signal is GPIO 14 (D5), not a boot strap. GPIO 0 (D3), GPIO 2 (D4), and GPIO 15 (D8) are left unused.",
        "PS1  External 5 V, ground shared with U1. The board 5 V pin is the alternative; do not tie it to PS1.",
        "LDR1 Same photoresistor, aimed at the PC power LED. A GL5528-class part is assumed. The node goes to the A0 header.",
        "R1   10 kΩ at the header, the value written in config.h. The D1 mini then divides A0 again before the chip.",
        "Onboard divider: typical D1 mini is 220 kΩ from A0 to the ADC and 100 kΩ to ground. The product page does not print those values.",
        "The chip ADC is 10-bit, 0–1 V. The sketch’s starting threshold is 375. Calibrate it. No relay, optocoupler, or transistor is used.",
    ),
)


def build(sheet: Sheet = ESP32_SHEET) -> schemdraw.Drawing:
    drawing = schemdraw.Drawing(unit=2.15, fontsize=11, lw=1.55)
    drawing.config(inches_per_unit=0.5, color=INK)

    esp = drawing.add(
        elm.Ic(
            size=(6.6, 8.6),
            edgepadH=1.05,
            leadlen=0.55,
            lsize=12,
            plblsize=10,
            pins=[
                elm.IcPin(name="5V", side="left", slot="2/2", anchorname="v5"),
                elm.IcPin(name="GND", side="left", slot="1/2", anchorname="gnd_l"),
                elm.IcPin(name=sheet.pwm_pin, side="right", slot="4/4", anchorname="pwm"),
                elm.IcPin(name="3V3", side="right", slot="3/4", anchorname="v3"),
                elm.IcPin(name=sheet.adc_pin, side="right", slot="2/4", anchorname="adc"),
                elm.IcPin(name="GND", side="right", slot="1/4", anchorname="gnd"),
            ],
            label=sheet.chip,
        )
        .theta(0)
        .anchor("center")
    )

    # Divider. Pin spacing matches `unit`, so the parts land on the pins.
    drawing.add(elm.Line().at(esp.adc).right(2.7))
    sense = drawing.here
    drawing.add(elm.Dot())
    drawing.push()
    drawing.add(elm.PhotoresistorIEEE().up().label("LDR1", loc="bot", ofst=(0.72, 0)))
    ldr_top = drawing.here
    drawing.add(elm.Dot())
    drawing.add(elm.Wire("-|").at(ldr_top).to(esp.v3))
    drawing.pop()

    drawing.add(elm.Resistor().at(sense).down().label("R1  10 kΩ", loc="bot", ofst=(0.62, 0)))
    sense_low = drawing.here
    drawing.add(elm.Dot())
    drawing.add(elm.Wire("-|").at(sense_low).to(esp.gnd))
    rail_y = sense_low[1]

    text(
        drawing,
        sheet.adc_note,
        ((esp.adc[0] + sense[0]) / 2, esp.adc[1] - 0.34),
        fontsize=9,
        color=MUTED,
    )

    drawing.add(elm.Line().at(esp.pwm).right(7.6))
    text(
        drawing,
        sheet.pwm_note,
        ((esp.pwm[0] + drawing.here[0]) / 2, esp.pwm[1] + 0.38),
        fontsize=9,
        color=MUTED,
    )
    servo = drawing.add(
        elm.Ic(
            size=(4.4, 3.6),
            edgepadH=0.48,
            leadlen=0.45,
            lsize=12,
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

    # SourceV().up() puts + at the top and − on the ground rail.
    supply_x = servo.vcc[0] - 2.15
    drawing.add(elm.Ground().at((supply_x, rail_y)))
    drawing.add(elm.Dot().at((supply_x, rail_y)))
    drawing.add(elm.SourceV().at((supply_x, rail_y)).up())
    plus = drawing.here
    text(drawing, "PS1", (supply_x + 0.85, (rail_y + plus[1]) / 2 + 0.18), fontsize=11, halign="left")
    text(
        drawing,
        "external 5 V",
        (supply_x + 0.85, (rail_y + plus[1]) / 2 - 0.28),
        fontsize=9,
        halign="left",
        color=MUTED,
    )
    drawing.add(elm.Wire("|-").at(plus).to(servo.vcc).dot())
    drawing.add(elm.Line().at(servo.gnd).toy(rail_y))
    drawing.add(elm.Dot())
    drawing.add(elm.Line().tox(supply_x))

    # USB feeds the dev-board 5 V pin. That pin is not wired to the servo.
    drawing.add(elm.Line().at(esp.v5).left(3.1))
    usb = drawing.add(
        elm.Ic(
            size=(2.7, 2.3),
            edgepadH=0.34,
            leadlen=0.4,
            lsize=11,
            pins=[
                elm.IcPin(name="VBUS", side="right", slot="2/2", anchorname="vbus"),
                elm.IcPin(name="GND", side="right", slot="1/2", anchorname="gnd"),
            ],
            label="J1\nUSB",
        )
        .theta(0)
        .anchor("vbus")
    )
    text(
        drawing,
        "5 V pin, from USB",
        (esp.v5[0] - 0.25, esp.v5[1] + 0.62),
        fontsize=9,
        halign="right",
    )
    text(
        drawing,
        "not tied to PS1",
        (esp.v5[0] - 0.25, esp.v5[1] + 0.26),
        fontsize=8,
        halign="right",
        color=NONELECTRICAL,
    )
    drawing.add(elm.Line().at(usb.gnd).toy(rail_y))
    drawing.add(elm.Dot())
    drawing.add(elm.Line().tox(esp.gnd_l[0]))
    drawing.add(elm.Line().at(esp.gnd_l).tox(usb.gnd[0]))
    usb_box = usb.get_bbox(transform=True, includetext=False)
    text(
        drawing,
        sheet.usb_caption,
        ((usb_box.xmin + usb_box.xmax) / 2, usb_box.ymin - 0.62),
        fontsize=8,
        color=MUTED,
    )

    servo_box = servo.get_bbox(transform=True, includetext=False)
    horn_y = (servo_box.ymin + servo_box.ymax) / 2
    pc_x = servo_box.xmax + 2.6
    pc_w = 4.8
    pc_y = horn_y - 1.35
    pc_h = 4.5
    drawing.add(
        elm.Rect(corner1=(0, 0), corner2=(pc_w, pc_h), fill="#fff7ed", lw=1.25, ls="--", color=NONELECTRICAL)
        .theta(0)
        .at((pc_x, pc_y))
    )
    text(drawing, "PC case", (pc_x + pc_w / 2, horn_y + 2.55), fontsize=12, color=NONELECTRICAL)
    text(
        drawing,
        "not wired to this board",
        (pc_x + pc_w / 2, horn_y + 2.15),
        fontsize=9,
        color=NONELECTRICAL,
    )
    drawing.add(elm.LED().theta(0).at((pc_x + 0.55, horn_y + 0.95)).right().color(NONELECTRICAL))
    text(
        drawing,
        "power LED",
        (pc_x + 2.85, horn_y + 0.95),
        fontsize=9,
        halign="left",
        color=NONELECTRICAL,
    )
    button_at = (pc_x + 0.7, horn_y)
    drawing.add(elm.Button().theta(0).at(button_at).right().color(NONELECTRICAL))
    text(
        drawing,
        "power button",
        (pc_x + pc_w / 2, horn_y - 0.72),
        fontsize=9,
        color=NONELECTRICAL,
    )
    drawing.add(
        elm.Line().at((servo_box.xmax, horn_y)).to(button_at).color(NONELECTRICAL).linestyle("--")
    )
    text(
        drawing,
        "horn\nmechanical only",
        ((servo_box.xmax + button_at[0]) / 2, horn_y + 0.62),
        fontsize=8,
        color=NONELECTRICAL,
    )

    # Title and notes use the placed geometry so they stay off the parts.
    sheet_left = usb_box.xmin - 0.15
    text(drawing, "ESP-PowerOn", (sheet_left, esp.pwm[1] + 2.15), fontsize=18, halign="left")
    text(
        drawing,
        "Solid black lines are wires. Dashed orange lines are not.",
        (sheet_left, esp.pwm[1] + 1.6),
        fontsize=10,
        halign="left",
        color=MUTED,
    )

    notes = list(sheet.notes)
    notes_top = min(usb_box.ymin, esp.get_bbox(transform=True, includetext=False).ymin) - 1.35
    for index, line in enumerate(notes):
        text(drawing, line, (sheet_left, notes_top - index * 0.48), fontsize=9, halign="left")

    return drawing


def save_sheet(sheet: Sheet, pdf_path: Path, png_path: Path) -> None:
    drawing = build(sheet)
    drawing.draw(show=False)
    drawing.save(pdf_path, transparent=False, dpi=160)
    drawing.save(png_path, transparent=False, dpi=140)
    print(f"wrote {pdf_path}")
    print(f"wrote {png_path}")


def main() -> None:
    save_sheet(ESP32_SHEET, PDF_PATH, PNG_PATH)
    save_sheet(D1_SHEET, D1_PDF_PATH, D1_PNG_PATH)


if __name__ == "__main__":
    main()
