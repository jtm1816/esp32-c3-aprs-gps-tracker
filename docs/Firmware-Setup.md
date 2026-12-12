# Firmware download and setup

Repository: https://github.com/jtm1816/esp32-c3-aprs-gps-tracker

1. Click **Code > Download ZIP**. Extract the archive.
2. Open `firmware/C3Tracker/C3Tracker.ino` in Arduino IDE.
3. Copy `secrets.example.h` to `secrets.h` in that same folder; keep the `.h` extension visible. Fill your own WiFi, APRS_CALLSIGN and APRS_PASSCODE. Do not use another operator's identity.
4. Optional: copy `wifi_extra.example.h` to `wifi_extra.h` for a second WiFi connection.
5. Install board package **esp32 by Espressif Systems**, version 3.3.12 for the tested configuration. If needed, add the official stable Boards Manager URL: https://espressif.github.io/arduino-esp32/package_esp32_index.json
6. Install TinyGPSPlus, Adafruit SSD1306, Adafruit GFX Library and Adafruit BusIO in Library Manager.
7. Select ESP32C3 Dev Module. Enable USB CDC On Boot; use DIO, 40MHz flash frequency, 4MB flash and 115200 upload speed. Select the C3's COM port.
8. Verify and Upload. If USB enumeration changes during BOOT/RESET, reselect the current port. Close other serial monitors before uploading.
9. After boot, verify WiFi and APRS status, GPS fix and Sent count. Serial Monitor is 115200 baud.

## Configuration example
```cpp
#define WIFI_SSID "YOUR_2_4_GHZ_WIFI"
#define WIFI_PASSWORD "YOUR_WIFI_PASSWORD"
#define APRS_CALLSIGN "YOURCALL-9"
#define APRS_PASSCODE "YOUR_OWN_APRS_IS_PASSCODE"
```

The included `-1` passcode is read-only. Sending waits for a verified APRS-IS login and fresh GPS fix. No preconfigured binary is distributed because firmware binaries embed private credentials.

## CLI target used for verification
```text
esp32:esp32:esp32c3:CDCOnBoot=cdc,FlashMode=dio,FlashFreq=40,FlashSize=4M,UploadSpeed=115200
```

## Official setup references
- ESP32 board package installation: https://docs.espressif.com/projects/arduino-esp32/en/latest/installing.html
- Arduino library installation: https://docs.arduino.cc/software/ide-v2/tutorials/ide-v2-installing-a-library
