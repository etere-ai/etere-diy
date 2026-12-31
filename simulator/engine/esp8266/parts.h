// What is wired to the ESP8266 or to the Uno on the bench: at most one display.
#pragma once
#include <stdbool.h>
#include <stdint.h>

bool parts_ssd1306(int sda, int scl, int address, int high);
bool parts_ili9341(int cs, int dc);
void parts_power(void);
void parts_pins(uint32_t changed, uint32_t levels);              // soc.c: some pin has just moved
bool parts_i2c(int address);                                      // for the Uno, whose I2C is not two pins to watch: whether anybody answers
void parts_i2c_byte(uint8_t b);
void parts_spi(uint8_t *bytes, int n, uint32_t levels);          // soc.c: HSPI sends these, and keeps what is left here
const uint16_t *parts_frame(int *wide, int *high);               // NULL when the glass has not changed
