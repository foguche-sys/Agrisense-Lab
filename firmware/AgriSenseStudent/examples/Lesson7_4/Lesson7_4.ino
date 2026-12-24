// Lesson 7.4 Control from the cloud: the UNO reads a set point from your "refill-point" feed on the website,
// so anyone on the team can change it from a browser. It shows DRY or OK and the LED bar, and checks every 30 s.
#include <WiFiS3.h>
#include <ArduinoHttpClient.h>
#include <AgriSenseStudent.h>
#include "secrets.h"

const char HOST[] = "agrisense-lab.onrender.com";
WiFiSSLClient tls;
HttpClient http(tls, HOST, 443);
AgriSenseStudent trainer;
float refillPoint = 20.0;                     // used until the cloud answers

void connectWiFi() {
  while (WiFi.status() != WL_CONNECTED) { Serial.println("Joining Wi-Fi..."); WiFi.begin(WIFI_SSID, WIFI_PASS); delay(5000); }
}

// GET the latest value of a feed. Returns true and puts the number in out if it worked.
bool readFeed(const char* feed, float &out) {
  String path = String("/api/v1/feeds/") + feed + "/data/last";
  http.beginRequest();
  http.get(path);
  http.sendHeader("X-Team-Key", TEAM_KEY);
  http.endRequest();
  int code = http.responseStatusCode();
  String reply = http.responseBody();         // like {"ok":true,"value":"21.5",...}
  if (code != 200) { Serial.print("HTTP "); Serial.println(code); return false; }
  int i = reply.indexOf("\"value\":");
  if (i < 0) return false;
  i += 8;
  while (i < (int)reply.length() && (reply[i] == ' ' || reply[i] == '"')) i++;
  String number = reply.substring(i);
  if (number.startsWith("null")) return false;
  out = number.toFloat();
  return true;
}

void setup() {
  Serial.begin(115200);
  delay(1500);
  trainer.begin();
  connectWiFi();
}

void loop() {
  connectWiFi();
  float fromCloud;
  if (readFeed("refill-point", fromCloud)) refillPoint = fromCloud;
  if (trainer.update() && trainer.probeOk()) {
    float m = trainer.moisture();
    int segments = (int)(m / 5.0 + 0.5);
    trainer.ledBar(segments > 10 ? 10 : segments);
    Serial.print("Moisture "); Serial.print(m, 1);
    Serial.print(" %  refill point (from the cloud) "); Serial.print(refillPoint, 1);
    Serial.println(m < refillPoint ? "  DRY" : "  OK");
  }
  delay(30000);
}
