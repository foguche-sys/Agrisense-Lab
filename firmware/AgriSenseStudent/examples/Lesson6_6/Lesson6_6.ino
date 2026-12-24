// Lesson 6.6 Data logger: print a CSV line every 10 seconds, ready to paste into a spreadsheet.
#include <AgriSenseStudent.h>

const unsigned long EVERY_MS = 10000;   // log every 10 s
unsigned long startMs;
AgriSenseStudent trainer;

void setup() {
  Serial.begin(115200);
  delay(1500);
  trainer.begin();
  startMs = millis();                   // millis() counts ms since the board started
  Serial.println("seconds,moisture,soil_temp,ec,ph,air_temp,humidity,light");
}

void loop() {
  if (trainer.update()) {
    Serial.print((millis() - startMs) / 1000); Serial.print(",");
    Serial.print(trainer.moisture(), 1); Serial.print(",");
    Serial.print(trainer.soilTemp(), 1); Serial.print(",");
    Serial.print(trainer.ec(), 0);       Serial.print(",");
    Serial.print(trainer.ph(), 1);       Serial.print(",");
    Serial.print(trainer.airTemp(), 1);  Serial.print(",");
    Serial.print(trainer.humidity(), 0); Serial.print(",");
    Serial.println(trainer.light(), 0);
  }
  delay(EVERY_MS);
}
