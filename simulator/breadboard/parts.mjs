// The parts that the breadboard works out with their voltages and currents. The other twenty thousand, of which it knows name, package and pins,
// are in catalog.json.gz. One pitch is 2.54 mm: `at` says where each pin goes from the first, in columns and rows.

const two = { pins: ['1', '2'] }, polar = { pins: ['+', '-'] }, diode = { pins: ['A', 'K'] };
const line = (...pins) => ({ pins, at: pins.map((_, i) => [i, 0]) });
/** Two rows of pins with `wide` pitches between them, numbered round as a chip is. */
const dip = (pins, wide = 3) => ({ pins, at: pins.map((_, i) => { const half = pins.length / 2; return i < half ? [i, 0] : [pins.length - 1 - i, -wide]; }) });
const ohm = (x = 1000) => ({ R: [x, 'Ω', 0.1, 1e8] }), farad = (x) => ({ C: [x, 'F', 1e-13, 0.1] }), henry = (x) => ({ L: [x, 'H', 1e-9, 100] });

/** The shelves, in the order they are shown. */
export const GROUPS = ['Power', 'Resistors', 'Capacitors', 'Coils and crystals', 'Diodes and LEDs', 'Transistors', 'Radio chips', 'Amplifiers', 'Regulators', 'Timers and logic', 'Switches and knobs', 'Sound', 'Aerials and sockets', 'Sensors', 'Displays', 'Boards', 'Instruments'];
const shelf = (group, parts) => Object.fromEntries(Object.entries(parts).map(([key, p]) => [key, { key, group, values: {}, ...p }]));

// Diodes: saturation current, ideality, series resistance, reverse breakdown, junction capacitance, most current.
const D = (Is, n, Rs, Bv, Cj, most) => ({ Is, n, Rs, Bv, Cj, most });
const led = (volts, colour, nm) => ({ look: 'led', ...diode, model: 'led', colour, does: `Lights up with 2 to 20 mA. Needs a resistor in series. ${nm} nm, about ${volts} V`, data: { ...D(0.01 / Math.exp(volts / (2 * 0.02585)), 2, 4, 5, 15e-12, 0.03) } });
const npn = (name, pins, Is, B, most, watts, volts, ft, does) => ({ name, look: 'to92', ...line(...pins), model: 'bjt', does, data: { sign: 1, Is, B, most, watts, volts, ft } });
const pnp = (...a) => { const p = npn(...a); return { ...p, data: { ...p.data, sign: -1 } }; };
const opamp = (name, pins, units, data, does) => ({ name, look: `dip${pins.length}`, ...dip(pins), model: 'opamp', units, data, does });
const DUAL = ['OUT A', 'IN- A', 'IN+ A', 'V-', 'IN+ B', 'IN- B', 'OUT B', 'V+'], QUAD = ['OUT A', 'IN- A', 'IN+ A', 'V+', 'IN+ B', 'IN- B', 'OUT B', 'OUT C', 'IN- C', 'IN+ C', 'V-', 'IN+ D', 'IN- D', 'OUT D'];
const units = (...letters) => letters.map((l) => ({ plus: `IN+ ${l}`, minus: `IN- ${l}`, out: `OUT ${l}` }));
const regulator = (name, volts, drop, most, pins, top, does, look = 'to220') => ({ name, look, ...line(...pins), model: 'regulator', data: { volts, drop, most, top, watts: look === 'to220' ? 1.5 : 0.6, quiet: 0.004 }, does });
// 74HC, four gates of two inputs: the same pins for all but the 02.
const gates = (name, does, f, pins = ['1A', '1B', '1Y', '2A', '2B', '2Y', 'GND', '3Y', '3A', '3B', '4Y', '4A', '4B', 'VCC']) => ({ name, look: 'dip14', ...dip(pins), model: 'logic', does, data: { f, gates: [1, 2, 3, 4].map((n) => ({ in: [`${n}A`, `${n}B`], out: `${n}Y` })) } });
const SIX = ['1A', '1Y', '2A', '2Y', '3A', '3Y', 'GND', '4Y', '4A', '5Y', '5A', '6Y', '6A', 'VCC'];
const six = (name, does, f, schmitt) => ({ name, look: 'dip14', ...dip(SIX), model: 'logic', does, data: { f, schmitt, gates: [1, 2, 3, 4, 5, 6].map((n) => ({ in: [`${n}A`], out: `${n}Y` })) } });

// A board of pins: `out` is what each one is for the program, `supply` what it gives.
const S3 = ['3V3', '3V3.2', 'RST', '4', '5', '6', '7', '15', '16', '17', '18', '8', '3', '46', '9', '10', '11', '12', '13', '14', '5V', 'GND'];
const S3_ = ['GND.2', 'GND.3', '19', '20', '21', '47', '48', '45', '0', '35', '36', '37', '38', '39', '40', '41', '42', '2', '1', 'RX', 'TX', 'GND.4'];
const bare = (names) => Object.fromEntries(names.filter((n) => /^\d+$/.test(n)).map((n) => [n, Number(n)]));

export const PARTS = {
  ...shelf('Power', {
    battery9: { name: '9 V battery', look: 'battery9', off: true, ...polar, model: 'battery', values: { V: [9, 'V', 1, 30] }, data: { R: 1.5, most: 0.5 }, does: 'The usual supply of a small radio. About 500 mAh' },
    aa2: { name: '2 x AA batteries', look: 'aa2', off: true, ...polar, model: 'battery', values: { V: [3, 'V', 1, 30] }, data: { R: 0.3, most: 2 }, does: '3 volts in a holder, for transistors and low power logic' },
    aa4: { name: '4 x AA batteries', look: 'aa4', off: true, ...polar, model: 'battery', values: { V: [6, 'V', 1, 30] }, data: { R: 0.6, most: 2 }, does: '6 volts in a holder' },
    liion: { name: '18650 lithium cell', look: 'liion', off: true, ...polar, model: 'battery', values: { V: [3.7, 'V', 2.5, 4.3] }, data: { R: 0.06, most: 5 }, does: 'A rechargeable cell. It gives tens of amperes into a short: use one with its protection' },
    supply: { name: 'Bench supply', look: 'supply', off: true, ...polar, model: 'battery', values: { V: [5, 'V', 0, 30], limit: [1, 'A', 0.01, 5] }, data: { R: 0.02 }, does: 'A steady voltage with a limit on the current' },
    usb5: { name: 'Breadboard power module', look: 'mb102', off: true, pins: ['5V', '3V3', 'GND'], model: 'module5', data: { most: 0.7 }, shop: 'starter', does: '5 and 3.3 volts from a USB cable, on the long lines of the breadboard' },
  }),
  ...shelf('Resistors', {
    resistor: { name: 'Resistor', look: 'resistor', span: [3, 16], ...two, model: 'resistor', values: { ...ohm(), P: [0.25, 'W', 0.125, 5] }, find: 'metal film carbon 1/4 W', does: 'Limits the current: volts divided by ohms' },
    resistor5w: { name: 'Power resistor, 5 W', look: 'resistor5w', span: [8, 20], ...two, model: 'resistor', values: { ...ohm(10), P: [5, 'W', 2, 10] }, find: 'wirewound cement', does: 'For heavy currents. It gets hot' },
    dummy: { name: 'Dummy load, 50 Ω', look: 'dummy', off: true, ...two, model: 'resistor', values: { ...ohm(50), P: [5, 'W', 1, 100] }, find: 'rf termination', does: 'Takes the place of the aerial: a transmitter is tested on it, without going on the air' },
    trimmer: { name: 'Trimmer', look: 'trimmer', ...line('1', 'W', '3'), model: 'pot', values: { ...ohm(1e4), turn: [0.5, '', 0, 1] }, data: { watts: 0.25 }, find: 'preset potentiometer bias', does: 'A resistor set once with a screwdriver' },
    thermistor: { name: 'Thermistor, NTC', look: 'thermistor', span: [1, 8], ...two, model: 'ntc', values: { ...ohm(1e4), T: [25, '°C', -40, 125] }, data: { B: 3950 }, find: 'temperature sensor', does: 'Its resistance falls when it is warm' },
    ldr: { name: 'Light sensor, LDR', look: 'ldr', span: [1, 8], ...two, model: 'ldr', values: { lux: [300, 'lx', 0.1, 1e5] }, find: 'photoresistor GL5528', does: 'From a megohm in the dark to a few hundred ohms in the sun' },
  }),
  ...shelf('Capacitors', {
    ceramic: { name: 'Ceramic capacitor', look: 'ceramic', span: [1, 8], ...two, model: 'capacitor', values: { ...farad(1e-7), V: [50, 'V', 6, 3000] }, data: { Rs: 0.05 }, find: 'disc np0 c0g x7r bypass', does: 'Lets radio frequency through and stops direct current. 100 nF beside each chip' },
    film: { name: 'Film capacitor', look: 'film', span: [2, 9], ...two, model: 'capacitor', values: { ...farad(1e-8), V: [100, 'V', 50, 1000] }, data: { Rs: 0.02 }, find: 'polyester mylar polypropylene', does: 'Steady, for audio filters and oscillators' },
    mica: { name: 'Silver mica capacitor', look: 'mica', span: [2, 9], ...two, model: 'capacitor', values: { ...farad(1e-10), V: [500, 'V', 100, 1000] }, data: { Rs: 0.01 }, find: 'vfo filter', does: 'Hardly moves with temperature: for oscillators and filters of transmitters' },
    electrolytic: { name: 'Electrolytic capacitor', look: 'electrolytic', span: [1, 8], ...polar, model: 'capacitor', polar: true, values: { ...farad(1e-4), V: [25, 'V', 6.3, 450] }, data: { Rs: 0.2 }, find: 'elco aluminium', does: 'Much capacitance for supplies and audio. It has a right way round: the stripe is the minus' },
    tantalum: { name: 'Tantalum capacitor', look: 'tantalum', span: [1, 8], ...polar, model: 'capacitor', polar: true, values: { ...farad(1e-5), V: [16, 'V', 4, 50] }, data: { Rs: 0.5 }, does: 'Small and polarised. It may burn when it is the wrong way round' },
    varcap: { name: 'Tuning capacitor', look: 'varcap', off: true, pins: ['ROTOR', 'STATOR'], model: 'varcap', values: { C: [3.65e-10, 'F', 1e-11, 1e-9], turn: [0.5, '', 0, 1] }, data: { least: 0.04 }, find: 'variable polyvaricon air', does: 'With a coil it chooses the station: turn it and the circuit resonates elsewhere' },
    trimcap: { name: 'Trimmer capacitor', look: 'trimcap', span: [1, 3], ...two, model: 'varcap', values: { C: [3e-11, 'F', 1e-12, 2e-10], turn: [0.5, '', 0, 1] }, data: { least: 0.15 }, find: 'variable adjust', does: 'A few picofarads, set once: to put a crystal on its frequency' },
  }),
  ...shelf('Coils and crystals', {
    choke: { name: 'Inductor', look: 'choke', span: [3, 14], ...two, model: 'inductor', values: { ...henry(1e-4), Q: [60, '', 5, 400], I: [0.3, 'A', 0.01, 10] }, find: 'rf choke coil', does: 'Lets direct current through and stops radio frequency' },
    toroid: { name: 'Toroid coil', look: 'toroid', span: [2, 9], ...two, model: 'toroid', values: { N: [20, 'turns', 1, 200], AL: [4, 'nH/N²', 0.5, 5000], Q: [150, '', 10, 400] }, find: 't37 t50 ft37 ft50 amidon iron ferrite', does: 'Wound by hand: AL is 4 for a T50-6 yellow core, 3 for a T37-6, 4.9 for a T50-2 red, 350 for an FT37-43' },
    transformer: { name: 'RF transformer', look: 'transformer', pins: ['P1', 'P2', 'S1', 'S2'], at: [[0, 0], [2, 0], [0, -3], [2, -3]], model: 'transformer', values: { L: [1e-5, 'H', 1e-8, 1], ratio: [1, '', 0.01, 100], k: [0.98, '', 0.1, 0.999] }, find: 'balun 1:1 ifa coupling wideband', does: 'Two windings: it changes impedance and keeps direct current apart. ratio is secondary turns over primary' },
    ferrite: { name: 'Ferrite rod aerial', look: 'ferrite', off: true, pins: ['A', 'B', 'C', 'D'], model: 'ferrite', values: { L: [3.3e-4, 'H', 1e-6, 1e-2], uV: [1e4, 'µV', 0, 1e6], f: [1e6, 'Hz', 1e4, 3e7], tone: [1000, 'Hz', 0, 5000] }, find: 'loopstick medium wave am coil antenna', does: 'The coil of a medium wave radio and its aerial in one. A and B are the long winding, C and D the short one' },
    crystal: { name: 'Crystal', look: 'crystal', span: [2, 4], ...two, model: 'crystal', values: { f: [7.03e6, 'Hz', 3e4, 5e7] }, data: { Rs: 30, Cm: 1.5e-14, Cp: 5e-12 }, find: 'quartz hc49 xtal filter bfo', does: 'Resonates on one frequency and no other: for oscillators and narrow filters' },
  }),
  ...shelf('Diodes and LEDs', {
    d1n4148: { name: '1N4148', look: 'diodeglass', span: [3, 12], ...diode, model: 'diode', data: D(2.5e-9, 1.75, 0.6, 100, 4e-12, 0.3), find: 'silicon signal switching', does: 'The common fast diode, 0.6 V' },
    d1n34: { name: '1N34A germanium', look: 'diodeglass', span: [3, 14], ...diode, model: 'diode', data: D(2e-7, 1.3, 7, 60, 1e-12, 0.05), find: 'detector crystal radio oa90 aa119', does: 'Conducts from 0.2 V: the detector of a crystal radio' },
    bat43: { name: 'BAT43 Schottky', look: 'diodeglass', span: [3, 12], ...diode, model: 'diode', data: D(1e-7, 1.1, 5, 30, 7e-12, 0.2), find: 'detector mixer bat41 bat85', does: 'Fast, and conducts from 0.25 V: detectors and mixers' },
    d1n4007: { name: '1N4007', look: 'diodepower', span: [4, 14], ...diode, model: 'diode', data: D(7e-9, 1.8, 0.03, 1000, 1.5e-11, 1), find: 'rectifier', does: 'Rectifier, 1 A. Saves a radio from a battery the wrong way round' },
    d1n5819: { name: '1N5819 Schottky', look: 'diodepower', span: [4, 14], ...diode, model: 'diode', data: D(3e-6, 1.05, 0.04, 40, 1.1e-10, 1), find: 'rectifier low drop', does: 'Rectifier with a small drop, 0.3 V' },
    zener: { name: 'Zener diode', look: 'diodeglass', span: [3, 12], ...diode, model: 'zener', values: { V: [5.1, 'V', 2, 75] }, data: D(2e-9, 1.8, 3, 5.1, 5e-11, 0.1), find: 'bzx55 1n4733 reference', does: 'The other way round it holds a fixed voltage' },
    varicap: { name: 'Varicap BB112', look: 'to92two', ...line('A', 'K'), model: 'varicap', data: { ...D(1e-12, 1.1, 0.5, 12, 0, 0.05), C0: 6.2e-10, Vj: 2.5, m: 1.6 }, find: 'varactor tuning bb112 mv209', does: 'A capacitor tuned by a voltage, for a radio without a mechanical one' },
    led_red: { name: 'LED, red', ...led(1.85, '#ff2a1a', 630) }, led_green: { name: 'LED, green', ...led(2.1, '#35e04a', 565) }, led_yellow: { name: 'LED, yellow', ...led(2.0, '#ffc21a', 590) },
    led_blue: { name: 'LED, blue', ...led(3.0, '#2a66ff', 470) }, led_white: { name: 'LED, white', ...led(3.0, '#f4f6ff', 460) },
  }),
  ...shelf('Transistors', {
    q2n3904: npn('2N3904', ['E', 'B', 'C'], 6.7e-15, 200, 0.2, 0.6, 40, 3e8, 'NPN for everything small: amplifiers, oscillators, switches'),
    q2n3906: pnp('2N3906', ['E', 'B', 'C'], 1.4e-15, 180, 0.2, 0.6, 40, 2.5e8, 'The PNP brother of the 2N3904'),
    bc547: npn('BC547', ['C', 'B', 'E'], 1.8e-14, 300, 0.1, 0.5, 45, 3e8, 'The European NPN. Its legs are the other way from a 2N3904'),
    bc557: pnp('BC557', ['C', 'B', 'E'], 1.8e-14, 250, 0.1, 0.5, 45, 1.5e8, 'The European PNP'),
    q2n2222: npn('2N2222A', ['E', 'B', 'C'], 1.4e-14, 200, 0.8, 0.6, 40, 3e8, 'NPN for a little more current: drivers and small transmitters'),
    bf199: npn('BF199', ['C', 'E', 'B'], 4e-16, 90, 0.025, 0.5, 25, 5.5e8, 'NPN for radio frequency and intermediate frequency'),
    mpsh10: npn('MPSH10', ['B', 'E', 'C'], 7e-17, 80, 0.05, 0.35, 25, 6.5e8, 'NPN for VHF: oscillators and mixers'),
    bd139: { ...npn('BD139', ['E', 'C', 'B'], 1e-13, 100, 1.5, 1.25, 80, 1.9e8, 'NPN for a watt: audio and the last stage of a small transmitter'), look: 'to126' },
    j310: { name: 'J310', look: 'to92', ...line('D', 'S', 'G'), model: 'jfet', data: { Vp: -3.5, Idss: 0.035, most: 0.06, watts: 0.35, volts: 25, Cgs: 4e-12, Cgd: 2e-12 }, find: 'n channel vhf uhf vfo', does: 'JFET for radio: aerial amplifiers, mixers, steady oscillators' },
    bf245a: { name: 'BF245A', look: 'to92', ...line('G', 'S', 'D'), model: 'jfet', data: { Vp: -1.5, Idss: 0.004, most: 0.025, watts: 0.3, volts: 30, Cgs: 4e-12, Cgd: 1.1e-12 }, find: 'n channel', does: 'The JFET of European projects' },
    q2n3819: { name: '2N3819', look: 'to92', ...line('D', 'G', 'S'), model: 'jfet', data: { Vp: -3, Idss: 0.01, most: 0.02, watts: 0.35, volts: 25, Cgs: 4e-12, Cgd: 2e-12 }, find: 'n channel', does: 'JFET for radio and for inputs that must not load' },
    bs170: { name: 'BS170', look: 'to92', ...line('D', 'G', 'S'), model: 'mosfet', data: { sign: 1, Vt: 2.1, K: 0.25, most: 0.5, watts: 0.83, volts: 60, Cgs: 2.4e-11, Cgd: 7e-12 }, find: 'n channel qrp finals', does: 'MOSFET switch. Three of them are the last stage of many QRP transmitters' },
    q2n7000: { name: '2N7000', look: 'to92', ...line('S', 'G', 'D'), model: 'mosfet', data: { sign: 1, Vt: 2.1, K: 0.2, most: 0.2, watts: 0.4, volts: 60, Cgs: 2e-11, Cgd: 5e-12 }, find: 'n channel switch', does: 'MOSFET switch for logic. Its legs are the other way from a BS170' },
    irf510: { name: 'IRF510', look: 'to220', ...line('G', 'D', 'S'), model: 'mosfet', data: { sign: 1, Vt: 3.3, K: 1.3, most: 5.6, watts: 2, volts: 100, Cgs: 1.35e-10, Cgd: 2e-11 }, find: 'n channel hf amplifier', does: 'Power MOSFET, 5 watts and more on HF. It needs a heatsink' },
  }),
  ...shelf('Radio chips', {
    ne602: { name: 'NE602 / SA612', look: 'dip8', ...dip(['IN A', 'IN B', 'GND', 'OUT A', 'OUT B', 'OSC B', 'OSC E', 'VCC']), model: 'ne602', data: { volts: [4.5, 8], amps: 0.0024 }, find: 'mixer oscillator direct conversion gilbert sa602', does: 'Mixer and oscillator in one chip: the heart of a direct conversion receiver. 4.5 to 8 V' },
    ta7642: { name: 'TA7642', look: 'to92', ...line('GND', 'IN', 'OUT'), model: 'ta7642', data: { volts: [1.2, 3] }, find: 'mk484 zn414 am receiver trf', does: 'A medium wave receiver in three legs: a coil, a capacitor and an earphone make a radio. 1.5 V' },
    si5351: { name: 'Si5351A module', look: 'si5351', ...line('VIN', 'GND', 'SDA', 'SCL', 'CLK0', 'CLK1', 'CLK2'), model: 'si5351', values: { f0: [7e6, 'Hz', 0, 1.6e8], f1: [0, 'Hz', 0, 1.6e8], f2: [0, 'Hz', 0, 1.6e8] }, data: { volts: [3, 5.5], amps: 0.025, i2c: 0x60 }, find: 'vfo clock generator dds synthesizer', does: 'Three clocks from 8 kHz to 160 MHz, set by a program over I2C: the VFO of today’s kits' },
    ad8307: { name: 'AD8307', look: 'dip8', ...dip(['INM', 'COM', 'OFS', 'OUT', 'INT', 'ENB', 'VPS', 'INP']), model: 'ad8307', data: { volts: [2.7, 5.5], amps: 0.0075 }, find: 'log detector power meter s meter', does: 'Measures the power of a signal, 25 mV for each dB, to 500 MHz' },
  }),
  ...shelf('Amplifiers', {
    lm386: { name: 'LM386', look: 'dip8', ...dip(['GAIN', 'IN-', 'IN+', 'GND', 'OUT', 'VS', 'BYPASS', 'GAIN8']), model: 'lm386', data: { volts: [4, 12], amps: 0.004, most: 0.5, watts: 1.2 }, find: 'audio power speaker', does: 'Drives a small loudspeaker. 20 times, or 200 with 10 µF from pin 1 to 8' },
    lm358: opamp('LM358', DUAL, units('A', 'B'), { A: 1e5, f: 7e5, high: 1.5, low: 0.02, most: 0.03, volts: [3, 32], amps: 0.0007 }, 'Two operational amplifiers that work from one battery'),
    tl072: opamp('TL072', DUAL, units('A', 'B'), { A: 2e5, f: 3e6, high: 1.5, low: 1.5, most: 0.03, volts: [7, 36], amps: 0.0028 }, 'Two quiet amplifiers for audio, with an input that loads nothing'),
    ne5532: opamp('NE5532', DUAL, units('A', 'B'), { A: 1e5, f: 1e7, high: 1.5, low: 1.5, most: 0.038, volts: [6, 40], amps: 0.008 }, 'Two amplifiers of low noise: the audio of good receivers'),
    lm324: opamp('LM324', QUAD, units('A', 'B', 'C', 'D'), { A: 1e5, f: 1e6, high: 1.5, low: 0.02, most: 0.03, volts: [3, 32], amps: 0.0014 }, 'Four operational amplifiers in one chip'),
    mcp6002: opamp('MCP6002', DUAL, units('A', 'B'), { A: 2e5, f: 1e6, high: 0.02, low: 0.02, most: 0.02, volts: [1.8, 6], amps: 0.0002 }, 'Two amplifiers that go from rail to rail: right for 3.3 V'),
    lm393: { ...opamp('LM393', DUAL, units('A', 'B'), { A: 2e5, f: 3e6, open: true, most: 0.016, volts: [2, 36], amps: 0.0008 }, 'Two comparators. The output only pulls down: it needs a resistor to the plus'), find: 'comparator' },
  }),
  ...shelf('Regulators', {
    l7805: regulator('L7805', 5, 2, 1, ['IN', 'GND', 'OUT'], 35, 'Gives 5 V from 7 to 25. What is too much becomes heat'),
    l7808: regulator('L7808', 8, 2, 1, ['IN', 'GND', 'OUT'], 35, 'Gives 8 V: the steady supply of a VFO or an NE602 with a resistor'),
    l7812: regulator('L7812', 12, 2, 1, ['IN', 'GND', 'OUT'], 35, 'Gives 12 V from 14.5 or more'),
    l78l05: regulator('78L05', 5, 1.7, 0.1, ['OUT', 'GND', 'IN'], 30, 'A small 5 V, to 100 mA. Its legs are the other way from a 7805', 'to92'),
    l78l06: regulator('78L06', 6, 1.7, 0.1, ['OUT', 'GND', 'IN'], 30, 'A small 6 V, to 100 mA: right for an NE602', 'to92'),
    lm1117: regulator('LD1117V33', 3.3, 1.1, 0.8, ['GND', 'OUT', 'IN'], 15, 'Gives 3.3 V for an ESP32 from 5 V'),
    lm317: { name: 'LM317', look: 'to220', ...line('ADJ', 'OUT', 'IN'), model: 'regulator', data: { volts: 1.25, adjust: true, drop: 2, most: 1.5, top: 40, watts: 1.5, quiet: 0 }, find: 'adjustable', does: 'From 1.25 to 37 V, set by two resistors' },
  }),
  ...shelf('Timers and logic', {
    ne555: { name: 'NE555', look: 'dip8', ...dip(['GND', 'TRIG', 'OUT', 'RESET', 'CTRL', 'THRES', 'DISCH', 'VCC']), model: 'ne555', data: { volts: [4.5, 16], amps: 0.005, most: 0.2 }, find: 'timer oscillator', does: 'Timer: it blinks, beeps, sends Morse tones' },
    hc00: gates('74HC00', 'Four NAND gates. With a crystal, a small oscillator', 'nand'), hc08: gates('74HC08', 'Four AND gates', 'and'), hc32: gates('74HC32', 'Four OR gates', 'or'), hc86: gates('74HC86', 'Four XOR gates: a phase detector', 'xor'),
    hc02: gates('74HC02', 'Four NOR gates', 'nor', ['1Y', '1A', '1B', '2Y', '2A', '2B', 'GND', '3A', '3B', '3Y', '4A', '4B', '4Y', 'VCC']),
    hc04: six('74HC04', 'Six inverters: oscillators, buffers', 'not'), hc14: six('74HC14', 'Six inverters with a threshold: they clean the contacts of a key', 'not', true),
    hc74: { name: '74HC74', look: 'dip14', ...dip(['/CLR1', 'D1', 'CLK1', '/PR1', 'Q1', '/Q1', 'GND', '/Q2', 'Q2', '/PR2', 'CLK2', 'D2', '/CLR2', 'VCC']), model: 'flipflop', data: { volts: [2, 6] }, find: 'flip flop divider johnson quadrature sdr', does: 'Two flip-flops. They divide a clock by 4 into I and Q, for a software radio' },
  }),
  ...shelf('Switches and knobs', {
    button: { name: 'Push button', look: 'button', pins: ['1', '1b', '2', '2b'], at: [[0, 0], [2, 0], [0, -3], [2, -3]], model: 'switch', joined: [['1', '1b'], ['2', '2b']], values: { on: [0, '', 0, 1] }, hold: true, find: 'tactile key', does: 'Closes while it is pressed' },
    switch: { name: 'Slide switch', look: 'slideswitch', ...line('A', 'COM', 'B'), model: 'spdt', values: { on: [0, '', 0, 1] }, find: 'spdt toggle', does: 'Joins the middle to one side or the other' },
    key: { name: 'Morse key', look: 'morsekey', off: true, ...two, model: 'switch', values: { on: [0, '', 0, 1] }, hold: true, find: 'cw telegraph', does: 'For telegraphy: it closes while it is down' },
    pot: { name: 'Potentiometer', look: 'pot', ...line('1', 'W', '3'), at: [[0, 0], [2, 0], [4, 0]], model: 'pot', values: { ...ohm(1e4), turn: [0.5, '', 0, 1] }, data: { watts: 0.2 }, find: 'volume gain tuning', does: 'Volume, gain, tuning: the middle pin runs from one end to the other' },
    ky040: { name: 'Encoder module, KY-040', look: 'ky040', ...line('CLK', 'DT', 'SW', '+', 'GND'), model: 'encoder', data: { volts: [3, 5.5] }, find: 'rotary knob', does: 'A knob without an end, for the program of a board. It pushes too' },
    relay: { name: 'Relay, 5 V', look: 'relay', pins: ['COIL1', 'COIL2', 'COM', 'NC', 'NO'], at: [[0, 0], [0, -5], [3, 0], [6, 0], [6, -5]], model: 'relay', data: { R: 70, pull: 0.05, L: 0.05 }, find: 'srd-05vdc antenna switch', does: 'A switch moved by a current: aerial from receiver to transmitter. A diode across the coil' },
  }),
  ...shelf('Sound', {
    speaker: { name: 'Loudspeaker, 8 Ω', look: 'speaker', off: true, ...polar, model: 'sound', data: { R: 8, L: 1e-4, watts: 0.5 }, does: 'Half a watt' },
    headphones: { name: 'Headphones, 32 Ω', look: 'jack', off: true, ...polar, model: 'sound', data: { R: 32, L: 1e-4, watts: 0.1 }, find: 'jack 3.5 mm earphone', does: 'Loud enough with a few milliwatts' },
    earphone: { name: 'Crystal earphone', look: 'earphone', off: true, ...two, model: 'earphone', data: { R: 47000, C: 1.5e-8 }, find: 'piezo high impedance crystal radio', does: 'Hears microwatts and hardly loads: for a radio without a battery' },
    buzzer: { name: 'Buzzer, active', look: 'buzzer', span: [3, 3], ...polar, model: 'buzzer', data: { R: 200, volts: [3, 7] }, does: 'Beeps as long as it has its 5 V' },
    mic: { name: 'Electret microphone', look: 'mic', span: [1, 3], ...polar, model: 'mic', values: { mV: [10, 'mV', 0, 200], f: [1000, 'Hz', 20, 2e4] }, data: { amps: 0.0003 }, does: 'Needs a resistor of some kilohms to the supply' },
  }),
  ...shelf('Aerials and sockets', {
    aerial: { name: 'Aerial and earth', look: 'aerial', off: true, pins: ['ANT', 'EARTH'], model: 'aerial', values: { uV: [5e4, 'µV', 0, 1e6], f: [1e6, 'Hz', 1e4, 3e7], tone: [1000, 'Hz', 0, 5000] }, data: { R: 30, C: 2e-10 }, find: 'antenna wire long station', does: 'Ten metres of wire with a station on it: 200 pF and 30 Ω, modulated in AM by a tone' },
    coax: { name: '50 Ω aerial', look: 'bnc', off: true, pins: ['CENTRE', 'SHIELD'], model: 'generator', values: { f: [7.03e6, 'Hz', 1e3, 1e9], uV: [1000, 'µV', 0, 1e7] }, data: { R: 50, rms: true }, find: 'bnc sma dipole connector', does: 'A dipole at the end of its cable, with a signal on it' },
  }),
  ...shelf('Sensors', {
    bme280: { name: 'BME280 module', look: 'bme280', ...line('VIN', 'GND', 'SCL', 'SDA'), model: 'i2c', data: { volts: [3, 5.5], amps: 0.001, i2c: 0x76, wired: 'bme280' }, find: 'temperature humidity pressure weather', does: 'Temperature, humidity and pressure over I2C' },
    bmp280: { name: 'BMP280 module', look: 'bme280', ...line('VCC', 'GND', 'SCL', 'SDA', 'CSB', 'SDO'), model: 'i2c', data: { volts: [1.7, 3.6], amps: 0.001, i2c: 0x76, wired: 'bmp280' }, find: 'temperature pressure', does: 'Temperature and pressure over I2C. 3.3 V only' },
  }),
  ...shelf('Displays', {
    oled: { name: 'SSD1306 display, 128 x 64', look: 'oled', ...line('GND', 'VCC', 'SCL', 'SDA'), model: 'i2c', data: { volts: [3, 5.5], amps: 0.02, i2c: 0x3c, wired: 'ssd1306' }, find: 'oled 0.96 screen', does: 'The small screen of most kits, over I2C' },
    tft28: { name: 'ILI9341 display, 2.8 inch', look: 'tft28', off: true, pins: ['VCC', 'GND', 'CS', 'RESET', 'DC', 'SDI', 'SCK', 'LED', 'SDO'], model: 'spi', shop: 'display28', data: { volts: [3, 5.5], amps: 0.09, wired: 'ili9341' }, find: 'tft colour screen', does: 'Colour screen, 320 x 240, over SPI' },
  }),
  ...shelf('Boards', {
    esp32s3: { name: 'ESP32-S3 DevKit', look: 'esp32s3', pins: [...S3, ...S3_.toReversed()], at: [...S3.map((_, i) => [i, 0]), ...S3.map((_, i) => [21 - i, -9])], model: 'board', chip: 'esp32s3', gpio: { ...bare([...S3, ...S3_]), TX: 43, RX: 44 }, data: { high: 3.3, takes: 3.6, most: 0.04, supply: { '3V3': 3.3, '5V': 5 } }, find: 'devkitc wifi bluetooth', does: 'The board of most new radio projects. Its pins are for 3.3 V' },
    esp32c3: { name: 'ESP32-C3 SuperMini', look: 'esp32c3', ...dip(['5V', 'GND', '3V3', '4', '3', '2', '1', '0', '21', '20', '10', '9', '8', '7', '6', '5'], 6), model: 'board', chip: 'esp32c3', gpio: bare(['4', '3', '2', '1', '0', '21', '20', '10', '9', '8', '7', '6', '5']), data: { high: 3.3, takes: 3.6, most: 0.04, supply: { '3V3': 3.3, '5V': 5 } }, does: 'As small as a stamp. Its pins are for 3.3 V' },
    d1mini: { name: 'D1 mini, ESP8266', look: 'd1mini', ...dip(['RST', 'A0', 'D0', 'D5', 'D6', 'D7', 'D8', '3V3', '5V', 'GND', 'D4', 'D3', 'D2', 'D1', 'RX', 'TX'], 9), model: 'board', chip: 'esp8266', build: 'd1mini', gpio: { D0: 16, D5: 14, D6: 12, D7: 13, D8: 15, D4: 2, D3: 0, D2: 4, D1: 5, RX: 3, TX: 1, A0: 17 }, analogue: ['A0'], data: { high: 3.3, takes: 3.6, most: 0.012, supply: { '3V3': 3.3, '5V': 5 } }, find: 'wemos wifi', does: 'Small, with Wi-Fi. Its pins are for 3.3 V' },
    uno: { name: 'Arduino Uno', look: 'uno', off: true, pins: ['5V', '3V3', 'GND', 'GND.2', 'VIN', 'A0', 'A1', 'A2', 'A3', 'A4', 'A5', ...Array.from({ length: 14 }, (_, i) => `D${i}`), 'GND.3', 'AREF'], model: 'board', chip: 'atmega328p', build: 'uno', gpio: Object.fromEntries([...Array.from({ length: 14 }, (_, i) => [`D${i}`, i]), ...Array.from({ length: 6 }, (_, i) => [`A${i}`, 14 + i])]), analogue: ['A0', 'A1', 'A2', 'A3', 'A4', 'A5'], data: { high: 5, takes: 5.5, most: 0.04, supply: { '5V': 5, '3V3': 3.3 } }, find: 'atmega328p', does: 'The board everybody starts with. Its pins are for 5 V' },
  }),
  ...shelf('Instruments', {
    generator: { name: 'Signal generator', look: 'generator', off: true, ...polar, model: 'generator', values: { f: [1000, 'Hz', 0.01, 1e9], V: [1, 'V', 0, 20], offset: [0, 'V', -15, 15], square: [0, '', 0, 1] }, data: { R: 50 }, find: 'sine square test', does: 'A sine or a square wave of the frequency you say, to try a circuit. 50 Ω' },
  }),
};

/** The pins of a part with one name for its supply, as the verdicts say them. */
export const isGround = (pin) => /^(GND|V-|VSS|COM|EARTH|SHIELD)\b/i.test(pin), isSupply = (pin) => /^(VCC|VDD|V\+|VS|VIN|VPS|5V|3V3)$/i.test(pin);
