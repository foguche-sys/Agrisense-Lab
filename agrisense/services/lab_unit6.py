"""Unit 4 (file named after the old Unit 6): Code the Farm (Dec 2026). Eight coding labs on the student Arduino UNO R4 WiFi with the AgriSenseStudent library,
from a first program to a safe automatic watering program. Every lab gives students the full code (step "code") and the same
code ships as an example in AgriSenseStudent.zip (File > Examples > AgriSenseStudent > Lesson6_x).

Library calls used (firmware/AgriSenseStudent/src/AgriSenseStudent.h): begin(), update(), moisture(), soilTemp(), ec(), ph(),
pressure(), airTemp(), humidity(), light(), probeOk(), tankOk(), pumpOn(), unlocked(), hasAir(), hasLight(), askForWater(s),
waitSeconds(), stopPump(), beep(seconds), ledBar(segments), AgriSenseStudent::reason(code), AS_OK, AS_TOO_SOON.
"""

UPLOAD = ["Plug the UNO R4's USB-C cable into your computer and its Qwiic cable into STUDENT QWIIC on the Trainer's Controller panel.",
          "In the Arduino editor choose Tools > Board > Arduino UNO R4 WiFi, then Tools > Port > the port that says UNO R4.",
          "Paste the code into a new sketch (select all the old text first and delete it).",
          "Click Upload (the right-arrow button). Wait for 'Done uploading'.",
          "Open Tools > Serial Monitor and set it to 115200 baud."]

CODE = {}
CODE["4.2"] = r'''// Lesson 4.2 Hello, farm: your first program on the UNO R4 WiFi.
// It blinks the board's own LED and prints a message to the Serial Monitor.

void setup() {
  pinMode(LED_BUILTIN, OUTPUT);     // the small LED on the board is an output
  Serial.begin(115200);             // start talking to the computer at 115200 baud
  delay(1500);                      // give the Serial Monitor time to open
  Serial.println("Hello, farm! This is team ____.");   // put your team name here
}

void loop() {                       // loop() runs again and again, forever
  digitalWrite(LED_BUILTIN, HIGH);  // LED on
  Serial.println("LED on");
  delay(1000);                      // wait 1000 ms = 1 second
  digitalWrite(LED_BUILTIN, LOW);   // LED off
  Serial.println("LED off");
  delay(1000);
}
'''
CODE["4.3"] = r'''// Lesson 4.3 Read every sensor: ask the Trainer for all its readings and print them on one line.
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
'''
CODE["4.4"] = r'''// Lesson 4.4 Decide with if and else: is the soil dry, OK or wet?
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
'''
CODE["4.5"] = r'''// Lesson 4.5 Loops and arrays: smooth noisy readings with an average of the last 10.
#include <AgriSenseStudent.h>

const int N = 10;                   // how many readings to average
float readings[N];                  // an array holds N numbers
int count = 0;                      // how many we have so far (up to N)
int next = 0;                       // where the next reading goes
AgriSenseStudent trainer;

void setup() {
  Serial.begin(115200);
  delay(1500);
  trainer.begin();
  Serial.println("Now, Average, Lowest, Highest");
}

void loop() {
  if (trainer.update() && trainer.probeOk()) {
    readings[next] = trainer.moisture();
    next = (next + 1) % N;          // go back to 0 after the last slot
    if (count < N) count++;

    float sum = 0, lowest = 1000, highest = -1000;
    for (int i = 0; i < count; i++) {     // a for loop visits every reading
      sum += readings[i];
      if (readings[i] < lowest) lowest = readings[i];
      if (readings[i] > highest) highest = readings[i];
    }
    float average = sum / count;
    Serial.print(trainer.moisture(), 1); Serial.print(", ");
    Serial.print(average, 1);  Serial.print(", ");
    Serial.print(lowest, 1);   Serial.print(", ");
    Serial.println(highest, 1);
  }
  delay(2000);
}
'''
CODE["4.6"] = r'''// Lesson 4.6 Functions: work out VPD (vapour pressure deficit) and judge the air for plants.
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
'''
CODE["4.7"] = r'''// Lesson 4.7 Data logger: print a CSV line every 10 seconds, ready to paste into a spreadsheet.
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
'''
CODE["4.9"] = r'''// Lesson 4.9 Safe automatic watering: a state machine that asks for water, waits for it to soak in, then checks.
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
'''
CODE["4.13"] = r'''// Lesson 4.13 Capstone: Farm Monitor. A starting point that combines what you learned:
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
'''


def _upload_step(code_key, extra_see):
    return {"title": "Upload the code", "why": "Every program goes through the same five steps: connect, choose the board, paste, upload, watch.",
            "do": UPLOAD + [f"Or open it ready-made: File > Examples > AgriSenseStudent > Lesson{code_key.replace('.', '_')}."],
            "code": CODE[code_key], "see": extra_see,
            "fix": ["'Port not found' or greyed out: try another USB-C cable (some only charge) or another USB port.",
                    "'AgriSenseStudent.h: No such file': add the library once with Sketch > Include Library > Add .ZIP Library > AgriSenseStudent.zip.",
                    "Nothing in the Serial Monitor: check it is set to 115200 baud, then press the UNO's reset button."],
            "check": "The code uploaded and the Serial Monitor shows its first lines."}


CODE["4.10"] = r'''// Lesson 4.10 Measure the tank with sound: an HC-SR04 ultrasonic sensor on the UNO R4 reads the water level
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
'''


CODE["4.11"] = r'''// Lesson 4.11 Code a pod yourself: find every chip on the Qwiic (I2C) bus, then read the AIR pod (AHT20)
// and the LIGHT pod (BH1750) straight from your own code, using the commands in their datasheets.
// Chain (UNO unplugged): UNO Qwiic -> spare AIR pod -> spare LIGHT pod -> STUDENT QWIIC on the Trainer.
#include <Wire.h>
#include <AgriSenseStudent.h>

const uint8_t AIR_ADDR = 0x38;     // AHT20, from its datasheet
const uint8_t LIGHT_ADDR = 0x23;   // BH1750, from its datasheet
const uint8_t TRAINER_ADDR = 0x42; // the Trainer's STUDENT QWIIC socket
AgriSenseStudent trainer;

// Knock on one address: true if a chip answers.
bool present(uint8_t address) {
  Wire1.beginTransmission(address);
  return Wire1.endTransmission() == 0;
}

// Knock on every address from 1 to 126 and print who answers.
void scanBus() {
  Serial.println("Scanning the Qwiic bus...");
  int found = 0;
  for (uint8_t a = 1; a < 127; a++) {
    if (!present(a)) continue;
    Serial.print("  found 0x");
    if (a < 16) Serial.print("0");
    Serial.print(a, HEX);
    if (a == AIR_ADDR) Serial.print("  AIR pod (AHT20)");
    else if (a == LIGHT_ADDR) Serial.print("  LIGHT pod (BH1750)");
    else if (a == TRAINER_ADDR) Serial.print("  the Trainer");
    Serial.println();
    found++;
  }
  Serial.print(found);
  Serial.println(" devices found");
}

// AHT20: send "measure" (0xAC 0x33 0x00), wait 80 ms, read 6 bytes, turn them into degrees and %RH.
bool readAir(float &airC, float &rh) {
  Wire1.beginTransmission(AIR_ADDR);
  Wire1.write(0xAC); Wire1.write(0x33); Wire1.write(0x00);
  if (Wire1.endTransmission() != 0) return false;
  delay(80);
  if (Wire1.requestFrom(AIR_ADDR, (uint8_t)6) != 6) return false;
  uint8_t b[6];
  for (int i = 0; i < 6; i++) b[i] = Wire1.read();
  if (b[0] & 0x80) return false;                     // bit 7 set: still busy
  uint32_t rawRh = ((uint32_t)b[1] << 12) | ((uint32_t)b[2] << 4) | (b[3] >> 4);
  uint32_t rawT = (((uint32_t)b[3] & 0x0F) << 16) | ((uint32_t)b[4] << 8) | b[5];
  rh = rawRh * 100.0 / 1048576.0;                    // 1048576 = 2 to the power 20
  airC = rawT * 200.0 / 1048576.0 - 50.0;
  return true;
}

// BH1750: power on (0x01), then measure continuously at high resolution (0x10).
bool startLight() {
  Wire1.beginTransmission(LIGHT_ADDR);
  Wire1.write(0x01);
  if (Wire1.endTransmission() != 0) return false;
  Wire1.beginTransmission(LIGHT_ADDR);
  Wire1.write(0x10);
  return Wire1.endTransmission() == 0;
}

// BH1750: read 2 bytes; lux = raw / 1.2 (from the datasheet).
bool readLight(float &lux) {
  if (Wire1.requestFrom(LIGHT_ADDR, (uint8_t)2) != 2) return false;
  uint16_t raw = ((uint16_t)Wire1.read() << 8) | Wire1.read();
  lux = raw / 1.2;
  return true;
}

void setup() {
  Serial.begin(115200);
  delay(1500);
  Wire1.begin();
  trainer.begin(Wire1);
  scanBus();
  if (present(AIR_ADDR)) {                           // AHT20: one-time setup command from its datasheet
    Wire1.beginTransmission(AIR_ADDR);
    Wire1.write(0xBE); Wire1.write(0x08); Wire1.write(0x00);
    Wire1.endTransmission();
    delay(10);
  }
  if (present(LIGHT_ADDR)) startLight();
  delay(200);
  Serial.println("my_air_C,my_RH,my_lux,trainer_air_C");
}

void loop() {
  float airC, rh, lux;
  if (readAir(airC, rh)) { Serial.print(airC, 1); Serial.print(","); Serial.print(rh, 1); }
  else Serial.print("no AIR pod,-");
  Serial.print(",");
  if (readLight(lux)) Serial.print(lux, 0); else Serial.print("no LIGHT pod");
  Serial.print(",");
  if (trainer.update() && trainer.hasAir()) Serial.println(trainer.airTemp(), 1);
  else Serial.println("-");
  delay(2000);
}
'''

CODE["4.12"] = r'''// Lesson 4.12 Add a new sensor yourself: a capacitive soil moisture sensor (v1.2) on the UNO's A0 pin.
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
'''


LABS = {
    "4.2": {
        "hook": "Every smart farm machine runs a program someone wrote. Today you write and upload your first one: a light that blinks and a message to your computer.",
        "goal": "Upload a program to the UNO R4 WiFi, blink its LED, print to the Serial Monitor, and change the code to make it your own.",
        "need": ["UNO R4 WiFi and its USB-C cable", "A Chromebook or laptop with the Arduino editor (Cloud Editor or IDE)", "This page (the code is below)"],
        "safety": ["Hold the UNO by its edges; do not touch the pins while it is plugged in.", "Keep drinks away from the computer and board."],
        "intro": ["A program is a list of instructions. Arduino programs have two parts: setup() runs once when the board starts, loop() runs again and again forever.",
                  "Each line ends with a semicolon ;. Text after // is a comment for humans; the board ignores it. delay(1000) waits 1000 milliseconds, which is 1 second."],
        "steps": [
            _upload_step("4.2", "The small LED on the UNO blinks once a second and the Serial Monitor prints LED on, LED off."),
            {"title": "Read the code", "why": "You must understand code before you change it.",
             "do": ["Find setup() and loop(). Which lines run once and which run forever?", "Find the two delay lines. What would delay(250) do?"],
             "see": "You can explain each line to a partner.", "fix": [], "check": "Every line labelled once or forever on your sheet."},
            {"title": "Make it yours", "why": "Changing code is how you learn what each part does.",
             "do": ["Put your team name in the Hello message.", "Change both delays to 250 and upload again. Then try 2000.",
                    "Add a line Serial.println(\"Ready to farm!\"); inside setup()."],
             "see": "The blink speeds up at 250 and slows at 2000; your new message appears once at the start.", "fix": ["Red error: check every line ends with ; and every \" has a partner."],
             "check": "Your changed program runs."},
        ],
        "table": ["Change I made", "What I predicted", "What happened"],
        "rows": ["Team name", "delay(250)", "delay(2000)", "New message in setup()"],
        "questions": ["What is the difference between setup() and loop()?", "Why do we need delay() in this program?", "What does // do in a line of code?"],
        "challenge": "Make the LED blink SOS in Morse code: three short, three long, three short.",
        "exit": "Write the two parts every Arduino program has and what each does.",
        "words": {"Upload": "Send your program from the computer to the board.", "Serial Monitor": "A window that shows messages the board prints.",
                  "setup()": "Runs once at the start.", "loop()": "Runs again and again forever."},
        "ffa": ["CDE practice: ATMS emerging technology (programming).", "Career Ready Practices: CRP.11, CRP.06."],
    },
    "4.3": {
        "hook": "A farm controller is only as good as the data it reads. Your UNO can read every sensor on the Trainer through one small cable. Let's prove it.",
        "goal": "Use the AgriSenseStudent library to read every Trainer sensor and print them, then check them against the website.",
        "need": ["UNO R4 WiFi, USB-C cable and Qwiic cable", "Trainer Board running, probe in soil, AIR and LIGHT pods plugged in", "The website (Our tray)"],
        "safety": ["Plug the Qwiic cable into STUDENT QWIIC on the Controller panel only, not the Coding panel."],
        "intro": ["A library is code someone already wrote that you can use. AgriSenseStudent gives you an object called trainer with simple commands: "
                  "trainer.update() fetches fresh readings; trainer.moisture(), trainer.ec(), trainer.airTemp() and the others give each number.",
                  "Always check the data is real before you use it: trainer.probeOk() is false if the probe is not answering, hasAir() and hasLight() say if the pods are there."],
        "steps": [
            _upload_step("4.3", "A header line, then a new line every 2 seconds with moisture, soil temperature, EC, pH, air, humidity, light and pressure."),
            {"title": "Check against the website", "why": "Two sources agreeing is how you trust data.",
             "do": ["Open Our tray on the website. Compare moisture, EC and pH with your Serial Monitor."], "see": "Within about 1 % moisture of the website.", "fix": [],
             "check": "Three values compared in the table."},
            {"title": "Test the checks", "why": "Good code handles missing data.",
             "do": ["Unplug the LIGHT pod (ask your teacher; power off the Trainer first). What does your program print?", "Plug it back and power on."],
             "see": "It prints 'no LIGHT pod' instead of a wrong number.", "fix": [], "check": "What happened is written."},
        ],
        "table": ["Reading", "Serial Monitor", "Website", "Agree?"],
        "rows": ["Moisture %", "EC µS/cm", "pH", "Air °C", "Light lux"],
        "questions": ["What does trainer.update() do, and why do we check if it returned false?", "Why is it important to check probeOk() before using moisture?",
                      "What is a library, and why use one?"],
        "challenge": "Print the readings as a neat table with labels, for example 'Moisture: 23.4 %'.",
        "exit": "Write the line of code that prints soil moisture with one decimal place.",
        "words": {"Library": "Ready-made code you can use in your program.", "Object": "A thing in code with its own commands, like trainer.",
                  "Function call": "Using a command, such as trainer.moisture()."},
        "ffa": ["CDE practice: ATMS emerging technology (data and sensors).", "Career Ready Practices: CRP.11, CRP.07."],
    },
    "4.4": {
        "hook": "Farmers make the same decision every day: is the soil dry, OK or too wet? Teach your UNO to make it, show it on the LED bar and sound the alarm when it is dry.",
        "goal": "Use if, else if and else to classify moisture, drive the LED bar as a gauge and beep when the soil is dry.",
        "need": ["UNO R4 WiFi with Qwiic to STUDENT QWIIC", "Trainer running with probe in soil", "Your tray's refill point and field capacity (Our tray advisor)"],
        "safety": [],
        "intro": ["if (condition) { ... } runs the code inside only when the condition is true. else if checks the next condition; else catches everything left. "
                  "Comparisons: < less than, > more than, <= less or equal, == equal (two equals signs).",
                  "Constants (const float REFILL_POINT = 20.5;) are numbers you set once at the top so they are easy to change."],
        "steps": [
            {"title": "Set your numbers", "why": "Every tray has its own refill point.",
             "do": ["Read your tray's refill point and field capacity on Our tray.", "Change REFILL_POINT and FIELD_CAPACITY at the top of the code."],
             "see": "Two numbers changed in the code.", "fix": [], "check": "Your numbers are in the code."},
            _upload_step("4.4", "The LED bar shows moisture (24 % = 5 segments) and the Serial Monitor says DRY, OK or WET every 3 seconds."),
            {"title": "Test every branch", "why": "Untested branches hide bugs.",
             "do": ["Lift the probe out of the soil (or set REFILL_POINT above today's moisture): you should hear the beep and see DRY.",
                    "Push it back in: OK.", "Set FIELD_CAPACITY below today's moisture: WET."],
             "see": "All three messages appear when their condition is true.", "fix": [], "check": "All three branches seen."},
        ],
        "table": ["Test", "Moisture", "Message", "LED bar segments"],
        "rows": ["Probe in soil", "Probe lifted out", "FIELD_CAPACITY lowered"],
        "questions": ["Why is else if checked only when the first if is false?", "What would happen if you used = instead of == in a condition?",
                      "Why put REFILL_POINT at the top as a constant?"],
        "challenge": "Add a fourth message: 'VERY DRY: below wilting point' when moisture is below 12 %, with a longer beep.",
        "exit": "Write an if statement that prints 'Water now' when m is below 20.",
        "words": {"Condition": "A test that is true or false.", "Branch": "One path of an if/else.", "Constant": "A value that does not change while the program runs."},
        "ffa": ["CDE practice: ATMS (control logic).", "Career Ready Practices: CRP.08, CRP.11."],
    },
    "4.5": {
        "hook": "Sensor readings jump around a little. A farm controller that watered every time a reading dipped would waste water. Smooth the data with an average.",
        "goal": "Store the last 10 readings in an array, use a for loop to work out the average, lowest and highest, and see how smoothing helps.",
        "need": ["UNO R4 WiFi with Qwiic to STUDENT QWIIC", "Trainer running with probe in soil"],
        "safety": [],
        "intro": ["An array holds many values under one name: readings[0] to readings[9]. A for loop repeats code a set number of times: for (int i = 0; i < count; i++) visits every slot.",
                  "A moving average keeps only the latest 10 readings: each new reading replaces the oldest. The % (modulo) operator wraps the position back to 0 after 9."],
        "steps": [
            _upload_step("4.5", "Four numbers per line: now, average, lowest, highest. The average changes more slowly than 'now'."),
            {"title": "Make noise", "why": "Smoothing only matters when data is noisy.",
             "do": ["Gently wiggle the probe for 10 seconds, then leave it still.", "Watch 'now' and 'average'."],
             "see": "'Now' jumps; the average moves less.", "fix": [], "check": "A sentence comparing the two."},
            {"title": "Change N", "why": "Engineers tune how much to smooth.",
             "do": ["Change N to 3, upload and wiggle again. Then try 20."], "see": "N = 3 follows quickly but is noisy; N = 20 is smooth but slow.", "fix": [],
             "check": "Both results written."},
        ],
        "table": ["N", "How fast the average follows", "How smooth"],
        "rows": ["3", "10", "20"],
        "questions": ["What does readings[next] = trainer.moisture(); do?", "Why does next = (next + 1) % N; never go past 9 when N is 10?",
                      "What is the trade-off when choosing N?"],
        "challenge": "Only print DRY when the average (not 'now') is below the refill point. Why is that better?",
        "exit": "Write a for loop that adds up 10 numbers in an array called readings.",
        "words": {"Array": "A list of values under one name.", "for loop": "Code that repeats a set number of times.", "Moving average": "The average of the latest few readings."},
        "ffa": ["CDE practice: ATMS emerging technology (data handling).", "Career Ready Practices: CRP.08, CRP.11."],
    },
    "4.6": {
        "hook": "Greenhouse growers watch VPD, not just temperature. Write a function that turns air temperature and humidity into VPD and tells you if the air is good for plants.",
        "goal": "Write and use functions that calculate VPD and judge it, using the AIR pod's live readings.",
        "need": ["UNO R4 WiFi with Qwiic to STUDENT QWIIC", "Trainer with the AIR pod plugged in", "Your VPD results from lesson 3.1 (if done)"],
        "safety": [],
        "intro": ["A function is a named block of code with inputs and an output: float vpd(float tempC, float humidity) takes two numbers and returns one. "
                  "Writing it once means you can use it anywhere, and fix it in one place.",
                  "VPD = SVP × (1 - RH ÷ 100), where SVP = 0.6108 × e^(17.27 × T ÷ (T + 237.3)) kPa. Good greenhouse air is about 0.8 to 1.2 kPa."],
        "steps": [
            _upload_step("4.6", "A line every 3 seconds with air temperature, humidity, VPD and a judgement such as 'good for plants'."),
            {"title": "Check by hand", "why": "Testing a function against a hand calculation catches mistakes.",
             "do": ["Take one line's temperature and humidity and work out VPD with a calculator (lesson 3.1 method).", "Compare with the program's VPD."],
             "see": "Your hand answer matches within 0.02 kPa.", "fix": [], "check": "Hand and program values in the table."},
            {"title": "Change the air", "why": "Live data shows the function working.",
             "do": ["Breathe on the AIR pod gently 3 times. Watch VPD and the judgement change.", "Cup it in your hands for 1 minute and watch again."],
             "see": "Breath makes VPD drop (too damp); warm hands make it rise.", "fix": [], "check": "Two changes recorded."},
        ],
        "table": ["Air °C", "Humidity %", "VPD by hand (kPa)", "VPD from program (kPa)", "Judgement"],
        "rows": ["Room", "After breath", "After hands"],
        "questions": ["What are the inputs and the output of the vpd() function?", "Why is a function better than writing the formula three times?",
                      "What would a greenhouse controller do when VPD is too low?"],
        "challenge": "Write a second function dewPoint(tempC, humidity) and print it too (look up the formula).",
        "exit": "Write the first line (the signature) of a function that takes a temperature and returns a float.",
        "words": {"Function": "A named block of code with inputs and an output.", "Return": "The answer a function gives back.", "Parameter": "An input to a function."},
        "ffa": ["CDE practice: Floriculture or Nursery/Landscape (greenhouse climate) and ATMS.", "Career Ready Practices: CRP.02, CRP.11."],
    },
    "4.7": {
        "hook": "Researchers and farmers both need a record. Turn your UNO into a data logger that writes a spreadsheet-ready line every 10 seconds, then graph it.",
        "goal": "Log sensor data as CSV, copy it into a spreadsheet and make a graph.",
        "need": ["UNO R4 WiFi with Qwiic to STUDENT QWIIC", "Trainer running", "A spreadsheet (Google Sheets or Excel)"],
        "safety": [],
        "intro": ["CSV means comma-separated values: one line per reading, commas between the columns, and a header line with the column names. Every spreadsheet can open it.",
                  "millis() counts milliseconds since the board started; dividing by 1000 gives seconds. unsigned long is a type that can hold very big counts."],
        "steps": [
            _upload_step("4.7", "A header line, then a line every 10 seconds such as 30,23.4,21.0,310,6.8,22.5,45,350."),
            {"title": "Collect data", "why": "A graph needs enough points.",
             "do": ["Let it run for 5 minutes. During that time, water the tray lightly (with your teacher) or breathe on the AIR pod."],
             "see": "About 30 lines.", "fix": [], "check": "At least 30 lines logged."},
            {"title": "Copy into a spreadsheet", "why": "Spreadsheets turn data into graphs.",
             "do": ["In the Serial Monitor, turn timestamps off if they are on, then select all the lines and copy (Ctrl + C).",
                    "Paste into cell A1 of a new spreadsheet. If it all lands in one column, use Data > Split text to columns (comma).",
                    "Select the seconds and moisture columns and insert a line chart."],
             "see": "A chart of moisture over time.", "fix": ["Numbers pasted as text: use Split text to columns, separator comma."], "check": "A chart in your spreadsheet."},
        ],
        "table": ["Time (s)", "Moisture %", "Event (watered, breathed…)"],
        "rows": ["0", "60", "120", "180", "240", "300"],
        "questions": ["Why does the first line contain names, not numbers?", "Why use a comma between values?", "What could you study with a week of logged data?"],
        "challenge": "Log only when moisture changes by more than 0.5 % since the last line. How many lines does that save?",
        "exit": "Write the CSV header you would use for time, moisture and pH.",
        "words": {"CSV": "Comma-separated values, a simple spreadsheet format.", "Header": "The first line with column names.", "millis()": "Milliseconds since the board started."},
        "ffa": ["Research SAE: log data for an experiment and record it in AET.", "CDE practice: Agronomy (data).", "Career Ready Practices: CRP.07, CRP.11."],
    },
    "4.9": {
        "hook": "An automatic watering program must never flood the field or run the pump dry, even if the code has a bug. Write one that asks, waits and checks, and let the Trainer keep it safe.",
        "goal": "Write a state machine that asks for water when dry, waits for it to soak in, then checks the result, handling every answer the Trainer can give.",
        "need": ["UNO R4 WiFi with Qwiic to STUDENT QWIIC", "Trainer with the water station connected and the tank filled", "Your teacher, to unlock the controls"],
        "safety": ["The Trainer decides every run: OK only if your teacher unlocked the controls, the tank is OK, the pump has rested and the soil is below 40 %.",
                   "Keep water away from the boards."],
        "intro": ["A state machine remembers what it is doing. Our program has two states: WATCHING (check the soil) and SOAKING (wait 5 minutes after watering). "
                  "A switch (state) { case ...: } block runs different code for each state.",
                  "askForWater(seconds) returns a code: AS_OK means the pump runs; AS_TOO_SOON means wait trainer.waitSeconds(); anything else is a REFUSED reason "
                  "(locked, tank low, offline, too long). reason(code) gives the words. The program never waters without a probe reading."],
        "steps": [
            {"title": "Set your numbers", "why": "Use your tray's refill point.", "do": ["Change REFILL_POINT to your tray's refill point. Keep RUN_SECONDS at 10."],
             "see": "Your number in the code.", "fix": [], "check": "Numbers set."},
            _upload_step("4.9", "Watching. Moisture … every 3 seconds; when dry it asks and prints the Trainer's answer."),
            {"title": "Locked, then unlocked", "why": "The safety system must win over the code.",
             "do": ["With controls locked, make it ask (set REFILL_POINT above today's moisture). Read the answer.",
                    "Your teacher unlocks the controls. Read the next answer and watch the state change to SOAKING."],
             "see": "Locked: REFUSED: your teacher has not unlocked the controls. Unlocked: OK, the pump runs 10 s, State: SOAKING.", "fix": [],
             "check": "Both answers written."},
            {"title": "Check the result", "why": "Closed loop: measure after acting.",
             "do": ["Wait for the 'After soaking' line. Write the moisture before and after."], "see": "Moisture rose by a few percent.", "fix": ["It did not rise: pour was too far from the probe or the soil is very dry; check the soil cup."],
             "check": "Before and after values written."},
        ],
        "table": ["Event", "Trainer's answer", "State after", "Moisture"],
        "rows": ["Ask while locked", "Ask after unlock", "After soaking", "Ask again too soon"],
        "questions": ["Why does the program need a SOAKING state?", "Why should the code never water when probeOk() is false?",
                      "If your code had a bug that asked every second, what would protect the pump?"],
        "challenge": "Add a third state, ALARM, entered when the tank is LOW: beep every 10 seconds and do not ask for water until the tank is OK.",
        "exit": "Name the two states and what makes the program move between them.",
        "words": {"State machine": "A program that remembers what it is doing and changes state on events.", "switch/case": "Code that picks a block by a value.",
                  "Interlock": "A safety rule outside your code that stops unsafe actions."},
        "ffa": ["CDE practice: ATMS (control systems and safety).", "Research SAE idea: compare your code's water use with a timer.", "Career Ready Practices: CRP.08, CRP.03 (safety)."],
    },
    "4.13": {
        "hook": "Your final coding challenge: build a Farm Monitor a grower would actually want on the wall, then present it like an engineer.",
        "goal": "Start from the Farm Monitor code, add at least two features of your own, test them and present your design.",
        "need": ["UNO R4 WiFi with Qwiic to STUDENT QWIIC", "Trainer running with pods and water station", "Your code from 4.3 to 4.9"],
        "safety": ["Any watering feature must use askForWater (never anything else) and the 4.9 soaking wait."],
        "intro": ["The starting code shows a face on the LED grid, moisture on the LED bar, beeps when the tank is low and logs CSV. "
                  "Good projects pick a real user (a greenhouse worker, a gardener), add features they need, and test each one."],
        "steps": [
            _upload_step("4.13", "A happy or sad face, the LED bar following moisture, and a CSV line every 5 seconds."),
            {"title": "Choose your features", "why": "Engineers design for a user.",
             "do": ["Pick at least two: VPD alarm (4.6), smoothed moisture (4.5), safe watering (4.9), very-dry warning (4.4), light check (lights on at night?), your own idea.",
                    "Write who it is for and why each feature helps them."],
             "see": "Two features and a user written down.", "fix": [], "check": "Design written."},
            {"title": "Build and test", "why": "Add one feature at a time so bugs are easy to find.",
             "do": ["Add the first feature, upload, test it. Then the second.", "Write a test for each: what you did and what should happen."],
             "see": "Each feature passes its test.", "fix": ["Something broke: undo your last change and add it again in smaller steps."], "check": "Two tested features."},
            {"title": "Present", "why": "Explaining your design is part of engineering.",
             "do": ["Two minutes: the user, the features, one test result, one thing you would add next."], "see": "Presented to the class.", "fix": [], "check": "Presented."},
        ],
        "table": ["Feature", "Test", "Expected", "Result"],
        "rows": ["Feature 1", "Feature 2", "Feature 3 (optional)"],
        "questions": ["Who is your Farm Monitor for, and what problem does it solve?", "Which feature was hardest to get right, and how did you fix it?",
                      "What would you add with one more week?"],
        "challenge": "Send your monitor's CSV to a spreadsheet for a full day and present a chart with your design.",
        "exit": "Describe one bug you fixed and how you found it.",
        "words": {"Feature": "Something the program does for the user.", "Test case": "A check of what should happen for a given input.", "Iteration": "Improving a design step by step."},
        "ffa": ["Research SAE (invention): your Farm Monitor; record hours in AET.", "CDE practice: ATMS emerging technology.", "Career Ready Practices: CRP.06, CRP.04, CRP.12."],
    },
    "4.10": {
        "hook": "Farmers lose crops when a water tank runs dry overnight. Can you measure how much water is left without putting anything in the water?",
        "goal": "Wire an ultrasonic sensor to the UNO, measure distance by echo, correct for air temperature, and turn it into a tank water level.",
        "need": ["UNO R4 WiFi with Qwiic to STUDENT QWIIC (for the air temperature)", "HC-SR04 ultrasonic sensor (add-on part) and 4 female-to-male jumper wires",
                 "A ruler or tape measure", "The water station tank, or a bucket or tall container with water", "Tape or a strip of card to hold the sensor face down"],
        "safety": ["Wire the sensor with the UNO unplugged from USB.", "Keep the sensor and the UNO dry: mount the sensor above the water and wipe up spills straight away.",
                   "Plug the jumper wires into the UNO's own header sockets only, not into the Trainer."],
        "intro": ["The HC-SR04 is a speaker and a microphone. The UNO asks it to send a short burst of 40 kHz sound. The sound bounces off the water surface, and the sensor holds its Echo pin HIGH until the echo returns.",
                  "The UNO times that pulse in microseconds. Sound goes down AND back, so the distance is half of time × speed. Sound travels faster in warm air, so the code uses the AIR pod's temperature."],
        "parts": [("HC-SR04", "On the tank, face down", "Sends sound and hears the echo", "4 jumper wires to the UNO"),
                  ("Vcc and Gnd pins", "Sensor", "5 V power for the sensor", "UNO 5V and GND"),
                  ("Trig pin", "Sensor", "A 10 µs pulse starts one measurement", "UNO D7"),
                  ("Echo pin", "Sensor", "HIGH for as long as the sound is travelling", "UNO D8"),
                  ("Qwiic cable", "UNO to STUDENT QWIIC", "Brings the air temperature from the Trainer", "Controller panel")],
        "steps": [
            {"title": "Wire the sensor", "why": "Four wires: power, ground, start and answer.",
             "do": ["UNO unplugged. Connect HC-SR04 Vcc to UNO 5V, Gnd to UNO GND, Trig to D7 and Echo to D8.",
                    "Plug the Qwiic cable from the UNO into STUDENT QWIIC on the Trainer's Controller panel."],
             "see": "Four wires from the sensor to the UNO's header sockets, each in the right socket.",
             "fix": ["Not sure which is which: the pin names are printed on the sensor's front, under the two round cans."],
             "check": "Your partner checks all four wires against the list."},
            {"title": "Upload the code", "why": "Every program goes through the same five steps: connect, choose the board, paste, upload, watch.",
             "do": UPLOAD + ["Or open it ready-made: File > Examples > AgriSenseStudent > Lesson4_10."],
             "code": CODE["4.10"], "see": "A header line, then a line every second such as 21.4,344.3,19.8,10.2.",
             "fix": ["'No echo': point the sensor straight down at a flat surface at least 2 cm away.",
                     "Distance stuck at 0 or jumping wildly: Trig and Echo are swapped, or a jumper is loose.",
                     "air_C stays 20.0: the AIR pod or the Qwiic cable is not connected; the code then assumes 20 °C."],
             "check": "Distance lines appear in the Serial Monitor."},
            {"title": "Check against a ruler", "why": "Never trust a sensor you have not checked.",
             "do": ["Hold the sensor face down over a table. Measure the real distance with a ruler at 10, 20 and 30 cm and write the sensor's distance each time.",
                    "Work out the error: sensor − ruler."],
             "see": "The sensor is within about 1 cm of the ruler at each height.",
             "fix": ["Always about 1 cm out: measure from the front of the round cans, not the back of the board."],
             "check": "Three ruler and sensor pairs in the table."},
            {"title": "Measure the tank", "why": "Distance becomes level once you know the tank depth.",
             "do": ["Measure D: from the sensor's face to the tank floor. Put it in TANK_DEPTH_CM and upload again.",
                    "Mount the sensor face down over the water. Write the level, then take out 1 litre (or a cup) of water and read again.",
                    "Pour it back and watch the level rise."],
             "see": "The level drops when you remove water and returns when you pour it back. The UNO's small LED lights below 5 cm.",
             "fix": ["Level jumps around: the tank opening is narrow and the sound bounces off the walls; use a wider container or raise the sensor."],
             "check": "Level before, after removing water, and after refilling."},
            {"title": "Test the temperature effect", "why": "Good engineers know what changes their readings.",
             "do": ["Use the formula to work out the distance for the same echo time at 5 °C and at 35 °C (a cold morning and a hot afternoon).",
                    "Breathe on or cup the AIR pod to warm it, and watch air_C and the speed change."],
             "see": "At 30 cm, the 30-degree swing changes the distance by about 1.6 cm without correction.",
             "fix": [], "check": "Two distances worked out and the difference explained."},
        ],
        "table": ["Test", "Ruler or expected", "Sensor reading", "Difference"],
        "rows": ["Ruler 10 cm", "Ruler 20 cm", "Ruler 30 cm", "Tank level (start)", "After removing water", "After refilling"],
        "questions": ["Why does the code divide by 2?", "Why is it better to measure a tank level without touching the water?",
                      "How would a farmer use this sensor with a rule or an alert on the website?"],
        "challenge": "Turn the level into litres: measure the tank's inside length and width, and print litres = length × width × level ÷ 1000 (all in cm).",
        "exit": "Write the two formulas that turn an echo time into a water level.",
        "words": {"Ultrasonic": "Sound above 20 kHz, too high for people to hear.", "Echo": "Sound that bounces back from a surface.",
                  "pulseIn()": "An Arduino command that times how long a pin stays HIGH, in microseconds.",
                  "Resolution": "The smallest change a sensor can show."},
        "ffa": ["CDE practice: ATMS (electrical and electronic systems, water management).", "Research SAE idea: log tank use over a week and predict refill days.",
                "Career Ready Practices: CRP.04, CRP.08."],
    },
}

GUIDES = {
    "4.2": {"big_idea": "A program is instructions in order; setup runs once and loop forever, and changing code safely is how students learn it.",
            "before": ["Install the Arduino IDE or set up the Cloud Editor and the UNO R4 board package on every computer.", "Test one UNO upload yourself."],
            "plan": [(10, "Hook and setup/loop explanation."), (15, "Upload the blink program."), (10, "Read the code."), (10, "Make it yours.")],
            "expect": ["Most first uploads fail on the port choice or a charge-only cable."],
            "answers": ["setup() runs once at the start; loop() repeats forever.", "Without delay the LED would switch too fast to see and the monitor would flood.",
                        "It marks a comment; the board ignores the rest of the line."],
            "trouble": [("Board not listed", "Install Arduino UNO R4 Boards in Boards Manager."), ("Upload fails", "Double-press the UNO's reset button and upload again.")],
            "assess": ["Program uploaded and changed.", "Can explain setup and loop."], "support": "Pair students; one types, one reads the code aloud.",
            "stretch": "Morse code SOS challenge.", "backup": "No boards yet: use the Arduino Cloud simulator or Wokwi with an UNO."},
    "4.3": {"big_idea": "Libraries give simple commands to read real sensors; good code checks that data is real before using it.",
            "before": ["Add AgriSenseStudent.zip to each computer (Sketch > Include Library > Add .ZIP Library).", "Trainer running trainer_studio, online, probe in soil."],
            "plan": [(15, "Upload and read all sensors."), (15, "Check against the website."), (15, "Test the checks.")],
            "expect": ["Serial values match Our tray within about 1 % moisture and 0.1 pH."],
            "answers": ["It fetches a fresh snapshot from the Trainer; false means no answer, so the old numbers should not be trusted.",
                        "If the probe is not answering, moisture is not a real reading and decisions would be wrong.",
                        "Ready-made code that hides the details, so students use simple commands and avoid mistakes."],
            "trouble": [("No answer from the Trainer", "Cable in the Coding Qwiic socket, or the Trainer is not running trainer_studio.")],
            "assess": ["All readings printed and checked."], "support": "Give a half-filled comparison table.", "stretch": "Neat labelled output.",
            "backup": "Trainer offline: students read the code and predict output; run when it is back."},
    "4.4": {"big_idea": "if/else turns readings into decisions, and every branch must be tested.",
            "before": ["Have each team's refill point and field capacity from Our tray."],
            "plan": [(10, "Conditions explained."), (10, "Set numbers and upload."), (20, "Test every branch."), (5, "Exit ticket.")],
            "expect": ["LED bar segments = moisture ÷ 5 rounded."],
            "answers": ["else if is part of the same chain; once a branch runs the rest are skipped.", "= sets a value; the condition would always be true (or change m), a common bug.",
                        "Easy to find and change in one place for a different tray."],
            "trouble": [("LED bar does nothing", "Trainer offline or not running trainer_studio.")],
            "assess": ["All three branches demonstrated."], "support": "Provide a flowchart of the if/else chain.", "stretch": "Very-dry branch.",
            "backup": "Use fixed test numbers in place of trainer.moisture() to test branches."},
    "4.5": {"big_idea": "Arrays and loops let a program remember and summarise readings; smoothing trades speed for stability.",
            "before": ["Nothing extra; probe in soil."],
            "plan": [(10, "Arrays, loops, moving average."), (10, "Upload."), (15, "Make noise, change N."), (10, "Questions.")],
            "expect": ["Average lags 'now' by several readings at N = 10."],
            "answers": ["It stores the newest reading in the current slot of the array.", "% N gives the remainder after dividing by N, so 10 becomes 0.",
                        "Small N reacts fast but is noisy; large N is smooth but slow to show real change."],
            "trouble": [("Average wrong at the start", "It averages only 'count' readings until the array is full; that is correct.")],
            "assess": ["N comparison recorded.", "Explains modulo."], "support": "Draw the array as 10 boxes on the board.", "stretch": "Decide on the average.",
            "backup": "Use a list of numbers on paper to trace the loop."},
    "4.6": {"big_idea": "Functions package a calculation so it can be reused and tested.",
            "before": ["AIR pod plugged into the Coding panel Qwiic socket."],
            "plan": [(10, "Functions and VPD."), (10, "Upload."), (15, "Check by hand."), (10, "Change the air.")],
            "expect": ["VPD 0.8 to 1.6 kPa in a typical classroom; breath drops it."],
            "answers": ["Inputs: temperature and humidity; output: VPD in kPa.", "One place to fix and test; less copying, fewer mistakes.",
                        "Raise temperature or lower humidity: heat, vent or dehumidify."],
            "trouble": [("No AIR pod reading", "Re-seat the Qwiic plug with the Trainer powered off.")],
            "assess": ["Hand check matches.", "Explains inputs and output."], "support": "Give a worked VPD example.", "stretch": "Dew point function.",
            "backup": "Hard-code a temperature and humidity to test the function."},
    "4.7": {"big_idea": "A logger turns readings into a dataset; CSV moves data into any spreadsheet.",
            "before": ["Check students can paste into Google Sheets or Excel."],
            "plan": [(10, "CSV and millis()."), (15, "Upload and collect."), (15, "Spreadsheet and chart."), (5, "Questions.")],
            "expect": ["About 30 lines in 5 minutes."],
            "answers": ["It names the columns so the spreadsheet and readers know what each number is.", "Commas separate the columns; spreadsheets split on them.",
                        "Drying rates, watering effects, day and night temperature patterns."],
            "trouble": [("Pasted into one column", "Data > Split text to columns, comma.")],
            "assess": ["Chart made from their own log."], "support": "Model the copy-paste on the projector.", "stretch": "Log on change only.",
            "backup": "Use the website Data download as the dataset instead."},
    "4.9": {"big_idea": "Safe automation asks, waits and checks; the Trainer's interlocks protect the pump even when student code is wrong.",
            "before": ["Fill the tank; float lifted = OK.", "Keep controls locked at the start; unlock during step 3."],
            "plan": [(10, "State machines."), (10, "Upload."), (15, "Locked then unlocked."), (10, "Check the result.")],
            "expect": ["Locked: REFUSED. Unlocked and dry: OK, 10 s run, SOAKING for 5 minutes."],
            "answers": ["Water takes minutes to reach the probe; without waiting it would ask again and over-water.",
                        "Without a probe reading it cannot know the soil is dry; watering blind could flood.",
                        "The Trainer's rules: 20 s maximum per ask, 60 s rest, tank check, teacher's unlock and its own 30 s pump limit."],
            "trouble": [("Always REFUSED: offline", "Trainer has no Wi-Fi; check its screen.")],
            "assess": ["Both answers recorded.", "Before and after moisture."], "support": "Draw the two states and arrows on the board.", "stretch": "ALARM state.",
            "backup": "Without the water station, test the locked and too-soon answers only."},
    "4.13": {"big_idea": "Engineering is designing for a user, building one feature at a time and testing each.",
            "before": ["Print a simple design sheet: user, features, tests.", "Allow two class periods."],
            "plan": [(10, "Upload the starter."), (15, "Choose features."), (40, "Build and test."), (25, "Present.")],
            "expect": ["Most teams add VPD or smoothed moisture first."],
            "answers": ["Answers vary; should name a real user and problem.", "Answers vary; look for a systematic fix (undo, smaller steps).", "Answers vary."],
            "trouble": [("Code stops compiling after many changes", "Go back to the last version that worked and add one change at a time.")],
            "assess": ["Two working, tested features.", "Clear presentation with a test result."], "support": "Offer a menu of features with hints.", "stretch": "A full-day log and chart.",
            "backup": "If hardware fails, present the design and code walkthrough."},
    "4.10": {"big_idea": "Distance by echo is time × speed ÷ 2; sound speed changes with temperature, and a level is the tank depth minus that distance.",
            "before": ["One HC-SR04 and 4 female-to-male jumper wires per team (about $3 to $4 each; add-on, not in the base kit).",
                       "Fill the tank or a bucket. Wide containers work best: the sound spreads out about 15°.", "Have rulers ready."],
            "plan": [(5, "Hook: a tank that runs dry at night."), (10, "Wire the sensor."), (10, "Upload."), (10, "Ruler check."), (10, "Tank and temperature.")],
            "expect": ["Distances within about 1 cm of the ruler from 5 to 50 cm.", "A 30 °C change shifts a 30 cm reading by about 1.6 cm (about 0.18 % per °C)."],
            "answers": ["The sound travels to the water and back, so time × speed is twice the distance.",
                        "Nothing to rust, foul or leak, and the sensor never touches the water a crop or animal will drink.",
                        "Send the level to a custom feed (5.3) and add a rule or alert when it drops below a refill level."],
            "trouble": [("No echo", "Sensor not facing straight down, closer than 2 cm, or Echo and Trig swapped."),
                        ("Readings jump", "Narrow container: echoes off the walls. Use a bucket or raise the sensor."),
                        ("Upload works but nothing prints", "Serial Monitor at 115200 baud; press reset.")],
            "assess": ["Ruler check within 1 cm.", "Level falls and rises with the water.", "Explains the ÷ 2."],
            "support": "Give a printed wiring card with the four wires coloured.", "stretch": "Litres challenge, then post the level to the cloud with 5.3's code.",
            "backup": "No sensors yet: run the formulas on the example echo times and measure a hallway with a phone's measure app for comparison."},
}


LABS["4.11"] = {
    "hook": "Every sensor you have used so far, the Trainer read for you. A real engineer can talk to a sensor chip directly. Today your own code finds the chips on the wire and reads them.",
    "goal": "Run an I2C scan to find every chip on the Qwiic bus (0x23, 0x38, 0x42), then read the AIR and LIGHT pods directly with their datasheet commands and check them against the Trainer.",
    "need": ["UNO R4 WiFi and its USB-C cable", "A spare AIR pod (AHT20, Qwiic) and a spare LIGHT pod (BH1750, Qwiic): add-on parts, so the Trainer's own pods stay where they are",
             "2 extra Qwiic cables", "Trainer Board running trainer_studio, with its own AIR pod plugged in", "A phone torch"],
    "safety": ["Plug and unplug Qwiic cables only with the UNO unplugged from USB.", "Do not move the Trainer's own pods on the Coding panel.",
               "Qwiic plugs go only into the UNO, the spare pods and STUDENT QWIIC on the Controller panel."],
    "intro": ["I2C is two shared wires: SDA carries the data and SCL the clock. Every chip on the wire has its own address, like a house number. Qwiic cables chain chips together, so one plug reaches them all.",
              "An I2C scan knocks on every address from 1 to 126 and lists who answers. Then your code sends each chip the commands from its datasheet: the AHT20 measures when it gets 0xAC 0x33 0x00, and the BH1750 starts measuring light after 0x01 then 0x10.",
              "Addresses are written in hexadecimal (base 16): 0x38 is 56 and 0x23 is 35."],
    "parts": [("UNO Qwiic socket", "UNO R4 WiFi, next to the USB-C", "Starts the chain; your code talks on it as Wire1", "Qwiic cable to the spare AIR pod"),
              ("Spare AIR pod (AHT20)", "In the chain", "Air temperature and humidity", "Address 0x38"),
              ("Spare LIGHT pod (BH1750)", "In the chain", "Light level in lux", "Address 0x23"),
              ("STUDENT QWIIC", "Trainer, Controller panel", "The Trainer answers here", "Address 0x42"),
              ("Qwiic cables", "Between each pair", "4 wires: 3.3 V, GND, SDA, SCL", "Each pod has two sockets, in and out")],
    "steps": [
        {"title": "Chain the pods", "why": "One cable path reaches every chip, because they all share SDA and SCL.",
         "do": ["UNO unplugged. Qwiic cable from the UNO's Qwiic socket to the spare AIR pod.",
                "Second cable from the AIR pod's other socket to the spare LIGHT pod.",
                "Third cable from the LIGHT pod's other socket to STUDENT QWIIC on the Trainer's Controller panel."],
         "see": "UNO, AIR pod, LIGHT pod and Trainer joined in a line by three Qwiic cables.",
         "fix": ["A plug will not go in: turn it over; Qwiic plugs fit one way only and click."],
         "check": "Your partner follows the chain from the UNO to the Trainer."},
        {"title": "Scan the bus", "why": "Before you read a chip, prove it is there and learn its address.",
         "do": ["Plug the UNO's USB-C cable into your computer. Leave the Qwiic chain as you built it."] + UPLOAD[1:] + ["Or open it ready-made: File > Examples > AgriSenseStudent > Lesson4_11.", "Read the first lines in the Serial Monitor and write each address you see."],
         "code": CODE["4.11"], "see": "Scanning the Qwiic bus... found 0x23 LIGHT pod, found 0x38 AIR pod, found 0x42 the Trainer, 3 devices found.",
         "fix": ["0 devices found: the first cable is not in the UNO's Qwiic socket, or a plug is not clicked in.",
                 "Only 0x42: the pods are not in the chain; check both pod cables.",
                 "'AgriSenseStudent.h: No such file': add the library once with Sketch > Include Library > Add .ZIP Library > AgriSenseStudent.zip."],
         "check": "Three addresses written in the table, each with its chip."},
        {"title": "Read the pods yourself", "why": "Now your code, not the Trainer, turns the chips' bytes into degrees, % and lux.",
         "do": ["Watch the lines after the scan: my_air_C, my_RH, my_lux, trainer_air_C.", "Breathe gently on the spare AIR pod 3 times, then wait 20 s.",
                "Cover the spare LIGHT pod with your hand, then shine a phone torch on it."],
         "see": "Humidity jumps when you breathe and falls back; lux drops near 0 under your hand and rises to hundreds or thousands with the torch.",
         "fix": ["'no AIR pod' or 'no LIGHT pod': unplug the UNO, re-seat that pod's cables, plug in and press reset."],
         "check": "Before and after numbers for both pods in the table."},
        {"title": "Measure it, then compare: your pod against the Trainer", "why": "Two sensors in the same room should agree; if they do not, find out why.",
         "do": ["Put the spare AIR pod beside the Trainer's AIR pod and wait 2 minutes.", "Write my_air_C and trainer_air_C from five lines and work out the difference each time."],
         "see": "The two temperatures agree within about 1 °C (the AHT20 is accurate to about ±0.3 °C, but a pod near a warm board reads higher).",
         "fix": ["A big difference: one pod is in sun, on top of the warm Trainer or in your hand. Move them side by side and wait."],
         "check": "Five pairs and their differences in the table."},
        {"title": "Unplug it, and handle it", "why": "Good code notices a missing sensor instead of printing a wrong number.",
         "do": ["UNO unplugged. Take the LIGHT pod out of the chain and plug the AIR pod straight into STUDENT QWIIC.", "Plug the UNO in and watch the scan and the lines."],
         "see": "The scan shows only 0x38 and 0x42, and each line says 'no LIGHT pod' instead of a number.",
         "fix": [], "check": "The two scans (before and after) compared in one sentence."},
    ],
    "table": ["Test", "Expected", "What my code printed"],
    "rows": ["Address of the AIR pod", "Address of the LIGHT pod", "Address of the Trainer", "Humidity before and after breathing", "Lux covered and with the torch", "My air °C − Trainer air °C (average of 5)", "Scan with the LIGHT pod removed"],
    "questions": ["What would happen if two chips on the same bus had the same address?", "Why does the code check bit 7 of the AHT20's first byte?",
                  "Why is it better for the code to print 'no LIGHT pod' than to print 0?"],
    "challenge": "Show the lux on the UNO's LED grid as a bar, or add a second AHT20 with a different address (some boards have an address jumper) and read both.",
    "exit": "Write the three addresses your scan found and the chip at each one.",
    "words": {"I2C address": "The number a chip answers to on the shared I2C wires.", "Qwiic": "A plug-and-play cable for I2C: 3.3 V, GND, SDA and SCL in one small plug.",
              "Hexadecimal": "Base-16 numbers written with 0x in front: 0x38 is 56.", "Datasheet": "The maker's document that lists a chip's pins, address and commands."},
    "ffa": ["CDE practice: ATMS (electrical and electronic systems).", "Research SAE idea: add a third sensor pod to a greenhouse logger and compare readings across the bench.",
            "Career Ready Practices: CRP.04, CRP.08."],
}

LABS["4.12"] = {
    "hook": "Lesson 1.4 said 'this is how you add a new sensor to a controller'. Today you do the whole job yourself: a sensor that is not in the kit, from its pin labels to calibrated numbers.",
    "goal": "Add a capacitive soil moisture sensor to the UNO: read its pinout, wire it, write and upload the code, calibrate it in air and water, check it against the 7-in-1 probe, and make the code catch a loose wire.",
    "need": ["UNO R4 WiFi with Qwiic to STUDENT QWIIC (to compare with the 7-in-1 probe)", "Capacitive soil moisture sensor v1.2 with its 3-wire cable, or 3 female-to-male jumper wires (add-on part)",
             "A cup of water and a paper towel", "Your tray with the 7-in-1 probe in the soil", "A small cup of water for light watering (with your teacher)"],
    "safety": ["Wire the sensor with the UNO unplugged from USB.", "Push the sensor into soil or water only up to its max line: the parts above it must stay dry.",
               "Plug the wires into the UNO's own header sockets only, never into the Trainer's posts."],
    "intro": ["Adding any sensor means answering five questions: What does it measure? What power does it need? What kind of signal does it give (a voltage, a pulse or I2C)? Which pin does each wire go to? How do I turn its signal into real units?",
              "This sensor's pad and the soil make a capacitor. Wet soil stores more charge than dry soil, and the sensor turns that into a voltage on AOUT: wetter soil gives a LOWER voltage.",
              "analogRead(A0) turns 0 to 5 V into a number from 0 to 1023. Two known points, dry air (0 %) and water (100 %), turn that number into a moisture index with a straight line."],
    "parts": [("Capacitive soil moisture sensor v1.2", "In the soil, up to the max line", "Senses how wet the soil is, with no bare metal to corrode", "3 wires to the UNO"),
              ("GND pin", "Sensor", "Ground", "UNO GND"), ("VCC pin", "Sensor", "Power, 3.3 to 5 V", "UNO 5V"),
              ("AOUT pin", "Sensor", "Analog voltage: lower when wetter", "UNO A0"),
              ("Qwiic cable", "UNO to STUDENT QWIIC", "Brings the 7-in-1 probe's reading to compare", "Controller panel")],
    "steps": [
        {"title": "Read the pinout", "why": "Every new sensor starts with its label and datasheet, not with guessing.",
         "do": ["Find the three pin names printed on the sensor.", "Fill in a sensor card: measures ___, power ___ V, signal ___ (analog or digital), pins ___, range ___.",
                "Check your card against the part card on this page."],
         "see": "A filled sensor card: soil moisture, 3.3 to 5 V, analog voltage, GND/VCC/AOUT, about 1.2 to 2.5 V out.",
         "fix": ["Pin names worn off: the seller's page or the part card shows the order (GND, VCC, AOUT from the edge)."],
         "check": "Your teacher or partner checks the card."},
        {"title": "Wire it", "why": "Three wires: ground, power and signal.",
         "do": ["UNO unplugged. Sensor GND to UNO GND, VCC to UNO 5V, AOUT to UNO A0.", "Plug the Qwiic cable from the UNO into STUDENT QWIIC on the Trainer."],
         "see": "Three wires from the sensor to the UNO's header sockets, each in the right socket.",
         "fix": ["The cable's colours are not standard: follow the pin names on the board, not the colours."],
         "check": "Your partner checks all three wires against the card."},
        {"title": "Upload the code", "why": "Read the code first: find where it reads A0, averages, and turns raw numbers into %.",
         "do": UPLOAD + ["Or open it ready-made: File > Examples > AgriSenseStudent > Lesson4_12.", "Hold the sensor in the air and write the raw number."],
         "code": CODE["4.12"], "see": "A header line, then a line every 2 s such as 517,1.2,24.6.",
         "fix": ["'unsteady: check the AOUT wire': the AOUT wire is loose or in the wrong socket.",
                 "raw stays at 0 or 1023: AOUT is in GND or 5V by mistake; unplug and check.",
                 "'no probe': the Qwiic cable is not in STUDENT QWIIC, or the 7-in-1 probe is not answering."],
         "check": "Raw numbers appear in the Serial Monitor."},
        {"title": "Calibrate it", "why": "Every sensor is a little different; two known points make yours honest.",
         "do": ["Dry point: hold the sensor in the air for 20 s. Write the average raw number and put it in DRY_RAW.",
                "Wet point: stand it in the cup of water up to the max line for 20 s. Write the raw number and put it in WET_RAW.",
                "Dry it with the paper towel, upload again, and check: air should read about 0 % and water about 100 %."],
         "see": "After uploading, air reads 0 to 3 % and water reads 97 to 100 %.",
         "fix": ["Water reads more than DRY_RAW: the two numbers are swapped."],
         "check": "DRY_RAW and WET_RAW written in the table."},
        {"title": "Measure it, then compare: your sensor against the 7-in-1 probe", "why": "A new sensor earns trust only when it agrees with one you already trust.",
         "do": ["Push your sensor into the tray up to the max line, about 5 cm from the 7-in-1 probe. Wait 1 minute and write five pairs of readings.",
                "With your teacher, water the tray lightly between the two sensors. Watch both numbers for 3 minutes."],
         "see": "Both readings rise after watering. They are not the same number: yours is an index from 0 to 100 between air and water, the probe's is the soil's water content.",
         "fix": ["Yours does not change: the pad is not touching soil; firm the soil around it."],
         "check": "Five pairs before watering and the readings after, in the table."},
        {"title": "Break it, then make it safe", "why": "A loose wire in a field must give an alarm, not a fake moisture number.",
         "do": ["UNO plugged in. Pull the AOUT wire out of A0 (power and ground stay in) and watch the lines.", "Plug it back in."],
         "see": "With AOUT loose the readings jump about and the code prints 'unsteady: check the AOUT wire' instead of a %.",
         "fix": ["It still prints a %: raise the spread test by lowering MAX_SPREAD to 40 and try again."],
         "check": "What happened is written, with the rule your code used to catch it."},
    ],
    "table": ["Test", "Expected", "My reading"],
    "rows": ["Raw in dry air (DRY_RAW)", "Raw in water (WET_RAW)", "My % in air after calibrating", "My % in water after calibrating", "My % and probe % before watering (average of 5)",
             "My % and probe % 3 minutes after watering", "With the AOUT wire loose"],
    "questions": ["Why does a wetter soil give a lower raw number with this sensor?", "Why can your % and the probe's % differ but still both be useful?",
                  "Name the five questions you answer before adding any new sensor.", "Why does a capacitive sensor last longer in soil than one with two bare metal prongs?"],
    "challenge": "Fit a line between your % and the probe's % (lesson 1.9) so your sensor reads like the probe, or, once you have done lesson 5.3, send your reading to a custom feed.",
    "exit": "List the five questions you answer to add any sensor, and your answers for this one.",
    "words": {"Analog signal": "A voltage that can be any value in a range, like a dimmer.", "analogRead()": "An Arduino command that turns 0 to 5 V on a pin into a number from 0 to 1023.",
              "Calibration": "Matching a sensor's raw numbers to known real values.", "Floating input": "A pin with nothing connected: it picks up noise and reads random numbers.",
              "Capacitance": "How much electric charge two plates can hold; water raises it."},
    "ffa": ["CDE practice: ATMS (electrical and electronic systems, water management).", "Research SAE idea: compare a low-cost sensor with the 7-in-1 probe over a month and report when it can be trusted.",
            "Career Ready Practices: CRP.04, CRP.06, CRP.08."],
}

GUIDES["4.11"] = {
    "big_idea": "Chips on an I2C bus are found by address and read with commands from their datasheets; libraries only hide those steps.",
    "before": ["One spare AIR pod (Adafruit AHT20 4566, about $4.50), one spare LIGHT pod (Adafruit BH1750 4681, about $4.50) and 2 extra Qwiic cables per team (add-on parts).",
               "Trainer running trainer_studio with its own pods plugged in. Upload Lesson4_11 once yourself and check the scan shows 0x23, 0x38 and 0x42."],
    "plan": [(5, "Hook: who reads the sensor?"), (10, "Chain the pods."), (10, "Scan the bus."), (10, "Read the pods and compare."), (10, "Unplug it, exit ticket.")],
    "expect": ["Scan: 0x23, 0x38, 0x42 (3 devices).", "My air °C within about 1 °C of the Trainer's AIR pod; humidity +10 to +30 %RH after breathing; lux under 10 covered, hundreds to thousands with a torch."],
    "answers": ["They would both answer at once and garble the data; the master could not tell them apart.",
                "Bit 7 is the busy flag: if it is set the measurement is not finished, so the bytes are not a real reading yet.",
                "0 is a believable reading (a dark room), so a fake 0 could drive a wrong decision; 'no LIGHT pod' tells you to fix the sensor."],
    "trouble": [("0 devices found", "First Qwiic cable not in the UNO's own Qwiic socket, or a plug not clicked in."),
                ("Only 0x42", "Pods not in the chain."), ("Numbers freeze", "A pod was plugged in with the UNO powered: unplug, re-seat, plug in.")],
    "assess": ["Scan shows all three addresses, labelled.", "Direct readings change as expected.", "Explains what an address is."],
    "support": "Give a printed chain diagram and a hex-to-decimal card (0x23 = 35, 0x38 = 56, 0x42 = 66).",
    "stretch": "LED-grid lux bar, or a second AHT20 on its alternate address.",
    "backup": "No spare pods yet: run the scan with only the Trainer (0x42 found) and walk through the AHT20 byte maths on paper with example bytes.",
}

GUIDES["4.12"] = {
    "big_idea": "Adding any sensor is five questions: what it measures, its power, its signal, its pins and its calibration; then trust it only after comparing and breaking it.",
    "before": ["One capacitive soil moisture sensor v1.2 with its 3-wire cable per team (about $2 to $3 each; add-on part).", "Cups of water and paper towels; trays watered 1 to 2 days before so the soil is mid-moist.",
               "Upload Lesson4_12 once yourself and note your sensor's dry and wet raw numbers."],
    "plan": [(10, "Hook and the five questions."), (10, "Read the pinout."), (10, "Wire it."), (15, "Upload and read the code."), (15, "Calibrate."), (20, "Compare with the probe."), (10, "Break it, exit ticket.")],
    "expect": ["Dry raw about 480 to 560; wet raw about 240 to 300 (varies by sensor).", "After calibrating: air 0 to 3 %, water 97 to 100 %.",
               "Both sensors rise within a minute or two of watering; values differ because one is an index and one is water content."],
    "answers": ["Water raises the capacitance around the pad, and this sensor's circuit outputs a lower voltage as capacitance rises.",
                "They use different scales (an air-to-water index against volumetric water content) but both track the same wetting and drying; a calibration line links them.",
                "What it measures, the power it needs, its signal type, which pin each wire goes to, and how to convert its signal to units.",
                "It has no bare metal in the soil to corrode or to pass current through the soil, so it drifts much less over time."],
    "trouble": [("'unsteady' all the time", "AOUT in the wrong pin, or a cheap sensor with a noisy output: raise MAX_SPREAD to 80."),
                ("raw 0 or 1023", "AOUT wire in GND or 5V."), ("Reading drifts upward in a wet tray", "Water above the max line has wet the electronics: dry it and push in less deeply.")],
    "assess": ["Sensor card correct.", "Calibrated readings near 0 % and 100 %.", "Both sensors respond to watering.", "Explains how the code catches a loose wire."],
    "support": "Give a printed sensor card with the five questions and a wiring card with three coloured wires.",
    "stretch": "Fit a line to the probe (1.9) or post to a feed (5.3); add a second sensor at another depth.",
    "backup": "No sensors yet: run the steps with the knob on the Trainer as a stand-in 'sensor' on paper, and calibrate the example numbers from the part card.",
}
