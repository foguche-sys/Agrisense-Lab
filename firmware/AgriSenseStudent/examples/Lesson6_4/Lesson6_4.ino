// Lesson 6.4 Loops and arrays: smooth noisy readings with an average of the last 10.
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
