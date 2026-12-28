// Lesson 4.10 Measure the tank with sound: an HC-SR04 ultrasonic sensor on the UNO R4 reads the water level
// without touching the water. The speed of sound is corrected with the air temperature from the Trainer's AIR pod.
// Wiring (UNO headers): HC-SR04 Vcc -> 5V, Gnd -> GND, Trig -> D7, Echo -> D8. Keep the Qwiic cable in STUDENT QWIIC.
#include <AgriSenseStudent.h>

const int TRIG_PIN = 7;
const int ECHO_PIN = 8;
const float TANK_DEPTH_CM = 30.0;   // measure it: from the sensor's face down to the tank floor
const float LOW_LEVEL_CM = 5.0;     // below this the LED on the UNO lights: time to refill
const int SAMPLES = 5;              // average 5 echoes to smooth the noise
AgriSenseStudent trainer;

// Speed of sound in air rises with temperature (m/s).
float soundSpeed(float airC) {
  return 331.3 + 0.606 * airC;
}

// One echo: returns the distance in cm, or -1 if no echo came back.
float readDistanceCm(float airC) {
  digitalWrite(TRIG_PIN, LOW);
  delayMicroseconds(2);
  digitalWrite(TRIG_PIN, HIGH);          // a 10 microsecond pulse starts one measurement
  delayMicroseconds(10);
  digitalWrite(TRIG_PIN, LOW);
  unsigned long us = pulseIn(ECHO_PIN, HIGH, 30000UL);   // wait at most 30 ms (about 5 m), never freeze
  if (us == 0) return -1;
  return (us / 1000000.0) * soundSpeed(airC) * 100.0 / 2.0;   // down and back, so divide by 2
}

void setup() {
  Serial.begin(115200);
  delay(1500);
  pinMode(TRIG_PIN, OUTPUT);
  pinMode(ECHO_PIN, INPUT);
  pinMode(LED_BUILTIN, OUTPUT);
  trainer.begin();
  Serial.println("air_C,speed_m_s,distance_cm,level_cm");
}

void loop() {
  float airC = 20.0;                                  // used if the AIR pod is missing
  if (trainer.update() && trainer.hasAir()) airC = trainer.airTemp();

  float total = 0;
  int good = 0;
  for (int i = 0; i < SAMPLES; i++) {
    float d = readDistanceCm(airC);
    if (d > 2 && d < 400) { total += d; good++; }     // the HC-SR04 works from 2 to 400 cm
    delay(60);                                        // let old echoes die away before the next ping
  }
  if (good == 0) {
    Serial.println("No echo: is the sensor face down, level and at least 2 cm above the water?");
    delay(1000);
    return;
  }

  float distance = total / good;
  float level = TANK_DEPTH_CM - distance;
  digitalWrite(LED_BUILTIN, level < LOW_LEVEL_CM ? HIGH : LOW);

  Serial.print(airC, 1);            Serial.print(",");
  Serial.print(soundSpeed(airC), 1); Serial.print(",");
  Serial.print(distance, 1);        Serial.print(",");
  Serial.println(level, 1);
  delay(1000);
}
