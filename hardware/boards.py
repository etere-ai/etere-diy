#!/usr/bin/env python3
"""The boards one buys, drawn for the pictures of bare.py: <out folder>/<board>.glb.

    /Applications/KiCad.app/Contents/Frameworks/Python.framework/Versions/Current/bin/python3 hardware/boards.py <out folder> [board ...]

Sizes, parts and where they sit follow what each maker publishes (drawings, board files, photos of the board). The copper between
them is ours, found by the router of pcb.py so that the board looks like one: these are not files to have a board made from.
"""
import math
import sys
from pathlib import Path

import pcbnew
from pcbnew import FromMM

import pcb
from pcb import AT, cli, footprint, text

CHIP = {"0402": "0402_1005Metric", "0603": "0603_1608Metric", "0805": "0805_2012Metric", "1206": "1206_3216Metric"}
WROOM = "RF_Module", "ESP32-S3-WROOM-1"
USB_C = "Connector_USB", "USB_C_Receptacle_GCT_USB4105-xx-A_16P_TopMnt_Horizontal"
BUTTON = "Button_Switch_SMD", "SW_SPST_PTS810"
SOT23, SOT23_5, SOT23_6 = (("Package_TO_SOT_SMD", n) for n in ("SOT-23", "SOT-23-5", "SOT-23-6"))
LDO = "Package_TO_SOT_SMD", "SOT-223-3_TabPin2"
qfn = lambda n, s, p, e: ("Package_DFN_QFN", f"QFN-{n}-1EP_{s}x{s}mm_P{p}mm_EP{e}x{e}mm")
QFN28, QFN24, QFN32, QFN56 = qfn(28, 5, 0.5, 3.35), qfn(24, 4, 0.5, 2.6), qfn(32, 5, 0.5, 3.45), qfn(56, 7, 0.4, 5.6)
XTAL = "Crystal", "Crystal_SMD_3225-4Pin_3.2x2.5mm"
PINS = "Connector_PinHeader_2.54mm", "PinHeader_1x{:02d}_P2.54mm_Vertical"


def small(rows, scale=1.0, x0=0.0, y0=0.0):
    """`kind size x y turn` a line: resistors, capacitors, lamps."""
    out = []
    for row in rows.split("\n"):
        if row.strip():
            kind, size, x, y, turn = row.split()
            lib = {"R": "Resistor_SMD", "C": "Capacitor_SMD", "D": "LED_SMD", "L": "Inductor_SMD"}[kind]
            out.append(((lib, f"{ {'D': 'LED'}.get(kind, kind)}_{CHIP[size]}"), ((float(x) - x0) / scale, (float(y) - y0) / scale), float(turn)))
    return out


def devkit(size, first, left, right, module, parts, words):
    """A development board of Espressif's: the module at the top, two rows of pins, its USB at the bottom."""
    w, h = size
    n = len(left)
    label = lambda x, names, align: [(s, x, first + 2.54 * i, 0.85, 0) for i, s in enumerate(names)]
    return dict(size=size, round=0.6, parts=[
        (module[0], module[1], 0),
        ((PINS[0], PINS[1].format(n)), (1.27, first + 1.27 * (n - 1)), 0, "back"),
        ((PINS[0], PINS[1].format(n)), (w - 1.27, first + 1.27 * (n - 1)), 0, "back"),
        *parts], words=[*label(3.6, left, "left"), *label(w - 3.6, right, "right"), *words], nets="rows")


def oval(w, h):
    r = h / 2
    return [("line", (r, 0), (w - r, 0)), ("arc", (w - r, 0), (w, r), (w - r, h)), ("line", (w - r, h), (r, h)), ("arc", (r, h), (0, r), (r, 0))]


S3_LEFT = "3V3 3V3 RST 4 5 6 7 15 16 17 18 8 3 46 9 10 11 12 13 14 5V G".split()
S3_RIGHT = "G TX RX 1 2 42 41 40 39 38 37 36 35 0 45 48 47 21 20 19 G G".split()
at = lambda x, y: ((x - 117) / 8.33, (y - 89) / 8.33)      # the pixels of Espressif's drawing


def esp32_s3():
    return devkit((25.4, 62.74), 1.4, S3_LEFT, S3_RIGHT, (WROOM, (12.7, 6.55)), [
        (LDO, at(229, 309), 0), (("LED_SMD", "LED_WS2812B-Mini_PLCC4_3.5x3.5mm"), at(180, 370), 0),
        (SOT23, at(222, 371), 90), (SOT23, at(265, 371), 90), (QFN28, at(230, 444), 0), (BUTTON, at(180, 496), 0), (BUTTON, at(266, 496), 0),
        (("Diode_SMD", "D_SOD-323"), at(204, 538), 0), (("Diode_SMD", "D_SOD-323"), at(241, 538), 0),
        (USB_C, (6.05, 60.2), 0), (USB_C, (19.35, 60.2), 0),
        *small("""C 0402 171 283 90\nR 0402 185 283 90\nR 0402 204 276 0\nC 0402 221 276 0\nC 0603 178 301 0\nC 0402 168 316 90\nC 0402 178 316 90
                  C 0402 187 316 90\nC 0603 178 331 0\nR 0402 276 293 90\nD 0603 276 320 90\nR 0402 190 398 0\nR 0402 214 398 0\nR 0402 233 398 0
                  R 0402 251 398 0\nR 0402 272 398 0\nC 0603 178 425 0\nR 0402 173 437 0\nC 0402 188 441 90\nR 0402 173 447 0\nR 0402 173 456 0
                  R 0402 173 465 0\nR 0402 273 437 0\nR 0402 273 448 0\nC 0603 222 489 0\nC 0603 222 503 0\nC 0402 169 517 0\nC 0402 276 517 0
                  C 0402 155 537 90\nC 0402 165 537 90\nC 0402 175 537 90\nC 0402 264 537 90\nC 0402 274 537 90\nC 0402 284 537 90""", 8.33, 117, 89)],
        [("BOOT", 7.45, 51.7, 0.8, 0), ("RESET", 17.9, 51.7, 0.8, 0), ("UART", 6.05, 55.6, 0.9, 0), ("USB", 19.35, 55.6, 0.9, 0), ("RGB", 7.6, 30.8, 0.8, 0)])


def esp32_c6():
    left = "3V3 RST 4 5 6 7 0 1 8 10 11 2 3 5V G NC".split()
    right = "G TX RX 15 23 22 21 20 19 18 9 G 13 12 G NC".split()
    return devkit((25.4, 51.8), 1.7, left, right, (WROOM, (12.7, 6.55)), [
        (("LED_SMD", "LED_WS2812B-Mini_PLCC4_3.5x3.5mm"), (8.0, 26.4), 0), (LDO, (15.4, 25.0), 0), (QFN28, (12.7, 34.0), 0),
        (BUTTON, (7.6, 40.4), 0), (BUTTON, (17.8, 40.4), 0), (USB_C, (6.05, 49.2), 0), (USB_C, (19.35, 49.2), 0),
        (SOT23, (18.2, 33.2), 90), (("Diode_SMD", "D_SOD-323"), (10.6, 44.4), 0), (("Diode_SMD", "D_SOD-323"), (14.8, 44.4), 0),
        *small("""C 0603 7.6 22.6 0\nC 0402 7.2 29.6 0\nR 0402 9.4 29.6 0\nR 0402 7.4 32.2 0\nR 0402 7.4 33.6 0\nR 0402 7.4 35 0\nC 0402 7.4 36.4 0
                  R 0402 12.7 29.8 0\nC 0402 15 29.8 0\nR 0402 18 36.2 0\nC 0402 18 37.6 0\nC 0603 12.7 39.2 0\nC 0603 12.7 41 0
                  C 0402 6 44.4 90\nC 0402 7.4 44.4 90\nC 0402 18 44.4 90\nC 0402 19.4 44.4 90\nD 0603 19.4 28.4 90""")],
        [("BOOT", 7.6, 42.9, 0.8, 0), ("RESET", 17.8, 42.9, 0.8, 0)])


def esp32():
    left = "3V3 EN VP VN 34 35 32 33 25 26 27 14 12 G 13 D2 D3 CMD 5V".split()
    right = "G 23 22 TX RX 21 G 19 18 5 17 16 4 0 2 15 D1 D0 CLK".split()
    return devkit((27.94, 54.4), 4.34, left, right, (("RF_Module", "ESP32-WROOM-32E"), (13.97, 6.55)), [
        (LDO, (17.6, 27.0), 0), (QFN28, (11.2, 34.6), 0), (BUTTON, (7.4, 49.8), 90), (BUTTON, (20.6, 49.8), 90),
        (("Connector_USB", "USB_Micro-B_Molex_47346-0001"), (13.97, 52.0), 0), (SOT23, (18.4, 34.2), 90), (SOT23, (18.4, 38.6), 90),
        (("Diode_SMD", "D_SOD-323"), (13.97, 45.6), 0),
        *small("""C 0805 9.2 23 0\nC 0603 9.2 25.4 0\nC 0402 9.2 27.2 0\nR 0402 9.2 28.6 0\nR 0402 9.2 30 0\nR 0402 12.4 30 0\nC 0402 12.4 28.6 0
                  R 0402 7 33.4 90\nR 0402 7 36 90\nC 0402 10 39.2 0\nR 0402 12.4 39.2 0\nR 0402 10 40.6 0\nR 0402 12.4 40.6 0\nC 0603 10 43 0
                  C 0603 18 43 0\nR 0402 13.97 43 0\nD 0603 18.8 45.8 0\nR 0402 8.6 45.6 0""")],
        [("EN", 7.4, 53.0, 0.8, 0), ("BOOT", 20.6, 53.0, 0.8, 0)])


def esp32_c3():
    """The SuperMini."""
    return dict(size=(18, 22.52), round=1, nets="rows", parts=[
        ((PINS[0], PINS[1].format(8)), (1.38, 12.4), 0, "bare"), ((PINS[0], PINS[1].format(8)), (16.62, 12.4), 0, "bare"),
        (USB_C, (9, 2.3), 180), (QFN32, (9, 12.0), 0), (XTAL, (9.2, 16.6), 0), (("Button_Switch_SMD", "SW_SPST_B3U-1000P"), (5.6, 19.2), 90),
        (("Button_Switch_SMD", "SW_SPST_B3U-1000P"), (12.4, 19.2), 90), (SOT23_5, (5.7, 9.0), 90), (("RF_Antenna", "Johanson_2450AT18x100"), (9, 21.0), 0),
        *small("""C 0402 13.2 7.4 90\nC 0402 12 7.4 90\nR 0402 13.4 9.6 0\nR 0402 13.4 10.8 0\nC 0402 5 12.2 0\nC 0402 5 13.5 0\nC 0402 5 14.8 0
                  L 0402 9.6 19.2 90\nC 0402 8.4 19.2 90\nD 0402 4.6 5.6 0\nD 0402 13.4 5.6 0\nR 0402 13.4 13.2 0""")],
        words=[*[(s, 2.95, 3.55 + 2.54 * i - 1.27, 0.62, 0) for i, s in enumerate("5V G 3.3 4 3 2 1 0".split())],
               *[(s, 15.05, 3.55 + 2.54 * i - 1.27, 0.62, 0) for i, s in enumerate("5 6 7 8 9 10 20 21".split())]])


def tembed():
    """The side with the parts: the display and the encoder are on the other one."""
    p = lambda x, y: ((x - 240) / 8.95, (y - 630) / 8.95)   # the pixels of LILYGO's picture
    return dict(size=(88, 30.7), edge=oval(88, 30.7), nets="near", parts=[
        (WROOM, p(416, 742), 90), (("Connector_JST", "JST_PH_S4B-PH-K_1x04_P2.00mm_Horizontal"), p(717, 678), 180),
        (qfn(32, 5, 0.5, 3.45), p(680, 778), 0), (SOT23_6, p(817, 690), 90), (("Inductor_SMD", "L_Bourns-SRN4018"), p(830, 812), 0), (SOT23_5, p(826, 765), 0),
        (("Connector_JST", "JST_GH_SM02B-GHS-TB_1x02-1MP_P1.25mm_Horizontal"), p(923, 690), 180), (USB_C, (85.0, 15.35), 90),
        (("Button_Switch_SMD", "SW_SPST_B3U-1000P"), p(783, 880), 0), (("Connector_JST", "JST_SH_BM02B-SRSS-TB_1x02-1MP_P1.00mm_Vertical"), p(590, 862), 90),
        (qfn(16, 3, 0.5, 1.7), p(655, 872), 0), (("Connector_PinHeader_2.54mm", "PinHeader_2x05_P2.54mm_Vertical"), p(480, 868), 90, "bare"),
        (SOT23, p(893, 850), 0), (SOT23, p(760, 838), 90),
        *small("""C 0805 370 845 0\nC 0805 370 866 0\nC 0402 356 884 90\nC 0402 378 884 90\nC 0402 571 663 90\nC 0402 583 663 90\nC 0402 595 663 90\nC 0402 607 663 90
                  C 0402 619 663 90\nC 0402 648 742 0\nC 0402 660 742 0\nR 0402 700 742 0\nR 0402 716 742 0\nR 0402 634 762 90\nR 0402 634 780 90\nC 0402 634 798 90
                  C 0402 722 762 90\nR 0402 722 780 90\nC 0402 722 798 90\nC 0603 658 815 0\nC 0603 690 815 0\nC 0402 613 845 90\nC 0402 613 862 90\nC 0402 613 880 90
                  R 0402 688 862 90\nR 0402 688 880 90\nC 0805 785 806 90\nC 0805 768 765 0\nR 0402 800 655 0\nR 0402 835 655 0\nC 0402 800 725 0\nR 0402 835 725 0
                  C 0805 900 735 90\nR 0402 878 775 90\nR 0402 890 775 90\nR 0402 902 775 90\nC 0603 905 815 90\nD 0603 922 850 90\nR 0402 740 730 90
                  R 0402 750 730 90\nC 0402 740 810 90\nR 0402 930 740 0\nR 0402 930 752 0\nC 0603 872 812 90""", 8.95, 240, 630)],
        words=[("GND 3V3 44 43", 53.3, 11.0, 0.8, 0), ("RST", 60.7, 25.9, 0.8, 0), ("SPK", 39, 23.2, 0.8, 0), ("BAT", 76.3, 11.3, 0.8, 0), ("SDA SCL 3V3 GND", 26.8, 22.6, 0.8, 0)],
        holes=[(7.3, 6.2, 2.0), (7.3, 24.4, 2.0), (80.4, 27.2, 1.2), (80.4, 3.6, 1.2)])


# What is on the board of the CrowPanel Rotary and where, in the coordinates of Elecrow's board file; a turn with M is on the display's side.
ROTARY = """C 0603 -538.96 12.68 270|C 0805 -541.87 35.06 90|C 0603 -538.08 35.11 270|C 0603 -548.09 41.89 0|C 0805 -550.77 34.24 180|C 0805 -550.73 36.2 180|C 0603 -553.46 7.34 45
C 0805 -535.51 41.3 180|C 0805 -539.88 35.05 90|C 0603 -548.53 4.48 270|C 0603 -535.87 12.68 270|L 0603 -537.48 12.69 270|Q -560.78 27.11 270|Q -558.97 29.62 0|R 0402 -561.27 29.77 90
R 0402 -550.13 4.92 45|R 0402 -537.57 38.38 270|R 0402 -538.7 38.39 270|R 0402 -551.42 17.39 180|R 0402 -551.46 10.72 270|R 0402 -557.21 19.39 0|R 0402 -547.54 39.42 90|R 0402 -550.93 8.3 180
R 0402 -550.95 9.32 0|R 0402 -557.21 18.4 180|R 0402 -557.21 17.41 0|R 0402 -546.54 39.43 270|R 0402 -551.21 21.39 0|R 0402 -551.21 20.17 0|R 0402 -536.48 34.53 270|R 0402 -539.85 9.11 120
R 0402 -557.69 27.34 0|R 0402 -553.45 39.61 180|C 0402 -540.24 12.33 90|C 0402 -542.81 5.72 90|D 0603 -550.78 6.17 45|C 0402 -546.54 3.46 270|C 0402 -545.13 3.46 270|R 0402 -525.05 33.52 90
R 0402 -526.06 33.54 90|C 0402 -551.42 18.46 180|Q -535.03 38.44 90|R 0402 -532.6 38.77 270|Q -532.14 35.15 0|C 0805 -534.72 35.03 90|R 0402 -532.59 32.5 0"""


def rotary():
    p = lambda x, y: (x + 542.1 + 23, 22.97 + 23 - y)
    big = {"L": ("Inductor_SMD", "L_Bourns-SRN4018")}
    parts = [(QFN56, p(-545.79, 13.66), 180), (XTAL, p(-545.64, 6.19), 180), (("Package_SO", "SOIC-8_5.3x5.3mm_P1.27mm"), p(-555.58, 14.13), 270),
             (SOT23_5, p(-549.92, 39.31), 90), (big["L"], p(-545.71, 35.95), 90), (SOT23_6, p(-560.17, 18.17), 90), (BUTTON, p(-537.93, 31.08), 180), (BUTTON, p(-546.7, 31.08), 0),
             (("Connector_FFC-FPC", "Hirose_FH12-12S-0.5SH_1x12-1MP_P0.50mm_Horizontal"), p(-554.6, 24.6), 270)]
    for x, y in ((-528.6, 28.9), (-528.6, 18.2), (-556.5, 33.4)):
        parts.append((("Connector_JST", "JST_GH_BM04B-GHS-TBT_1x04-1MP_P1.25mm_Vertical"), p(x, y), 90))
    for row in ROTARY.replace("\n", "|").split("|"):
        kind, *rest = row.split()
        if kind == "Q":
            x, y, turn = map(float, rest)
            parts.append((SOT23, p(x, y), turn))
        else:
            size, x, y, turn = rest
            parts += small(f"{kind} {size} {p(float(x), 0)[0]} {p(0, float(y))[1]} {turn}")
    return dict(size=(46, 46), edge=[("circle", (23, 23), 23)], nets="near", parts=parts,
                words=[("RESET", *p(-537.93, 28.4), 0.9, 0), ("BOOT", *p(-546.7, 28.4), 0.9, 0), ("UART", *p(-533.2, 28.9), 0.9, 90), ("I2C", *p(-533.2, 18.2), 0.9, 90), ("PWR", *p(-552.3, 4.6), 0.8, 45)],
                holes=[(23, 8.27, 1.6), (23, 37.67, 1.6)])


def zbitx():
    """The parts of HF Signals' published circuit on a board laid out by us: filters above, receiver in the middle, sound and power below."""
    toroid = "Inductor_THT", "L_Toroid_Vertical_L10.0mm_W5.0mm_P5.08mm"
    parts = []
    for i in range(4):          # a filter a band
        for k in range(3):
            parts.append((toroid, (14 + 12.2 * k, 11 + 9.6 * i), 0))
            parts += small(f"C 0805 {20 + 12.2 * k} {14.6 + 9.6 * i} 90\nC 0805 {20 + 12.2 * k} {9.6 + 9.6 * i} 90") if k < 2 else []
        parts += small(f"D 0603 48 {9 + 9.6 * i} 90\nR 0603 48 {13.6 + 9.6 * i} 90\nD 0603 5 {9 + 9.6 * i} 90\nR 0603 5 {13.6 + 9.6 * i} 90")
    parts += [(("Package_TO_SOT_THT", "TO-220-3_Vertical"), (62, 10), 0), (("Package_TO_SOT_THT", "TO-220-3_Vertical"), (80, 10), 0), (toroid, (71, 20), 90), (toroid, (62, 24), 0), (toroid, (80, 24), 0)]
    parts += [(("Crystal", "Crystal_HC49-U_Vertical"), (62 + 12.6 * (i % 3), 38 + 7 * (i // 3)), 0) for i in range(6)]
    parts += small("\n".join(f"C 0603 {56.5 + 12.6 * (i % 4)} {41.5 + 7 * (i // 4)} 90" for i in range(8)))
    parts += [(("Package_SO", "MSOP-10_3x3mm_P0.5mm"), (62, 58), 0), (XTAL, (55, 58), 90), (("Package_SO", "SOIC-16W_7.5x10.3mm_P1.27mm"), (76, 60), 0), (("Package_SO", "SSOP-28_5.3x10.2mm_P0.65mm"), (46, 62), 0),
              (SOT23, (55, 52), 0), (SOT23, (62, 52), 0), (SOT23, (69, 52), 0), (LDO, (18, 56), 0), (LDO, (18, 66), 0),
              (("Capacitor_THT", "CP_Radial_D8.0mm_P3.50mm"), (30, 56), 0), (("Capacitor_THT", "CP_Radial_D8.0mm_P3.50mm"), (30, 66), 0),
              (("Connector_PinSocket_2.54mm", "PinSocket_2x20_P2.54mm_Vertical"), (110, 33), 90),
              (("Connector_Coaxial", "BNC_Amphenol_B6252HB-NPP3G-50_Horizontal"), (104, 8), 180), (("Connector_BarrelJack", "BarrelJack_GCT_DCJ200-10-A_Horizontal"), (128, 8), 270), (("Relay_THT", "Relay_DPDT_Omron_G5V-2"), (98, 74), 90), (("Relay_THT", "Relay_DPDT_Omron_G5V-2"), (124, 74), 90)]
    parts += small("\n".join(f"{'RC'[i % 2]} 0603 {38 + 2.2 * (i % 8)} {51 + 2.4 * (i // 8)} 90" for i in range(8)) + "\n" +
                   "\n".join(f"{'RC'[i % 2]} 0603 {56 + 2.4 * i} 64 90" for i in range(6)) + "\n" + "\n".join(f"{'RC'[i % 2]} 0603 {56 + 2.4 * i} 68.4 90" for i in range(6)) + "\n" +
                   "\n".join(f"{'CR'[i % 2]} 0805 {8 + 3 * i} 75 90" for i in range(8)))
    parts += [(("Connector_Audio", "Jack_3.5mm_CUI_SJ1-3523N_Horizontal"), (44 + 15 * i, 78), 180) for i in range(3)]
    return dict(size=(146, 84), round=3, nets="near", grid=0.254, parts=parts,
                words=[("LOW PASS", 27, 4.2, 1.6, 0), ("DRIVER", 71, 31.4, 1.2, 0), ("CRYSTAL FILTER", 73, 34, 1.2, 0), ("RECEIVER", 66, 71.6, 1.2, 0), ("POWER", 9, 50, 1.4, 0), ("CODEC", 46, 70, 1.0, 0),
                       ("ANTENNA", 92, 22, 1.2, 0), ("13.8 V", 137, 16, 1.2, 0)],
                holes=[(4, 4, 3.0), (142, 4, 3.0), (4, 80, 3.0), (142, 80, 3.0)])


def flat(corners, w, h):
    """The places on a board seen aslant in a photo: from pixels to millimetres, by its four corners (upper left, upper right, lower right, lower left)."""
    to, rows, right = ((0, 0), (w, 0), (w, h), (0, h)), [], []
    for (x, y), (u, v) in zip(corners, to):
        rows += [[x, y, 1, 0, 0, 0, -u * x, -u * y], [0, 0, 0, x, y, 1, -v * x, -v * y]]
        right += [u, v]
    a = [row + [r] for row, r in zip(rows, right)]
    for i in range(8):
        k = max(range(i, 8), key=lambda k: abs(a[k][i]))
        a[i], a[k] = a[k], a[i]
        a[i] = [c / a[i][i] for c in a[i]]
        for j in range(8):
            if j != i:
                a[j] = [c - a[j][i] * d for c, d in zip(a[j], a[i])]
    m = [row[8] for row in a]
    return lambda x, y: tuple((m[k] * x + m[k + 1] * y + m[k + 2]) / (m[6] * x + m[7] * y + 1) for k in (0, 3))


def advance():
    """The back of the CrowPanel Advance 2.8, from the photo on Elecrow's page. The radio module that plugs into the two sockets is left out."""
    w, h = 84, 57
    p = flat(((168, 322), (990, 392), (1030, 920), (203, 880)), w, h)
    jst = lambda kind, n, way: ("Connector_JST", f"JST_PH_{kind}{n}B-PH-K_1x0{n}_P2.00mm_{way}")
    parts = [(WROOM, p(318, 535), 90), (("Connector_Card", "microSD_HC_Hirose_DM3AT-SF-PEJM5"), p(372, 806), 0), (USB_C, (w - 3.2, p(985, 540)[1]), 90), (USB_C, (w - 3.2, p(1000, 742)[1]), 90),
             (jst("S", 4, "Horizontal"), p(534, 378), 180), (jst("S", 2, "Horizontal"), p(690, 640), 180), (jst("S", 2, "Horizontal"), p(906, 832), 180),
             (jst("B", 4, "Vertical"), p(578, 838), 0), (jst("B", 4, "Vertical"), p(765, 838), 0),
             (("Connector_PinSocket_2.54mm", "PinSocket_1x07_P2.54mm_Vertical"), p(630, 450), 0), (("Connector_PinSocket_2.54mm", "PinSocket_1x07_P2.54mm_Vertical"), p(832, 460), 0),
             (("Package_SO", "SOIC-16_3.9x9.9mm_P1.27mm"), p(556, 650), 0), (("Package_SO", "SOIC-8_3.9x4.9mm_P1.27mm"), p(858, 655), 0), (("Inductor_SMD", "L_Bourns-SRN4018"), p(497, 497), 0),
             (BUTTON, p(228, 684), 0), (BUTTON, p(232, 774), 0), (SOT23_6, p(802, 604), 0), (SOT23, p(778, 688), 0), (SOT23, p(775, 730), 90), (SOT23, p(775, 762), 90), (SOT23_5, p(860, 602), 0), (SOT23, p(563, 585), 0)]
    rows = """D 0805 962 636 90|D 0805 982 640 90|C 0805 497 548 0|C 0805 497 572 0|C 0603 606 580 0|C 0603 606 604 0|C 0805 618 692 90|R 0402 612 732 0|R 0402 612 748 0
              C 0402 340 348 90|C 0402 340 364 90|C 0402 340 380 90|R 0402 362 384 0|R 0402 526 524 0|R 0402 546 524 0|C 0402 488 606 90|C 0402 502 606 90|C 0402 516 606 90|C 0402 488 630 90
              R 0402 292 660 0|R 0402 292 676 0|R 0402 292 692 0|C 0603 320 674 90|R 0402 366 662 90|R 0402 380 662 90|R 0402 308 708 90|R 0402 322 708 90|R 0402 358 708 90|R 0402 372 710 90
              C 0603 512 676 90|C 0603 512 706 90|R 0402 868 530 90|R 0402 868 546 90|R 0402 868 562 90|C 0402 912 660 90|C 0402 820 646 90|C 0402 820 662 90|R 0402 786 600 90|R 0402 818 604 90
              C 0603 826 734 0|C 0603 826 752 0|C 0603 826 770 0|C 0603 700 736 90|R 0402 720 704 0|R 0402 738 704 0|R 0402 648 704 0|R 0402 846 684 0|R 0402 866 688 0|C 0402 884 604 90
              R 0402 600 760 90|R 0402 616 766 90"""
    for row in rows.replace("\n", "|").split("|"):
        kind, size, x, y, turn = row.split()
        at = p(float(x), float(y))
        parts += small(f"{kind} {size} {at[0]} {at[1]} {turn}")
    word = lambda s, x, y, size=1.1, turn=0: (s, *p(x, y), size, turn)
    return dict(size=(w, h), round=3, nets="near", parts=parts, holes=[(3.4, 3.4, 3.0), (w - 3.4, 3.4, 3.0), (3.4, h - 3.4, 3.0), (w - 3.4, h - 3.4, 3.0)],
                words=[word("UART1-OUT", 527, 447), word("BOOT", 226, 656, 1), word("RESET", 232, 747, 1), word("TF", 420, 722), word("BUZZER", 488, 747, 1),
                       word("I2C-OUT", 578, 884, 1), word("UART0-IN", 765, 894, 1), word("USB1", 950, 488, 1), word("USB0", 960, 800, 1), word("OTG", 900, 540, 0.9, 90), word("UART0", 916, 742, 0.9, 90),
                       word("CrowPanel", 735, 440, 1.3), word("Advance 2.8", 735, 470, 1), word("Wireless", 735, 520, 1), word("CHG", 958, 672, 0.7), word("PWR", 984, 676, 0.7)])


def d1mini():
    """The D1 mini: the module and the reset key on this side, the USB socket, its chip and the regulator behind."""
    w, h = 25.6, 34.2
    left, right = "RST A0 D0 D5 D6 D7 D8 3V3".split(), "TX RX D1 D2 D3 D4 G 5V".split()
    pin = lambda i: 8.21 + 2.54 * i
    row = PINS[0], PINS[1].format(8)
    return dict(size=(w, h), round=1.6, nets="rows", parts=[
        (("RF_Module", "ESP-12E"), (w / 2, 12.3), 0), (row, (1.37, pin(3.5)), 0, "back"), (row, (w - 1.37, pin(3.5)), 0, "back"),
        (("Button_Switch_SMD", "SW_SPST_B3U-1000P"), (4.6, 31.4), 90),
        (("Connector_USB", "USB_Micro-B_Molex_47346-0001"), (w / 2, h - 2.4), 0, "back"), (("Package_SO", "SOIC-16_3.9x9.9mm_P1.27mm"), (w / 2, 21.4), 90, "back"),
        (SOT23_5, (7.4, 28.6), 0, "back"), (("Diode_SMD", "D_SOD-123"), (19.4, 28.6), 90, "back"),
        *small("""C 0603 8.4 28.2 0\nR 0603 11.4 28.2 0\nR 0603 14.4 28.2 0\nC 0603 17.4 28.2 0\nR 0603 9.8 30.4 0\nR 0603 16 30.4 0\nD 0603 20.6 29.8 90"""),
    ], words=[*[(s, 3.2, pin(i), 0.6, 0) for i, s in enumerate(left)], *[(s, w - 3.2, pin(i), 0.6, 0) for i, s in enumerate(right)], ("RESET", 8.4, 32.2, 0.8, 0), ("D1 mini", 19.4, 32.2, 1.1, 0)])


def uno():
    """The Uno R3. Its USB-B socket has no model in KiCad: bare.py draws it."""
    w, h = 68.58, 53.34
    row = lambda n: ("Connector_PinSocket_2.54mm", f"PinSocket_1x{n:02d}_P2.54mm_Vertical")
    low, high = 50.8, 2.54
    digital = "SCL SDA AREF GND 13 12 ~11 ~10 ~9 8".split(), "7 ~6 ~5 4 ~3 2 TX1 RX0".split()
    power, analog = "NC IOREF RST 3V3 5V GND GND VIN".split(), "A0 A1 A2 A3 A4 A5".split()
    at = lambda x: x + 27.94
    d_x, e_x = [at(-9.14 + 2.54 * i) for i in range(10)], [at(17.78 + 2.54 * i) for i in range(8)]
    p_x, a_x = [at(2.54 * i) for i in range(8)], [at(22.86 + 2.54 * i) for i in range(6)]
    mid = lambda xs: (xs[0] + xs[-1]) / 2
    return dict(size=(w, h), nets="near",
                edge=[("line", (0, 0), (64.52, 0)), ("line", (64.52, 0), (66.04, 1.52)), ("line", (66.04, 1.52), (66.04, 12.95)), ("line", (66.04, 12.95), (w, 15.49)), ("line", (w, 15.49), (w, 48.26)),
                      ("line", (w, 48.26), (66.04, 50.8)), ("line", (66.04, 50.8), (66.04, h)), ("line", (66.04, h), (0, h)), ("line", (0, h), (0, 0))],
                parts=[
        (row(10), (mid(d_x), high), 90), (row(8), (mid(e_x), high), 90), (row(8), (mid(p_x), low), 90), (row(6), (mid(a_x), low), 90),
        (("Package_DIP", "DIP-28_W7.62mm_Socket"), (45.6, 38.4), 90), (("Package_DIP", "DIP-28_W7.62mm"), (45.6, 38.4), 90),
        (qfn(32, 5, 0.5, 3.45), (19.6, 14.6), 0), (("Connector_BarrelJack", "BarrelJack_Horizontal"), (5.4, 45.2), 0),
        (("Capacitor_SMD", "CP_Elec_6.3x5.8"), (17.4, 45.6), 90), (("Capacitor_SMD", "CP_Elec_6.3x5.8"), (24.6, 44.6), 90), (LDO, (17.2, 35.0), 0), (SOT23_5, (24.2, 35.2), 0),
        (("Crystal", "Crystal_HC49-4H_Vertical"), (13.4, 24.2), 90), (XTAL, (27.4, 27.6), 0), (BUTTON, (6.4, 4.6), 0),
        (("Connector_PinHeader_2.54mm", "PinHeader_2x03_P2.54mm_Vertical"), (64.2, 27.9), 0), (("Connector_PinHeader_2.54mm", "PinHeader_2x03_P2.54mm_Vertical"), (17.4, 7.4), 90),
        (("Package_SO", "SOIC-8_3.9x4.9mm_P1.27mm"), (28.4, 21.0), 0), (("Fuse", "Fuse_1812_4532Metric"), (15.4, 18.6), 90), (("Diode_SMD", "D_SMA"), (12.6, 40.4), 90),
        *small("""D 0805 29.6 9.4 0\nD 0805 29.6 14.2 0\nD 0805 29.6 16.8 0\nD 0805 58.6 14.2 0\nR 0603 33 9.4 0\nR 0603 33 14.2 0\nR 0603 33 16.8 0\nR 0603 55 14.2 0
                  C 0603 24.6 11.8 90\nC 0603 24.6 15 90\nC 0603 24.6 18.2 90\nR 0603 15 12.4 0\nR 0603 15 14.4 0\nC 0603 22 22.6 0\nC 0603 22 25 0\nR 0603 18.6 24.2 90
                  C 0603 23.4 28.6 90\nC 0603 31.4 28 90\nR 0603 27.4 30.6 0\nC 0603 23.8 31.6 0\nC 0603 14 30.4 0\nR 0603 34.4 21 90\nC 0603 36.4 21 90\nR 0603 58.6 21.2 0\nC 0603 58.6 23.4 0"""),
    ], holes=[(13.97, high, 3.2), (15.24, low, 3.2), (66.04, 45.72, 3.2), (66.04, 17.78, 3.2)],
                words=[*[(s, x, high + 3.1, 0.95, 90) for s, x in zip(digital[0][2:], d_x[2:])], *[(s, x, high + 3.1, 0.95, 90) for s, x in zip(digital[1], e_x)],
                       *[(s, x, low - 3.3, 0.95, 90) for s, x in zip(power[1:], p_x[1:])], *[(s, x, low - 3.1, 0.95, 90) for s, x in zip(analog, a_x)],
                       ("DIGITAL (PWM ~)", 44, 8.4, 1.3, 0), ("POWER", 36.8, 44.6, 1.2, 0), ("ANALOG IN", 57.2, 44.6, 1.2, 0), ("L", 26.9, 9.4, 1.2, 0), ("TX", 26.4, 14.2, 1.2, 0), ("RX", 26.4, 16.8, 1.2, 0),
                       ("ON", 61.4, 14.2, 1.2, 0), ("RESET", 6.4, 8.3, 1, 0), ("ICSP", 64.2, 22.9, 1, 0)])


BOARDS = dict(d1mini=d1mini, uno=uno, esp32s3=esp32_s3, esp32c3=esp32_c3, esp32c6=esp32_c6, esp32=esp32, tembed=tembed, rotary=rotary, zbitx=zbitx, advance=advance)


def put(board, library, lib, where, turn, side, k):
    one = pcbnew.FOOTPRINT(library[lib])
    one.SetReference(f"P{k}")
    board.Add(one)
    if side == "back":
        one.Flip(one.GetPosition(), pcbnew.FLIP_DIRECTION_LEFT_RIGHT)
    one.SetOrientationDegrees(turn)
    box = None
    for g in one.GraphicalItems():
        if g.GetLayer() in (pcbnew.F_Fab, pcbnew.B_Fab) and g.GetClass() == "PCB_SHAPE":
            box = g.GetBoundingBox() if box is None else box
            box.Merge(g.GetBoundingBox())
    middle = box.GetCenter() if box else one.GetPosition()
    to, now = AT(*where), one.GetPosition()
    one.SetPosition(pcbnew.VECTOR2I(now.x + to.x - middle.x, now.y + to.y - middle.y))
    if side == "bare":
        one.Models().clear()
    one.Reference().SetVisible(False)
    one.Value().SetVisible(False)
    for g in list(one.GraphicalItems()):       # the outlines of the module would run off the board
        if g.GetClass() == "PCB_SHAPE" and g.GetLayer() in (pcbnew.F_SilkS, pcbnew.B_SilkS) and (lib[0] == "RF_Module" or side):
            g.SetLayer(pcbnew.Dwgs_User)
    return one


def draw(name, out):
    b = BOARDS[name]()
    w, h = b["size"]
    hole_ = "MountingHole", "MountingHole_2.2mm_M2"
    library = {lib: footprint(*lib) for lib in {hole_, *(p[0] for p in b["parts"])}}     # all at once: one by one they stop loading once a board is under way
    board = pcbnew.CreateEmptyBoard()
    board.SetFileName(str(out / f"{name}.kicad_pcb"))
    rules = board.GetDesignSettings()
    rules.m_TrackMinWidth = rules.m_MinClearance = FromMM(0.1)
    parts = [put(board, library, *(p + ("",))[:4], k) for k, p in enumerate(b["parts"])]
    for shape in b.get("edge") or [("rect", (0, 0), (w, h))]:
        kind, *at_ = shape
        edge = pcbnew.PCB_SHAPE(board, dict(rect=pcbnew.SHAPE_T_RECTANGLE, line=pcbnew.SHAPE_T_SEGMENT, arc=pcbnew.SHAPE_T_ARC, circle=pcbnew.SHAPE_T_CIRCLE)[kind])
        if kind == "arc":
            edge.SetArcGeometry(*(AT(*x) for x in at_))
        elif kind == "circle":
            edge.SetCenter(AT(*at_[0]))
            edge.SetEnd(AT(at_[0][0] + at_[1], at_[0][1]))
        else:
            edge.SetStart(AT(*at_[0]))
            edge.SetEnd(AT(*at_[1]))
            if kind == "rect":
                edge.SetCornerRadius(FromMM(b["round"]))
        edge.SetLayer(pcbnew.Edge_Cuts)
        edge.SetWidth(FromMM(0.05))
        board.Add(edge)
    for x, y, d in b.get("holes", []):
        hole = pcbnew.FOOTPRINT(library[hole_])
        for pad in hole.Pads():
            pad.SetDrillSize(AT(d, d))
            pad.SetSize(AT(d, d))
        hole.SetPosition(AT(x, y))
        for g in [hole.Reference(), hole.Value()]:
            g.SetVisible(False)
        board.Add(hole)
    for s, x, y, size, turn in b["words"]:
        if size > 0.1:
            text(board, s, x, y, pcbnew.F_SilkS, size, turn)

    # Who goes to whom: the module to the pins at the edge in their order, each small part to the nearest leg of a bigger one, and to ground.
    nets = {}

    def net(n):
        if n not in nets:
            nets[n] = pcbnew.NETINFO_ITEM(board, n)
            board.Add(nets[n])
        return nets[n]

    here = lambda pad: (pcbnew.ToMM(pad.GetPosition().x), pcbnew.ToMM(pad.GetPosition().y))
    far = lambda a, c: math.dist(here(a), here(c))
    real = lambda part: [p for p in part.Pads() if p.GetNumber() and p.GetAttribute() != pcbnew.PAD_ATTRIB_NPTH]
    big = [p for p in parts if len(real(p)) > 3]
    legs = [p for part in big for p in real(part) if pcbnew.ToMM(max(p.GetSize().x, p.GetSize().y)) < 2.6]
    count = 0
    if b["nets"] == "rows":
        rows, chip = [p for p in parts if "PinHeader" in p.GetFPIDAsString()], max((p for p in big if "PinHeader" not in p.GetFPIDAsString()), key=lambda p: len(real(p)))
        free = [p for p in real(chip) if pcbnew.ToMM(max(p.GetSize().x, p.GetSize().y)) < 2]
        for row in rows:
            for pin in list(real(row))[1:]:
                if free:
                    one = min(free, key=lambda p: far(p, pin))
                    free.remove(one)
                    for p in (one, pin):
                        p.SetNet(net(f"n{count}"))
                    count += 1
    for part in parts:
        pads = real(part)
        if len(pads) > 3 or not pads:
            continue
        open_ = [p for p in legs if not p.GetNetname() and p.GetParentFootprint() != part and far(p, pads[0]) < 14]
        if open_:
            one = min(open_, key=lambda p: far(p, pads[0]))
            for p in (one, pads[0]):
                p.SetNet(net(f"n{count}"))
            count += 1
    if b["nets"] == "near":      # the bigger ones among themselves
        for part in big:
            for p in real(part):
                there = [q for q in legs if not q.GetNetname() and q.GetParentFootprint() != part]
                if p in legs and not p.GetNetname() and there and count % 5:
                    q = min(there, key=lambda q: far(p, q))
                    for x in (p, q):
                        x.SetNet(net(f"n{count}"))
                count += 1
    for part in parts:
        for p in real(part):
            if not p.GetNetname():
                p.SetNet(net("GND"))
    pcb.GRID, pcb.TRACK, pcb.GAP, pcb.DRILL, pcb.VIA = b.get("grid", 0.127), 0.16 if name != "zbitx" else 0.3, 0.12, 0.25, 0.5
    pcb.route(board, nets, b["size"], [], must=False)
    # The ground of the two sides sewn together.
    taken = [(here(p), pcbnew.ToMM(max(p.GetBoundingBox().GetWidth(), p.GetBoundingBox().GetHeight())) / 2) for part in parts for p in part.Pads()]
    lines = [(pcbnew.ToMM(t.GetStart().x), pcbnew.ToMM(t.GetStart().y), pcbnew.ToMM(t.GetEnd().x), pcbnew.ToMM(t.GetEnd().y)) for t in board.GetTracks()]

    def off(x, y, line):
        x1, y1, x2, y2 = line
        n = (x2 - x1) ** 2 + (y2 - y1) ** 2
        t = max(0, min(1, ((x - x1) * (x2 - x1) + (y - y1) * (y2 - y1)) / n)) if n else 0
        return math.hypot(x - x1 - t * (x2 - x1), y - y1 - t * (y2 - y1))

    inside = lambda x, y: math.hypot(x - 23, y - 23) < 22 if name == "rotary" else name != "tembed" or math.hypot(x - min(max(x, h / 2), w - h / 2), y - h / 2) < h / 2 - 1
    step = 2.3 if name != "zbitx" else 4.1
    for i in range(1, int(w / step)):
        for j in range(1, int(h / step)):
            x, y = i * step + 0.9 * math.sin(7 * i + 3 * j), j * step + 0.9 * math.cos(5 * i + 11 * j)
            if 0.8 < x < w - 0.8 and 0.8 < y < h - 0.8 and inside(x, y) and all(math.dist((x, y), q) > r + 0.45 for q, r in taken) and all(off(x, y, l) > 0.55 for l in lines):
                v = pcbnew.PCB_VIA(board)
                v.SetPosition(AT(x, y))
                v.SetDrill(FromMM(0.3))
                v.SetWidth(FromMM(0.6))
                v.SetNet(net("GND"))
                board.Add(v)
    pcb.ground(board, nets, b["size"])
    file = out / f"{name}.kicad_pcb"
    pcbnew.SaveBoard(str(file), board)
    cli("pcb", "export", "glb", "--subst-models", "--include-tracks", "--include-pads", "--include-zones", "--include-silkscreen", "--include-soldermask", "--force", "-o", out / f"{name}.glb", file)
    print(f"{name}: {len(parts)} parts, {len(lines)} pieces of track")


if __name__ == "__main__":
    out = Path(sys.argv[1]).resolve()
    out.mkdir(parents=True, exist_ok=True)
    for one in sys.argv[2:] or BOARDS:
        draw(one, out)
