// Lesson 6.5 Functions: work out VPD (vapour pressure deficit) and judge the air for plants.
#include <AgriSenseStudent.h>
#include <math.h>

AgriSenseStudent trainer;

// A function takes inputs and returns an answer. VPD in kPa from air temperature (C) and humidity (%).
float vpd(float tempC, float humidity) {
  float svp = 0.6108 * exp(17.27 * tempC / (tempC + 237.3));   // saturation vapour pressure
  return svp * (1.0 - humidity / 100.0);
}

// Most greenhouse crops like 0.8 to 1.2 kPa.
const char* judge(float v) {
  if (v < 0.8) return "too damp (disease risk)";
  if (v <= 1.2) return "good for plants";
  return "too dry (plants lose water fast)";
}

void setup() {
  Serial.begin(115200);
  delay(1500);
  trainer.begin();
}

void loop() {
  if (trainer.update() && trainer.hasAir()) {
    float t = trainer.airTemp(), rh = trainer.humidity();
    float v = vpd(t, rh);
    Serial.print("Air "); Serial.print(t, 1); Serial.print(" C, ");
    Serial.print(rh, 0); Serial.print(" %RH -> VPD ");
    Serial.print(v, 2); Serial.print(" kPa: ");
    Serial.println(judge(v));
  } else {
    Serial.println("No AIR pod reading. Plug the AIR pod into the Qwiic socket on the Coding panel.");
  }
  delay(3000);
}
