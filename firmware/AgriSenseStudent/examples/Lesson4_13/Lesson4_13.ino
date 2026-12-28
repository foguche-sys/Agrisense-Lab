// Lesson 4.13 Capstone: Farm Monitor. A starting point that combines what you learned:
// LED grid face, LED bar gauge, tank alarm and a CSV log. Add your own feature (see the lab page).
#include <AgriSenseStudent.h>
#include "Arduino_LED_Matrix.h"

const float REFILL_POINT = 20.5;
AgriSenseStudent trainer;
ArduinoLEDMatrix grid;

uint8_t happy[8][12] = {
  {0,0,0,0,0,0,0,0,0,0,0,0}, {0,0,0,1,0,0,0,0,1,0,0,0}, {0,0,0,1,0,0,0,0,1,0,0,0}, {0,0,0,0,0,0,0,0,0,0,0,0},
  {0,0,1,0,0,0,0,0,0,1,0,0}, {0,0,0,1,0,0,0,0,1,0,0,0}, {0,0,0,0,1,1,1,1,0,0,0,0}, {0,0,0,0,0,0,0,0,0,0,0,0}};
uint8_t sad[8][12] = {
  {0,0,0,0,0,0,0,0,0,0,0,0}, {0,0,0,1,0,0,0,0,1,0,0,0}, {0,0,0,1,0,0,0,0,1,0,0,0}, {0,0,0,0,0,0,0,0,0,0,0,0},
  {0,0,0,0,1,1,1,1,0,0,0,0}, {0,0,0,1,0,0,0,0,1,0,0,0}, {0,0,1,0,0,0,0,0,0,1,0,0}, {0,0,0,0,0,0,0,0,0,0,0,0}};

void showMoisture(float m) {                 // your own function: face + LED bar
  if (m < REFILL_POINT) grid.renderBitmap(sad, 8, 12);
  else grid.renderBitmap(happy, 8, 12);
  int segments = (int)(m / 5.0 + 0.5);
  trainer.ledBar(segments > 10 ? 10 : segments);
}

void setup() {
  Serial.begin(115200);
  delay(1500);
  grid.begin();
  trainer.begin();
  Serial.println("seconds,moisture,tank_ok");
}

void loop() {
  if (trainer.update() && trainer.probeOk()) {
    float m = trainer.moisture();
    showMoisture(m);
    if (!trainer.tankOk()) trainer.beep(0.5);   // alarm: tank LOW
    Serial.print(millis() / 1000); Serial.print(",");
    Serial.print(m, 1); Serial.print(",");
    Serial.println(trainer.tankOk() ? 1 : 0);
  }
  delay(5000);
}
