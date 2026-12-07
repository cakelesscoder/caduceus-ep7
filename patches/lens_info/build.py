#!/usr/bin/env python3
"""lens_info: Lens Info Settings on Custom Menu A.

  python3 -I patches/lens_info/build.py BASE.json --out NEW.json

The firmware carries the Lens Info Settings screens (row 5053: a list of 10 lenses, screen (14, 92); each with a
name, focal length and aperture) and its picture data takes the selected lens's name, focal length and aperture
for a lens without contacts (0x602a99be..), but no page of this body lists the row. Data only:
  - page A's row list has one more entry, 5053: the list goes to the stock list's place in the .data image, whose
    16 slots hold the 4 stock ids and 12 ids no record points at, and the row record names it with the new count;
  - page A's records of row 5082 (a row the page carries and this body does not list; both menu trees) become
    the tree's stock records of row 5053 (label, help, lists);
  - page A's two transitions of row 5082 become row 5053's to the screen (14, 92).
After focus_ring when it is built (its row stays, the list moves).
"""
import argparse, copy, importlib.util, json, struct
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SRC = 'patches/lens_info'


def _load(name, path):
    s = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(s)
    s.loader.exec_module(m)
    return m


PL = _load('ep7_pl_build_li', ROOT / 'patches/plugin_loader/build.py')
ST = PL.ST
STOCK, BASE = PL.STOCK, PL.BASE

SID, REC_OLD = 5053, 5082
DATA_DELTA = 0x61fc27d0 - 0x6025aa90               # .data RAM address - its init image in the flash
ROWS = 0x61150b5c                                  # page A's row record {u16 0, u16 count, u32 list of u16 ids}
LIST, SLOTS = 0x61fc1dcc, 16                       # the stock list (RAM): 4 ids, then 12 of lists nothing points at
ROWS_STOCK = (65, 241, 5009, 81)
RECS = (0x6117d824 + 17 * 36, 0x6115fd28 + 17 * 36)    # row 5082's record in the two menu trees (page A's, 36 B)
SRCS = (0x6117e3d0, 0x611608d4)                    # row 5053's stock record in the same trees
OPENS = (0x61148094 + 13 * 24, 0x611481e4 + 10 * 24)   # page A's transitions {1, 5082, 0, 8, 46, 0}
OPEN_OLD = struct.pack('<6I', 1, REC_OLD, 0, 8, 46, 0)
OPEN_NEW = struct.pack('<6I', 1, SID, 0, 14, 92, 0)


def rows_of(im):
    z, n, lst = struct.unpack_from('<HHI', im, ROWS - BASE)
    at = lst - DATA_DELTA if lst >= 0x61fc0000 else lst
    if z or not 4 <= n <= 6 or not BASE <= at < BASE + len(im):
        raise SystemExit('page A rows: not as studied')
    ids = list(struct.unpack_from(f'<{n}H', im, at - BASE))
    if SID in ids or REC_OLD in ids:
        raise SystemExit(f'page A rows {ids}')
    return ids


def pointed(im):
    """The addresses after the list's first, up to its 16th slot, that a word of the image names."""
    return [a for a in range(LIST + 1, LIST + 2 * SLOTS) if struct.pack('<I', a) in im]


def check_base(spec, stock, im):
    if 'lens_info' in spec:
        raise SystemExit('lens_info is in the spec already')
    if struct.unpack_from('<4H', stock, LIST - DATA_DELTA - BASE) != ROWS_STOCK or struct.unpack_from('<HHI', stock, ROWS - BASE) != (0, 4, LIST):
        raise SystemExit('page A rows: not as studied')
    for b in (stock, im):
        if pointed(b):
            raise SystemExit('the slots after the stock list are pointed at')
        for r, s in zip(RECS, SRCS):
            if struct.unpack_from('<H', b, r - BASE)[0] != REC_OLD or b[s - BASE:s - BASE + 36] != stock[s - BASE:s - BASE + 36] \
                    or struct.unpack_from('<H', stock, s - BASE)[0] != SID:
                raise SystemExit(f'row record {r:#x}: not as studied')
        for o in OPENS:
            if b[o - BASE:o - BASE + 24] != OPEN_OLD:
                raise SystemExit(f'transition {o:#x}: not as studied')
    return rows_of(im)


def put(spec, stock, at, nw, why):
    """Write nw at `at`: bytes inside an edit of the spec go into that edit, the others into new edits."""
    own = {}
    for x in spec['edits']:
        if x['kind'] == '0x100' and not x['addr'].startswith('off:'):
            xa, b = int(x['addr'], 16), None
            for i in range(max(at, xa), min(at + len(nw), xa + len(x['new']) // 2)):
                b = b or bytearray.fromhex(x['new'])
                b[i - xa] = nw[i - at]
                own[i] = x
            if b:
                x['new'] = b.hex()
                x['why'] += f' [lens_info: {why}]'
    i = at
    while i < at + len(nw):
        if i in own:
            i += 1
            continue
        j = i
        while j < at + len(nw) and j not in own:
            j += 1
        spec['edits'].append(dict(kind='0x100', addr=hex(i), expect=stock[i - BASE:j - BASE].hex(), new=nw[i - at:j - at].hex(), source=SRC,
                                  why=f'lens_info: {why}'))
        i = j


def apply(spec):
    stock = STOCK.read_bytes()
    spec = copy.deepcopy(spec)
    ids = check_base(spec, stock, ST.img_of(spec, stock))
    new = ids + [SID]
    put(spec, stock, LIST - DATA_DELTA + 8, struct.pack(f'<{len(new) - 4}H', *new[4:]), f'page A\'s row list in the stock list\'s place (.data image): {new}')
    if ids[:4] != list(ROWS_STOCK):
        put(spec, stock, LIST - DATA_DELTA, struct.pack('<4H', *new[:4]), 'page A\'s row list, its first 4 ids')
    put(spec, stock, ROWS, struct.pack('<HHI', 0, len(new), LIST), f'Custom Menu A row record: {ids} -> {new}')
    for r, s in zip(RECS, SRCS):
        put(spec, stock, r, stock[s - BASE:s - BASE + 36], f'Custom Menu A row record {r:#x}: row {REC_OLD} -> the stock record of row {SID} ({s:#x})')
    for o in OPENS:
        put(spec, stock, o, OPEN_NEW, f'Custom Menu A transition {o:#x}: row {REC_OLD} -> row {SID} opens Lens Info Settings (14, 92)')
    spec['lens_info'] = dict(built_by=SRC, rows=new, row_list=hex(LIST))
    return spec


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('spec', type=Path)
    ap.add_argument('--out', type=Path, required=True)
    a = ap.parse_args()
    spec = apply(json.loads(a.spec.read_text()))
    a.out.parent.mkdir(parents=True, exist_ok=True)
    a.out.write_text(json.dumps(spec, indent=1))
    print(json.dumps(spec['lens_info']))
