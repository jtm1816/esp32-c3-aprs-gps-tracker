# ESP32-C3 APRS GPS Tracker

USB-powered WiFi APRS-IS tracker with a 0.96-inch SSD1306 display and a snap-fit printed case. Created by Jeffrey Moore (jtm1816). Case release: R49.

## What it does
- Reads a GY-NEO6MV2 GPS at 9600 baud.
- Sends position reports to APRS-IS over 2.4 GHz WiFi. Services such as APRS.fi can display those reports.
- Shows WiFi and APRS status in the OLED's yellow top band, with larger GPS, satellite, sent, last-send and next-send information in blue below. The yellow/blue split is a physical display feature.
- Uses one or two configured WiFi networks, switching attempts every 15 seconds.
- Optionally supports password-protected local WiFi firmware updates (OTA), with progress on the OLED.
- Reports every 30 seconds at or below 10 mph and every 10 seconds at or above 60 mph, scaling linearly between those speeds.
- Also reports after a heading change greater than 10 degrees when moving at least 1 mph with fresh motion data.

This is an internet tracker, not a LoRa or standalone RF APRS transmitter. It needs USB power, a WiFi connection with internet access, GPS reception and your own APRS station configuration. There is no battery in this build.

## Download the project
Open this repository on GitHub. Choose the green **Code** button, then **Download ZIP**, and extract the ZIP before opening any files. The Arduino sketch is `firmware/C3Tracker/C3Tracker.ino`. The latest STL set is in `case/STL/`; use the matching R49 parts together.

See [the illustrated assembly guide](docs/Assembly-Guide.pdf), [the wiring and firmware instructions](docs/Firmware-Setup.md), and [component links](docs/Component-Links.md).

## Parts
- ESP32-C3 SuperMini and its expansion/carrier board.
- 0.96-inch 128 x 64 I2C SSD1306 OLED, nominal 24.7 x 27 mm PCB.
- TZT GY-NEO6MV2 GPS breakout with patch antenna glued to the back, facing the plastic lid.
- Dupont jumper wires and a USB-C data/power cable.
- **8 M3 heat-set inserts: M3 thread x 3 mm long x 4.2 mm outside diameter.**
- **8 M3 x 4 mm screws (length measured under the head).** Two hold the OLED frame, four hold the GPS, and two hold the carrier tabs.

Module variants differ. Match the shown hardware and test the fit coupons before printing the full shell. Check GPS screw heads against the glued antenna; the nominal CAD clearance allows heads up to 5 mm wide there.

## Wiring
| Module pin | C3/carrier pin |
|---|---|
| GPS VCC | 5V, for the linked 5V-compatible breakout |
| GPS GND | GND |
| GPS TX | GPIO4 |
| GPS RX | Leave unconnected |
| OLED VDD/VCC | 3V3 |
| OLED GND | GND |
| OLED SDA | GPIO6 |
| OLED SCL | GPIO7 |

Power goes to the **C3 SuperMini USB-C socket**. Disconnect USB before changing wires. Follow printed pin labels; do not rely on wire colors or header order.

## Configure and upload
1. Install Arduino IDE and the **esp32 by Espressif Systems** board package. This firmware was compiled with core **3.3.12**.
2. Install **TinyGPSPlus**, **Adafruit SSD1306**, **Adafruit GFX Library** and **Adafruit BusIO** using Library Manager.
3. In `firmware/C3Tracker/`, copy `secrets.example.h` to `secrets.h`. Enter your 2.4 GHz WiFi name/password, your own station identifier including SSID, and your APRS-IS passcode.
4. Optional: copy `wifi_extra.example.h` to `wifi_extra.h` and enter your second WiFi network. Otherwise leave the example unused.
5. Open `C3Tracker.ino`. Select **ESP32C3 Dev Module**, **USB CDC On Boot: Enabled**, **Flash Size: 4MB**, **Flash Mode: DIO**, **Flash Frequency: 40MHz** and **Upload Speed: 115200**. Select the COM port belonging to your C3.
6. Verify, then upload. If bootloader entry is needed, hold BOOT, briefly press/release RESET, release BOOT, reselect the port if it changes, and retry Upload. Do not hold RESET during the upload.
7. Open Serial Monitor at 115200 baud and check the OLED. WiFi should connect, APRS should become Verified, and GPS should obtain a fresh fix before reports are sent.

APRS **Verified** means the server accepted the login. **Sent** counts reports fully written to the TCP connection; it is not an acknowledgment from APRS.fi. A GPS fix can exist while WiFi is offline. The tracker waits until both the APRS connection is verified and the GPS fix is fresh before sending.

For wireless updates, set a private `OTA_PASSWORD` of at least 16 characters in `secrets.h`, choose a two-slot OTA partition scheme (such as Minimal SPIFFS), and upload by USB once. See [OTA setup and WiFi network cleanup](docs/Firmware-Setup.md#optional-wifi-firmware-updates-ota). OTA is disabled unless configured. The OTA-enabled firmware requires physical compile/upload validation.

Never publish `secrets.h`, `wifi_extra.h` or binaries compiled with personal credentials. They are excluded by `.gitignore`. The example passcode `-1` is read-only; configure your own passcode to send reports.

## Printing and assembly
Print five parts: base, lid, OLED retaining frame and two carrier tabs. The case is nominally **80 x 43.8 x 34 mm** with a flush C3 USB socket, a 10 x 4.4 mm USB opening, six upright snap clips and a flush locating recess for the OLED. The retaining frame uses one M3 insert at each end; its four locating tips are 2.5 mm diameter x 1.2 mm high. Hole pitch is 23 x 20.5 mm. All eight inserts use a nominal 3.9 mm seat; fit-test first.

The reference unit was printed in black **Polymaker HT PLA Pro** on a **Flashforge AD5X with a 0.4 mm nozzle**. Start with 0.20 mm layers, 4 walls and 20% infill as practical starting settings; these are not a verified exported slicer profile. Base floor down, lid outer face down, frame rear rails down and carrier tabs flat. Inspect overhangs/support requirements in your slicer. The 3MF is geometry only.

The paired front clips are shorter to clear the carrier connectors. Route the flexible wires inward above the plugs before closing. Do not pinch them in a catch. Heat-set inserts only with electronics removed, then let the parts cool before mounting boards. Snug the short screws without overtightening.

## Validation
The reference firmware was uploaded with verified flash hashes. Live logs confirmed OLED detection, WiFi connection, APRS verified login, GPS fix and a sent report. The published source replaces the personal station identifier and credentials with configuration examples. Road testing of the turn/speed behavior is not claimed. The latest case/clip geometry passed digital interference and watertightness checks; photos show the assembled reference unit. The R49 locating tips are 0.2 mm longer than R48 and still need a physical fit check on each builder's OLED.

## CAD source and license
`cad/build_case.py` regenerates the design with CadQuery and trimesh. Install the requirements listed alongside it. Generated output is written under `case/generated/`. The screw envelopes in this source use the assembly guide's **4 mm** screws; the existing blind screw-relief pockets are intentionally left deeper.

Original project files are shared under **CC BY-NC 4.0**: noncommercial use and sharing with credit. Commercial sales of printed copies are not licensed. See [LICENSE](LICENSE). Third-party libraries retain their own licenses and are not included.
