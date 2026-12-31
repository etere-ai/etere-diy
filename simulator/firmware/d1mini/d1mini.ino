// What the Wemos D1 mini on the bench runs: the dial of a receiver, without the receiver. The knob tunes, a push changes how much a click is, and
// a frequency in hertz can be written on the serial port. Wired to it: a 0.96 inch SSD1306 display on I2C (SDA to D2, SCL to D1, VCC to 3V3) and an
// EC11 knob, its contacts on D5 and D6 and its push on D7, with the common ones to ground.
#include <Adafruit_GFX.h>
#include <Adafruit_SSD1306.h>
#include <Wire.h>

const uint8_t KNOB_A = D5, KNOB_B = D6, PUSH = D7;
const uint32_t BLINK_MS = 500, BOUNCE_MS = 20;
const uint32_t LOWEST_HZ = 100000, HIGHEST_HZ = 30000000;

// How much a click is, and which of the ten characters of the frequency it moves.
const struct { uint32_t hz; const char *name; uint8_t digit; } STEPS[] = {{1000, "1 kHz", 5}, {10000, "10 kHz", 4}, {100000, "100 kHz", 3}, {100, "100 Hz", 7}};

Adafruit_SSD1306 oled(128, 64, &Wire, -1);
volatile int16_t clicked = 0;
uint32_t dialHz = 7100000;
uint8_t step = 0;

// A click of the knob is four changes of its two contacts, each in one of two directions, and ends with both open. A bounce goes and comes back.
IRAM_ATTR void moved() {
  static const int8_t WAY[16] = {0, -1, 1, 0, 1, 0, 0, -1, -1, 0, 0, 1, 0, 1, -1, 0};
  static uint8_t was = 3;
  static int8_t quarters = 0;
  const uint8_t is = digitalRead(KNOB_A) << 1 | digitalRead(KNOB_B);
  quarters += WAY[was << 2 | is];
  was = is;
  if (is != 3) return;
  if (quarters >= 2) clicked++;
  if (quarters <= -2) clicked--;
  quarters = 0;
}

int16_t clicks() {
  noInterrupts();
  const int16_t some = clicked;
  clicked = 0;
  interrupts();
  return some;
}

void show() {
  char hz[11] = "          ";
  uint32_t rest = dialHz;
  for (int8_t at = 9; at >= 0 && rest; at--) {
    if (at == 6 || at == 2) {
      hz[at] = '.';
      continue;
    }
    hz[at] = '0' + rest % 10;
    rest /= 10;
  }
  oled.clearDisplay();
  oled.setTextSize(1);
  oled.setCursor(0, 0);
  oled.print(F("Wemos D1 mini"));
  oled.setTextSize(2);
  oled.setCursor(0, 20);
  oled.print(hz);
  oled.fillRect(12 * STEPS[step].digit, 37, 10, 2, SSD1306_WHITE);
  oled.setTextSize(1);
  oled.setCursor(0, 52);
  oled.print(F("step "));
  oled.print(STEPS[step].name);
  oled.display();
}

void tune(int32_t hz) {
  dialHz = constrain(hz, (int32_t)LOWEST_HZ, (int32_t)HIGHEST_HZ);
  Serial.print(dialHz);
  Serial.println(F(" Hz"));
  show();
}

void setup() {
  Serial.begin(115200);
  pinMode(LED_BUILTIN, OUTPUT);
  pinMode(KNOB_A, INPUT_PULLUP);
  pinMode(KNOB_B, INPUT_PULLUP);
  pinMode(PUSH, INPUT_PULLUP);
  attachInterrupt(digitalPinToInterrupt(KNOB_A), moved, CHANGE);
  attachInterrupt(digitalPinToInterrupt(KNOB_B), moved, CHANGE);
  if (!oled.begin(SSD1306_SWITCHCAPVCC, 0x3C)) Serial.println(F("no display at 0x3C"));
  oled.setTextColor(SSD1306_WHITE);
  Serial.println(F("\nready: turn the knob, push it, or write a frequency in hertz"));
  tune(dialHz);
}

void loop() {
  const uint32_t now = millis();
  if (const int16_t some = clicks()) tune((int32_t)dialHz + some * (int32_t)STEPS[step].hz);

  static uint32_t movedAt = 0;
  static bool wasUp = true;
  const bool up = digitalRead(PUSH);
  if (up != wasUp && now - movedAt > BOUNCE_MS) {
    wasUp = up;
    movedAt = now;
    if (!up) {
      step = (step + 1) % (sizeof STEPS / sizeof *STEPS);
      Serial.print(F("step "));
      Serial.println(STEPS[step].name);
      show();
    }
  }

  static uint32_t blinkedAt = 0;
  if (now - blinkedAt >= BLINK_MS) {
    blinkedAt = now;
    digitalWrite(LED_BUILTIN, !digitalRead(LED_BUILTIN));
  }

  if (Serial.available()) {
    const int32_t hz = Serial.readStringUntil('\n').toInt();
    if (hz > 0) tune(hz);
  }
}
