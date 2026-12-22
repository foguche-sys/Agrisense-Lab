/*
  AgriSense Trainer - Soil probe finder v4 (XIAO ESP32S3)
  Wiring (Lonely Binary MAX3485 board - its labels are from the BOARD's side):
    XIAO D3 / GPIO4  -> board RX  (chip DI)
    XIAO D7 / GPIO44 <- board TX  (chip RO)
    XIAO D2 / GPIO3  -> board DE  (RE is linked to DE on the board)
    3V3, GND; board A -> GX16 pin 3, board B -> GX16 pin 4
  Serial Monitor 115200.
  Keys + Enter:
    f = find the probe: tries 3 ways of switching DE x 3 speeds x 3 addresses
    r = read again with the setting that worked
    t = driver test for the meter (A + to B -)
*/
#define RS485_TX 4
#define RS485_RX 44
#define RS485_DE 3

const char *METHOD_NAME[] = {"", "1 manual DE + flush", "2 manual DE + exact frame time", "3 UART hardware drives DE"};
long goodBaud = 0; uint8_t goodAddr = 0; int goodMethod = 0;

uint16_t crc16(const uint8_t *b, size_t n) {
  uint16_t c = 0xFFFF;
  for (size_t i = 0; i < n; i++) { c ^= b[i]; for (int k = 0; k < 8; k++) c = (c & 1) ? (c >> 1) ^ 0xA001 : c >> 1; }
  return c;
}

void startPort(long baud, int method) {
  Serial1.end(); delay(20);
  pinMode(RS485_DE, OUTPUT); digitalWrite(RS485_DE, LOW);
  Serial1.begin(baud, SERIAL_8N1, RS485_RX, RS485_TX);
  if (method == 3) {
    bool p = Serial1.setPins(RS485_RX, RS485_TX, -1, RS485_DE);   // DE on the UART's RTS line
    bool m = Serial1.setMode(UART_MODE_RS485_HALF_DUPLEX);
    if (!p || !m) Serial.println("   (method 3 could not start on this board core)");
  }
  delay(30);
}

// asks for 4 registers from 0; returns number of bytes that came back, fills r
int ask(long baud, uint8_t addr, int method, uint8_t *r) {
  uint8_t q[8] = {addr, 0x03, 0x00, 0x00, 0x00, 0x04, 0, 0};
  uint16_t c = crc16(q, 6); q[6] = c & 0xFF; q[7] = c >> 8;
  while (Serial1.available()) Serial1.read();
  if (method == 1) {
    digitalWrite(RS485_DE, HIGH); Serial1.write(q, 8); Serial1.flush(); digitalWrite(RS485_DE, LOW);
  } else if (method == 2) {
    uint32_t frameUs = 8UL * 10UL * 1000000UL / baud + 300;       // 8 bytes x 10 bits, plus 0.3 ms
    digitalWrite(RS485_DE, HIGH); uint32_t t = micros(); Serial1.write(q, 8);
    while (micros() - t < frameUs) {}
    digitalWrite(RS485_DE, LOW);
  } else {
    Serial1.write(q, 8);                                           // UART switches DE by itself
  }
  int n = 0; uint32_t t0 = millis();
  while (n < 13 && millis() - t0 < 500) if (Serial1.available()) r[n++] = Serial1.read();
  return n;
}

void showReading(uint8_t *r) {
  Serial.printf("   Moisture %.1f %%   Soil temp %.1f C   EC %d uS/cm   pH %.1f\n",
    ((r[3] << 8) | r[4]) / 10.0, (int16_t)((r[5] << 8) | r[6]) / 10.0, (r[7] << 8) | r[8], ((r[9] << 8) | r[10]) / 10.0);
}

void findProbe() {
  long bauds[] = {4800, 9600, 2400};
  bool anyBytes = false; goodBaud = 0;
  Serial.println("Searching: 3 methods x 3 speeds x 3 addresses (about 20 s)...");
  for (int m = 1; m <= 3; m++) {
    Serial.printf(" Method %s\n", METHOD_NAME[m]);
    for (long b : bauds) {
      startPort(b, m);
      for (uint8_t a = 1; a <= 3; a++) {
        uint8_t r[13]; int n = ask(b, a, m, r);
        if (n == 0) { Serial.printf("   %ld baud, address %d: no answer\n", b, a); continue; }
        anyBytes = true;
        bool ok = n == 13 && r[0] == a && r[1] == 0x03 && crc16(r, 11) == (uint16_t)(r[11] | (r[12] << 8));
        Serial.printf("   %ld baud, address %d: %d bytes  ", b, a, n);
        for (int i = 0; i < n; i++) Serial.printf("%02X ", r[i]);
        Serial.println(ok ? " <-- GOOD" : " (garbled)");
        if (ok && !goodBaud) { goodBaud = b; goodAddr = a; goodMethod = m; showReading(r); }
      }
    }
  }
  Serial.println();
  if (goodBaud) {
    Serial.printf("FOUND: %ld baud, address %d, method %s.\n", goodBaud, goodAddr, METHOD_NAME[goodMethod]);
    Serial.println("Copy this line to Claude.");
  } else if (anyBytes) {
    Serial.println("Bytes came back but garbled: swap A and B (GX16 pins 3 and 4) and press f again.");
  } else {
    Serial.println("NOTHING with any method. Power off, swap A and B (GX16 pins 3 and 4), and press f again.");
  }
}

void driverTest() {
  Serial1.end(); delay(20);
  pinMode(RS485_TX, OUTPUT); pinMode(RS485_DE, OUTPUT);
  Serial.println("DRIVER TEST. Meter DC volts: red on GX16 pin 3 (A), black on pin 4 (B).");
  Serial.println(" Part 1 (8 s): expect +1.5 to +3 V");
  digitalWrite(RS485_TX, HIGH); digitalWrite(RS485_DE, HIGH); delay(8000);
  Serial.println(" Part 2 (8 s): expect -1.5 to -3 V (NEGATIVE)");
  digitalWrite(RS485_TX, LOW); delay(8000);
  digitalWrite(RS485_TX, HIGH); digitalWrite(RS485_DE, LOW);
  Serial.println(" Done (idle, about +0.2 V).");
}

void setup() {
  Serial.begin(115200); delay(1500);
  pinMode(RS485_DE, OUTPUT); digitalWrite(RS485_DE, LOW);
  Serial.println("\nAgriSense soil probe finder v4.  f = find   r = read again   t = driver test");
  delay(2000);
  findProbe();
}

void loop() {
  if (!Serial.available()) return;
  char k = Serial.read();
  if (k == 'f') findProbe();
  else if (k == 't') driverTest();
  else if (k == 'r') {
    if (!goodBaud) { Serial.println("No good setting yet. Press f."); return; }
    startPort(goodBaud, goodMethod);
    uint8_t r[13]; int n = ask(goodBaud, goodAddr, goodMethod, r);
    if (n == 13) showReading(r); else Serial.printf("Only %d bytes came back.\n", n);
  }
}
