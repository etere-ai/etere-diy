// The Arduino Uno: the ATmega328P of avr8js (avr8js/), with the displays of the ESP8266. Pins have the numbers of the board, A0 is 14.
import { ADCMuxInputType, AVRADC, adcConfig } from './avr8js/peripherals/adc.js';
import { CPU } from './avr8js/cpu/cpu.js';
import { avrInstruction } from './avr8js/cpu/instruction.js';
import { AVRClock } from './avr8js/peripherals/clock.js';
import { AVREEPROM, EEPROMMemoryBackend } from './avr8js/peripherals/eeprom.js';
import { AVRIOPort, portBConfig, portCConfig, portDConfig } from './avr8js/peripherals/gpio.js';
import { AVRSPI, spiConfig } from './avr8js/peripherals/spi.js';
import { AVRTimer, timer0Config, timer1Config, timer2Config } from './avr8js/peripherals/timer.js';
import { AVRTWI, twiConfig } from './avr8js/peripherals/twi.js';
import { AVRUSART, usart0Config } from './avr8js/peripherals/usart.js';
import { AVRWatchdog, watchdogConfig } from './avr8js/peripherals/watchdog.js';
import { HIGH, engine, picture, serve } from './bench.js';

const HZ = 16e6, FLASH = 32768, RAM = 2048;
const BITTEN = new Error('the watchdog');
let parts = null, program = null, cpu = null, uart = null, before = 0, insns = 0, levels = 0, traced = 0, moved = [], sent = [];
const eeprom = new EEPROMMemoryBackend(1024), due = [], ports = [];
const volts = {};                              // on the analogue pins that something holds at a voltage
const held = { pins: 0, high: 0 };            // the pins that a wire holds, and where; the others follow their pull-up

/** An Intel HEX, as Arduino leaves it, in `flash`. */
function unpack(bytes, flash) {
  for (const line of new TextDecoder().decode(bytes).split(/\r?\n/)) {
    const record = (line.slice(1).match(/../g) ?? []).map((x) => parseInt(x, 16)), [n, high, low, kind] = record;
    if (kind !== 0) continue;
    const at = high << 8 | low;
    if (at + n > FLASH) return false;
    flash.set(record.slice(4, 4 + n), at);
  }
  return true;
}

/** What the pins of `port` are now, for who listens and for the inputs without a wire. */
function settle({ port, base, mask }, latch = cpu.data[port.portConfig.PORT]) {
  const out = cpu.data[port.portConfig.DDR];
  for (let bit = 0; bit < 8; bit++) {
    if (!(mask >> bit & 1)) continue;
    const n = base + bit, wire = held.pins >> n & 1 ? held.high >> n & 1 : latch >> bit & 1;
    if (!(out >> bit & 1)) port.setPin(bit, wire === 1);
    const to = out >> bit & 1 ? latch >> bit & 1 : wire;
    if ((levels >> n & 1) === to) continue;
    levels ^= 1 << n;
    if (traced >> n & 1) moved.push([Math.round((before + cpu.cycles) * 1e9 / HZ), n, to]);
  }
}

/** A byte that waits for the one before to have gone in. */
function listen() { if (due.length && !uart.rxBusy && uart.writeByte(due[0])) due.shift(); }

/** Reset: a new chip on the same flash and EEPROM. avr8js would leave its registers as they were. */
function reset() {
  before += cpu?.cycles ?? 0;
  cpu = new CPU(program, RAM);
  cpu.reset = () => { throw BITTEN; };
  for (const timer of [timer0Config, timer1Config, timer2Config]) new AVRTimer(cpu, timer);
  ports.length = 0;
  for (const [config, base, mask] of [[portDConfig, 0, 0xff], [portBConfig, 8, 0x3f], [portCConfig, 14, 0x3f]]) {
    const side = { port: new AVRIOPort(cpu, config), base, mask };
    side.port.addListener((latch) => settle(side, latch));
    ports.push(side);
  }
  new AVRWatchdog(cpu, watchdogConfig, new AVRClock(cpu, HZ));
  new AVREEPROM(cpu, eeprom);
  // An analogue pin with nothing on it reads as if it were at ground, one that a wire holds high as 5 V.
  const adc = new AVRADC(cpu, adcConfig), read = adc.onADCRead;
  adc.onADCRead = (input) => {
    if (input.type === ADCMuxInputType.SingleEnded) adc.channelValues[input.channel] = volts[14 + input.channel] ?? (held.high >> (14 + input.channel) & 1 ? 5 : 0);
    read(input);
  };
  uart = new AVRUSART(cpu, usart0Config, HZ);
  uart.onByteTransmit = (byte) => sent.push(byte);
  uart.onRxComplete = listen;
  new AVRSPI(cpu, spiConfig, HZ).onTransfer = (byte) => parts.spi(byte, levels);
  const twi = new AVRTWI(cpu, twiConfig, HZ), later = (bits, then) => cpu.addClockEvent(then, bits * HZ / twi.sclFrequency);
  twi.eventHandler = {
    start: () => later(1, () => twi.completeStart()),
    stop: () => later(1, () => twi.completeStop()),
    connectToSlave: (address, write) => { const here = parts.i2c(address) === 1; later(9, () => twi.completeConnect(here && write)); },
    writeByte: (byte) => { parts.i2c_byte(byte); later(9, () => twi.completeWrite(true)); },
    readByte: () => later(9, () => twi.completeRead(0xff)),
  };
  for (const side of ports) settle(side);
}

const chip = {
  name: 'atmega328p', pins: 20,
  async init(bytes) { parts = await engine(bytes); },
  /** BUS:ADDRESS:ssd1306 is on A4 and A5, where the I2C of the chip is; 13:11:CS:DC:ili9341 on its SPI. */
  wire(model, at) {
    if (HIGH[model]) return at.length === 2 && at[0] === 0 && parts.ssd1306(0, 1, at[1], HIGH[model]);
    return model === 'ili9341' && at.length === 4 && at[0] === 13 && at[1] === 11 && parts.ili9341(at[2], at[3]);
  },
  load(bytes) {
    const flash = new Uint8Array(FLASH).fill(0xff);
    if (!unpack(bytes, flash)) return false;
    program = new Uint16Array(flash.buffer);
    parts.power();
    reset();
    return true;
  },
  run() {
    listen();
    try {
      for (const until = cpu.cycles + HZ / 1000; cpu.cycles < until; insns++) { avrInstruction(cpu); cpu.tick(); }
    } catch (e) {
      if (e !== BITTEN) throw e;
      reset();
    }
    return true;
  },
  seconds: () => (before + (cpu?.cycles ?? 0)) / HZ,
  insns: () => insns,
  volts(n, v) {
    this.pin(n, v > 2.5);
    volts[n] = v;
  },
  pin(n, high) {
    delete volts[n];
    held.pins |= 1 << n;
    held.high = high ? held.high | 1 << n : held.high & ~(1 << n);
    for (const side of ports) settle(side);
  },
  level: (n) => levels >> n & 1,
  trace(pins) { traced = pins.reduce((all, n) => all | 1 << n, 0); moved = []; },
  edges() { const some = moved; moved = []; return some; },
  hear: (byte) => due.push(byte),
  serial() { const some = sent; sent = []; return new Uint8Array(some); },
  frame: () => picture(parts),
  complaint: () => null,
};
serve(chip);
