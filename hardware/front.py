"""The front panels: one drawing for the case (case.py), the metal plate (plate.py) and the pictures (render.py).

Millimetres, seen from the front: x to the right, y up, from the lower left corner. The plate is 1.6 mm of aluminium, a hair
smaller than the case behind it. Keys are 1.25u caps on MX switches, which clip in the plate's 14 mm square holes.
"""
PLATE, EDGE, ROUND = 1.6, 0.4, 3.6
KNOB, SKIRT, TICKS = 17.5, 24, (26.6, 30.2)   # radius of the metal cap, of the black skirt, and the marks round it
CAP, HOLE = (23.0, 17.0), 14.0

# Lettering: x, y of the middle of the line (or of its left end), height of the capitals, words.
PANELS = {
    "dial": dict(size=(190, 108, 58), knob=(151, 45), keys=[(26.5, 20, "POWER"), (51.5, 20, "MODE"), (76.5, 20, "SCAN"), (101.5, 20, "SAVE")],
                 window=(64, 71, 57.6, 43.2), bezel=(64, 71, 72, 56),
                 words=[(122, 92.5, 6.4, "ETERE", "left", 0.42), (122, 85.6, 2.1, "DIAL  ·  SHORTWAVE CONTROL", "left", 0.26),
                        (151, 9.6, 2.1, "PUSH  ·  STEP", "middle", 0.26)]),
    "knob": dict(size=(128, 78, 50), knob=(43, 39), keys=[(103, 21, "SCAN"), (103, 43, "POWER")],
                 words=[(91.8, 63.6, 6.4, "ETERE", "left", 0.42), (91.8, 57.6, 2.1, "KNOB", "left", 0.26)]),
    # The SDR's end wall: aerial socket and filter switch, both through the plate.
    "sdr": dict(size=(105.8, 35.2, 186), knob=(33.8, 17.6), aerial=(79, 17.6), keys=[], small=0.46,
                words=[(58.5, 21.6, 4.2, "ETERE", "middle", 0.28), (58.5, 16, 1.7, "SDR  0.5-30 MHz", "middle", 0.14), (79, 5.2, 1.7, "AERIAL", "middle", 0.26),
                       (33.8, 3.9, 1.7, "FILTER", "middle", 0.26)]),
}
SCREW_AT = 6.5  # from the edges; 5 on the SDR's low wall


def screws(w, h):
    at = SCREW_AT if h > 40 else 5
    return [(x, y) for x in (at, w - at) for y in (at, h - at)]
