// For server/test.mjs: what a sketch on an Uno asks of the chip, one thing a line, after a line comes in. A display on SPI at 10 and 9.
#include <Adafruit_ILI9341.h>
#include <EEPROM.h>
#include <SPI.h>
#include <avr/wdt.h>

Adafruit_ILI9341 tft(10, 9);
volatile uint16_t falls = 0;
void fell() { falls++; }

void setup() {
  Serial.begin(115200);
  if (EEPROM.read(0) == 77) { Serial.println(F("\nrestarted, eeprom 77")); wdt_disable(); return; }

  pinMode(2, INPUT_PULLUP);
  attachInterrupt(digitalPinToInterrupt(2), fell, FALLING);
  analogWrite(6, 64);  // a quarter of 256, at 977 Hz
  tft.begin();
  tft.setRotation(1);
  tft.fillScreen(ILI9341_NAVY);
  tft.fillRect(20, 100, 60, 60, ILI9341_RED);
  tft.fillRect(100, 100, 60, 60, ILI9341_GREEN);
  Serial.println(F("\ngo?"));
  while (!Serial.available()) {}

  Serial.print(F("a0 "));
  Serial.println(analogRead(A0));
  Serial.print(F("falls "));
  Serial.println(falls);
  Serial.flush();
  uint32_t t = micros();
  for (int i = 0; i < 576; i++) Serial.write(i % 64 == 63 ? '\n' : '.');
  Serial.flush();
  t = micros() - t;
  Serial.print(F("576 bytes in "));
  Serial.print(t);
  Serial.println(F(" us"));
  Serial.flush();
  t = micros();
  delayMicroseconds(1000);
  t = micros() - t;
  Serial.print(F("1000 us are "));
  Serial.println(t);
  tone(8, 1000, 20);  // forty turns of the pin
  delay(30);
  EEPROM.write(0, 77);
  Serial.println(F("restart"));
  Serial.flush();
  wdt_enable(WDTO_120MS);
  while (true) {}
}

void loop() {}
