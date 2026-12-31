// The way in from ../esp8266.js, in place of upstream's main.c: the chip runs a millisecond at a time, so that the worker can listen in between.
#include "emu.h"
#include "parts.h"
#include <stdarg.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

uint32_t soc_uart_baud(int u);
int soc_uart_on_pad(int u);

#define EXPORT(name) __attribute__((export_name(#name)))

enum { POWER = 1, WOKEN = 2, SOFT = 3, WATCHDOG = 4, ASLEEP = 8, HALT = 9 };             // SOFT is the 3 that rom.c jumps with

static uint8_t sent[1 << 16];
static uint32_t sent_n;
// The ROM and the SDK write their own log at 74880 baud, before the sketch sets its speed: a monitor at that speed shows a few signs without
// sense. It is held here, and comes out only if a second later the port is still theirs, or if the chip stops.
static uint8_t log_of_boot[8192];
static uint32_t log_n;
static bool booting;
static uint8_t due[4096];                                         // for the serial port, which takes it at its own speed
static uint32_t due_from, due_n;
static uint32_t due_part;
static struct { double us; uint32_t pin, level; } edge[4096];
static uint32_t edge_n, edge_lost, traced, levels;
static int wide, high, note_n;
static char why[256];
static uint64_t wakes;
static int again = POWER;                                         // what the chip has to start from, 0 when it is running

EXPORT(flash) uint8_t *flash(uint32_t size)
{
    // Eight more: the interpreter reads whole words up to the last byte.
    E.flash = malloc(size + 8);
    if (!E.flash) return NULL;
    memset(E.flash, 0xFF, size + 8);
    E.flash_size = size;
    E.flash_id = 0xEF | 0x40 << 8 | (uint32_t)__builtin_ctz(size) << 16;
    rom_init();
    return E.flash;
}
EXPORT(ssd1306) int ssd1306(int sda, int scl, int address, int high) { return parts_ssd1306(sda, scl, address, high); }
EXPORT(ili9341) int ili9341(int cs, int dc) { return parts_ili9341(cs, dc); }

static void start(int from)
{
    if (from != SOFT) {
        E.reset_reason = from;
        if (from == POWER) { soc_power_on(); parts_power(); } else soc_reset(true);
        E.tick_epoch = E.tick;
    }
    E.boot_count++;
    booting = true;
    log_n = 0;
    E.call_depth = 0;
    E.fault_jmp = NULL;
    E.boot_cycles = E.cycles;
    // A watchdog that bites at once must not put off the end of the slice for ever.
    if (from != WATCHDOG) E.slice_end = E.tick + 160000;
    cpu_fetch_invalidate();
    rom_boot();
}

static void show_boot(void)
{
    if (!booting) return;
    booting = false;
    if (log_n > sizeof sent - sent_n) log_n = sizeof sent - sent_n;
    memcpy(sent + sent_n, log_of_boot, log_n);
    sent_n += log_n;
}

/** One millisecond, or a little more when it ends inside an interrupt. 0 when the chip can go no further: `reason` says why. */
EXPORT(run) int run(void)
{
    int from = setjmp(E.reset_jmp);
    if (from) again = from;
    if (again == HALT) { show_boot(); return 0; }
    if (again == ASLEEP) {
        E.tick += 160000;
        if (E.tick < wakes) return 1;
        again = WOKEN;
    }
    if (again) { int how = again; again = 0; start(how); }
    cpu_run(0);
    if (E.tick - E.tick_epoch > 160000000) show_boot();
    return 1;
}
/** Whether the firmware has called a part of the ROM that is not here: said once, in `reason`. */
EXPORT(hole) int hole(void) { return note_n; }
EXPORT(reason) const char *reason(void) { return why; }
EXPORT(seconds) double seconds(void) { return (double)E.tick / 160e6; }
EXPORT(insns) double insns(void) { return (double)(E.cycles - E.idle); }

EXPORT(pin) void pin(int n, int level) { soc_set_input(n, level); }
EXPORT(analogue) void analogue(uint32_t reading) { soc_set_analogue(reading); }
EXPORT(trace) void trace(uint32_t pins) { traced = pins; edge_n = edge_lost = 0; }
EXPORT(level) int level(int n) { return levels >> n & 1; }
EXPORT(edges) void *edges(void) { return edge; }
EXPORT(edges_n) uint32_t edges_n(void) { uint32_t n = edge_n; edge_n = 0; return n; }
EXPORT(edges_lost) uint32_t edges_lost(void) { return edge_lost; }

EXPORT(serial) uint8_t *serial(void) { return sent; }
EXPORT(serial_n) uint32_t serial_n(void) { uint32_t n = sent_n; sent_n = 0; return n; }
EXPORT(hear) void hear(uint32_t byte) { if (due_n < sizeof due) due[(due_from + due_n++) % sizeof due] = (uint8_t)byte; }

EXPORT(frame) const uint16_t *frame(void) { return parts_frame(&wide, &high); }
EXPORT(frame_wide) int frame_wide(void) { return wide; }
EXPORT(frame_high) int frame_high(void) { return high; }

// The displays alone, for ../uno.js: `levels` has its pins as the ESP8266 has its own.
EXPORT(power) void power(void) { parts_power(); }
EXPORT(i2c) int i2c(int address) { return parts_i2c(address); }
EXPORT(i2c_byte) void i2c_byte(uint32_t b) { parts_i2c_byte((uint8_t)b); }
EXPORT(spi) uint32_t spi(uint32_t b, uint32_t levels)
{
    uint8_t byte = (uint8_t)b;
    parts_spi(&byte, 1, levels);
    return byte;
}

void host_service(void)
{
    // Ten bits on the line for each byte.
    uint32_t baud = soc_uart_baud(0);
    due_part += due_n ? baud : 0;
    for (; due_n && due_part >= 10000; due_n--, due_part -= 10000) {
        soc_uart_rx(0, due + due_from, 1);
        due_from = (due_from + 1) % sizeof due;
    }
    if (!due_n) due_part = 0;
    E.stop = STOP_QUIT;
}

void uart_tx_byte(int u, uint8_t b)
{
    if (u || !soc_uart_on_pad(0)) return;
    if (!booting) { if (sent_n < sizeof sent) sent[sent_n++] = b; }
    else if (log_n < sizeof log_of_boot) log_of_boot[log_n++] = b;
}

void uart_rate(int u, uint32_t baud)
{
    if (u == 0 && (baud < 74000 || baud > 75800)) booting = false;
}

void pin_edge(int n, int to, char mode)
{
    (void)mode;
    if ((levels >> n & 1) == (uint32_t)to) return;
    levels ^= 1u << n;
    if (!(traced >> n & 1)) return;
    if (edge_n == sizeof edge / sizeof *edge) { edge_lost++; return; }
    edge[edge_n].us = (double)E.tick / 160;
    edge[edge_n].pin = (uint32_t)n;
    edge[edge_n++].level = (uint32_t)to;
}

// Of what upstream logs, only a hole in its ROM concerns who wrote the firmware.
void ev_log(const char *fmt, ...)
{
    if (note_n || strncmp(fmt, "unimplemented ROM", 17)) return;
    va_list ap;
    va_start(ap, fmt);
    note_n = vsnprintf(why, sizeof why, fmt, ap);
    va_end(ap);
}

void emu_halt(const char *fmt, ...)
{
    va_list ap;
    va_start(ap, fmt);
    vsnprintf(why, sizeof why, fmt, ap);
    va_end(ap);
    longjmp(E.reset_jmp, HALT);
}
// The timer wakes the chip as D0 does when it is wired to RST. A board without that wire would sleep for ever.
void emu_sleep(uint64_t ticks)
{
    wakes = E.tick + ticks;
    soc_reset(true);
    longjmp(E.reset_jmp, ASLEEP);
}
void emu_watchdog_reset(void) { longjmp(E.reset_jmp, WATCHDOG); }

// Upstream's window on the interpreter, which this bench has not got.
void ev_stage(int stage) { E.stage = stage; }
void ev_printf(const char *fmt, ...) { (void)fmt; }
void ctrace_log(uint32_t from, uint32_t to) { (void)from; (void)to; }
void mtrace_log(int write, uint32_t addr, uint32_t val) { (void)write; (void)addr; (void)val; }
