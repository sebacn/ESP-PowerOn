"""WeMos D1 mini (ESP8266, ESP-12F) top-view pinout with the pins ESP-PowerOn uses.
python3 docs/d1_mini_pinout.py  ->  docs/d1-mini-pinout.png"""
import os
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, Rectangle, Circle

HERE = os.path.dirname(os.path.abspath(__file__))

# top view, antenna up, micro-USB down; pins listed from the antenna end
LEFT = [("RST", "reset"), ("A0", "ADC 0-3.2 V"), ("D0", "GPIO16"), ("D5", "GPIO14"),
        ("D6", "GPIO12"), ("D7", "GPIO13"), ("D8", "GPIO15"), ("3V3", "3.3 V")]
RIGHT = [("TX", "GPIO1"), ("RX", "GPIO3"), ("D1", "GPIO5"), ("D2", "GPIO4"),
         ("D3", "GPIO0"), ("D4", "GPIO2"), ("G", "GND"), ("5V", "5 V (USB)")]
USED = {"D5": ("Servo signal", "#e07b39"), "A0": ("Photoresistor (to 10 k to GND)", "#2a9d8f"),
        "3V3": ("Photoresistor top", "#2a9d8f"), "5V": ("Servo + (via F1, C1)", "#c0392b"),
        "G": ("Servo -, 10 k, C1 -", "#333333")}
STRAP = {"D3", "D4", "D8"}

W, H = 25.6, 34.2
pitch = 2.54
fig, ax = plt.subplots(figsize=(12, 6.2), dpi=150)
ax.add_patch(FancyBboxPatch((0, 0), W, H, boxstyle="round,pad=0,rounding_size=1.2", fc="#1f5f8b", ec="k", lw=1.5))
ax.add_patch(Rectangle((4.8, 10.0), 16, 24.0, fc="#c9ced3", ec="#555", lw=1))            # ESP-12F, 16 x 24
ax.add_patch(Rectangle((4.8, 28.0), 16, 6.0, fc="#d7dbe0", ec="#555", lw=0.6, hatch="////"))  # antenna
ax.text(12.8, 20.5, "ESP-12F\n(ESP8266)", ha="center", va="center", fontsize=11)
ax.text(12.8, 30.4, "antenna", ha="center", va="center", fontsize=8, color="#333")
ax.add_patch(Rectangle((9.0, -1.2), 7.6, 5.4, fc="#b0b0b0", ec="k"))                     # micro-USB
ax.text(12.8, 1.5, "micro-USB", ha="center", va="center", fontsize=8)
ax.add_patch(Rectangle((0.6, 2.6), 3.2, 2.2, fc="#eee", ec="k")); ax.text(2.2, 5.6, "RST", ha="center", fontsize=6, color="w")
ax.text(12.8, 7.6, "WeMos D1 mini\nCH340 USB-UART on the back", ha="center", va="center", fontsize=8, color="w")

y0 = H - 6.0
for side, pins in (("L", LEFT), ("R", RIGHT)):
    x = 1.6 if side == "L" else W - 1.6
    for i, (name, fn) in enumerate(pins):
        y = y0 - i * pitch * 1.05
        used = name in USED
        col = USED[name][1] if used else "#d4af37"
        ax.add_patch(Circle((x, y), 0.75, fc=col, ec="k", lw=0.8))
        lx = -2 if side == "L" else W + 2
        label = f"{name}  {fn}" if side == "R" else f"{fn}  {name}"
        ax.text(lx, y, label, ha="right" if side == "L" else "left", va="center", fontsize=9,
                weight="bold" if used else "normal", color=col if used else "#333")
        note = USED[name][0] if used else ("boot strap, unused" if name in STRAP else "")
        if note:
            nx = -19 if side == "L" else W + 19
            ax.text(nx, y, ("<- " if side == "R" else "") + note + (" ->" if side == "L" else ""),
                    ha="right" if side == "L" else "left", va="center",
                    fontsize=9 if used else 7.5, color=col if used else "#999")
ax.set_xlim(-50, W + 50); ax.set_ylim(-3, H + 2); ax.set_aspect("equal"); ax.axis("off")
ax.set_title("WeMos D1 mini (ESP8266 / ESP-12F), top view - pins used by ESP-PowerOn", fontsize=12)
plt.tight_layout()
plt.savefig(os.path.join(HERE, "d1-mini-pinout.png"), bbox_inches="tight", pad_inches=0.15)
print("written docs/d1-mini-pinout.png")
