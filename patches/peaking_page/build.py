#!/usr/bin/env python3
"""peaking_page: Custom Menu C's row Peaking Color opens the stock peaking page. docs/PEAKING_PAGE.md.

  python3 -I patches/peaking_page/build.py BASE.json --out NEW.json

Data only, two transitions. The firmware has a peaking page, screen (14, 84), with the rows Peaking Color (566),
Highlight Intensity (756) and Image Brightness Adj. (757); nothing on this body opens it. Custom Menu C's row Peaking
Color opens the colour picker (8, 189); its two transitions `{1, 566, 0, 8, 189, 0}` (the page kind's lists B and C)
become `{1, 566, 0, 14, 84, 0}`. The colour picker stays reachable from the page's own Peaking Color row.
"""
import argparse, copy, importlib.util, json, struct
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SRC = 'patches/peaking_page'


def _load(name, path):
    s = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(s)
    s.loader.exec_module(m)
    return m


PL = _load('ep7_pl_build_peaking_page', ROOT / 'patches/plugin_loader/build.py')
ST, STOCK, BASE = PL.ST, PL.STOCK, PL.BASE

SITES = (0x61148664, 0x611487fc)                   # the transitions of row 566 in lists B and C of 2CNL kinds 73 / 74
OLD = struct.pack('<6I', 1, 566, 0, 8, 189, 0)
NEW = struct.pack('<6I', 1, 566, 0, 14, 84, 0)
PAGE = (0x6114c594, 114, 0x61145d54)               # the page of screen (14, 84): its 2CNL record, kind, list B
PAGE_ROWS = [(566, 0, 8, 189), (756, 0, 8, 322), (757, 0, 8, 323)]   # that list: each row's picker
SCREENS = (0x6119cb54, 132)                        # group 14's screen descriptors {key, actuator, actuator param, viewer, ..}, 24 B


def check_base(spec, stock, im):
    if 'peaking_page' in spec:
        raise SystemExit('peaking_page is in the spec already')
    for b in (stock, im):
        if any(b[a - BASE:a - BASE + 24] != OLD for a in SITES):
            raise SystemExit('the transitions of row 566: not as studied')
        kind, lst, n = struct.unpack_from('<I', b, PAGE[0] - BASE)[0], struct.unpack_from('<I', b, PAGE[0] + 20 - BASE)[0], struct.unpack_from('<H', b, PAGE[0] + 24 - BASE)[0]
        if (kind, lst, n) != (PAGE[1], PAGE[2], 3) or [struct.unpack_from('<6I', b, lst + 24 * j - BASE)[1:5] for j in range(3)] != PAGE_ROWS:
            raise SystemExit('the peaking page: not as studied')
        scr = [struct.unpack_from('<3I', b, SCREENS[0] + 24 * j - BASE) for j in range(SCREENS[1])]
        if [s for s in scr if s[0] == 84] != [(84, 21, PAGE[1])]:
            raise SystemExit('screen (14, 84): not as studied')


def apply(spec):
    stock = STOCK.read_bytes()
    spec = copy.deepcopy(spec)
    check_base(spec, stock, ST.img_of(spec, stock))
    for a in SITES:
        spec['edits'].append(dict(kind='0x100', addr=hex(a + 12), expect=OLD[12:20].hex(), new=NEW[12:20].hex(), source=SRC,
                                  why='peaking_page: Custom Menu C, row 566 (Peaking Color): screen (8, 189) -> (14, 84), the peaking page'))
    spec['peaking_page'] = dict(built_by=SRC, sites=[hex(a) for a in SITES])
    return spec


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('spec', type=Path)
    ap.add_argument('--out', type=Path, required=True)
    a = ap.parse_args()
    spec = apply(json.loads(a.spec.read_text()))
    a.out.parent.mkdir(parents=True, exist_ok=True)
    a.out.write_text(json.dumps(spec, indent=1))
    print(json.dumps(spec['peaking_page']))
