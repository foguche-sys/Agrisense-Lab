// Lesson 6.3 Decide with if and else: is the soil dry, OK or wet?
// Shows moisture on the LED bar (1 segment = 5 %) and beeps when it is dry.
#include <AgriSenseStudent.h>

const float REFILL_POINT = 20.5;    // % : change to your tray's refill point (Our tray)
const float FIELD_CAPACITY = 29.0;  // % : change to your tray's field capacity
AgriSenseStudent trainer;

void setup() {
  Serial.begin(115200);
  delay(1500);
  trainer.begin();
}

void loop() {
  if (!trainer.update() || !trainer.probeOk()) {
    Serial.println("No soil reading yet.");
    delay(3000);
    return;
  }
  float m = trainer.moisture();
  int segments = (int)(m / 5.0 + 0.5);    // 24 % -> 5 segments
  if (segments > 10) segments = 10;
  trainer.ledBar(segments);

  Serial.print("Moisture "); Serial.print(m, 1); Serial.print(" %  ");
  if (m < REFILL_POINT) {
    Serial.println("DRY: water now");
    trainer.beep(0.3);                    // a short beep
  } else if (m > FIELD_CAPACITY) {
    Serial.println("WET: do not water");
  } else {
    Serial.println("OK: healthy range");
  }
  if (!trainer.tankOk()) Serial.println("  Warning: tank is LOW");
  delay(3000);
}
