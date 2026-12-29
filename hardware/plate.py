#!/usr/bin/env python3
"""The aluminium front plates of the Dial, the Knob and the SDR: hardware/<build>/plate/.

    pip install fonttools && hardware/plate.py

One drawing for each, as DXF and SVG for whoever cuts and prints metal, and as Gerber for a maker of circuit boards, when KiCad 10 is
there. Layer CUT is the outline and the holes, layer PRINT the white: letters as outlines, no font needed. Millimetres, seen from the front.
"""
import json
import math
import shutil
import subprocess
import sys
import uuid
import zipfile
from functools import lru_cache
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from front import EDGE, HOLE, PANELS, PLATE, ROUND, TICKS, screws  # noqa: E402

CLI = Path("/Applications/KiCad.app/Contents/MacOS/kicad-cli")
CUTTER = 1.6                    # the smallest that makers of aluminium boards use
NUT = 16                        # the encoder's nut holds the printed front: the plate lets it through, under the knob
LIP = 1.5                       # how much the window is larger than the bezel's own opening, for the bezel's lip
SOCKET, SWITCH = 9.6, 10.2      # the SDR's BNC and rotary switch
SCREW = 3.4


def rounded(x, y, w, h, r):
    """About x, y, counter-clockwise: x, y and the bulge of the side that starts there, as DXF wants it."""
    b, (a, c) = math.tan(math.pi / 8), (w / 2, h / 2)
    corners = [(a - r, -c, b), (a, r - c, 0), (a, c - r, b), (a - r, c, 0), (r - a, c, b), (-a, c - r, 0), (-a, r - c, b), (r - a, -c, 0)]
    return [(x + p, y + q, k) for p, q, k in corners]


def switch_hole(x, y):
    """A cutter leaves its own radius in a corner and an MX switch wants 0.3 at most: so it goes a little past each corner."""
    r, a = CUTTER / 2, HOLE / 2
    # The circle passes through the corner and crosses both sides 2 * r / sqrt(2) before it.
    d = r * math.sqrt(2)
    out = []
    for sx, sy in ((1, -1), (1, 1), (-1, 1), (-1, -1)):
        near, far = (sx * (a - d), sy * a), (sx * a, sy * (a - d))
        first, last = (near, far) if sx * sy < 0 else (far, near)
        out += [(x + first[0], y + first[1], 1), (x + last[0], y + last[1], 0)]
    return out


def cuts(name):
    """The outline first, then the holes: closed paths, or circles as (x, y, diameter)."""
    p = PANELS[name]
    w, h, _ = p["size"]
    out = [rounded(w / 2, h / 2, w - 2 * EDGE, h - 2 * EDGE, ROUND)]
    out += [(x, y, SCREW) for x, y in screws(w, h)] + [switch_hole(x, y) for x, y, _ in p["keys"]]
    out.append((*p["knob"], SWITCH if "aerial" in p else NUT))
    if "aerial" in p:
        out.append((*p["aerial"], SOCKET))
    if "window" in p:
        x, y, ww, wh = p["window"]
        out.append(rounded(x, y, ww + 1 + 2 * LIP, wh + 1 + 2 * LIP, 1))
    return out


def flat(path, steps=12):
    """A path of `cuts` as plain points."""
    if len(path) == 3 and not isinstance(path[0], tuple):
        x, y, d = path
        return [(x + d / 2 * math.cos(math.tau * i / 96), y + d / 2 * math.sin(math.tau * i / 96)) for i in range(96)]
    out = []
    for (x0, y0, b), (x1, y1, _) in zip(path, path[1:] + path[:1]):
        out.append((x0, y0))
        if b:
            turn = 4 * math.atan(b)
            k = (1 - b * b) / (4 * b)
            cx, cy = (x0 + x1) / 2 - k * (y1 - y0), (y0 + y1) / 2 + k * (x1 - x0)
            r, a = math.hypot(x0 - cx, y0 - cy), math.atan2(y0 - cy, x0 - cx)
            out += [(cx + r * math.cos(a + turn * i / steps), cy + r * math.sin(a + turn * i / steps)) for i in range(1, steps)]
    return out


@lru_cache
def font(weight):
    from fontTools.ttLib import TTFont
    f = TTFont(HERE / f"fonts/BarlowCondensed-{weight}.ttf")
    return f, f.getGlyphSet(), f.getBestCmap()


def lettering(words, x, y, high, align, spacing, weight):
    """Closed outlines, the capitals `high` and their middle at y."""
    from fontTools.pens.basePen import BasePen
    f, glyphs, letters = font(weight)
    k = high / f["OS/2"].sCapHeight
    gap = 0.5 * spacing * f["head"].unitsPerEm     # as Blender spaces them in render.py

    class Points(BasePen):
        def __init__(self, at):
            super().__init__(glyphs)
            self.at, self.paths = at, []

        def _moveTo(self, p):
            self.paths.append([p])

        def _lineTo(self, p):
            self.paths[-1].append(p)

        def _curveToOne(self, a, b, c):
            p = self.paths[-1][-1]
            for i in range(1, 7):
                t, s = i / 6, 1 - i / 6
                self.paths[-1].append(tuple(s ** 3 * p[n] + 3 * s * s * t * a[n] + 3 * s * t * t * b[n] + t ** 3 * c[n] for n in (0, 1)))

    pens, at = [], 0
    for letter in words:
        pens.append(Points(at))
        glyphs[letters[ord(letter)]].draw(pens[-1])
        at += glyphs[letters[ord(letter)]].width + gap
    left = x - (at - gap) * k / 2 if align == "middle" else x
    out = []
    for pen in pens:
        for path in pen.paths:
            path = [(left + (px + pen.at) * k, y + (py - f["OS/2"].sCapHeight / 2) * k) for px, py in path]
            out.append(path[:-1] if math.dist(path[0], path[-1]) < 1e-6 else path)
    return out


def white(name):
    """What is printed: the marks round the knob and the words, as groups of closed outlines."""
    p = PANELS[name]
    small, (x, y) = p.get("small", 1), p["knob"]
    marks = [(math.tau * i / 48, i % 4 == 0) for i in range(48)] if small == 1 else [(math.radians(60 + 30 * i), True) for i in range(3)]   # the filter switch has three ways
    out = []
    for a, long in marks:
        near, far, d = TICKS[0] * small, (TICKS[1] + long) * small, 0.16 if long else 0.1
        c, s = math.cos(a), math.sin(a)
        out.append([[(x + c * q - s * e, y + s * q + c * e) for q, e in ((near, -d), (far, -d), (far, d), (near, d))]])
    for wx, wy, high, words, align, spacing in p["words"]:
        out.append(lettering(words, wx, wy, high, align, spacing, "Bold" if high > 3 else "SemiBold"))
    return out


def area(path):
    return sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(path, path[1:] + path[:1])) / 2


def within(p, path):
    odd = False
    for (x0, y0), (x1, y1) in zip(path, path[1:] + path[:1]):
        if (y0 > p[1]) != (y1 > p[1]) and p[0] < x0 + (p[1] - y0) * (x1 - x0) / (y1 - y0):
            odd = not odd
    return odd


def seamed(paths):
    """Outlines without holes, for KiCad: each hole is joined to what surrounds it by a cut of no width."""
    outer = {i: list(p) for i, p in enumerate(paths) if not any(within(p[0], q) for q in paths if q is not p)}
    for hole in (p for i, p in enumerate(paths) if i not in outer):
        ring = outer[next(i for i in outer if within(hole[0], paths[i]))]
        if area(hole) * area(ring) > 0:
            hole = hole[::-1]
        i, j = min(((i, j) for i in range(len(ring)) for j in range(len(hole))), key=lambda t: math.dist(ring[t[0]], hole[t[1]]))
        ring[i + 1:i + 1] = hole[j:] + hole[:j + 1] + [ring[i]]
    return list(outer.values())


def dxf(name):
    """Release 12, which everything reads."""
    out = ["0", "SECTION", "2", "HEADER", "9", "$ACADVER", "1", "AC1009", "9", "$INSUNITS", "70", "4", "0", "ENDSEC", "0", "SECTION", "2", "TABLES",
           "0", "TABLE", "2", "LAYER", "70", "2"]
    for layer, colour in (("CUT", 1), ("PRINT", 5)):
        out += ["0", "LAYER", "2", layer, "70", "0", "62", str(colour), "6", "CONTINUOUS"]
    out += ["0", "ENDTAB", "0", "ENDSEC", "0", "SECTION", "2", "ENTITIES"]

    def closed(layer, path):
        out.extend(["0", "POLYLINE", "8", layer, "66", "1", "70", "1", "10", "0", "20", "0", "30", "0"])
        for x, y, *bulge in path:
            out.extend(["0", "VERTEX", "8", layer, "10", f"{x:.4f}", "20", f"{y:.4f}", "30", "0", "42", f"{bulge[0] if bulge else 0:.6f}"])
        out.extend(["0", "SEQEND", "8", layer])

    for c in cuts(name):
        if isinstance(c[0], tuple):
            closed("CUT", c)
        else:
            out += ["0", "CIRCLE", "8", "CUT", "10", f"{c[0]:.4f}", "20", f"{c[1]:.4f}", "30", "0", "40", f"{c[2] / 2:.4f}"]
    for group in white(name):
        for path in group:
            closed("PRINT", path)
    return "\n".join([*out, "0", "ENDSEC", "0", "EOF", ""])


def svg(name):
    w, h, _ = PANELS[name]["size"]
    way = lambda paths: "".join("M" + "L".join(f"{x:.3f} {h - y:.3f}" for x, y in p) + "Z" for p in paths)
    metal = way([flat(c, 24) for c in cuts(name)])
    print_ = way([p for group in white(name) for p in group])
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}mm" height="{h}mm" viewBox="0 0 {w} {h}">\n'
            f'<path id="CUT" fill="#4c5057" fill-rule="evenodd" stroke="#c00" stroke-width="0.05" d="{metal}"/>\n'
            f'<path id="PRINT" fill="#fff" fill-rule="evenodd" d="{print_}"/>\n</svg>\n')


def board(name):
    """KiCad's own file. Its y goes down."""
    w, h, _ = PANELS[name]["size"]
    at = lambda x, y: f"{x + 20:.4f} {h - y + 20:.4f}"
    ids = (uuid.uuid5(uuid.NAMESPACE_URL, f"etere-{name}-plate-{i}") for i in range(10 ** 6))
    line = lambda what, layer="Edge.Cuts": f'  ({what} (stroke (width 0.05) (type solid)) (layer "{layer}") (uuid "{next(ids)}"))'
    out = ['(kicad_pcb (version 20241229) (generator "etere_plate")', f"  (general (thickness {PLATE}))", '  (paper "A4")',
           f'  (title_block (title "Etere {name.title()}, front plate") (company "Andrea Piani, CERN-OHL-P-2.0"))',
           '  (layers (0 "F.Cu" signal) (2 "B.Cu" signal) (5 "F.SilkS" user) (7 "B.SilkS" user) (1 "F.Mask" user) (3 "B.Mask" user) (25 "Edge.Cuts" user))',
           '  (net 0 "")']
    for c in cuts(name):
        if not isinstance(c[0], tuple):
            x, y, d = c
            out.append(line(f"gr_circle (center {at(x, y)}) (end {at(x + d / 2, y)}) (fill no)"))
            continue
        for (x0, y0, b), (x1, y1, _) in zip(c, c[1:] + c[:1]):
            if b:
                # The bulge is the height of the arc over half its chord.
                mx, my = (x0 + x1) / 2 + b * (y1 - y0) / 2, (y0 + y1) / 2 - b * (x1 - x0) / 2
                out.append(line(f"gr_arc (start {at(x0, y0)}) (mid {at(mx, my)}) (end {at(x1, y1)})"))
            else:
                out.append(line(f"gr_line (start {at(x0, y0)}) (end {at(x1, y1)})"))
    for group in white(name):
        for path in seamed(group):
            out.append(f'  (gr_poly (pts {" ".join(f"(xy {at(x, y)})" for x, y in path)}) (stroke (width 0) (type solid)) (fill yes) (layer "F.SilkS") (uuid "{next(ids)}"))')
    return "\n".join([*out, ")", ""])


def gerber(name, out):
    file = out / f"etere-{name}-plate.kicad_pcb"
    file.write_text(board(name))
    report, maker = out / "check.json", out / "gerber"
    run = lambda *a: subprocess.run([str(CLI), "pcb", *map(str, a)], capture_output=True, text=True)
    done = run("drc", "--format", "json", "--severity-all", "-o", report, file)
    if not report.exists():
        sys.exit(f"{name}: KiCad does not read the plate: {done.stdout}{done.stderr}")
    said = json.loads(report.read_text())
    report.unlink()
    wrong = [f"{x['severity']} {x['type']}: {x['description']}" for x in said["violations"]]
    if wrong:
        sys.exit(f"{name}: " + "\n  ".join(wrong))
    for what in (("gerbers", "--layers", "F.Cu,F.Mask,F.SilkS,Edge.Cuts"), ("drill",)):
        done = run("export", *what, "-o", f"{maker}/", file)
        if done.returncode:
            sys.exit(f"{name}: {done.stdout}{done.stderr}")
    with zipfile.ZipFile(out / f"etere-{name}-plate-gerber.zip", "w", zipfile.ZIP_DEFLATED) as z:
        for f in sorted(maker.iterdir()):
            z.writestr(zipfile.ZipInfo(f.name, (2026, 12, 28, 0, 0, 0)), f.read_bytes(), zipfile.ZIP_DEFLATED)
    shutil.rmtree(maker)
    for junk in out.glob("*.kicad_pr?"):
        junk.unlink()


def check(name):
    """Holes inside the outline and apart from each other, white on metal."""
    outline, *holes = [flat(c, 24) for c in cuts(name)]
    gap = lambda a, b: min(math.dist(p, q) for p in a for q in b)
    for i, one in enumerate(holes):
        assert all(within(p, outline) for p in one) and gap(one, outline) > 1.5, f"{name}: hole {i} is too near the edge"
        for two in holes[i + 1:]:
            assert gap(one, two) > 2, f"{name}: two holes with less than 2 mm between them"
    for group in white(name):
        for path in group:
            assert all(within(p, outline) and not any(within(p, h) for h in holes) for p in path), f"{name}: white where there is no metal"


if __name__ == "__main__":
    for name in PANELS:
        check(name)
        out = HERE / name / "plate"
        out.mkdir(exist_ok=True)
        (out / f"etere-{name}-plate.dxf").write_text(dxf(name))
        (out / f"etere-{name}-plate.svg").write_text(svg(name))
        if CLI.exists():
            gerber(name, out)
        w, h, _ = PANELS[name]["size"]
        print(f"{name}: {w - 2 * EDGE:.1f} x {h - 2 * EDGE:.1f} x {PLATE} mm, {len(cuts(name)) - 1} holes" + (", KiCad finds nothing wrong" if CLI.exists() else ", no Gerber: KiCad is not there"))
