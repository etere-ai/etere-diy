#!/usr/bin/env python3
"""The boards that take the place of the loose wires: hardware/<build>/pcb/.

    /Applications/KiCad.app/Contents/Frameworks/Python.framework/Versions/Current/bin/python3 hardware/pcb.py

Pins and nets come from circuit.json, the same file the wiring is drawn from. The tracks are found here; whether they are right is
for KiCad to say: its rule check has to pass with no errors and nothing unconnected, or nothing is written for the maker.
"""
import heapq
import json
import shutil
import subprocess
import sys
import zipfile
from pathlib import Path

import pcbnew
from pcbnew import B_Cu, F_Cu, FromMM, VECTOR2I

HERE = Path(__file__).resolve().parent
CONTENTS = Path(pcbnew.__file__).resolve()
while CONTENTS.name != "Contents" or not (CONTENTS / "SharedSupport/footprints").exists():
    CONTENTS = CONTENTS.parent
LIBRARY = CONTENTS / "SharedSupport/footprints"
CLI = CONTENTS / "MacOS/kicad-cli"
GRID, TRACK, GAP, DRILL, VIA = 0.254, 0.3, 0.2, 0.4, 0.8   # a track fits between two pins of a header
SOCKET = "Connector_PinSocket_2.54mm", "PinSocket_1x{:02d}_P2.54mm_Vertical"
HEADER = "Connector_PinHeader_2.54mm", "PinHeader_1x{:02d}_P2.54mm_Vertical"
AT = lambda x, y: VECTOR2I(FromMM(x), FromMM(y))

# Millimetres from the board's upper left corner. `pins` name the pin of circuit.json under each pad.
BUILDS = {
    # Held behind the front by the encoder's own nut. The headers look to the back, where the ESP32 stands.
    "knob": dict(size=(50, 40), name="Etere Knob", parts=[
        dict(ref="ENC1", lib=("Rotary_Encoder", "RotaryEncoder_Alps_EC11E-Switch_Vertical_H20mm"), at=(12.5, 17.5), value="EC11",
             pins={"A": "ENC1.A", "C": "ENC1.C", "B": "ENC1.B", "S1": "ENC1.D", "S2": "ENC1.E", "MP": "GND"}),
        dict(ref="J1", lib=HEADER, back=True, at=(18.65, 35.5), turn=-90, value="ESP32-C3", label=["G", "4", "3", "5", "6", "7"],
             pins=["U1.GND", "U1.GPIO4", "U1.GPIO3", "U1.GPIO5", "U1.GPIO6", "U1.GPIO7"]),
        dict(ref="J2", lib=HEADER, back=True, at=(44.5, 11), value="KEY 1", label=["1", "G"], pins=["SW1.1", "SW1.2"]),
        dict(ref="J3", lib=HEADER, back=True, at=(44.5, 23), value="KEY 2", label=["2", "G"], pins=["SW2.1", "SW2.2"]),
    ], holes=[(3.5, 3.5), (46.5, 3.5), (3.5, 36.5), (46.5, 36.5)]),
    # On the pins of the DevKitC-1. Component side of the ESP32 board towards you, its USB sockets at the bottom.
    "dial": dict(size=(37, 58), name="Etere Dial", parts=[
        dict(ref="J1", lib=SOCKET, at=(11.684, 2.54), value="ESP32-S3 J1", header="left", count=22),
        dict(ref="J3", lib=SOCKET, at=(34.544, 2.54), value="ESP32-S3 J3", header="right", count=22),
        dict(ref="J4", lib=HEADER, at=(3.302, 36.576), value="DISPLAY", label=["VCC", "GND", "CS", "RST", "DC", "SDI", "SCK", "LED"],
             pins=["DS1.VCC", "DS1.GND", "DS1.CS", "DS1.RESET", "DS1.DC", "DS1.SDI", "DS1.SCK", "DS1.LED"]),
        dict(ref="J5", lib=HEADER, at=(3.302, 3.556), value="ENCODER", label=["A", "C", "B", "D", "E"],
             pins=["ENC1.A", "ENC1.C", "ENC1.B", "ENC1.D", "ENC1.E"]),
        dict(ref="J6", lib=HEADER, at=(3.302, 19.05), value="KEYS", label=["1", "2", "3", "4", "G", "G"],
             pins=["SW1.1", "SW2.1", "SW3.1", "SW4.1", "SW1.2", "SW2.2"]),
        dict(ref="R1", lib=("Resistor_THT", "R_Axial_DIN0207_L6.3mm_D2.5mm_P10.16mm_Horizontal"), at=(18, 50), value="220", pins={"1": "R1.1", "2": "R1.2"}),
    ], holes=[(16.5, 5), (30, 5), (16.5, 54.6), (30, 54.6)]),
}


def nets_of(build):
    circuit = json.loads((HERE / build / "circuit.json").read_text())
    return {pin: net["name"] for net in circuit["nets"] for pin in net["pins"]}, {n["name"] for n in circuit["nets"]}


def footprint(lib, name):
    part = pcbnew.FootprintLoad(str(LIBRARY / f"{lib}.pretty"), name)
    assert part, f"{lib}:{name} is not in KiCad's library"
    part.SetFPID(pcbnew.LIB_ID(lib, name))
    return part


def text(board, words, x, y, layer, size=1.0, turn=0, middle=True):
    t = pcbnew.PCB_TEXT(board)
    t.SetText(words)
    t.SetPosition(AT(x, y))
    t.SetLayer(layer)
    t.SetTextSize(AT(size, size))
    t.SetTextThickness(FromMM(size * 0.15))
    t.SetTextAngleDegrees(turn)
    t.SetMirrored(layer == pcbnew.B_SilkS)
    if not middle:
        t.SetHorizJustify(pcbnew.GR_TEXT_H_ALIGN_LEFT)
    board.Add(t)


def place(build, b):
    w, h = b["size"]
    board = pcbnew.CreateEmptyBoard()
    board.SetFileName(str(HERE / build / "pcb" / f"etere-{build}.kicad_pcb"))
    rules = board.GetDesignSettings()
    rules.m_TrackMinWidth, rules.m_MinClearance = FromMM(0.2), FromMM(0.2)
    title = board.GetTitleBlock()
    title.SetTitle(b["name"])
    title.SetCompany("Andrea Piani, CERN-OHL-P-2.0")
    pin_net, names = nets_of(build)
    nets = {}
    for name in sorted(names):
        nets[name] = pcbnew.NETINFO_ITEM(board, name)
        board.Add(nets[name])
    modules = json.loads((HERE / "common/modules.json").read_text())
    used = set()
    for p in b["parts"]:
        pins = p.get("pins")
        if "header" in p:
            pins = [f"U1.{x['id']}" for x in modules["esp32-s3-devkitc-1"][p["header"]]]
        lib, name = p["lib"]
        one = footprint(lib, name.format(len(pins)))
        one.SetReference(p["ref"])
        one.SetValue(p["value"])
        board.Add(one)
        one.SetPosition(AT(*p["at"]))
        if p.get("back"):
            one.Flip(AT(*p["at"]), pcbnew.FLIP_DIRECTION_LEFT_RIGHT)
        one.SetOrientationDegrees(p.get("turn", 0))
        one.Reference().SetVisible(False)
        one.Value().SetVisible(False)
        side = pcbnew.B_SilkS if p.get("back") else pcbnew.F_SilkS
        for pad in one.Pads():
            n = pad.GetNumber()
            pin = pins.get(n) if isinstance(pins, dict) else pins[int(n) - 1]
            net = pin if pin in nets else pin_net.get(pin)
            if net:
                pad.SetNet(nets[net])
                used.add(pin)
            # Every hole says where its wire goes.
            if "label" in p:
                at, words = pad.GetPosition(), p["label"][int(n) - 1]
                x, y = pcbnew.ToMM(at.x), pcbnew.ToMM(at.y)
                if p.get("turn"):
                    text(board, words, x, y - 2.4, side, 0.9)
                else:
                    text(board, words, x + (2.9 if x < w / 2 else -2.4), y, side, 0.8 if len(words) > 2 else 0.9)
    lost = {pin for pin in pin_net if not (pin in used or pin_net[pin] == "GND")}
    assert not lost, f"{build}: {lost} not on the board"
    for x, y in b["holes"]:
        hole = footprint("MountingHole", "MountingHole_2.2mm_M2")
        hole.SetPosition(AT(x, y))
        hole.Reference().SetVisible(False)
        hole.Value().SetVisible(False)
        board.Add(hole)
    edge = pcbnew.PCB_SHAPE(board, pcbnew.SHAPE_T_RECTANGLE)
    edge.SetStart(AT(0, 0))
    edge.SetEnd(AT(w, h))
    edge.SetCornerRadius(FromMM(2))
    edge.SetLayer(pcbnew.Edge_Cuts)
    edge.SetWidth(FromMM(0.1))
    board.Add(edge)
    return board, nets


class NoWay(Exception):
    pass


def route(board, nets, size, hard, must=True):
    """Lee's way: the shortest path on a grid of two layers, net after net: the `hard` ones, then the short ones.
    Without `must`, a net that finds no way is left out."""
    w, h = (round(s / GRID) for s in size)
    keep = TRACK / 2 + GAP
    blocked = {}   # (x, y, layer) -> nets that may not pass; None forbids everybody
    layers = (F_Cu, B_Cu)

    def forbid(cx, cy, rx, ry, net, on=(0, 1), more=keep, square=True):
        for x in range(max(0, int((cx - rx - more) / GRID)), min(w, int((cx + rx + more) / GRID) + 1) + 1):
            for y in range(max(0, int((cy - ry - more) / GRID)), min(h, int((cy + ry + more) / GRID) + 1) + 1):
                dx, dy = max(abs(x * GRID - cx) - (rx if square else 0), 0), max(abs(y * GRID - cy) - (ry if square else 0), 0)
                if (dx * dx + dy * dy) ** 0.5 < more + (0 if square else rx) - 1e-6:
                    for l in on:
                        blocked.setdefault((x, y, l), set()).add(net)

    pads = {}
    for part in board.GetFootprints():
        for pad in part.Pads():
            at, box = pad.GetPosition(), pad.GetBoundingBox()
            x, y = pcbnew.ToMM(at.x), pcbnew.ToMM(at.y)
            net = pad.GetNetname() or None
            on = tuple(i for i, layer in enumerate(layers) if pad.IsOnLayer(layer))
            forbid(x, y, pcbnew.ToMM(box.GetWidth()) / 2, pcbnew.ToMM(box.GetHeight()) / 2, net or f"-{x},{y}", on)
            if net and net != "GND":
                pads.setdefault(net, []).append([(round(x / GRID), round(y / GRID), i) for i in on])
    margin = round((0.5 + TRACK / 2) / GRID)
    free = lambda x, y, l, net: margin <= x <= w - margin and margin <= y <= h - margin and not (blocked.get((x, y, l), set()) - {net})

    def via_fits(x, y, net):
        r = int((VIA / 2 + GAP + TRACK / 2) / GRID)
        return all(free(x + i, y + j, l, net) for i in range(-1, 2) for j in range(-1, 2) for l in (0, 1)) and r

    def path(net, start, goals):
        heap, best, came = [], {}, {}
        gx, gy, _ = next(iter(goals))

        def left(x, y):    # drawn towards the goal, when the shortest way is not worth the wait
            if must:
                return 0
            dx, dy = abs(x - gx), abs(y - gy)
            return 1.3 * (max(dx, dy) + 0.42 * min(dx, dy))

        for s in start:
            best[s] = 0
            heapq.heappush(heap, (left(*s[:2]), s, None, 0))
        while heap:
            _, here, way, cost = heapq.heappop(heap)
            if not must and len(best) > 9000:
                return None
            if cost > best.get(here, 1e9):
                continue
            x, y, l = here
            if here in goals:
                out = [here]
                while out[-1] in came:
                    out.append(came[out[-1]])
                return out[::-1]
            steps = [(x + dx, y + dy, l, 1 if not (dx and dy) else 1.42, (dx, dy)) for dx in (-1, 0, 1) for dy in (-1, 0, 1) if dx or dy]
            for nx, ny, nl, c, d in steps + [(x, y, 1 - l, 14, None)]:
                if d is None and not via_fits(x, y, net) or not free(nx, ny, nl, net):
                    continue
                total = cost + c + (0.35 if d and way not in (None, (0, 0), d) else 0)
                if total < best.get((nx, ny, nl), 1e9):
                    best[(nx, ny, nl)] = total
                    came[(nx, ny, nl)] = here
                    heapq.heappush(heap, (total + left(nx, ny), (nx, ny, nl), d or (0, 0), total))
        return None

    length = lambda net: max(abs(a[0][0] - b[0][0]) + abs(a[0][1] - b[0][1]) for a in pads[net] for b in pads[net])
    for net in sorted(pads, key=lambda n: (hard.index(n) if n in hard else len(hard), length(n))):
        done = set(pads[net][0])
        for goal in pads[net][1:]:
            found = path(net, done, set(goal))
            if not found and not must:
                continue
            if not found:
                raise NoWay(net)
            done |= {*found, *goal}
            # Straight pieces, one track each.
            start = found[0]
            for i in range(1, len(found)):
                here, last = found[i], found[i - 1]
                after = found[i + 1] if i + 1 < len(found) else None
                if here[2] != last[2]:
                    v = pcbnew.PCB_VIA(board)
                    v.SetPosition(AT(here[0] * GRID, here[1] * GRID))
                    v.SetDrill(FromMM(DRILL))
                    v.SetWidth(FromMM(VIA))
                    v.SetNet(nets[net])
                    board.Add(v)
                    forbid(here[0] * GRID, here[1] * GRID, VIA / 2, VIA / 2, net, square=False)
                    start = here
                    continue
                step = (here[0] - last[0], here[1] - last[1])
                if after is None or after[2] != here[2] or (after[0] - here[0], after[1] - here[1]) != step:
                    t = pcbnew.PCB_TRACK(board)
                    t.SetStart(AT(start[0] * GRID, start[1] * GRID))
                    t.SetEnd(AT(here[0] * GRID, here[1] * GRID))
                    t.SetWidth(FromMM(TRACK))
                    t.SetLayer(layers[here[2]])
                    t.SetNet(nets[net])
                    board.Add(t)
                    start = here
            for x, y, l in found:
                forbid(x * GRID, y * GRID, TRACK / 2, TRACK / 2, net, (l,), square=False)


def ground(board, nets, size):
    w, h = size
    for layer in (F_Cu, B_Cu):
        zone = pcbnew.ZONE(board)
        zone.SetLayer(layer)
        zone.SetNet(nets["GND"])
        zone.SetLocalClearance(FromMM(0.3))
        zone.SetMinThickness(FromMM(0.25))
        zone.SetThermalReliefGap(FromMM(0.35))
        zone.SetThermalReliefSpokeWidth(FromMM(0.5))
        zone.SetIslandRemovalMode(pcbnew.ISLAND_REMOVAL_MODE_ALWAYS)
        shape = zone.Outline()
        shape.NewOutline()
        for x, y in ((0.5, 0.5), (w - 0.5, 0.5), (w - 0.5, h - 0.5), (0.5, h - 0.5)):
            shape.Append(FromMM(x), FromMM(y))
        board.Add(zone)
    pcbnew.ZONE_FILLER(board).Fill(board.Zones())


def cli(*args):
    done = subprocess.run([str(CLI), *map(str, args)], capture_output=True, text=True)
    if done.returncode:
        sys.exit(f"kicad-cli {args[0]} {args[1]}: {done.stdout}{done.stderr}")


def write(build):
    b = BUILDS[build]
    out = HERE / build / "pcb"
    shutil.rmtree(out, ignore_errors=True)
    out.mkdir()
    w, h = b["size"]
    # A net that finds no way goes first the next time.
    hard = []
    for _ in range(60):
        board, nets = place(build, b)
        try:
            route(board, nets, b["size"], hard)
            break
        except NoWay as stuck:
            net = stuck.args[0]
            hard = [net] + [n for n in hard if n != net]
    else:
        sys.exit(f"{build}: no way for {hard[0]}")
    front, behind = pcbnew.F_SilkS, pcbnew.B_SilkS
    if build == "knob":
        text(board, "Etere Knob", w / 2 - 6, 4, front, 1.5)
        text(board, "etereai.com  v1  CERN-OHL-P", 25, 38.2, front, 0.9)
        text(board, "ESP32-C3", 29.5, 31, behind, 0.9)
        text(board, "KEY 1", 37.5, 9.8, behind, 0.9)
        text(board, "KEY 2", 37.5, 21.8, behind, 0.9)
    else:
        text(board, "Etere Dial", 23.2, 14, front, 1.5)
        text(board, "etereai.com  v1", 23.2, 17, front, 0.9)
        text(board, "CERN-OHL-P", 23.2, 19, front, 0.9)
        text(board, "ESP32-S3", 23.2, 28, front, 1.0)
        text(board, "DevKitC-1", 23.2, 30, front, 1.0)
        text(board, "USB THIS END", 23.2, 41, front, 1.1)
        text(board, "R1 220", 23.2, 46.7, front, 0.9)
    ground(board, nets, b["size"])
    file = out / f"etere-{build}.kicad_pcb"
    pcbnew.SaveBoard(str(file), board)
    report = out / "check.json"
    subprocess.run([str(CLI), "pcb", "drc", "--format", "json", "--severity-all", "-o", str(report), str(file)], capture_output=True)
    said = json.loads(report.read_text())
    report.unlink()
    for x in said["violations"]:
        if x["type"] == "lib_footprint_issues":
            continue    # it only says that this Mac's KiCad has no library table
        print(f"{build}: {x['severity']} {x['type']}: {x['description']} {[i['description'] for i in x['items']][:2]}")
    wrong = [x for x in said["violations"] if x["severity"] == "error"]
    if wrong or said["unconnected_items"]:
        sys.exit(f"{build}: {len(wrong)} errors, {len(said['unconnected_items'])} unconnected")
    print(f"{build}: KiCad finds no errors, everything is connected")
    maker = out / "gerber"
    cli("pcb", "export", "gerbers", "--layers", "F.Cu,B.Cu,F.Mask,B.Mask,F.SilkS,B.SilkS,Edge.Cuts", "-o", f"{maker}/", file)
    cli("pcb", "export", "drill", "-o", f"{maker}/", file)
    with zipfile.ZipFile(out / f"etere-{build}-gerber.zip", "w", zipfile.ZIP_DEFLATED) as z:
        for f in sorted(maker.iterdir()):
            z.writestr(zipfile.ZipInfo(f.name, (2026, 12, 28, 0, 0, 0)), f.read_bytes(), zipfile.ZIP_DEFLATED)
    shutil.rmtree(maker)
    cli("pcb", "export", "glb", "--subst-models", "--include-tracks", "--include-pads", "--include-zones", "--include-silkscreen", "--include-soldermask", "--force", "-o", out / "board.glb", file)
    for junk in out.glob("*.kicad_pr?"):
        junk.unlink()


if __name__ == "__main__":
    for one in sys.argv[1:] or BUILDS:
        write(one)
