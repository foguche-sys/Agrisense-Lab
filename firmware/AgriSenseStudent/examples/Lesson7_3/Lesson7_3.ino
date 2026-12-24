// Lesson 7.3 Send your own data to the cloud: the UNO R4 works out VPD from the AIR pod and posts it
// to your team's "vpd" feed every 60 s over Wi-Fi. Needs: secrets.h (WIFI_SSID, WIFI_PASS, TEAM_KEY),
// the ArduinoHttpClient library (Library Manager) and a feed called "vpd" (Field Studio > Feeds > New feed).
#include <WiFiS3.h>
#include <ArduinoHttpClient.h>
#include <AgriSenseStudent.h>
#include <math.h>
#include "secrets.h"

const char HOST[] = "agrisense-lab.onrender.com";
const char FEED[] = "vpd";                    // the feed's short name
const unsigned long EVERY_MS = 60000;         // one value a minute

WiFiSSLClient tls;                            // secure (https) connection
HttpClient http(tls, HOST, 443);
AgriSenseStudent trainer;

void connectWiFi() {
  while (WiFi.status() != WL_CONNECTED) {
    Serial.println("Joining Wi-Fi...");
    WiFi.begin(WIFI_SSID, WIFI_PASS);
    delay(5000);
  }
  Serial.print("Wi-Fi OK, signal "); Serial.print(WiFi.RSSI()); Serial.println(" dBm");
}

float vpd(float tempC, float humidity) {
  float svp = 0.6108 * exp(17.27 * tempC / (tempC + 237.3));
  return svp * (1.0 - humidity / 100.0);
}

int sendValue(const char* feed, float value) {
  String path = String("/api/v1/feeds/") + feed + "/data";
  String body = String("{\"value\":") + String(value, 2) + "}";
  http.beginRequest();
  http.post(path);
  http.sendHeader("Content-Type", "application/json");
  http.sendHeader("X-Team-Key", TEAM_KEY);
  http.sendHeader("Content-Length", body.length());
  http.beginBody();
  http.print(body);
  http.endRequest();
  int code = http.responseStatusCode();
  String reply = http.responseBody();
  Serial.print("Sent "); Serial.print(value, 2); Serial.print(" -> HTTP "); Serial.print(code);
  Serial.print("  "); Serial.println(reply);
  return code;
}

void setup() {
  Serial.begin(115200);
  delay(1500);
  trainer.begin();
  connectWiFi();
}

void loop() {
  connectWiFi();                              // rejoins if Wi-Fi dropped
  if (trainer.update() && trainer.hasAir()) {
    sendValue(FEED, vpd(trainer.airTemp(), trainer.humidity()));
  } else {
    Serial.println("No AIR pod reading; nothing sent.");
  }
  delay(EVERY_MS);
}
