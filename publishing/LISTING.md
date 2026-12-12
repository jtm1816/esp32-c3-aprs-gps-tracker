# ESP32-C3 APRS GPS Tracker - Snap-Fit Case and Complete Build

Build a compact USB-powered GPS tracker that sends position reports to APRS-IS through WiFi, with status visible on a 0.96-inch SSD1306 OLED. This download includes the complete R49 printed case, CAD source, Arduino firmware with blank configuration examples, fit-test coupons and an illustrated assembly guide.

The case holds an ESP32-C3 SuperMini on its expansion board, a TZT GY-NEO6MV2 GPS board with the antenna glued to the back, and a 24.7 x 27 mm OLED module. Features include a flat 34 mm top, flush USB-C socket, six snap clips, an OLED locating recess and a two-screw retaining frame. R49 adds 2.5 mm diameter x 1.2 mm long OLED locating tips.

Hardware: 8 M3 inserts (3 mm long x 4.2 mm OD), 8 M3 x 4 mm screws, Dupont wires, C3/carrier, GPS/antenna and OLED. There is no battery. GPS screws need heads that clear the glued antenna; verify with the supplied fit coupons.

Reference printer/material: Flashforge AD5X, 0.4 mm nozzle, black Polymaker HT PLA Pro. Print base floor down, lid outside face down, frame rear rails down and carrier tabs flat. Inspect support needs in your slicer; included 3MF is geometry only, not a Bambu or AD5X print profile. Suggested starting settings are 0.20 mm layers, 4 walls and 20% infill.

Firmware: WiFi and APRS status in the yellow band; larger GPS/satellite/sending details in blue. Timed reports scale from 30 seconds at <=10 mph to 10 seconds at >=60 mph, with turn-triggered reporting above 1 mph. Download/configuration instructions are included; enter your own station identity, APRS-IS passcode and WiFi details.

GitHub: https://github.com/jtm1816/esp32-c3-aprs-gps-tracker

The photos show the real printed reference unit. Firmware startup and APRS send operation were verified; long-duration road testing is not claimed. Test the coupons with your actual modules before printing the full shell. The latest R49 locating-tip extension needs physical confirmation for your OLED.

License: Creative Commons Attribution-NonCommercial 4.0 (CC BY-NC 4.0). Noncommercial sharing and adaptation with credit; commercial printed-copy sales are not licensed.

Tags: GPS, APRS, ESP32-C3, SSD1306, electronics, ham radio, enclosure, snap fit, WiFi, NEO6M
