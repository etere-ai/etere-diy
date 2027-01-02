// The display of the CrowPanel Rotary 2.1", and the push of its ring, which is on the same I2C expander as the display's reset.
#pragma once
#include <stdbool.h>
#include <stdint.h>

void rotary21_open(void);
// The picture to draw next: what is on the glass stays there until it is shown.
uint16_t *rotary21_page(void);
void rotary21_show(void);
bool rotary21_pushed(void);
