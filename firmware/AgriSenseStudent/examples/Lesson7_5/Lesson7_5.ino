// Lesson 7.5 How far does Wi-Fi reach? Print the Wi-Fi signal strength (RSSI) every second while you walk.
// Needs only secrets.h with WIFI_SSID and WIFI_PASS (TEAM_KEY can stay as it is).
#include <WiFiS3.h>
#include "secrets.h"

void setup() {
  Serial.begin(115200);
  pinMode(LED_BUILTIN, OUTPUT);
  delay(1500);
  while (WiFi.status() != WL_CONNECTED) { Serial.println("Joining Wi-Fi..."); WiFi.begin(WIFI_SSID, WIFI_PASS); delay(5000); }
  Serial.println("seconds,rssi_dBm");
}

void loop() {
  long rssi = WiFi.RSSI();                    // about -30 (very close) to -90 (about to drop)
  Serial.print(millis() / 1000); Serial.print(","); Serial.println(rssi);
  int bars = rssi > -55 ? 4 : rssi > -67 ? 3 : rssi > -75 ? 2 : rssi > -85 ? 1 : 0;
  digitalWrite(LED_BUILTIN, bars <= 1 ? HIGH : LOW);   // board LED on = weak signal
  delay(1000);
}
