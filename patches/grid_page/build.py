#!/usr/bin/env python3
"""grid_page: a Grid Settings page (Display Color, Displayed Grid) on Custom Menu C1. docs/GRID_PAGE.md.

  python3 -I patches/grid_page/build.py BASE.json --out NEW.json

Data only. The firmware has screen (14, 56), 2CNL kind 127, column mode 120: Display Color (1118, two presets with
their editors (8, 432) / (8, 433)), Displayed Grid (155) and Apply Settings to EVF (1120). No list of this body has a
transition to it; page C1 lists Displayed Grid as a row of its own. The layer
  - turns page C's row record of Multi Function Settings (5034, on no page of this body, no value column) into row
    5092 "Grid Settings" (string 0xca0, in every language table) with Displayed Grid's help, in both menu trees;
  - gives that row's transitions in page C's lists B and C the row id and the screen (14, 56);
  - puts the row in Displayed Grid's place in C1's row list (column mode 91);
  - lists the first two rows on the grid page (the third is the EVF's).
"""
import argparse, copy, importlib.util, json, struct, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SRC = 'patches/grid_page'


def _load(name, path):
    s = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(s)
    s.loader.exec_module(m)
    return m


PL = _load('ep7_pl_build_grid_page', ROOT / 'patches/plugin_loader/build.py')
ST, STOCK, BASE = PL.ST, PL.STOCK, PL.BASE

ROW, DONOR, GRID, LABEL = 5092, 5034, 155, 0xca0   # the new row, the row whose record it takes, Displayed Grid, "Grid Settings"
SCREEN, KIND, MODE, PAGE_ROWS = 56, 127, 120, (1118, 155, 1120)   # the grid page: screen key, 2CNL kind, column mode, its rows
KIND_C, MODE_C1 = 73, 91                           # page C's 2CNL kind (74 has the same lists), C1's column mode
RECS = (0x6117dc80, 0x61160184)                    # page C's 19 row records (36 B) in the two menu trees
PAGES = (0x6114b2e0, 156)                          # 2CNL records, 36 B
SCREENS = (0x6119cb54, 132)                        # group 14's screens {key, actuator, 2CNL kind, ..}, 24 B
MODE_LISTS = (0x61150bb4, 15)                      # Custom Menu pages: {u16 mode, u16 n, u32 records {u16 0, u16 count, u32 list (RAM)}}
COL_MODES = (0x61150328, 150)                      # column modes {u32 mode, u32 list, u16 n, u16}, 12 B
DATA_DELTA = 0x61fc27d0 - 0x6025aa90               # .data RAM address - its init image in the flash
COND, TYPES = (0x60adf518, 611), (0x61161198, 97)  # grey-out table (12 B, u16 id), value-column types (4 B, u16 id)


def u(fmt, b, a):
    return struct.unpack_from(fmt, b, a - BASE)


def page(b, kind):
    return next(r for r in (u('<9I', b, PAGES[0] + 36 * j) for j in range(PAGES[1])) if r[0] == kind)


def transitions(b, row):
    r = page(b, KIND_C)
    out = [[lst + 24 * j for j in range(n & 0xffff) if u('<IHH', b, lst + 24 * j) == (1, row, 0)] for lst, n in ((r[5], r[6]), (r[7], r[8]))]
    if [len(x) for x in out] != [1, 1]:
        raise SystemExit(f'page C, row {row}: transitions not as studied')
    return out[0][0], out[1][0]


def record(b, recs, row):
    hits = [recs + 36 * j for j in range(19) if u('<H', b, recs + 36 * j)[0] == row]
    if len(hits) != 1:
        raise SystemExit(f'page C, row {row}: records in {recs:#x}: {len(hits)}')
    return hits[0]


def c1_list(b):
    """(the image address of C1's row list, its ids)."""
    rec = next(p for m, n, p in (u('<HHI', b, MODE_LISTS[0] + 8 * j) for j in range(MODE_LISTS[1])) if m == MODE_C1)
    z, count, lst = u('<HHI', b, rec)
    at = lst - DATA_DELTA if lst >= 0x61fc0000 else lst
    return at, u(f'<{count}H', b, at)


def grid_mode(b):
    return next((COL_MODES[0] + 12 * j, lst, n) for j in range(COL_MODES[1]) for m, lst, n in (u('<IIH', b, COL_MODES[0] + 12 * j),) if m == MODE)


def check_base(spec, stock, im):
    if 'grid_page' in spec:
        raise SystemExit('grid_page is in the spec already')
    ids = {u('<H', im, COND[0] + 12 * j)[0] for j in range(COND[1])} | {u('<H', im, TYPES[0] + 4 * j)[0] for j in range(TYPES[1])}
    for recs in RECS:
        ids |= {u('<H', im, recs + 36 * j)[0] for j in range(19)}
        if u('<4HH', im, record(im, recs, DONOR))[1:] != (0, 0, 0, 4) or u('<H', im, record(im, recs, GRID) + 16)[0] != 4:
            raise SystemExit('page C\'s records: not as studied')
    at, n = grid_mode(im)[0], grid_mode(im)[2]
    if ROW in ids or (SCREEN, 21, KIND) not in [u('<3I', im, SCREENS[0] + 24 * j) for j in range(SCREENS[1])] \
            or page(im, KIND)[2] != MODE or u(f'<{n}H', im, grid_mode(im)[1]) != PAGE_ROWS:
        raise SystemExit('the grid page: not as studied')
    if DONOR in c1_list(im)[1] or c1_list(im)[1].count(GRID) != 1:
        raise SystemExit('C1\'s row list: not as studied')
    transitions(im, DONOR)
    sys.path.insert(0, str(ROOT / 'tools'))
    import osd_extract as X
    o = X.OSD(X.COMPONENT, X.MAIN)
    tabs = [t for t in (o.strings(r)[1] for r in o.string_resources()) if len(t) > LABEL]
    if len(tabs) < 30 or any(not t[LABEL] for t in tabs):
        raise SystemExit('the label string is empty in a language')


def apply(spec):
    stock = STOCK.read_bytes()
    spec = copy.deepcopy(spec)
    im = ST.img_of(spec, stock)
    check_base(spec, stock, im)

    def put(a, new, why):
        spec['edits'].append(dict(kind='0x100', addr=hex(a), expect=stock[a - BASE:a - BASE + len(new)].hex(), new=new.hex(), source=SRC,
                                  why='grid_page: ' + why))
    for recs in RECS:
        r, g = record(im, recs, DONOR), record(im, recs, GRID)
        put(r, struct.pack('<H', ROW), f'row record {r:#x}: row {DONOR} -> {ROW}')
        put(r + 10, struct.pack('<H', LABEL), f'row {ROW}: label string {LABEL:#x}')
        put(r + 16, bytes(im[g + 16 - BASE:g + 24 - BASE]), f'row {ROW}: the help of row {GRID}')
    for t in transitions(im, DONOR):
        put(t + 4, struct.pack('<H', ROW), f'transition {t:#x}: row {DONOR} -> {ROW}')
        put(t + 12, struct.pack('<II', 14, SCREEN), f'row {ROW} opens screen (14, {SCREEN})')
    at, ids = c1_list(im)
    put(at + 2 * ids.index(GRID), struct.pack('<H', ROW), f'C1\'s row list: row {ROW} for row {GRID}')
    put(grid_mode(im)[0] + 8, struct.pack('<H', 2), f'column mode {MODE}: its first 2 rows')
    spec['grid_page'] = dict(built_by=SRC, row=ROW, screen=[14, SCREEN])
    return spec


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('spec', type=Path)
    ap.add_argument('--out', type=Path, required=True)
    a = ap.parse_args()
    spec = apply(json.loads(a.spec.read_text()))
    a.out.parent.mkdir(parents=True, exist_ok=True)
    a.out.write_text(json.dumps(spec, indent=1))
    print(json.dumps(spec['grid_page']))
