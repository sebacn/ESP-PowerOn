# ESP-PowerOn

ESP-PowerOn is a remote power-control device built on an ESP32. A web interface lets you control a PC from a browser. A servo presses and releases the computer's power button, and a photoresistor reads the power-on state from the PC power LED.

It is similar to mechanical button pushers and to motherboard power-control projects, with two differences: the button is pushed by a servo, and the power state is read optically from the power LED with a photoresistor. Nothing is wired to the motherboard.

## Similar projects

### Mechanical button pushers (servo / solenoid)

These press a button from outside the device, without changing its wiring.

- `vanyisg/esp-button-pusher` — ESP8266/ESP32 and a mini SG90 servo. A local web page has Press controls that rotate the servo to an angle and pull it back, like a mechanical finger.
- `fanthomas/ESP32-Mqtt-Servo-Button-Pusher` — the same kind of servo pusher, with commands over MQTT so it can be driven from Node-RED, Home Assistant, or openHAB instead of a page hosted on the board.

ESP-PowerOn uses that servo approach, and adds the photoresistor so the page can show whether the PC power LED is on.

### Direct motherboard power controls (relay / optocoupler)

These projects switch the front-panel power header electrically. [ESP32PCRemote](https://github.com/fnskye/ESP32PCRemote) is the relay version: an ESP32 web interface pulses a relay across the power switch. The projects below use the same idea with different isolation or sensing.

- `Aandis/ESP32-PC-Power-Control` — asynchronous web server on an ESP32. An optocoupler, instead of a mechanical relay, bridges the front-panel power header for a silent, isolated press.
- `AitorGs/ESP-PC-Remote-Control` — ESP8266/ESP32 firmware that reads the computer state from the motherboard power-LED pin and cycles power with a relay.

ESP-PowerOn does not use a relay, an optocoupler, or the motherboard LED pin. The servo is the button, and the photoresistor watches the light from the power LED.

### Smart-home firmware

- [esphome/esphome](https://github.com/esphome/esphome) — a YAML configuration, rather than an Arduino sketch, can drive a servo or a relay and expose it to Home Assistant, Apple Home, or Google Home over local Wi-Fi.

ESP-PowerOn is a small PlatformIO sketch with its own web page, for a device that only needs to tap one power button and report the LED.

## Comparing the methods

| Approach | Actuation | How power state is read | Primary interface | Best use |
| --- | --- | --- | --- | --- |
| ESP-PowerOn | Servo arm presses and releases the case button | Photoresistor aimed at the power LED | Web page on the ESP32 | A PC you do not want to open or wire into |
| Mechanical servo pusher | Physical arm rotation | Usually none | Web server or MQTT | Appliances, light switches, and other external buttons |
| ESP32PCRemote (relay) | Electromagnetic switch across the power header | Controller status, not the PC LED | Web interface | Desktop PCs and other low-voltage switch loops |
| Optocoupler control | Optical / solid-state switch on the power header | Motherboard power-LED pin | Web interface or API | Desktop PCs where the press should be silent and isolated |
| ESPHome YAML | Servo or relay | Whatever the YAML sensor reads | Home Assistant and other smart-home apps | A smart-home setup without a custom sketch |

## What the firmware does

The web interface has three pages, and every page asks for a login (HTTP basic authentication).

- **Main** shows the date and time (after NTP sync), uptime, IP address, Wi-Fi name, and MQTT connection state. The power-LED indicator is green when the photoresistor reads the PC as on and gray when it reads off. **Enable PC** moves the servo to the push angle, holds it, then returns to the initial angle.
- **Settings** sets the servo initial angle, push angle, and hold time in seconds. It also stores the Wi-Fi name and password, the Home Assistant MQTT host, the Cloudflare Access client ID and secret, and the MQTT user and password. SSL can be turned on after a PEM certificate and private key are uploaded. The login user and password are changed here too.
- **Logs** is a time series of power-LED on/off changes and power-button pushes and releases. Newest events are first. Rows use the device clock once it has synced; earlier rows show uptime.

On first boot the login is `admin` / `esp-poweron` unless `include/secrets.h` defines `AUTH_USER` and `AUTH_PASSWORD`. The device joins the Wi-Fi network saved on the settings page, or the one in `include/secrets.h` if nothing has been saved yet. If that network is missing, it starts an access point named `ESP-PowerOn` (password `esp-poweron`) at http://192.168.4.1.

## Home Assistant over Cloudflare

When a Home Assistant host is saved, the device connects with MQTT over secure WebSockets (`wss`, port 443). That is a normal HTTPS WebSocket upgrade, so Cloudflare can route it and apply Zero Trust rules. The handshake includes:

- `CF-Access-Client-Id`
- `CF-Access-Client-Secret`

After the socket is open, the MQTT `CONNECT` packet sends the MQTT user and password to the broker. The WebSocket path defaults to `/mqtt`. Save `mqtt.example.com/ws` if the tunnel uses another path. Plain `ws://` is rejected.

Home Assistant discovery is published for a PC-power binary sensor and an Enable PC button.

| Topic | Direction | Payload |
| --- | --- | --- |
| `esp-poweron/power` | device to broker | `ON` or `OFF`, retained |
| `esp-poweron/availability` | device to broker | `online` or `offline`, retained |
| `esp-poweron/button` | broker to device | `PRESS` runs Enable PC |
| `homeassistant/binary_sensor/esp_poweron_power/config` | discovery | retained JSON |
| `homeassistant/button/esp_poweron_enable/config` | discovery | retained JSON |

Point the Cloudflare tunnel at the broker's WebSocket listener and protect that hostname with a service token. The certificate is checked against the ESP32 CA bundle.

HTTPS listens on port 443 when SSL is enabled and both PEM files are stored. HTTP on port 80 then redirects to HTTPS. A self-signed certificate makes the browser show a warning. Generate a test pair with:

```bash
openssl req -x509 -newkey rsa:2048 -keyout key.pem -out cert.pem -days 3650 -nodes -subj "/CN=esp-poweron"
```

## Target board

The PlatformIO environment `esp32dev` is the Espressif ESP32 Dev Module.

| | |
| --- | --- |
| Chip | ESP32 (Xtensa LX6, dual core), 240 MHz |
| Module | ESP32-WROOM-32 class, which is the module that board definition targets. The USB-UART bridge on the dev board is not fixed by the firmware |
| Flash | 4 MB, DIO, 40 MHz |
| Partition scheme | `min_spiffs.csv` |
| Filesystem | LittleFS, mounted on the partition labeled `spiffs` |
| Platform | PlatformIO `espressif32` 7.1.3 |
| Framework | Arduino-ESP32 2.0.17 (ESP-IDF 4.4.7) |
| Libraries | ESP32Servo 3.2.1, WebSockets 2.6.1 |

`min_spiffs.csv` on a 4 MB chip:

| Name | Type | Offset | Size |
| --- | --- | --- | --- |
| nvs | data | 0x9000 | 20 KB |
| otadata | data | 0xe000 | 8 KB |
| app0 | app (ota_0) | 0x10000 | 1,966,080 bytes |
| app1 | app (ota_1) | 0x1F0000 | 1,966,080 bytes |
| spiffs | data, used as LittleFS | 0x3D0000 | 128 KB |
| coredump | data | 0x3F0000 | 64 KB |

Wi-Fi is the ESP32's own radio. The sketch does not use an external radio, a relay, an optocoupler, or any GPIO besides the two below.

## Hardware

The ESP32 wiring diagram is [docs/schematic.pdf](docs/schematic.pdf) (source: [docs/schematic.py](docs/schematic.py)). The WeMos D1 mini sheet is [docs/schematic-d1mini.pdf](docs/schematic-d1mini.pdf) (source: [docs/schematic_d1mini.py](docs/schematic_d1mini.py)). Solid lines are wires. The dashed orange horn and the dashed PC-case box are not electrical: the servo presses the case button, and the photoresistor only sees the power LED.

[![ESP32 Dev Module schematic](docs/schematic.png)](docs/schematic.pdf)

[![WeMos D1 mini schematic](docs/schematic-d1mini.png)](docs/schematic-d1mini.pdf)

The D1 mini drawing shows the header with each D-pin and its GPIO number, power from the micro-USB 5 V pin, and the same servo and photoresistor circuit. Regenerate both with `python3 -m pip install -r docs/requirements.txt` and `python3 docs/schematic.py`. The D1 mini sheet alone is `python3 docs/schematic_d1mini.py`.

| Part | Connection |
| --- | --- |
| Servo signal (orange / yellow) | GPIO 18. Output, 50 Hz, pulse 500–2400 µs, 3.3 V logic |
| Servo power (red) | 5 V from the board 5 V pin (USB 5 V) or from a separate 5 V supply. Share ground. Never connect both 5 V sources |
| Servo ground (brown / black) | GND |
| C1 | 470–1000 µF electrolytic, 10 V or higher, across servo 5 V and GND, close to the servo. Positive lead to 5 V |
| C2 | 100 nF ceramic in parallel with C1. Optional |
| F1 | 500 mA resettable PTC in series with the servo 5 V wire. Optional |
| Photoresistor divider | 3V3 — photoresistor — GPIO 34 — 10 kΩ — GND, aimed at the power LED |
| USB | Dev-board USB port: 5 V for the board, programming, and Serial at 115200 |

The board 5 V pin is USB 5 V. One SG90 on that pin is fine when the USB supply can deliver at least 1 A. An SG90 draws about 100–250 mA while it moves and up to about 650 mA stalled. Those spikes can pull the 5 V rail down and reset the ESP, especially during a Wi-Fi transmission. If the board resets when the arm moves, power the servo from a separate 5 V supply and share ground with the module. Do not connect that supply and the board 5 V pin at the same time: the two sources fight, and the external supply can backfeed the USB port.

C1, C2, and F1 are not in the firmware. They are the power parts drawn on both schematics. C1 is the bulk capacitor. C2 and F1 are optional.

Choose the PTC hold current around the servo’s moving current, and keep the trip current under what the USB port should be asked to supply. One SG90 moves at about 100–250 mA, so a 500 mA hold part stays closed in normal use. It trips near 1 A, which is under a 1 A USB budget for a short or a hard stall, and still above ordinary motion. A stall near 650 mA can sag 5 V without reaching that trip point. C1, or a separate 5 V supply, is what stops that sag from resetting the module.

These four parts match that 500 mA hold / about 1 A trip / at least 6 V rating. Links were checked against the live pages.

| Model | Hold | Trip | Max voltage | Package | Buy |
| --- | --- | --- | --- | --- | --- |
| Bourns MF-R050 | 0.50 A | 1.0 A | 60 V | Radial, 5.1 mm pitch | [TME](https://www.tme.eu/pl/details/mf-r050/bezpieczniki-polimerowe-tht/bourns/) |
| Littelfuse RXEF050 (RF2567-000) | 0.50 A | 1.0 A | 72 V | Radial, 5 mm pitch | [TME](https://www.tme.eu/pl/details/rxef050/bezpieczniki-polimerowe-tht/littelfuse/rf2567-000/) |
| Bourns MF-MSMF050-2 | 0.50 A | 1.0 A | 15 V | SMD 1812 | [TME](https://www.tme.eu/pl/details/mf-msmf050-2/bezpieczniki-polimerowe-smd/bourns/) |
| RXEF050 / XF050 class | 0.50 A | 1 A class | 72 V | Radial, 5 mm pitch | [AliExpress](https://www.aliexpress.com/w/wholesale-RXEF050.html) |

The drawing uses MF-R050 because it is a through-hole part in stock at TME in single pieces. RXEF050 is the same idea at 72 V; the taped Littelfuse order code RXEF050-2 is the same ratings and is stocked at [Sławmir](https://slawmir.com.pl/rxef050-2-p-3872446.html). A no-name radial equivalent, RA050-60 (0.50 A hold, 1.0 A trip, 60 V), is sold in packs of five at [Kamami](https://kamami.pl/bezpieczniki-i-filtry/1188011-ra050-60-5-szt-bezpiecznik-polimerowy-5-szt-5902186304345.html). The AliExpress search lists lots explicitly titled RXEF050 / XF050, 72 V, 0.5 A, 5 mm pitch. Allegro offer pages did not return a stable product page from here, so there is no Allegro link.

GPIO 34 is ADC1 channel 6, and it is input-only. The sketch reads it at 12 bits with 11 dB attenuation. ADC2 pins stop working while Wi-Fi is on, so keep the photoresistor on ADC1 (GPIO 32–39 on the classic ESP32).

The schematic calls out anything the firmware does not name:

- The photoresistor has no part number. A GL5528-class LDR is assumed.
- The servo is the class named in `include/config.h`: “SG90 or similar”, at 50 Hz and 500–2400 µs. A specific model is not fixed.
- The dev board's USB-UART bridge is assumed to be a CP2102, CH340, or a similar chip.
- R1 is 10 kΩ because `include/config.h` says so. That value is specified, not measured on a built board.

With the LED off and on, compare the `adc` field from `/api/status` and set `kPowerOnThreshold` in `include/config.h` between those two values. If a brighter LED makes the reading fall, set `kPowerOnWhenAbove` to `false` or swap the photoresistor and the 10 kΩ resistor. Starting servo angles are `kDefaultRestAngle` and `kDefaultPushAngle`; the settings page stores the angles actually used. The clock uses the POSIX timezone in `kTimeZone` (`UTC0` by default).

## Enclosure

[hardware/enclosure](hardware/enclosure/README.md) is a 3D-printed box that holds the D1 mini, the SG90, the pusher, and the photoresistor. Its back is taped to the PC front panel over the power button, and the photoresistor looks through a hole at the power LED, 10 mm left of the button. Each variant has two bases: one for a flat front panel (mini-PC), and one with a foot taped to the desk for a laptop side edge. The pusher swings through an opening in the lid, so the box is only 18.1 mm deep.

### Three variants

The pusher, servo, photoresistor, lid opening, and button and LED positions are the same in all three. They differ in where the D1 mini goes:

| | Tall | Wide | Upright |
| --- | --- | --- | --- |
| Outside (with lid) | 63.7 × 72.5 × 18.1 mm | 102.5 × 41.9 × 18.1 mm | 95.7 × 41.9 × 18.1 mm |
| Walls, back plate, lid | 1.6 mm | 1.6 mm | 1.6 mm |
| Outer edges | Rounded R1 | Rounded R1 | Rounded R1 |
| Free space beside the D1 mini's pin rows (for soldering and wires, lid on) | 2 mm above, 5.7 mm below | 5 mm above, 6.6 mm below | 5 mm left (to the servo), 2 mm right |
| D1 mini | Above the servo, mounted flipped (ESP-12F, USB and reset button toward the back plate) | 5 mm right of the servo and 5 mm below the top wall, not flipped (CH340, USB and reset button toward the lid) | Standing upright 5 mm right of the servo and 2 mm from the right wall, turned over (ESP-12F toward the lid) |
| Reset button | Under a 5.5 × 2.4 mm slot in the top wall, up to 4.5 mm below it | Under a 5.5 × 2.4 mm slot in the top wall, up to 7.5 mm below it | Behind a 5.5 × 2.4 mm slot in the right wall, up to 4.5 mm inside it |
| Micro-USB opening | Right wall, 12 mm high × 11.4 mm, centre 56.1 mm above the bottom | Right wall, 12 mm high × 9.5 mm, centre 22.5 mm above the bottom | Top wall, 12 mm wide × 10.9 mm, centre 16.4 mm in from the right edge |
| Interactive 3D view | [Open](https://sebacn.github.io/ESP-PowerOn/hardware/enclosure/viewer/) | [Open](https://sebacn.github.io/ESP-PowerOn/hardware/enclosure/variant_wide/viewer/) | [Open](https://sebacn.github.io/ESP-PowerOn/hardware/enclosure/variant_upright/viewer/) |
| Files and build notes | [hardware/enclosure](hardware/enclosure/README.md) | [hardware/enclosure/variant_wide](hardware/enclosure/variant_wide/README.md) | [hardware/enclosure/variant_upright](hardware/enclosure/variant_upright/README.md) |
| 1:1 A4 fit-check drawing | [base_panel_tall_1to1_A4.pdf](hardware/enclosure/drawings/base_panel_tall_1to1_A4.pdf) | [base_panel_wide_1to1_A4.pdf](hardware/enclosure/variant_wide/drawings/base_panel_wide_1to1_A4.pdf) | [base_panel_upright_1to1_A4.pdf](hardware/enclosure/variant_upright/drawings/base_panel_upright_1to1_A4.pdf) |

The 3D views rotate, hide parts, see through the walls, cut a section, explode the assembly, and move the servo to show the pusher working.

**Tall variant**

[![Tall enclosure layout](hardware/enclosure/images/enclosure_layout.png)](hardware/enclosure/README.md)

**Wide variant**

[![Wide enclosure layout](hardware/enclosure/variant_wide/images/enclosure_layout.png)](hardware/enclosure/variant_wide/README.md)

[![Wide enclosure assembly](hardware/enclosure/variant_wide/images/render_assembly.png)](https://sebacn.github.io/ESP-PowerOn/hardware/enclosure/variant_wide/viewer/)

**Upright variant**

[![Upright enclosure layout](hardware/enclosure/variant_upright/images/enclosure_layout.png)](hardware/enclosure/variant_upright/README.md)

[![Upright enclosure assembly](hardware/enclosure/variant_upright/images/render_assembly.png)](https://sebacn.github.io/ESP-PowerOn/hardware/enclosure/variant_upright/viewer/)

### Pusher

The pusher has two parts with one pen spring between them. Part A is on the servo horn; part B carries the finger and is driven through the spring, so the servo cannot press harder than the spring allows. Release pulls B back directly. `hardware/enclosure/make_stl.py` reads `kDefaultRestAngle` (70) and `kDefaultPushAngle` (20) from `include/config.h`: 25° to reach the button, then 25° of spring compression. `ENCLOSURE_VARIANT=wide` or `ENCLOSURE_VARIANT=upright` builds those variants; the default is tall.

[![Pusher at rest, contact and pressed](hardware/enclosure/images/pusher_mechanism.png)](hardware/enclosure/README.md)

## Open in VS Code with PlatformIO

1. Install [VS Code](https://code.visualstudio.com/) and the [PlatformIO IDE](https://platformio.org/install/ide?install=vscode) extension.
2. Open this folder. PlatformIO uses `platformio.ini` at the repository root. The recommended extension is listed in `.vscode/extensions.json`.
3. Copy `include/secrets.h.example` to `include/secrets.h` and set the Wi-Fi name and password. Leave the SSID empty to use only the access point (password `esp-poweron`, address http://192.168.4.1), then enter the network on the settings page.
4. Build, upload, and open the serial monitor from the PlatformIO toolbar. The monitor prints the IP address and the login user. On the station network the page is also at http://esp-poweron.local when mDNS works. Sign in with `admin` / `esp-poweron` until you change it.

From a terminal, with the [PlatformIO Core](https://docs.platformio.org/en/latest/core/installation.html) on your path:

```bash
pio run
pio run -t upload
pio device monitor
```

`pio run` builds the default environment, `esp32dev`. These figures are from that command with `espressif32` 7.1.3 and Arduino-ESP32 2.0.17:

```
RAM:   [==        ]  17.1% (used 56056 bytes from 327680 bytes)
Flash: [======    ]  60.9% (used 1196889 bytes from 1966080 bytes)
```

RAM is the static and global data: 56,056 bytes of 327,680 (17.1%). That 327,680-byte total is the DRAM region PlatformIO reports for this board. Flash is the application partition, `app0` in `min_spiffs.csv`: 1,196,889 bytes of 1,966,080 (60.9%), not the 4 MB chip.

Build the D1 mini with `pio run -e d1_mini`. GitHub Actions runs `pio run -e esp32dev -e d1_mini` on pull requests and on pushes to `main`.

## WeMos D1 mini

The `d1_mini` environment is the board in [this ESP-12F module](https://sklep.msalamon.pl/produkt/esp8266-wemos-d1-mini-esp-12f/): ESP8266, ESP-12F, 4 MB flash, micro-USB, CH340 USB-UART. PlatformIO board id `d1_mini` (WeMos D1 R2 and mini). The core clock in that board definition is 80 MHz, and the flash is 40 MHz DIO.

| | |
| --- | --- |
| Chip | ESP8266 (Tensilica L106), 80 MHz |
| Module | ESP-12F on a D1 mini board |
| Flash | 4 MB |
| Linker script | `eagle.flash.4m1m.ld` |
| Framework | Arduino-ESP8266 3.1.2, PlatformIO `espressif8266` 4.2.1 |
| Servo library | The core `Servo` library. ESP32Servo is only on `esp32dev` |

`eagle.flash.4m1m.ld` gives the sketch a slot of 1,044,464 bytes, then about 2.1 MB of empty flash, then a filesystem of 1,024,000 bytes. LittleFS uses that filesystem. OTA writes the new image into the empty region, which stays larger than the sketch slot, so a second image fits whenever the sketch links.

`pio run -e d1_mini` reported:

```
RAM:   [=====     ]  50.5% (used 41408 bytes from 81920 bytes)
Flash: [=====     ]  52.9% (used 552643 bytes from 1044464 bytes)
```

Flash is 552,643 of 1,044,464 bytes (52.9%). That total is the sketch slot, not the 4 MB chip. The image is about 553 KB, and the free gap before the filesystem is about 2.6 MB, so the OTA copy has room to spare.

RAM is 41,408 of 81,920 bytes (50.5%). That 81,920-byte total is the DRAM region. About 40 KB is left for stack, Wi-Fi, and TLS. That leftover is the tight part: BearSSL on this port uses 4096-byte receive and 1024-byte transmit buffers so a handshake can allocate next to Wi-Fi. Opening HTTPS and MQTT-over-WSS at the same time can run out of a contiguous block even though the static figure fits.

Pins, from `include/config.h` when `ESP8266` is set. GPIO 0 (D3), GPIO 2 (D4), and GPIO 15 (D8) are boot straps and are not used. GPIO 15 has to be low at boot; GPIO 0 and GPIO 2 have to be high.

| Part | Connection |
| --- | --- |
| Servo signal | GPIO 14, labeled D5. 50 Hz, 500–2400 µs, 3.3 V logic |
| Servo power | 5 V from the board 5 V pin (micro-USB 5 V) or from a separate 5 V supply. Share ground. Never connect both 5 V sources |
| Servo bulk capacitor | C1, 470–1000 µF, 10 V or higher, across servo 5 V and GND near the servo. Positive to 5 V. Optional 100 nF ceramic (C2) in parallel |
| Servo fuse | F1, optional 500 mA resettable PTC in series with the servo 5 V wire |
| Photoresistor | 3V3 — LDR — A0 — 10 kΩ — GND |
| USB | micro-USB, CH340, Serial at 115200. This is where the board 5 V pin gets its 5 V |

The same servo-current tradeoff applies here. The D1 mini 5 V pin is the micro-USB 5 V rail. One SG90 is fine from a USB supply of at least 1 A. Moving current is about 100–250 mA and a stall can reach about 650 mA, enough to sag 5 V and reset the module during Wi-Fi transmit. If that happens, use a separate 5 V supply for the servo and share ground. Never tie that supply to the board 5 V pin. F1 on the sheet is a Bourns MF-R050. The other 500 mA PTC options, and where to buy them, are in the hardware section above.

A0 is the only ADC. The ESP-12F pin is 10-bit and 0–1 V. A D1 mini puts a divider in front of it; the usual values are 220 kΩ from the header to the ADC and 100 kΩ to ground. The product page does not print those resistors, so treat them as the standard module values and calibrate. The starting threshold is 375, which is the ESP32 value 1500 scaled from 12 bits to 10 bits.

The D1 mini sheet is [docs/schematic-d1mini.pdf](docs/schematic-d1mini.pdf), linked beside the ESP32 schematic above.

Board reference, top view with the pins this project uses (source: [docs/d1_mini_pinout.py](docs/d1_mini_pinout.py)):

![WeMos D1 mini ESP8266-12F pinout](docs/d1-mini-pinout.png)

MQTT over WSS on this board cannot load the ESP32 CA bundle. The socket is checked against the ISRG Root X1 and X2 certificates and the Google Trust Services roots R1–R4, which cover typical Cloudflare edge certificates. A private CA will not verify. HTTPS uses BearSSL with the certificate uploaded on the settings page.

## Project layout

| Path | Purpose |
| --- | --- |
| `platformio.ini` | PlatformIO environment: ESP32, Arduino framework, ESP32Servo |
| `src/main.cpp` | Startup |
| `src/device.cpp` | Wi-Fi, servo, photoresistor, clock |
| `src/mqtt_wss.cpp` | MQTT over WebSocket (WSS) with Cloudflare Access headers |
| `src/web_ui.cpp` | Pages, settings, logs, basic authentication |
| `src/https_server.cpp` | HTTPS server used when SSL is enabled |
| `include/config.h` | Pins, default angles, LED threshold, timezone |
| `include/secrets.h` | Optional first-boot Wi-Fi and login (not committed; see `secrets.h.example`) |
| `docs/schematic.py` | ESP32 schematic source. Also regenerates the D1 mini sheet |
| `docs/schematic.pdf` | ESP32 Dev Module wiring |
| `docs/schematic_d1mini.py` | D1 mini schematic source |
| `docs/schematic-d1mini.pdf` | D1 mini wiring: D-pins, GPIO numbers, micro-USB power |
| `hardware/enclosure/` | 3D-printed enclosure and two-part spring pusher: STL files, generator, fit check, drawings |
| `hardware/enclosure/variant_wide/` | Wide enclosure variant (D1 mini beside the servo): STL files, drawings, 1:1 A4 PDF, 3D viewer |
| `hardware/enclosure/variant_upright/` | Upright enclosure variant (D1 mini standing beside the servo, USB on top): STL files, drawings, 1:1 A4 PDF, 3D viewer |
| `hardware/enclosure/stl_to_a4.py` | 1:1 A4 black-and-white top view of a base STL, for a paper fit check |
| `docs/d1_mini_pinout.py` | D1 mini pinout drawing, `docs/d1-mini-pinout.png` |
| `lib/` | Local libraries, if you add any |
| `test/` | PlatformIO tests, if you add any |

## License

MIT. See [LICENSE](LICENSE).
