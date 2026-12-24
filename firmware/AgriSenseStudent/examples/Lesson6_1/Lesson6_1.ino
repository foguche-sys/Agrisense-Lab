// Lesson 6.1 Hello, farm: your first program on the UNO R4 WiFi.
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
