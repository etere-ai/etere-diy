#!/usr/bin/env python3
"""Draws schematic.svg from circuit.json. Every wire is checked against the netlist, and a pin no wire reaches gets the
name of its net: the drawing cannot say something else."""
import json
import sys
from pathlib import Path
from xml.sax.saxutils import escape

HERE = Path(__file__).resolve().parent
C = json.loads((HERE / "circuit.json").read_text())
NET = {pin: net for net, pins in C["nets"].items() for pin in pins}
INK, WIRE, NOTE = "#1c1c1c", "#0b6e4f", "#6a675c"
out, at, reached = [], {}, set()


def line(points, colour=INK, width=1.6):
    out.append(f'<path d="M{" L".join(f"{x} {y}" for x, y in points)}" fill="none" stroke="{colour}" stroke-width="{width}" stroke-linejoin="round"/>')


def words(x, y, s, size=11, anchor="start", ink=INK, weight=400):
    out.append(f'<text x="{x}" y="{y}" font-size="{size}" text-anchor="{anchor}" fill="{ink}" font-weight="{weight}">{escape(s)}</text>')


def pin(name, x, y, way):
    at[name] = (x, y, way)


def two(ref, x, y, upright=False, flip=False):
    """Resistor, capacitor, inductor or diode, 60 long: pin 1 at the left or at the top."""
    part = C["parts"][ref]
    kind = part["kind"]
    p = (lambda a, b: (x + b, y + a)) if upright else (lambda a, b: (x + a, y + b))
    if kind == "resistor":
        line([p(0, 0), p(15, 0)]), line([p(45, 0), p(60, 0)])
        line([p(15, -6), p(45, -6), p(45, 6), p(15, 6), p(15, -6)])
    elif kind == "capacitor":
        line([p(0, 0), p(27, 0)]), line([p(33, 0), p(60, 0)]), line([p(27, -9), p(27, 9)], width=2.2), line([p(33, -9), p(33, 9)], width=2.2)
    elif kind == "inductor":
        a, b = p(10, 0), p(50, 0)
        sweep = 0 if upright else 1
        steps = " ".join(f"a5 5 0 0 {sweep} {0 if upright else 10} {10 if upright else 0}" for _ in range(4))
        line([p(0, 0), a]), line([b, p(60, 0)])
        out.append(f'<path d="M{a[0]} {a[1]} {steps}" fill="none" stroke="{INK}" stroke-width="1.6"/>')
    else:
        a, b = (42, 18) if flip else (18, 42)
        line([p(0, 0), p(60, 0)]), line([p(a, -8), p(a, 8), p(b, 0), p(a, -8)]), line([p(b, -8), p(b, 8)], width=2.2)
    first, second = ("A", "K") if kind == "diode" else ("1", "2")
    if flip:
        first, second = second, first
    pin(f"{ref}.{first}", *p(0, 0), "u" if upright else "l")
    pin(f"{ref}.{second}", *p(60, 0), "d" if upright else "r")
    value = part["value"].replace(" C0G or film", "").replace(" C0G", "").replace(" film", "").replace(" 1%", "")
    if upright:
        words(x + 11, y + 27, ref, 10.5, weight=700), words(x + 11, y + 40, value, 10)
    else:
        words(x + 30, y - 13, f"{ref} {value}", 10.5, "middle", weight=700)


def box(ref, x, y, w, left, right, title, step=26, top=34):
    h = top + step * max(len(left), len(right)) - 4
    out.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="#f6f3ea" stroke="{INK}" stroke-width="1.8"/>')
    words(x + w / 2, y + 15, ref.split(":")[0], 11.5, "middle", weight=700)
    words(x + w / 2, y - 7, title, 11, "middle")
    for side, pins in (("l", left), ("r", right)):
        for i, entry in enumerate(pins):
            if entry is None:
                continue
            name, _, say = entry.partition("=")
            py = y + top + i * step
            px = x if side == "l" else x + w
            reach = -12 if side == "l" else 12
            line([(px, py), (px + reach, py)])
            words(px + (5 if side == "l" else -5), py + 4, say or name, 10, "start" if side == "l" else "end")
            pin(f"{ref.split(':')[0]}.{name}", px + reach, py, side)


def amp(ref, x, y, neg, pos, output):
    line([(x, y - 40), (x, y + 40), (x + 76, y), (x, y - 40)])
    words(x + 8, y - 11, "-", 15), words(x + 8, y + 20, "+", 14), words(x + 24, y + 4, ref, 11, weight=700)
    pin(f"{ref}.{neg}", x, y - 15, "l"), pin(f"{ref}.{pos}", x, y + 15, "l"), pin(f"{ref}.{output}", x + 76, y, "r")


def wire(*stops):
    """Pins by name, corners as (x, y) with None for "as before"."""
    nets = {NET[s] for s in stops if isinstance(s, str)}
    if len(nets) != 1:
        sys.exit(f"a wire joins {nets}: {stops}")
    points = []
    for s in stops:
        if isinstance(s, str):
            reached.add(s)
            points.append(at[s][:2])
        else:
            points.append((points[-1][0] if s[0] is None else s[0], points[-1][1] if s[1] is None else s[1]))
    line(points, WIRE, 1.8)


def dot(x, y):
    out.append(f'<circle cx="{x}" cy="{y}" r="3.2" fill="{WIRE}"/>')


def shunts(start, row, *refs):
    for ref in refs:
        dot(at[f"{ref}.1" if f"{ref}.1" in at else ref][0], row)


words(40, 44, "Etere SDR, receive only, 0.5 to 30 MHz", 24, weight=700)
words(40, 68, "Works in simulation. Nobody has built it yet.", 14, ink="#b3261e", weight=700)

# Aerial, clamp, 30 MHz low-pass
box("J1", 40, 126, 60, [], ["1", "2"], "Antenna", 80)
two("R1", 140, 160, True), two("C1", 160, 160), two("D1", 232, 160, True), two("D2", 298, 160, True, True), two("C2", 360, 160, True)
two("L1", 375, 160), two("C3", 445, 160, True), two("L2", 475, 160), two("C4", 545, 160, True)
box("SW1:a", 610, 126, 60, ["A"], ["A1", None, None, None, "A2", None, None, None, "A3"], "Low-pass, by hand", 26)
wire("J1.1", "R1.1", "C1.1"), wire("C1.2", "D1.A", "D2.K", "C2.1", "L1.1"), wire("L1.2", "C3.1", "L2.1"), wire("L2.2", "C4.1", "SW1.A")
for name, row, parts in (("LPF11", 264, "C5 L3 C6 L4 C7"), ("LPF3", 368, "C8 L5 C9 L6 C10")):
    a, l1, b, l2, c = parts.split()
    two(a, 710, row, True), two(l1, 750, row), two(b, 825, row, True), two(l2, 865, row), two(c, 940, row, True)
box("SW1:b", 1010, 126, 60, ["B1", None, None, None, "B2", None, None, None, "B3"], ["B"], "Same switch")
wire("SW1.A1", "SW1.B1")
for k, parts in (("2", "C5 L3 C6 L4 C7"), ("3", "C8 L5 C9 L6 C10")):
    a, l1, b, l2, c = parts.split()
    wire(f"SW1.A{k}", f"{a}.1", f"{l1}.1"), wire(f"{l1}.2", f"{b}.1", f"{l2}.1"), wire(f"{l2}.2", f"{c}.1", f"SW1.B{k}")

# Detector
two("C11", 1100, 160), two("R2", 1185, 160, True)
box("U3", 1260, 126, 130, ["7=7  1A", "9=9  2A", None, "14=14  S0", "2=2  S1", None, "16=16  VCC", "1=1  1OE", "15=15  2OE", "8=8  GND"],
    ["6=1B1  6", "10=2B1  10", None, "3=1B4  3", "13=2B4  13", None, None, None, None, None, "5=1B2  5", "11=2B2  11", None, "4=1B3  4", "12=2B3  12"], "SN74CBTLV3253, detector")
wire("SW1.B", "C11.1"), wire("C11.2", "R2.1", "U3.7"), wire("U3.9", (1232, None), (None, 160)), dot(1232, 160)
rows = {"DET_0": (160, "6", "10", "C14", "R5"), "DET_180": (238, "3", "13", "C17", "R6"), "DET_90": (420, "5", "11", "C15", "R9"), "DET_270": (498, "4", "12", "C16", "R10")}
for row, a, b, cap, r in rows.values():
    two(cap, 1440, row, True), two(r, 1480, row)
    wire(f"U3.{a}", f"{cap}.1", f"{r}.1"), wire(f"U3.{b}", (1418, None), (None, row)), dot(1418, row)

# Two differential amplifiers
for y, n1, n2, o, neg, pos, bias, back, cn, cp, rs, cs in ((199, "2", "3", "1", "R5", "R6", "R7", "R8", "C18", "C19", "R13", "C22"), (459, "6", "5", "7", "R9", "R10", "R11", "R12", "C20", "C21", "R14", "C23")):
    two(back, 1650, y - 74), two(cn, 1650, y - 112), two(bias, 1575, y + 39, True), two(cp, 1625, y + 39, True)
    amp("U4", 1640, y, n1, n2, o)
    two(rs, 1760, y), two(cs, 1840, y)
    wire(f"{neg}.2", (1600, None), (None, y - 15), f"U4.{n1}"), wire(f"{back}.1", (1600, None), (None, y - 39)), wire(f"{cn}.1", (1600, None), (None, y - 74))
    dot(1600, y - 39), dot(1600, y - 74)
    wire(f"{pos}.2", f"{bias}.1", f"{cp}.1"), wire(f"U4.{n2}", (1610, None), (None, y + 39)), dot(1610, y + 39)
    wire(f"U4.{o}", f"{rs}.1"), wire(f"{back}.2", (1738, None), (None, y)), wire(f"{cn}.2", (1738, None), (None, y - 74)), dot(1738, y), dot(1738, y - 74)
    wire(f"{rs}.2", f"{cs}.1")

box("U5", 1960, 165, 120, ["LIN", None, "SCK", "FMT", "MD0", "MD1", None, None, None, None, "RIN", None, "5V", "3V3", "GND"], ["BCK", "LRC", "OUT"], "PCM1808 module")
box("U1", 2200, 165, 150, ["GPIO42", "GPIO41", "GPIO40", None, "GPIO1", "GPIO2", None, "5V", "3V3", "GND"], [], "ESP32-S3-DevKitC-1, USB to the Mac")
wire("C22.2", "U5.LIN"), wire("C23.2", "U5.RIN"), wire("U5.BCK", "U1.GPIO42"), wire("U5.LRC", "U1.GPIO41"), wire("U5.OUT", "U1.GPIO40")

# Clocks
words(40, 640, "Clocks", 16, weight=700)
box("U2", 130, 680, 130, ["VIN", "GND", "SDA", "SCL"], ["CLK0", "CLK1", "CLK2"], "Si5351A module, 25 MHz")
two("R15", 330, 714), two("R16", 330, 766)
box("U6", 520, 680, 150, ["3=3  1CLK", "11=11  2CLK", "2=2  1D", "12=12  2D", None, "14=14  VCC", "7=7  GND"],
    ["5=1Q  5", "6=1/Q  6", "9=2Q  9", "8=2/Q  8", None, "1=1CLR  1", "4=1PRE  4", "10=2PRE  10", "13=2CLR  13"], "SN74LVC74A, a quarter turn apart")
wire("U2.CLK0", "R15.1"), wire("R15.2", "U6.3"), wire("U6.11", (470, None), (None, 714)), dot(470, 714), wire("U2.CLK2", "R16.1")

# Supply
words(860, 640, "Supply", 16, weight=700)
two("R18", 940, 714), two("C24", 1020, 714, True), two("C25", 1080, 714, True), two("R3", 1150, 714, True), two("R4", 1150, 790, True)
two("C12", 1220, 790, True), two("C13", 1280, 790, True)
two("R19", 1420, 714), two("C26", 1500, 714, True), two("C27", 1560, 714, True), two("C28", 1620, 714, True)
box("U4:p", 1740, 680, 70, ["8", None, "4"], [], "MCP6022, supply")
wire("R18.2", "C24.1", "C25.1", "R3.1"), wire("R3.2", "R4.1", "C12.1", "C13.1"), wire("R19.2", "C26.1", "C27.1", "C28.1")

for name, net in NET.items():
    if name not in at:
        sys.exit(f"{name} is not on the drawing")
    if name in reached:
        continue
    x, y, way = at[name]
    dx, dy = {"l": (-1, 0), "r": (1, 0), "u": (0, -1), "d": (0, 1)}[way]
    if net == "GND" and way == "d":
        for k, w in enumerate((10, 6, 2)):
            line([(x - w, y + 4 * k + 2), (x + w, y + 4 * k + 2)], width=1.8)
        line([(x, y), (x, y + 2)])
        continue
    line([(x, y), (x + 8 * dx, y + 8 * dy)], WIRE, 1.8)
    ink = "#b3261e" if net.startswith("+") else INK if net == "GND" else WIRE
    if way in "lr":
        words(x + 11 * dx, y + 4, net, 10.5, "end" if way == "l" else "start", ink, 700)
    else:
        words(x, y + (19 if way == "d" else -11), net, 10.5, "middle", ink, 700)
words(40, 970, f"{C['author']}, {C['licence']}. A name at the end of a wire is the net: same names are joined. Values not marked otherwise: ohm, farad, henry.", 12, ink=NOTE)
svg = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 2400 990" font-family="Helvetica, Arial, sans-serif" role="img" aria-label="Etere SDR schematic">'
       f'<rect width="100%" height="100%" fill="#fff"/>{"".join(out)}</svg>\n')
(HERE / "schematic.svg").write_text(svg)
print(f"ok: {len(at)} pins drawn, {len(NET)} in the netlist")
