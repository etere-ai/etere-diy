// For server/test.mjs: what a sketch on an ESP8266 asks of the chip, one thing a line, after a line comes in. A display on SPI at D8 and D3.
#include <Adafruit_ILI9341.h>
#include <EEPROM.h>
#include <LittleFS.h>
#include <SPI.h>
#include <Ticker.h>

Adafruit_ILI9341 tft(D8, D3, -1);
Ticker ticker;
volatile uint32_t falls = 0, ticks = 0;
IRAM_ATTR void fell() { falls++; }

void setup() {
  Serial.begin(115200);
  Serial.printf("\nreset %s\n", ESP.getResetReason().c_str());
  EEPROM.begin(16);
  if (EEPROM.read(0) == 77) { Serial.printf("slept, eeprom %d\n", EEPROM.read(0)); return; }

  pinMode(D1, INPUT_PULLUP);
  attachInterrupt(digitalPinToInterrupt(D1), fell, FALLING);
  analogWriteFreq(1000);
  analogWrite(D2, 64);  // a quarter of 256
  tft.begin();
  tft.setRotation(1);
  tft.fillScreen(ILI9341_NAVY);
  tft.fillRect(20, 100, 60, 60, ILI9341_RED);
  tft.fillRect(100, 100, 60, 60, ILI9341_GREEN);
  Serial.println("go?");
  while (!Serial.available()) delay(1);

  Serial.printf("a0 %d\n", analogRead(A0));
  Serial.printf("falls %u\n", falls);
  ticker.attach_ms(10, [] { ticks++; });
  delay(505);
  Serial.printf("ticks %u\n", ticks);
  ticker.detach();
  Serial.flush();
  uint32_t t = micros();
  for (int i = 0; i < 576; i++) Serial.write(i % 64 == 63 ? '\n' : '.');
  Serial.flush();
  t = micros() - t;
  Serial.printf("576 bytes in %u us\n", t);
  Serial.flush();
  t = micros();
  delayMicroseconds(1000);
  Serial.printf("1000 us are %u\n", micros() - t);

  LittleFS.begin();
  File f = LittleFS.open("/kept", "w");
  f.print("a file");
  f.close();
  f = LittleFS.open("/kept", "r");
  Serial.printf("littlefs %s\n", f.readString().c_str());
  EEPROM.write(0, 77);
  EEPROM.commit();
  Serial.println("sleep");
  Serial.flush();
  ESP.deepSleep(500000);
}

void loop() {}
