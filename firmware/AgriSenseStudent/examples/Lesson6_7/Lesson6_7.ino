// Lesson 6.7 Safe automatic watering: a state machine that asks for water, waits for it to soak in, then checks.
// The Trainer still decides: it refuses unless your teacher unlocked the controls, the tank is OK and the pump has rested.
#include <AgriSenseStudent.h>

const float REFILL_POINT = 20.5;             // % : your tray's refill point
const int RUN_SECONDS = 10;                  // 1 to 20 s
const unsigned long SOAK_MS = 5UL * 60 * 1000;   // wait 5 minutes for water to reach the probe

enum State { WATCHING, SOAKING };
State state = WATCHING;
unsigned long soakStartMs = 0;
float beforeWatering = 0;
AgriSenseStudent trainer;

void setup() {
  Serial.begin(115200);
  delay(1500);
  trainer.begin();
  Serial.println("Safe watering program started. State: WATCHING");
}

void loop() {
  if (!trainer.update()) { Serial.println("No answer from the Trainer."); delay(3000); return; }
  if (!trainer.probeOk()) { Serial.println("No probe reading: I will not water blind."); delay(3000); return; }
  float m = trainer.moisture();

  switch (state) {
    case WATCHING:
      Serial.print("Watching. Moisture "); Serial.println(m, 1);
      if (m < REFILL_POINT) {
        uint8_t answer = trainer.askForWater(RUN_SECONDS);
        Serial.print("Asked for "); Serial.print(RUN_SECONDS); Serial.print(" s: ");
        Serial.println(AgriSenseStudent::reason(answer));
        if (answer == AS_OK) {
          beforeWatering = m;
          soakStartMs = millis();
          state = SOAKING;
          Serial.println("State: SOAKING");
        } else if (answer == AS_TOO_SOON) {
          delay(trainer.waitSeconds() * 1000UL);   // wait as long as the Trainer says
        } else {
          delay(30000);                            // locked, tank low or offline: try again later
        }
      }
      break;

    case SOAKING:
      if (millis() - soakStartMs > SOAK_MS) {
        Serial.print("After soaking: "); Serial.print(beforeWatering, 1);
        Serial.print(" % -> "); Serial.print(m, 1); Serial.println(" %");
        state = WATCHING;
        Serial.println("State: WATCHING");
      }
      break;
  }
  delay(3000);
}
