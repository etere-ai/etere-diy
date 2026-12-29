#!/usr/bin/env python3
"""Check circuit.json against docs/pins.md and write BOM.csv from it. SPDX-License-Identifier: MIT"""
import csv
import json
import pathlib
import re
import sys

here = pathlib.Path(__file__).resolve().parent
circuit = json.loads((here / "circuit.json").read_text())
parts, nets = circuit["parts"], circuit["nets"]
errors, seen = [], {}

for net, pins in nets.items():
    if len(pins) < 2:
        errors.append(f"net {net} has a single pin")
    for pin in pins:
        if pin in seen:
            errors.append(f"{pin} is on both {seen[pin]} and {net}")
        seen[pin] = net
        if pin.split(".")[0] not in parts:
            errors.append(f"{pin}: no such part")

for ref, part in parts.items():
    wired = [p for p in seen if p.split(".")[0] == ref]
    if part["kind"] in ("resistor", "capacitor", "inductor", "diode") and len(wired) != 2:
        errors.append(f"{ref} has {len(wired)} wired pins, wants 2")

chip_pins = {"U3": 16, "U4": 8, "U6": 14}
for ref, count in chip_pins.items():
    for n in range(1, count + 1):
        pin = f"{ref}.{n}"
        if pin not in seen and pin not in circuit["unconnected"]:
            errors.append(f"{pin} is left open and not declared")

text = (here.parents[1] / "docs" / "pins.md").read_text()
listed = re.search(r"The SDR build takes (.*)", text).group(1)
free = set()
for a, b in re.findall(r"\b(\d+)(?: to (\d+))?\b", listed.replace("GPIO", "")):
    free.update(range(int(a), int(b or a) + 1))
used = sorted(int(p[7:]) for p in seen if p.startswith("U1.GPIO"))
errors += [f"GPIO{n} is not the SDR's in docs/pins.md" for n in used if n not in free]

if errors:
    sys.exit("\n".join(errors))

rows = {}
for ref, part in parts.items():
    rows.setdefault((part["value"], part["kind"], part["note"]), []).append(ref)
with open(here / "BOM.csv", "w", newline="") as f:
    out = csv.writer(f)
    out.writerow(["quantity", "value", "kind", "references", "note"])
    for (value, kind, note), refs in rows.items():
        out.writerow([len(refs), value, kind, " ".join(refs), note])
    out.writerows(circuit["case"])
print(f"ok: {len(parts)} parts, {len(nets)} nets, GPIO {used}, BOM.csv written")
