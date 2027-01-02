#!/usr/bin/env python3
"""The catalogue of parts of the breadboard, out of the symbols of KiCad: name, what it is, package, pins, data sheet.

    git clone --depth 1 https://gitlab.com/kicad/libraries/kicad-symbols.git
    python3 scripts/catalog.py kicad-symbols

Writes simulator/breadboard/catalog.json.gz, under the licence of those symbols (simulator/breadboard/LICENSE-kicad)."""
import gzip, json, re, subprocess, sys
from pathlib import Path

ROOT = Path(__file__).parent.parent
# Drawings, doubles in another style, and sockets that are only a number of holes.
LEFT_OUT = re.compile(r'^(power|Graphic|Mechanical|Simulation_SPICE|Auxiliary_Items|Jumper|Device|Connector.*|.*_IEEE)$')
KINDS = {'power_in': 'P', 'power_out': 'S', 'output': 'O', 'input': 'I', 'bidirectional': 'B', 'tri_state': 'T', 'open_collector': 'C', 'open_emitter': 'E', 'passive': '-', 'no_connect': 'N', 'free': 'N', 'unspecified': '-'}
TOKEN = re.compile(r'\(|\)|"(?:[^"\\]|\\.)*"|[^\s()"]+')


def tree(text):
    stack = [[]]
    for token in TOKEN.findall(text):
        if token == '(':
            stack.append([])
        elif token == ')':
            done = stack.pop()
            stack[-1].append(done)
        else:
            stack[-1].append(json.loads(token) if token[0] == '"' else token)
    return stack[0][0]


def of(node, name):
    return [x for x in node if isinstance(x, list) and x and x[0] == name]


def pins(symbol):
    found = {}
    for unit in of(symbol, 'symbol'):
        # "NAME_2_1" is the second unit in the first style; the second style is the same part drawn in another way.
        if unit[1].rsplit('_', 1)[1] not in '01':
            continue
        for pin in of(unit, 'pin'):
            number, name = of(pin, 'number')[0][1], of(pin, 'name')[0][1]
            found.setdefault(number, [number, re.sub(r'~\{([^}]*)\}', r'/\1', name).replace('~', ''), KINDS[pin[1]]])
    order = lambda p: [(0, int(x), '') if x.isdigit() else (1, 0, x) for x in re.findall(r'\d+|\D+', p[0])]
    return sorted(found.values(), key=order)


def body(footprint, count):
    """How it stands on a breadboard: dip by itself, to for three legs in line, smd on an adapter, or not at all."""
    name = footprint.split(':')[-1]
    if re.match(r'(Cer)?DIP-\d+_W(7.62|10.16|15.24|22.86)', name):
        return 'dip'
    if re.match(r'TO-(92|220|126|247|218|251|262)', name) and count <= 5:
        return 'to'
    return 'smd' if 2 <= count <= 48 else 'no'


source = Path(sys.argv[1])
parts, pinouts, where = [], [], {}
for folder in sorted(source.glob('*.kicad_symdir')):
    group = folder.name.removesuffix('.kicad_symdir')
    if LEFT_OUT.match(group):
        continue
    symbols = {}
    for file in sorted(folder.glob('*.kicad_sym')):
        for symbol in of(tree(file.read_text()), 'symbol'):
            symbols[symbol[1]] = symbol
    for name, symbol in symbols.items():
        say = {p[1]: p[2] for p in of(symbol, 'property')}
        root = symbol
        while of(root, 'extends'):
            root = symbols[of(root, 'extends')[0][1]]
        legs = pins(root)
        if not legs or not say.get('Description'):
            continue
        key = json.dumps(legs)
        if key not in where:
            where[key] = len(pinouts)
            pinouts.append(legs)
        sheet = say.get('Datasheet', '')
        parts.append([name, group, say['Description'], say.get('ki_keywords', ''), say.get('Footprint', '').split(':')[-1], body(say.get('Footprint', ''), len(legs)), where[key], sheet if sheet.startswith('http') else ''])
commit = subprocess.run(['git', '-C', source, 'log', '-1', '--format=%H %cs'], capture_output=True, text=True, check=True).stdout.split()
out = ROOT / 'simulator/breadboard/catalog.json.gz'
text = json.dumps({'from': 'https://gitlab.com/kicad/libraries/kicad-symbols', 'commit': commit[0], 'day': commit[1], 'parts': parts, 'pinouts': pinouts}, ensure_ascii=False, separators=(',', ':'))
out.write_bytes(gzip.compress(text.encode(), 9, mtime=0))
print(f'{len(parts)} parts, {len(pinouts)} pinouts, {len(text) / 1e6:.1f} MB, {out.stat().st_size / 1e6:.2f} compressed')
