#!/usr/bin/env python3
"""The boards wired by their makers: hardware/boards.json drawn as hardware/<board>/wiring.svg, and as tables in docs/pins.md.

A pin the firmware uses names its #define of firmware/main/board.h: the two are compared, both ways.
"""
import json
import re
import sys
from pathlib import Path
from xml.sax.saxutils import escape

HERE = Path(__file__).resolve().parent
ROW, PART, WIRE, CHIP, TOP, GAP = 24, 262, 90, 176, 104, 16
COLOURS = {"SPI": "#1f6fb2", "I2C": "#8a4bb0", "UART": "#b3541e", "I2S": "#4d7f2a", "RGB": "#1f6fb2", None: "#c98a12"}


def check(name, board):
    wrong, seen = [], {}
    code = (HERE.parent / "firmware/main/board.h").read_text().split(f"{board['block']}\n" if "block" in board else f'#define MODEL "{name}"')
    said = {}
    for part in board["left"] + board["right"]:
        for pin, gpio, *define in part["pins"]:
            if gpio in seen:
                wrong.append(f"{gpio}: {seen[gpio]} and {part['part']}")
            seen[gpio] = part["part"]
            for d in define:
                said.setdefault(d, []).append(gpio)
                if not part.get("used"):
                    wrong.append(f"{part['part']} is not said to be used")
    if len(code) == 1:
        if said:
            wrong.append("board.h does not have it")
        return wrong
    ours = re.split(r"#el|#endif", code[1])[0]
    there = {k: [int(n) for n in re.findall(r"-?\d+", re.sub(r"//.*", "", v))] for k, v in re.findall(r"#define PIN_(\w+) (.*)", ours)}
    there = {k: v for k, v in there.items() if v and v != [-1]}
    if there != said:
        wrong.append(f"board.h has {there}, boards.json {said}")
    return wrong


def draw(board):
    out = []
    tall = lambda side: sum(34 + ROW * len(p["pins"]) + GAP for p in board[side]) - GAP
    high = max(tall("left"), tall("right"))
    chip_x = 24 + PART + WIRE
    width, height = chip_x * 2 + CHIP, TOP + high + 84

    def text(x, y, s, size=13, anchor="start", weight=400, ink="#1c1c1c"):
        out.append(f'<text x="{x}" y="{y}" font-size="{size}" text-anchor="{anchor}" font-weight="{weight}" fill="{ink}">{escape(s)}</text>')

    text(24, 40, board["title"], 25, weight=700)
    text(24, 64, f"How it is wired inside. In colour, what {board['firmware']} uses; in grey, the rest of the board.", 13, ink="#5d5a50")
    out.append(f'<rect x="{chip_x}" y="{TOP - 12}" width="{CHIP}" height="{high + 24}" rx="10" fill="#22313f"/>')
    text(chip_x + CHIP / 2, TOP + high / 2 - 6, "ESP32-S3", 18, "middle", 700, "#fff")
    text(chip_x + CHIP / 2, TOP + high / 2 + 14, "GPIO", 12, "middle", 400, "#a9b8c4")
    for side in ("left", "right"):
        x = 24 if side == "left" else width - 24 - PART
        y = TOP + (high - tall(side)) / 2
        for part in board[side]:
            used, h = part.get("used"), 34 + ROW * len(part["pins"])
            colour = COLOURS[part.get("bus")] if used else "#a9a69c"
            ink = "#1c1c1c" if used else "#77746a"
            out.append(f'<rect x="{x}" y="{y}" width="{PART}" height="{h}" rx="8" fill="{"#fbf7ec" if used else "#f6f5f2"}" stroke="{colour}" stroke-width="{2 if used else 1}"/>')
            text(x + 12, y + 20, part["part"], 12.5, weight=700, ink=ink)
            if part.get("bus"):
                text(x + PART - 10, y + 20, part["bus"], 11, "end", 700, colour)
            for i, (pin, gpio, *_) in enumerate(part["pins"]):
                at = y + 40 + ROW * i
                near, far, anchor = (x + PART, chip_x, "end") if side == "left" else (x, chip_x + CHIP, "start")
                away = -12 if side == "left" else 12
                out.append(f'<path d="M{near} {at}H{far}" stroke="{colour}" stroke-width="{3 if used else 1.5}"/>')
                out.append(f'<circle cx="{near}" cy="{at}" r="4.5" fill="{colour}"/><circle cx="{far}" cy="{at}" r="4.5" fill="{colour}"/>')
                text(near + away, at + 4, pin, 12, anchor, ink=ink)
                text(far - away, at + 4, str(gpio), 13, "start" if side == "left" else "end", 700 if used else 400, "#fff" if used else "#8b99a5")
            y += h + GAP
    text(24, height - 34, f"Pins from: {board['source']}.", 11.5, ink="#5d5a50")
    text(24, height - 16, "Drawn by Andrea Piani, CERN-OHL-P-2.0. Everything here is wired by the maker: there is nothing to solder.", 11.5, ink="#5d5a50")
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height:g}" width="{width}" height="{height:g}" '
            f'font-family="Helvetica, Arial, sans-serif" role="img" aria-label="{escape(board["title"], {chr(34): "&quot;"})}, wiring and pins">'
            f'<rect width="100%" height="100%" fill="#fff"/>' + "\n".join(out) + "</svg>\n")


def table(board):
    rows = [(gpio, f"{part['part']}: {pin}", bool(part.get("used"))) for part in board["left"] + board["right"] for pin, gpio, *_ in part["pins"]]
    say = lambda some: "| Pin | Goes to |\n|---|---|\n" + "\n".join(f"| {g if isinstance(g, str) else f'GPIO{g}'} | {what} |" for g, what, _ in sorted(some, key=lambda r: (isinstance(r[0], str), r[0])))
    return (f"Used by {board['firmware']}:\n\n{say([r for r in rows if r[2]])}\n\n<details><summary>The rest of the board</summary>\n\n"
            f"{say([r for r in rows if not r[2]])}\n\n</details>")


boards, failed = json.loads((HERE / "boards.json").read_text()), False
pins = HERE.parent / "docs/pins.md"
page = pins.read_text()
for name, board in boards.items():
    problems = check(name, board)
    if problems:
        failed = True
        print(f"{name}:", *problems, sep="\n  ")
        continue
    (HERE / name).mkdir(exist_ok=True)
    (HERE / name / "wiring.svg").write_text(draw(board))
    page, found = re.subn(rf"(<!-- {name} -->\n).*?(\n<!-- /{name} -->)", lambda m: m[1] + table(board) + m[2], page, flags=re.S)
    if not found:
        failed = True
        print(f"{name}: docs/pins.md has no place for it")
    print(f"{name}: ok, {sum(len(p['pins']) for p in board['left'] + board['right'])} pins")
if not failed:
    pins.write_text(page)
sys.exit(failed)
