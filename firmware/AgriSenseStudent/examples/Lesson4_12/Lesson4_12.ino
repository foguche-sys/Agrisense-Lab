// Lesson 4.12 Add a new sensor yourself: a capacitive soil moisture sensor (v1.2) on the UNO's A0 pin.
// You wire it, read it, calibrate it in air and water, and check it against the Trainer's 7-in-1 probe.
// Wiring (UNO headers): sensor GND -> GND, VCC -> 5V, AOUT -> A0. Keep the Qwiic cable in STUDENT QWIIC.
#include <AgriSenseStudent.h>

const int SENSOR_PIN = A0;
int DRY_RAW = 520;            // step 4: your reading with the sensor in dry air
int WET_RAW = 260;            // step 4: your reading with the sensor in water up to the max line
const int SAMPLES = 10;       // average 10 readings
const int MAX_SPREAD = 60;    // a steady sensor varies less than this; a loose wire varies far more
AgriSenseStudent trainer;

// Read 10 times. raw = the average. Returns false if the readings jump about (loose or missing wire).
bool readSensor(int &raw) {
  long sum = 0;
  int low = 1023, high = 0;
  for (int i = 0; i < SAMPLES; i++) {
    int r = analogRead(SENSOR_PIN);     // 0 to 1023 for 0 to 5 V
    sum += r;
    if (r < low) low = r;
    if (r > high) high = r;
    delay(10);
  }
  raw = sum / SAMPLES;
  return (high - low) <= MAX_SPREAD;
}

// Two-point calibration: dry air is 0 %, water is 100 %. Wetter soil gives a LOWER raw number.
float toPercent(int raw) {
  float pct = (float)(DRY_RAW - raw) * 100.0 / (DRY_RAW - WET_RAW);
  if (pct < 0) pct = 0;
  if (pct > 100) pct = 100;
  return pct;
}

void setup() {
  Serial.begin(115200);
  delay(1500);
  trainer.begin();
  Serial.println("raw,my_moisture_pct,probe_moisture_pct");
}

void loop() {
  int raw;
  bool steady = readSensor(raw);
  Serial.print(raw);
  Serial.print(",");
  if (!steady) {
    Serial.println("unsteady: check the AOUT wire");
    delay(2000);
    return;
  }
  Serial.print(toPercent(raw), 1);
  Serial.print(",");
  if (trainer.update() && trainer.probeOk()) Serial.println(trainer.moisture(), 1);
  else Serial.println("no probe");
  delay(2000);
}
