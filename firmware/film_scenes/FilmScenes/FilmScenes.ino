// AgriSense Lab: FILMING SCENES for the product video (one sketch, a menu in the Serial Monitor).
// Board: Arduino UNO R4 WiFi, plugged into STUDENT QWIIC on the Trainer. Works from a Chromebook (Cloud Editor).
//
// Type a number in the Serial Monitor (115200 baud) and press Enter:
//   1  LED grid shows soil moisture (V28)            5  Vent opens 0 -> 90 degrees
//   2  LED bar sweep + beep (V7, no Wi-Fi needed)    6  Pump: ask for a 5 s watering (V4/V7)
//   3  Fan ON for 10 s (V7, V17)                     7  OUTPUTS MONTAGE: bar, fan, grow light, vent, pump (V7, V13)
//   4  Grow light fades 0 -> 100 % (V7, V20)         8  Send a value to your "film-test" feed (V18)
//   0  Everything OFF                                a  Auto: repeat the montage (no pump) every 60 s; any key stops
//
// Before filming: teacher unlocks controls (website: Teach > Unlock controls). Scenes 3, 4, 5, 7 and 8 use Wi-Fi
// and secrets.h; scenes 1, 2 and 6 talk to the Trainer directly. Needs the ArduinoHttpClient library.
#include <WiFiS3.h>
#include <ArduinoHttpClient.h>
#include <AgriSenseStudent.h>
#include "Arduino_LED_Matrix.h"
#include "secrets.h"

const char HOST[] = "agrisense-lab.onrender.com";
const char FEED[] = "film-test";             // make it first: Field Studio > Feeds > New feed > "film-test"

WiFiSSLClient tls;
HttpClient http(tls, HOST, 443);
AgriSenseStudent trainer;
ArduinoLEDMatrix grid;
bool autoMode = false;
unsigned long lastAuto = 0, lastGrid = 0;

// ---------- Wi-Fi and the website ----------
bool wifiReady() {
  if (String(TEAM_KEY).startsWith("paste")) { Serial.println("  Put your Wi-Fi and team key in secrets.h first."); return false; }
  for (int i = 0; i < 4 && WiFi.status() != WL_CONNECTED; i++) {
    Serial.println("  Joining Wi-Fi...");
    WiFi.begin(WIFI_SSID, WIFI_PASS);
    delay(4000);
  }
  if (WiFi.status() != WL_CONNECTED) { Serial.println("  No Wi-Fi. Check the name and password in secrets.h."); return false; }
  return true;
}

// Switch a Trainer output through the website, e.g. setOutput("fan", "ON"), setOutput("growlight", "60").
// The Trainer picks the command up within about 1-2 seconds.
bool post(const char* feed, String json) {
  if (!wifiReady()) return false;
  String path = String("/api/v1/feeds/") + feed + "/data";
  http.beginRequest();
  http.post(path);
  http.sendHeader("Content-Type", "application/json");
  http.sendHeader("X-Team-Key", TEAM_KEY);
  http.sendHeader("Content-Length", json.length());
  http.beginBody();
  http.print(json);
  http.endRequest();
  int code = http.responseStatusCode();
  String reply = http.responseBody();
  Serial.print("  "); Serial.print(feed); Serial.print(" <- "); Serial.print(json);
  Serial.print("  HTTP "); Serial.print(code); Serial.print(" "); Serial.println(reply);
  if (code == 409) Serial.println("  (Refused: unlock controls on the website, or wait for the pump rest.)");
  if (code == 401) Serial.println("  (Team key not accepted: copy it again from Field Studio.)");
  return code == 200;
}
bool setOutput(const char* comp, const char* value) { return post(comp, String("{\"value\":\"") + value + "\"}"); }

// ---------- what each answer from the Trainer means ----------
void explain(uint8_t r) {
  switch (r) {
    case AS_OK:       Serial.println("  Pump OK: watering now."); break;
    case AS_LOCKED:   Serial.println("  Locked: teacher must unlock controls on the website."); break;
    case AS_TOO_LONG: Serial.println("  Too long: 20 s at most."); break;
    case AS_TOO_SOON: Serial.print("  Pump resting: wait "); Serial.print(trainer.waitSeconds()); Serial.println(" s."); break;
    case AS_TANK_LOW: Serial.println("  Tank low: fill the water station."); break;
    case AS_SOIL_WET: Serial.println("  Soil already wet (40 % or more): film with a drier tray."); break;
    case AS_NO_PROBE: Serial.println("  No soil reading: plug the probe in."); break;
    case AS_BUSY:     Serial.println("  Pump already running."); break;
    case AS_OFFLINE:  Serial.println("  Trainer has no Wi-Fi, so it can't check the unlock."); break;
    default:          Serial.print("  Answer code "); Serial.println(r);
  }
}

// ---------- LED grid: moisture as rising bars (each row = 12.5 %) ----------
void showMoisture() {
  if (!trainer.update() || !trainer.probeOk()) return;
  float m = constrain(trainer.moisture(), 0, 100);
  uint8_t frame[8][12] = {0};
  int rows = (int)(m / 12.5 + 0.5);
  for (int r = 0; r < rows; r++)
    for (int c = 0; c < 12; c++) frame[7 - r][c] = 1;
  grid.renderBitmap(frame, 8, 12);
  Serial.print("  Moisture "); Serial.print(m, 1); Serial.println(" %");
}

// ---------- scenes ----------
void barSweep() {
  Serial.println("Scene 2: LED bar sweep + beep");
  for (int n = 0; n <= 10; n++) { trainer.ledBar(n); delay(120); }
  trainer.beep(0.2);
  for (int n = 10; n >= 0; n--) { trainer.ledBar(n); delay(120); }
  trainer.ledBar(10);
}
void fanScene()   { Serial.println("Scene 3: fan ON 10 s"); setOutput("fan", "ON"); delay(10000); setOutput("fan", "OFF"); }
void growScene()  {
  Serial.println("Scene 4: grow light 0 -> 100 %");
  const char* steps[] = {"0", "25", "50", "75", "100"};
  for (auto s : steps) { setOutput("growlight", s); delay(2500); }
}
void ventScene()  { Serial.println("Scene 5: vent 0 -> 90"); setOutput("vent", "0"); delay(2500); setOutput("vent", "90"); }
void pumpScene()  { Serial.println("Scene 6: ask the Trainer for 5 s of water"); explain(trainer.askForWater(5)); }
void sendScene()  {
  Serial.println("Scene 8: send moisture to the film-test feed");
  if (trainer.update() && trainer.probeOk()) post(FEED, String("{\"value\":") + String(trainer.moisture(), 1) + "}");
  else Serial.println("  No soil reading to send.");
}
void allOff() {
  Serial.println("Scene 0: everything OFF");
  trainer.stopPump();
  trainer.ledBar(0);
  setOutput("fan", "OFF"); setOutput("growlight", "0"); setOutput("vent", "0"); setOutput("motor", "0");
}
void montage(bool withPump) {
  Serial.println("Scene 7: OUTPUTS MONTAGE (start the camera now)");
  delay(2000);
  barSweep();                         delay(1500);
  setOutput("fan", "ON");             delay(4000);
  setOutput("growlight", "100");      delay(4000);
  setOutput("vent", "90");            delay(4000);
  if (withPump) { pumpScene();        delay(7000); }
  Serial.println("  Holding everything on for 8 s (wide shot)");
  delay(8000);
  allOff();
}

void setup() {
  Serial.begin(115200);
  delay(1500);
  grid.begin();
  if (!trainer.begin()) Serial.println("Trainer not found: check the Qwiic cable in STUDENT QWIIC.");
  Serial.println("\nAgriSense filming scenes. Type 1-8, 0 or a, then Enter.");
}

void loop() {
  if (Serial.available()) {
    char c = Serial.read();
    while (Serial.available()) Serial.read();          // drop the Enter
    if (autoMode) { autoMode = false; Serial.println("Auto stopped."); allOff(); return; }
    switch (c) {
      case '1': Serial.println("Scene 1: LED grid shows moisture (updates every 2 s)"); showMoisture(); break;
      case '2': barSweep(); break;
      case '3': fanScene(); break;
      case '4': growScene(); break;
      case '5': ventScene(); break;
      case '6': pumpScene(); break;
      case '7': montage(true); break;
      case '8': sendScene(); break;
      case '0': allOff(); break;
      case 'a': autoMode = true; lastAuto = 0; Serial.println("Auto montage every 60 s. Press any key + Enter to stop."); break;
    }
  }
  if (autoMode && (lastAuto == 0 || millis() - lastAuto > 60000)) { lastAuto = millis(); montage(false); }
  if (!autoMode && millis() - lastGrid > 2000) {        // the grid keeps showing moisture between scenes
    lastGrid = millis();
    if (trainer.update() && trainer.probeOk()) {
      float m = constrain(trainer.moisture(), 0, 100);
      uint8_t frame[8][12] = {0};
      int rows = (int)(m / 12.5 + 0.5);
      for (int r = 0; r < rows; r++) for (int col = 0; col < 12; col++) frame[7 - r][col] = 1;
      grid.renderBitmap(frame, 8, 12);
    }
  }
}
