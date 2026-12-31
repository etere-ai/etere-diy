#!/usr/bin/env python3
"""Checks the netlists of the boards wired by hand, those of the Knob and the Dial against docs/pins.md too, and draws them as wiring.svg.

The boards are drawn with their pins in the order printed on them, so the drawing is also the building plan.
"""
import json
import re
import sys
from pathlib import Path
from xml.sax.saxutils import escape

HERE = Path(__file__).resolve().parent
MODULES = json.loads((HERE / "common/modules.json").read_text())
FORBIDDEN = {"knob": {2, 8, 9}, "dial": {0, 3, 19, 20, *range(26, 39), 43, 44, 45, 46, 47, 48},
             # They decide how the ESP8266 starts; on the Uno, the two of the USB line.
             "d1mini": {"D3", "D4", "D8"}, "uno": {"RX0", "TX1"}}
STEP, PART_W, TOP = 24, 216, 96


def pins_of(part):
    m = MODULES[part["module"]]
    return [p["id"] for side in ("left", "right") for p in m.get(side, [])]


def check(c):
    wrong, seen = [], {}
    for net in c["nets"]:
        if len(net["pins"]) < 2:
            wrong.append(f"{net['name']}: one pin only")
        for pin in net["pins"]:
            if pin in seen:
                wrong.append(f"{pin}: in {seen[pin]} and in {net['name']}")
            seen[pin] = net["name"]
    for ref, part in c["parts"].items():
        idle = set(c["unconnected"].get(ref, []))
        for pin in pins_of(part):
            if (f"{ref}.{pin}" in seen) == (pin in idle):
                wrong.append(f"{ref}.{pin}: neither wired nor said to be free, or both")
    for pin in seen:
        ref, name = pin.split(".", 1)
        if name not in pins_of(c["parts"][ref]):
            wrong.append(f"{pin}: no such pin")

    if "pins_section" not in c:
        used = {p[3:] for p in seen if p.startswith("U1.")}
        return wrong + [f"not to be used: {p}" for p in used & FORBIDDEN[c["build"]]]
    used = {int(p[7:]) for p in seen if p.startswith("U1.GPIO")}
    text = (HERE.parent / "docs/pins.md").read_text()
    section = re.search(rf"## {c['pins_section']}:.*?(?=\n## |\Z)", text, re.S)[0]
    said = {int(n): row[1].strip() for row in re.findall(r"^\| GPIO([\d, ]+) \|(.*)\|$", section, re.M) for n in row[0].split(",")}
    said = {n: what for n, what in said.items() if "own" not in what}
    if used != set(said):
        wrong.append(f"docs/pins.md has {sorted(said)}, the netlist {sorted(used)}")
    if used & FORBIDDEN[c["build"]]:
        wrong.append(f"not to be used: {sorted(used & FORBIDDEN[c['build']])}")
    board = (HERE.parent / "firmware/main/board.h").read_text()
    dial, knob = board.split("#elif CONFIG_ETERE_DIAL")[1].split("#else")[0], board.split("#else")[1]
    code = re.sub(r"//.*", "", dial if c["build"] == "dial" else knob)
    wired = {int(n) for line in re.findall(r"#define PIN_(?!LED\b)\w+ (.*)", code) for n in re.findall(r"\d+", line)}
    if wired != used:
        wrong.append(f"board.h has {sorted(wired)}, the netlist {sorted(used)}")
    return wrong


def draw(c):
    out, where = [], {}
    net_of = {pin: net for net in c["nets"] for pin in net["pins"]}
    board = c["parts"]["U1"]
    m = MODULES[board["module"]]
    left, right = m["left"], m["right"]
    turned = "USB at the bottom" in m["view"]
    if turned:  # half a turn: the USB goes up, the two rows change side
        left, right = [p for p in reversed(m["right"])], [p for p in reversed(m["left"])]
    loops = [p for p in left if f"U1.{p['id']}" in net_of]
    bx, bw = 60 + 14 * len(loops), 190
    bh = STEP * len(right) + 24

    def label(x, y, s, size=13, anchor="start", weight=400, ink="#1c1c1c"):
        out.append(f'<text x="{x}" y="{y}" font-size="{size}" text-anchor="{anchor}" font-weight="{weight}" fill="{ink}">{escape(s)}</text>')

    def hole(x, y, wired):
        out.append(f'<circle cx="{x}" cy="{y}" r="5" fill="{"#d9a53a" if wired else "#efe6cf"}" stroke="#7a6a3c"/>')

    label(24, 38, f"{c['title']}, wiring", 24, weight=700)
    out.append(f'<rect x="{bx}" y="{TOP}" width="{bw}" height="{bh}" rx="8" fill="#22313f"/>')
    out.append(f'<rect x="{bx + bw / 2 - 26}" y="{TOP - 12}" width="52" height="26" rx="4" fill="#b9bfc4" stroke="#7d858b"/>')
    label(bx + bw / 2, TOP - 20, "USB to the Mac", 12, "middle")
    middle = TOP + bh / 2
    out.append(f'<text transform="translate({bx + bw / 2} {middle}) rotate(-90)" font-size="15" font-weight="700" text-anchor="middle" fill="#fff">{escape(board["label"])}</text>')
    for side, pins, x, anchor, dx in (("l", left, bx + 12, "start", 12), ("r", right, bx + bw - 12, "end", -12)):
        for i, p in enumerate(pins):
            y = TOP + 24 + i * STEP
            wired = f"U1.{p['id']}" in net_of
            hole(x, y, wired)
            label(x + dx, y + 4, p["print"], 12, anchor, 700 if wired else 400, "#fff" if wired else "#8b99a5")
            where[f"U1.{p['id']}"] = (x, y, side)

    lanes = c["nets"]
    lane_x = {n["name"]: bx + bw + 34 + i * 15 for i, n in enumerate(lanes)}
    px = bx + bw + 34 + len(lanes) * 15 + 26
    y = TOP - 4
    for ref, part in c["parts"].items():
        if ref == "U1":
            continue
        pins = MODULES[part["module"]]["right"]
        h = STEP * len(pins) + 34
        out.append(f'<rect x="{px}" y="{y}" width="{PART_W}" height="{h}" rx="8" fill="#f3f0e8" stroke="#5d5a50"/>')
        words = part["label"]
        cut = words.find(",") if len(words) > 30 else -1
        label(px + 12, y + 20, f"{ref}  {words[:cut] if cut > 0 else words}", 12.5, weight=700)
        for i, p in enumerate(pins):
            py = y + 40 + i * STEP
            wired = f"{ref}.{p['id']}" in net_of
            hole(px + 14, py, wired)
            label(px + 28, py + 4, p["print"] + ("" if wired else "  (not used)"), 12, ink="#1c1c1c" if wired else "#8d897d")
            where[f"{ref}.{p['id']}"] = (px + 14, py, "p")
        y += h + 14
    height = max(y, TOP + bh + 20 + 14 * len(loops)) + 40

    under = 0
    for net in lanes:
        lane, colour, ends = lane_x[net["name"]], net["colour"], []
        for pin in net["pins"]:
            x, py, side = where[pin]
            if side == "l":
                under += 1
                out_x, low = bx - 14 * under, TOP + bh + 12 + 14 * under
                path = f"M{x} {py}H{out_x}V{low}H{lane}"
                ends.append(low)
            else:
                path = f"M{x} {py}H{lane}"
                ends.append(py)
            out.append(f'<path d="{path}" fill="none" stroke="#fff" stroke-width="6" stroke-opacity=".75"/><path d="{path}" fill="none" stroke="{colour}" stroke-width="3"/>')
            if len(net["pins"]) > 2:
                out.append(f'<circle cx="{lane}" cy="{ends[-1]}" r="4.5" fill="{colour}"/>')
        out.append(f'<path d="M{lane} {min(ends)}V{max(ends)}" stroke="{colour}" stroke-width="3" stroke-linecap="round"/>')
    width = px + PART_W + 24
    label(24, height - 14, f"{c['author']}, {c['licence']}. Component side up. Simulated, not built yet.", 11.5, ink="#5d5a50")
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" width="{width}" height="{height}" '
            f'font-family="Helvetica, Arial, sans-serif" role="img" aria-label="{escape(c["title"])} wiring">'
            f'<rect width="100%" height="100%" fill="#fff"/>' + "\n".join(out) + "</svg>\n")


failed = False
for build in ("knob", "dial", "d1mini", "uno"):
    circuit = json.loads((HERE / build / "circuit.json").read_text())
    problems = check(circuit)
    if problems:
        failed = True
        print(f"{build}:", *problems, sep="\n  ")
        continue
    (HERE / build / "wiring.svg").write_text(draw(circuit))
    print(f"{build}: ok, {len(circuit['nets'])} nets")
sys.exit(failed)
