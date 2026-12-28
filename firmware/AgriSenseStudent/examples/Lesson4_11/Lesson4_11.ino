// Lesson 4.11 Code a pod yourself: find every chip on the Qwiic (I2C) bus, then read the AIR pod (AHT20)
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
