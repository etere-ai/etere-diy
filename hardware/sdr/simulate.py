#!/usr/bin/env python3
"""Simulates the SDR's receiving path with ngspice, with the values of circuit.json. Writes RESULTS.md.

From the antenna to the two outputs that go to the ADC: low-pass, sampling detector (switches of 5 ohm, break before
make 1 ns), differential amplifiers (10 MHz gain-bandwidth). Not simulated: noise, overload, the clock's own noise, the
ADC, the layout. Needs ngspice only. About a minute.
"""
import json
import math
import re
import subprocess
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
PARTS = json.loads((HERE / "circuit.json").read_text())["parts"]
UNIT = {"p": 1e-12, "n": 1e-9, "u": 1e-6, "R": 1, "k": 1e3}
FILTERS = {30: "", 11: "C5 L3 C6 L4 C7", 3.5: "C8 L5 C9 L6 C10"}


def value(ref):
    number, unit = re.match(r"([\d.]+)([pnuRk])", PARTS[ref]["value"]).groups()
    return float(number) * UNIT[unit]


def path(low_pass):
    rows, node = ["L1 rf m1 %g" % value("L1"), "L2 m1 lp %g" % value("L2"),
                  *(f"{c} {n} 0 {value(c)}" for c, n in (("C2", "rf"), ("C3", "m1"), ("C4", "lp")))], "lp"
    if low_pass != 30:
        a, l1, b, l2, c = FILTERS[low_pass].split()
        rows += [f"{a} lp 0 {value(a)}", f"{l1} lp m2 {value(l1)}", f"{b} m2 0 {value(b)}", f"{l2} m2 sel {value(l2)}", f"{c} sel 0 {value(c)}"]
        node = "sel"
    return rows, node


def spice(text):
    with tempfile.TemporaryDirectory() as tmp:
        Path(tmp, "a.cir").write_text(text.replace("OUT", f"{tmp}/out"))
        run = subprocess.run(["ngspice", "-b", "a.cir"], cwd=tmp, capture_output=True, text=True, timeout=300)
        out = Path(tmp, "out")
        if not out.exists():
            raise SystemExit(run.stdout[-2000:] + run.stderr[-2000:])
        return [[float(x) for x in line.split()] for line in out.read_text().splitlines()]


def loss(low_pass, freqs):
    """The filter alone between 50 ohm and 50 ohm, in dB."""
    rows, node = path(low_pass)
    text = "\n".join(["* filter", "V1 a 0 AC 2", "Rs a rf 50", *rows, f"Rl {node} 0 50", ".control", "set wr_singlescale",
                      f"ac dec 400 100k 200meg", f"wrdata OUT vdb({node})", ".endc", ".end"])
    table = spice(text)
    return [min(table, key=lambda r: abs(math.log(r[0] / f)))[1] for f in freqs]


def receive(tune, offset, low_pass=30, uv=100, harmonic=1, skew=0.0, span=None):
    """A carrier at harmonic * tune + offset. Gives (I, Q) as complex amplitudes over the antenna's EMF."""
    rows, node = path(low_pass)
    period, wait, gap = 1 / tune, 250e-6, 1e-9
    span = span or max(2 / abs(offset), 100e-6)
    span = round(span * abs(offset)) / abs(offset)
    clocks, switches = [], []
    for i in range(4):
        start = i * period / 4 + gap / 2 + skew * (i % 2)
        clocks.append(f"Vc{i} c{i} 0 PULSE(0 1 {start} 0.5n 0.5n {period / 4 - gap - 0.5e-9} {period})")
        switches += [f"S{i}a det d{i} c{i} 0 sw", f"S{i}b det d{i} c{i} 0 sw"]
    amps = []
    for n, (neg, pos, rn, rp, bias, back, cb, cp) in enumerate([("d0", "d2", "R5", "R6", "R7", "R8", "C18", "C19"), ("d1", "d3", "R9", "R10", "R11", "R12", "C20", "C21")]):
        amps += [f"Rn{n} {neg} n{n} {value(rn)}", f"Rp{n} {pos} p{n} {value(rp)}", f"Rb{n} p{n} ref {value(bias)}", f"Rf{n} n{n} o{n} {value(back)}",
                 f"Cf{n} n{n} o{n} {value(cb)}", f"Cp{n} p{n} ref {value(cp)}",
                 f"Ga{n} 0 x{n} p{n} n{n} {2 * math.pi * 10e6 * 1e-9}", f"Ca{n} x{n} 0 1n", f"Ra{n} x{n} 0 1e8", f"Eo{n} o{n} ref x{n} 0 1"]
    text = "\n".join([
        "* receiver", f"V1 a 0 SIN(0 {uv * 1e-6} {harmonic * tune + offset})", "Rs a in 50", f"C1 in rf {value('C1')}", *rows, f"C11 {node} det {value('C11')}",
        f"R2 det ref {value('R2')}", "Vref ref 0 2", *clocks, *switches, ".model sw SW(vt=0.5 vh=0.05 ron=5 roff=10meg)",
        *(f"Cd{i} d{i} 0 {value(f'C{14 + i}')} IC=2" for i in range(4)), *amps,
        ".options reltol=1e-4 abstol=1e-13 vntol=1e-9 method=gear", ".control", "set wr_singlescale",
        f"tran {period / 40} {wait + span} {wait} {period / 40}", "linearize v(o0) v(o1)", "wrdata OUT v(o0) v(o1)", ".endc", ".end"])
    # linearize puts the samples at equal distance
    table = spice(text)
    table = [r for r in table if r[0] >= wait][: round(span / (period / 40))]
    n, w = len(table), 2 * math.pi * offset
    return [2 / n * sum(complex(math.cos(w * r[0]), -math.sin(w * r[0])) * r[k] for r in table) / (uv * 1e-6) for k in (1, 2)]


def db(x):
    return 20 * math.log10(max(abs(x), 1e-12))


def sides(iq):
    """The two sidebands of I + jQ: the wanted one and its mirror image."""
    i, q = iq
    a, b = abs(i + 1j * q) / 2, abs(i - 1j * q) / 2
    return max(a, b), min(a, b)


if __name__ == "__main__":
    jobs = {}
    with ThreadPoolExecutor(4) as pool:
        for f, lp in ((1.8e6, 3.5), (3.5e6, 3.5), (7.1e6, 11), (14.1e6, 30), (28.1e6, 30)):
            jobs["band", f, lp] = pool.submit(receive, f, 12e3, lp)
        for off in (3e3, 24e3, 40e3, 100e3):
            jobs["width", off] = pool.submit(receive, 7.1e6, off, 11)
        for lp in (30, 11):
            jobs["third", lp] = pool.submit(receive, 7.1e6, 12e3, lp, 100, 3)
        jobs["skew"] = pool.submit(receive, 14.1e6, 12e3, 30, 100, 1, 0.5e-9)
    got = {k: j.result() for k, j in jobs.items()}

    out = ["# What the simulation says", "", "Made by `simulate.py` (ngspice), with the values of `circuit.json`. Nobody has measured a real one.", "",
           "| Low-pass | Loss at 1.8 | 3.6 | 7.1 | 14.2 | 21.3 | 28.5 | 42.6 | 88 MHz |", "|---|---|---|---|---|---|---|---|---|"]
    freqs = [1.8e6, 3.6e6, 7.1e6, 14.2e6, 21.3e6, 28.5e6, 42.6e6, 88e6]
    for lp in (30, 11, 3.5):
        out.append(f"| {lp} MHz | " + " | ".join(f"{-x:.1f} dB" for x in loss(lp, freqs)) + " |")
    out += ["", "| Tuned to | Low-pass | Gain, antenna EMF to ADC | Mirror image |", "|---|---|---|---|"]
    for k, iq in got.items():
        if k[0] == "band":
            good, bad = sides(iq)
            out.append(f"| {k[1] / 1e6:g} MHz | {k[2]} MHz | {db(good):.1f} dB | {db(bad) - db(good):.0f} dB |")
    base = db(sides(got["band", 7.1e6, 11])[0])
    out += ["", "| Away from the centre | Level, against 12 kHz |", "|---|---|"]
    for k, iq in got.items():
        if k[0] == "width":
            out.append(f"| {k[1] / 1e3:g} kHz | {db(sides(iq)[0]) - base:+.1f} dB |")
    third = {k[1]: db(sides(iq)[0]) for k, iq in got.items() if k[0] == "third"}
    good, bad = sides(got["skew"])
    gain = 10 ** (base / 20)
    out += ["", f"- Tuned to 7.1 MHz, a station at 21.3 MHz comes through {base - third[30]:.0f} dB weaker with the 30 MHz low-pass and {base - third[11]:.0f} dB weaker with the 11 MHz one.",
            f"- Half a nanosecond between the two phases, at 14.1 MHz, leaves a mirror image at {db(bad) - db(good):.0f} dB. The app can correct it.",
            f"- The ADC is full (1.5 V peak) with {1.5 / gain * 1e3:.0f} mV of EMF at the antenna, {20 * math.log10(1.5 / gain / 2 / math.sqrt(2) / 0.2236):.0f} dBm.", ""]
    (HERE / "RESULTS.md").write_text("\n".join(out))
    print("\n".join(out))
