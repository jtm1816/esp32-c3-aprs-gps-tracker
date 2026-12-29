#include <Arduino.h>
#include <WiFi.h>
#include <Wire.h>
#include <Adafruit_GFX.h>
#include <Adafruit_SSD1306.h>
#include <Fonts/Org_01.h>
#include <TinyGPSPlus.h>
#include <esp_system.h>
#include "secrets.h"
#ifdef OTA_PASSWORD
#include <ArduinoOTA.h>
#include <esp_ota_ops.h>
static_assert(sizeof(OTA_PASSWORD) >= 17, "Choose an OTA password of at least 16 characters");
#endif
#ifndef APRS_CALLSIGN
#error "Set APRS_CALLSIGN in secrets.h. Start with secrets.example.h."
#endif
#if __has_include("wifi_extra.h")
#include "wifi_extra.h"
#endif

constexpr int GPS_RX_PIN = 4;
constexpr int OLED_SDA_PIN = 6;
constexpr int OLED_SCL_PIN = 7;
constexpr uint32_t GPS_BAUD = 9600;
constexpr uint32_t FIX_MAX_AGE_MS = 5000;
constexpr uint32_t WIFI_RETRY_MS = 15000;
constexpr uint32_t APRS_RETRY_MS = 30000;
constexpr uint32_t APRS_HANDSHAKE_MS = 30000;
constexpr int32_t APRS_CONNECT_TIMEOUT_MS = 5000;
constexpr uint32_t APRS_SILENCE_MS = 120000;
constexpr uint8_t APRS_FAILURES_BEFORE_WIFI_RESET = 3;
// Start with North America, then rotate through the worldwide pool.
constexpr const char* APRS_SERVERS[] = {"noam.aprs2.net", "rotate.aprs2.net"};
constexpr size_t APRS_SERVER_COUNT = sizeof(APRS_SERVERS) / sizeof(APRS_SERVERS[0]);
constexpr uint16_t APRS_PORT = 14580;
const char* station = APRS_CALLSIGN;

HardwareSerial gpsSerial(1);
TinyGPSPlus gps;
Adafruit_SSD1306 display(128, 64, &Wire, -1);
WiFiClient aprs;
struct WifiNetwork { const char* ssid; const char* password; };
const WifiNetwork wifiNetworks[] = {
  {WIFI_SSID, WIFI_PASSWORD},
#if defined(WIFI_EXTRA_SSID) && defined(WIFI_EXTRA_PASSWORD)
  {WIFI_EXTRA_SSID, WIFI_EXTRA_PASSWORD},
#endif
};
constexpr size_t wifiNetworkCount = sizeof(wifiNetworks) / sizeof(wifiNetworks[0]);
size_t wifiNetworkIndex = 0;
bool oledReady = false;
uint8_t oledAddress = 0;
bool verified = false, loginSent = false, sent = false;
bool connectAttempted = false;
enum class AprsState { Offline, Connecting, Login, Verified, TcpFailed, Timeout,
                       LoginRejected, Dropped, TxFailed, ProtocolError, WifiRetry, NoReply };
AprsState aprsState = AprsState::Offline;
size_t aprsServerIndex = 0;
uint8_t aprsFailures = 0;
bool wifiWasConnected = false;
bool aprsSessionOpen = false;
bool aprsReceivedBytes = false;
uint32_t lastAprsRx = 0;
uint32_t packets = 0, lastBeacon = 0;
long lastBeaconCourse = -1;
uint32_t lastWifiRetry = 0, lastConnect = 0, connectedAt = 0;
uint32_t lastDisplay = 0, lastStatus = 0, lastOledProbe = 0;
String aprsLine;

#ifdef OTA_PASSWORD
bool otaConfigured = false;
bool otaListening = false;
bool otaUpdating = false;
uint32_t lastOtaDisplay = 0;
#endif

void logMessage(const char* message) {
  if (Serial && Serial.availableForWrite() > (int)strlen(message) + 2)
    Serial.println(message);
}

void readGps() {
  while (gpsSerial.available()) gps.encode((char)gpsSerial.read());
}

bool freshFix() {
  return gps.location.isValid() && gps.location.age() < FIX_MAX_AGE_MS;
}

bool freshSpeed() {
  return gps.speed.isValid() && gps.speed.age() < FIX_MAX_AGE_MS;
}

uint32_t beaconInterval() {
  if (!freshSpeed()) return 30000;
  const double mph = gps.speed.mph();
  if (mph <= 10.0) return 30000;
  if (mph >= 60.0) return 10000;
  return (uint32_t)lround(30000.0 - (mph - 10.0) * 400.0);
}

String coordinate(double value, bool latitude) {
  const long hundredths = lround(fabs(value) * 6000.0);
  const int degrees = hundredths / 6000;
  const int minutes = (hundredths % 6000) / 100;
  const int fraction = hundredths % 100;
  char buffer[20];
  snprintf(buffer, sizeof(buffer), latitude ? "%02d%02d.%02d%c" : "%03d%02d.%02d%c",
           degrees, minutes, fraction,
           latitude ? (value < 0 ? 'S' : 'N') : (value < 0 ? 'W' : 'E'));
  return String(buffer);
}

void closeAprs() {
  aprs.stop();
  verified = false;
  loginSent = false;
  aprsSessionOpen = false;
  aprsLine = "";
}

#ifdef OTA_PASSWORD
void drawOtaScreen(const char* message, unsigned int percent) {
  if (!oledReady) return;
  display.clearDisplay();
  display.setFont(&Org_01);
  display.setCursor(0, 5);
  display.print("WiFi: Connected");
  display.setCursor(0, 13);
  display.print("OTA: Updating");
  display.setFont(nullptr);
  display.setCursor(0, 22);
  display.print(message);
  display.setCursor(0, 37);
  display.print(percent);
  display.print("%");
  display.drawRect(0, 50, 128, 10, SSD1306_WHITE);
  display.fillRect(2, 52, (124 * percent) / 100, 6, SSD1306_WHITE);
  display.display();
}

void configureOta() {
  const esp_partition_t* running = esp_ota_get_running_partition();
  const esp_partition_t* target = esp_ota_get_next_update_partition(nullptr);
  if (!running || !target || running->address == target->address) {
    logMessage("OTA disabled: select a partition scheme with two OTA app slots");
    return;
  }
  ArduinoOTA.setHostname("c3-aprs-tracker");
  ArduinoOTA.setPassword(OTA_PASSWORD);
  ArduinoOTA.setPort(3232);
  ArduinoOTA.setTimeout(5000);
  ArduinoOTA.onStart([]() {
    otaUpdating = true;
    lastOtaDisplay = millis();
    // OTA transfer runs synchronously in handle(), so APRS and WiFi reconnect
    // logic cannot interrupt an authenticated upload.
    closeAprs();
    aprsState = AprsState::Offline;
    connectAttempted = false;
    drawOtaScreen("Updating firmware", 0);
    logMessage("OTA started");
  });
  ArduinoOTA.onProgress([](unsigned int progress, unsigned int total) {
    if (!total) return;
    const unsigned int percent = (unsigned int)((uint64_t)progress * 100 / total);
    if (percent >= 100 || millis() - lastOtaDisplay >= 250) {
      lastOtaDisplay = millis();
      drawOtaScreen("Updating firmware", min(percent, 100U));
    }
  });
  ArduinoOTA.onEnd([]() {
    drawOtaScreen("Update complete", 100);
    logMessage("OTA complete; rebooting");
    otaUpdating = false;
  });
  ArduinoOTA.onError([](ota_error_t error) {
    if (Serial) Serial.printf("OTA error: %u\n", (unsigned int)error);
    if (otaUpdating) {
      otaUpdating = false;
      connectAttempted = false;
      // Force a normal status refresh once the upload has failed.
      lastDisplay = millis() - 1000;
    }
  });
  otaConfigured = true;
}

void stopOta() {
  if (otaListening) {
    ArduinoOTA.end();
    otaListening = false;
  }
}

void serviceOta() {
  if (!otaConfigured) return;
  if (WiFi.status() != WL_CONNECTED) {
    stopOta();
    return;
  }
  if (!otaListening) {
    ArduinoOTA.begin();
    otaListening = true;
    if (Serial) {
      Serial.print("OTA: c3-aprs-tracker.local, IP ");
      Serial.println(WiFi.localIP());
    }
  }
  ArduinoOTA.handle();
}
#else
void configureOta() {}
void stopOta() {}
void serviceOta() {}
#endif

void startWifiAttempt() {
  stopOta();
  lastWifiRetry = millis();
  WiFi.begin(wifiNetworks[wifiNetworkIndex].ssid, wifiNetworks[wifiNetworkIndex].password);
}

const char* aprsStatusText() {
  switch (aprsState) {
    case AprsState::Connecting:    return "APRS: Connecting";
    case AprsState::Login:         return "APRS: Login";
    case AprsState::Verified:      return "APRS: Verified";
    case AprsState::TcpFailed:     return "APRS: TCP failed";
    case AprsState::Timeout:       return "APRS: No verify";
    case AprsState::NoReply:       return "APRS: No reply";
    case AprsState::LoginRejected: return "APRS: Login rejected";
    case AprsState::Dropped:       return "APRS: Link lost";
    case AprsState::TxFailed:      return "APRS: TX failed";
    case AprsState::ProtocolError: return "APRS: Bad response";
    case AprsState::WifiRetry:     return "APRS: WiFi retry";
    default:                       return "APRS: Offline";
  }
}

void aprsFailure(AprsState reason, const char* message) {
  closeAprs();
  aprsState = reason;
  logMessage(message);
  lastConnect = millis();
  connectAttempted = true;
  // Invalid credentials are not a network failure; keep retrying without
  // cycling a healthy WiFi connection.
  if (reason == AprsState::LoginRejected) {
    aprsFailures = 0;
    return;
  }
  aprsServerIndex = (aprsServerIndex + 1) % APRS_SERVER_COUNT;
  if (++aprsFailures >= APRS_FAILURES_BEFORE_WIFI_RESET) {
    aprsFailures = 0;
    aprsState = AprsState::WifiRetry;
    wifiWasConnected = false;
    connectAttempted = false;
    logMessage("APRS repeated failures; reconnecting current WiFi");
    WiFi.disconnect();
    startWifiAttempt();
  }
}

bool sendAprsLogin() {
  // Login immediately after TCP connects. Do not wait indefinitely for a
  // server banner; some mobile links may delay or lose it.
  const String login = String("user ") + station + " pass " + APRS_PASSCODE +
                       " vers TenstarGPS 1.2\r\n";
  if (aprs.print(login) != login.length()) {
    aprsFailure(AprsState::TxFailed, "APRS login write failed");
    return false;
  }
  loginSent = true;
  aprsState = AprsState::Login;
  connectedAt = millis();
  logMessage("APRS login sent; waiting for verification");
  return true;
}

void handleAprsLine() {
  if (!loginSent || verified) return;
  String response = aprsLine;
  response.trim();
  response.toUpperCase();
  if (!response.startsWith("# LOGRESP ")) {
    if (response.startsWith("#")) logMessage("APRS server greeting received");
    return;
  }
  // Compare the complete login identity and exact token; never accept
  // "unverified" or a response intended for a different callsign.
  String prefix = String("# LOGRESP ") + station + " VERIFIED";
  prefix.toUpperCase();
  const size_t end = prefix.length();
  verified = response.startsWith(prefix) &&
             (response.length() == end || response[end] == ',' || response[end] == ' ');
  if (verified) {
    aprsState = AprsState::Verified;
    aprsFailures = 0;
    logMessage("APRS login VERIFIED");
  } else {
    aprsFailure(AprsState::LoginRejected, "APRS login rejected; reporting disabled");
  }
}

void serviceNetwork(uint32_t now) {
  if (WiFi.status() != WL_CONNECTED) {
    if (aprsSessionOpen || verified) closeAprs();
    if (wifiWasConnected) {
      wifiWasConnected = false;
      connectAttempted = false;
      aprsFailures = 0;
      aprsState = AprsState::WifiRetry;
      WiFi.disconnect();
      startWifiAttempt();
      return;
    }
    if (now - lastWifiRetry >= WIFI_RETRY_MS) {
      WiFi.disconnect();
      wifiNetworkIndex = (wifiNetworkIndex + 1) % wifiNetworkCount;
      startWifiAttempt();
    }
    return;
  }
  if (!wifiWasConnected) {
    wifiWasConnected = true;
    connectAttempted = false;
    aprsFailures = 0;
  }
  if (!aprs.connected()) {
    if (aprsSessionOpen) {
      aprsFailure(AprsState::Dropped, "APRS socket disconnected");
      return;
    }
    if (!connectAttempted || now - lastConnect >= APRS_RETRY_MS) {
      connectAttempted = true;
      aprsState = AprsState::Connecting;
      aprsLine = "";
      aprs.setTimeout(APRS_CONNECT_TIMEOUT_MS);
      logMessage(APRS_SERVERS[aprsServerIndex]);
      // The enlarged UART buffer preserves NMEA during slow TCP attempts.
      if (aprs.connect(APRS_SERVERS[aprsServerIndex], APRS_PORT, APRS_CONNECT_TIMEOUT_MS)) {
        aprs.setNoDelay(true);
        aprsSessionOpen = true;
        connectedAt = lastAprsRx = millis();
        aprsReceivedBytes = false;
        logMessage("APRS TCP connected; sending login");
        sendAprsLogin();
      } else {
        aprsFailure(AprsState::TcpFailed, "APRS connection failed; trying alternate server in 30s");
      }
      lastConnect = millis();
    }
    return;
  }
  while (aprs.available()) {
    const int value = aprs.read();
    if (value < 0) break;
    const char c = (char)value;
    aprsReceivedBytes = true;
    lastAprsRx = millis();
    if (c == '\n') {
      handleAprsLine();
      aprsLine = "";
      if (!aprsSessionOpen) break;
    } else if (c != '\r') {
      if (aprsLine.length() < 512) aprsLine += c;
      else {
        aprsFailure(AprsState::ProtocolError, "APRS response exceeded line limit");
        break;
      }
    }
  }
  if (aprsSessionOpen && !verified && millis() - connectedAt >= APRS_HANDSHAKE_MS) {
    if (aprsReceivedBytes) {
      aprsFailure(AprsState::Timeout, "APRS received data but no verification; trying alternate server");
    } else {
      aprsFailure(AprsState::NoReply, "APRS received no bytes after login; trying alternate server");
    }
  } else if (aprsSessionOpen && verified && millis() - lastAprsRx >= APRS_SILENCE_MS) {
    // APRS-IS servers send periodic comment/keepalive lines. Recover stale
    // sockets that may remain apparently connected after losing cell service.
    aprsFailure(AprsState::Dropped, "APRS connection silent; reconnecting");
  }
}

void sendPosition(uint32_t now) {
  if (!verified || !aprs.connected() || !freshFix()) return;
  const bool motionFresh = freshSpeed() && gps.course.isValid() &&
                           gps.course.age() < FIX_MAX_AGE_MS;
  const long course = motionFresh && gps.speed.mph() >= 1.0
                      ? (long)(gps.course.value() % 36000UL) : -1;
  long turnAngle = course >= 0 && lastBeaconCourse >= 0
                   ? labs(course - lastBeaconCourse) : 0;
  turnAngle = min(turnAngle, 36000L - turnAngle);
  const bool turnDue = course >= 0 && lastBeaconCourse >= 0 && turnAngle > 1000;
  if (sent && !turnDue && now - lastBeacon < beaconInterval()) return;
  String packet = String(station) + ">APRS,TCPIP*:!" + coordinate(gps.location.lat(), true)
                  + "/" + coordinate(gps.location.lng(), false) + ">";
  if (motionFresh) {
    char motion[12];
    const int packetCourse = ((int)lround(gps.course.deg())) % 360;
    snprintf(motion, sizeof(motion), "%03d/%03d", packetCourse,
             constrain((int)lround(gps.speed.knots()), 0, 999));
    packet += motion;
  }
  packet += " C3 GPS WiFi";
  const String wire = packet + "\r\n";
  if (aprs.print(wire) == wire.length()) {
    lastBeacon = millis();
    lastBeaconCourse = course;
    sent = true;
    ++packets;
    logMessage(turnDue ? "TX: turn report written to APRS-IS" : "TX: timed report written to APRS-IS");
  } else {
    aprsFailure(AprsState::TxFailed, "TX failed; APRS connection closed");
  }
}

void tryOled() {
  lastOledProbe = millis();
  for (uint8_t addr : {0x3C, 0x3D}) {
    Wire.beginTransmission(addr);
    if (Wire.endTransmission() != 0) continue;
    oledAddress = addr;
    oledReady = display.begin(SSD1306_SWITCHCAPVCC, addr, false, false);
    if (oledReady) {
      display.clearDisplay();
      display.setTextSize(1);
      display.setFont(&Org_01);
      display.setTextColor(SSD1306_WHITE);
      display.setTextWrap(false);
      display.display();
      logMessage("SSD1306 initialized (I2C device acknowledged)");
    }
    break;
  }
}

void displayRow(int y, const String& text) {
  if (y < 16) {
    // Compact status text stays entirely in the fixed yellow band.
    display.setFont(&Org_01);
    display.setCursor(0, y + 4);
  } else {
    // Larger standard 5x7 glyphs use the available blue area.
    display.setFont(nullptr);
    display.setCursor(0, y);
  }
  display.print(text);
}

void drawMain(uint32_t now) {
  if (!oledReady) return;
  display.clearDisplay();
  // The OLED's yellow band is fixed to rows 0-15, not software-colored.
  displayRow(0, WiFi.status() == WL_CONNECTED ? "WiFi: Connected" : "WiFi: Connecting");
  displayRow(8, aprsStatusText());
  displayRow(18, freshFix() ? "GPS: Fix" : "GPS: No Fix");
  const String sats = gps.satellites.isValid() && gps.satellites.age() < FIX_MAX_AGE_MS
                      ? String(gps.satellites.value()) : "--";
  display.setCursor(80, 18);
  display.print("Sat:" + sats);
  displayRow(30, "Sent: " + String(packets));
  displayRow(42, sent ? "Last: " + String((now - lastBeacon) / 1000UL) + "s" : "Last: --");
  const bool waiting = !sent || !verified || !freshFix();
  const uint32_t interval = beaconInterval();
  const uint32_t elapsed = now - lastBeacon;
  const uint32_t next = elapsed >= interval ? 0 : (interval - elapsed + 999) / 1000;
  displayRow(54, waiting ? "Next: Waiting" : "Next: " + String(next) + "s Int:" + String(interval / 1000) + "s");
  display.display();
}

void setup() {
  Serial.begin(115200);
  gpsSerial.setRxBufferSize(8192);
  gpsSerial.begin(GPS_BAUD, SERIAL_8N1, GPS_RX_PIN, -1);
  Wire.begin(OLED_SDA_PIN, OLED_SCL_PIN, 100000);
  Wire.setTimeOut(25);
  tryOled();
  WiFi.mode(WIFI_STA);
  WiFi.setAutoReconnect(false);
  configureOta();
  startWifiAttempt();
}

void loop() {
  readGps();
  serviceOta();
  serviceNetwork(millis());
  serviceOta();
  readGps();
  const uint32_t now = millis();
  sendPosition(now);
  readGps();
  if (!oledReady && now - lastOledProbe >= 5000) tryOled();
  if (now - lastDisplay >= 1000) { lastDisplay = now; drawMain(now); }
  if (now - lastStatus >= 5000) {
    lastStatus = now;
    if (Serial && Serial.availableForWrite() >= 240) {
      Serial.printf("C3_TRACKER uptime_ms=%lu reset=%d WiFi=%s APRS=%s GPSbytes=%lu valid=%lu bad=%lu fix=%s sats=%lu sent=%lu OLED=0x%02X ready=%d networks=%u\n",
        (unsigned long)now, (int)esp_reset_reason(),
        WiFi.status() == WL_CONNECTED ? "connected" : "waiting", aprsStatusText(),
        gps.charsProcessed(), gps.passedChecksum(), gps.failedChecksum(), freshFix() ? "yes" : "no",
        gps.satellites.value(), (unsigned long)packets, oledAddress, oledReady, (unsigned)wifiNetworkCount);
    }
  }
  delay(1);
}
