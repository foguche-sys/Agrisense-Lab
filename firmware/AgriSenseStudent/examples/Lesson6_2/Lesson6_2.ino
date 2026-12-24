// Lesson 6.2 Read every sensor: ask the Trainer for all its readings and print them on one line.
#include <AgriSenseStudent.h>

AgriSenseStudent trainer;           // an object that talks to the Trainer

void setup() {
  Serial.begin(115200);
  delay(1500);
  trainer.begin();                  // uses the Qwiic cable to STUDENT QWIIC
  Serial.println("Moisture %, Soil C, EC uS/cm, pH, Air C, Humidity %, Light lux, Pressure kPa");
}

void loop() {
  if (!trainer.update()) {          // update() gets fresh readings; false = no answer
    Serial.println("No answer from the Trainer. Check the STUDENT QWIIC cable.");
    delay(3000);
    return;                         // skip the rest of loop() this time
  }
  if (trainer.probeOk()) {
    Serial.print(trainer.moisture(), 1); Serial.print(", ");
    Serial.print(trainer.soilTemp(), 1); Serial.print(", ");
    Serial.print(trainer.ec(), 0);       Serial.print(", ");
    Serial.print(trainer.ph(), 1);       Serial.print(", ");
  } else {
    Serial.print("no probe reading, , , , ");
  }
  if (trainer.hasAir()) { Serial.print(trainer.airTemp(), 1); Serial.print(", "); Serial.print(trainer.humidity(), 0); }
  else Serial.print("no AIR pod, ");
  Serial.print(", ");
  if (trainer.hasLight()) Serial.print(trainer.light(), 0); else Serial.print("no LIGHT pod");
  Serial.print(", ");
  Serial.println(trainer.pressure(), 1);
  delay(2000);                      // a new line every 2 seconds
}
