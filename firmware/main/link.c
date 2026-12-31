#include "link.h"
#include "radio.h"
#include "sdkconfig.h"
#include "board.h"
#include "freertos/FreeRTOS.h"
#ifndef CONFIG_ETERE_SDR
#define CONFIG_ETERE_SDR 0
#endif
#include <stdarg.h>
#include <stdio.h>
#include <string.h>
#if CONFIG_ETERE_EMULATED || CONFIG_ETERE_TWO_SOCKETS
#include "driver/uart.h"
#endif
#if !CONFIG_ETERE_EMULATED
#include "driver/usb_serial_jtag.h"
#endif

static int read_byte(char *c, int wait_ms)
{
#if CONFIG_ETERE_EMULATED
    return uart_read_bytes(UART_NUM_0, c, 1, pdMS_TO_TICKS(wait_ms));
#elif CONFIG_ETERE_TWO_SOCKETS
    // The CrowPanels' sockets carry both the chip's USB and its serial line: the Mac may be on either.
    const int read = uart_read_bytes(UART_NUM_0, c, 1, 0);
    return read == 1 ? 1 : usb_serial_jtag_read_bytes(c, 1, pdMS_TO_TICKS(wait_ms));
#else
    return usb_serial_jtag_read_bytes(c, 1, pdMS_TO_TICKS(wait_ms));
#endif
}

void link_start(void)
{
#if CONFIG_ETERE_EMULATED || CONFIG_ETERE_TWO_SOCKETS
    const uart_config_t line = {
        .baud_rate = 115200, .data_bits = UART_DATA_8_BITS, .parity = UART_PARITY_DISABLE,
        .stop_bits = UART_STOP_BITS_1, .source_clk = UART_SCLK_DEFAULT,
    };
    ESP_ERROR_CHECK(uart_driver_install(UART_NUM_0, 1024, 0, 0, NULL, 0));
    ESP_ERROR_CHECK(uart_param_config(UART_NUM_0, &line));
#if CONFIG_ETERE_TWO_SOCKETS
    ESP_ERROR_CHECK(uart_set_pin(UART_NUM_0, PIN_TXD, PIN_RXD, UART_PIN_NO_CHANGE, UART_PIN_NO_CHANGE));
#endif
#endif
#if !CONFIG_ETERE_EMULATED
    usb_serial_jtag_driver_config_t usb = { .rx_buffer_size = 1024, .tx_buffer_size = CONFIG_ETERE_SDR ? 16384 : 1024 };
    ESP_ERROR_CHECK(usb_serial_jtag_driver_install(&usb));
#endif
}

bool link_read(char *line, int size, int wait_ms)
{
    static char kept[LINE_MAX_BYTES + 1];
    static int length;
    static bool too_long;
    char c;
    while (read_byte(&c, wait_ms) == 1) {
        if (c == '\r') continue;
        if (c != '\n') {
            if (length < LINE_MAX_BYTES) kept[length++] = c;
            else too_long = true;
            continue;
        }
        const bool good = length > 0 && !too_long && length < size;
        if (good) {
            memcpy(line, kept, length);
            line[length] = 0;
        }
        length = 0;
        too_long = false;
        if (good) return true;
    }
    return false;
}

void link_print(const char *format, ...)
{
    char line[LINE_MAX_BYTES + 2];
    va_list args;
    va_start(args, format);
    int n = vsnprintf(line, LINE_MAX_BYTES, format, args);
    va_end(args);
    if (n < 0) return;
    if (n >= LINE_MAX_BYTES) n = LINE_MAX_BYTES - 1;
    line[n++] = '\n';
#if CONFIG_ETERE_EMULATED
    uart_write_bytes(UART_NUM_0, line, n);
#else
#if CONFIG_ETERE_TWO_SOCKETS
    uart_write_bytes(UART_NUM_0, line, n);
    if (!usb_serial_jtag_is_connected()) return;
#endif
    // With no Mac on the cable nobody empties the buffer: better a lost line than a stuck knob.
    usb_serial_jtag_write_bytes(line, n, pdMS_TO_TICKS(20));
#endif
}

bool link_write(const void *bytes, int n)
{
#if CONFIG_ETERE_EMULATED
    return uart_write_bytes(UART_NUM_0, bytes, n) == n;
#else
    return usb_serial_jtag_write_bytes(bytes, n, pdMS_TO_TICKS(2)) == n;
#endif
}
