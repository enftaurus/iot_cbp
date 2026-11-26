/*
  ESP32 / ESP8266 Door Security Relay Controller
  
  Pin Configuration:
    - Relay: GPIO 27 (Active LOW)
    - Green LED: GPIO 26 (Active HIGH)
    - Red LED: GPIO 25 (Active HIGH)

  Serial Protocol (115200 Baud):
    - "UNLOCK\n" -> Activates relay & Green LED, deactivates Red LED for 5000ms.
    - "LOCK\n"   -> Deactivates relay & Green LED, activates Red LED.
*/

#define RELAY_PIN 27
#define GREEN_LED 26
#define RED_LED 25

#define RELAY_ON LOW
#define RELAY_OFF HIGH

unsigned long unlockTime = 0;
const unsigned long UNLOCK_DURATION = 5000;

bool unlocked = false;

void lockDoor() {
  digitalWrite(RELAY_PIN, RELAY_OFF);
  digitalWrite(GREEN_LED, LOW);
  digitalWrite(RED_LED, HIGH);
  unlocked = false;
}

void unlockDoor() {
  digitalWrite(RELAY_PIN, RELAY_ON);
  digitalWrite(GREEN_LED, HIGH);
  digitalWrite(RED_LED, LOW);
  unlockTime = millis();
  unlocked = true;
}

void setup() {
  Serial.begin(115200);

  pinMode(RELAY_PIN, OUTPUT);
  pinMode(GREEN_LED, OUTPUT);
  pinMode(RED_LED, OUTPUT);

  lockDoor();
}

void loop() {
  if (Serial.available()) {
    String command = Serial.readStringUntil('\n');
    command.trim();

    if (command == "UNLOCK") {
      unlockDoor();
    }
    else if (command == "LOCK") {
      lockDoor();
    }
  }

  if (unlocked && millis() - unlockTime >= UNLOCK_DURATION) {
    lockDoor();
  }
}
