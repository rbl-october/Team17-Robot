#include "WiFi.h"
#include "PubSubClient.h"

int trigPin = 2;
int echoPin = 3;

void setup() {
  // put your setup code here, to run once:
  Serial.begin(115200);
  pinMode(trigPin, OUTPUT);
  pinMode(echoPin, INPUT);
}

double getEmptiness(){
  digitalWrite(trigPin, LOW);
  delayMicroseconds(2);
  digitalWrite(trigPin, HIGH);
  delayMicroseconds(10);
  digitalWrite(trigPin, LOW);

  long duration = pulseIn(echoPin, HIGH);
  long distanceCm = duration * 0.034 / 2;
  double emptiness = distanceCm / 10;
  return emptiness;
}

void checkEmptiness(double emptiness){
  if (emptiness <= .1){}
}

void loop() {
  // put your main code here, to run repeatedly:
  delay(10); // this speeds up the simulation
}
