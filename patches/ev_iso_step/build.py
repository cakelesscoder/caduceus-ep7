#!/usr/bin/env python3
"""ev_iso_step: the Custom Menu D rows EV Step and ISO Step. docs/EV_ISO_STEP.md.

  python3 -I patches/ev_iso_step/build.py BASE.json --out NEW.json

Data only. Custom Menu D carries the stock records of the rows EV Step (64) and ISO Step (141) (label, help, value list in both menu trees, the inline entry
in the page kind's list A, the entry in the Custom Menu viewer's value-column types); only the page's row list leaves
them out. The layer reads the row list as it finds it (other layers extend it too), adds them and points the row
record at a read-only copy in .evs (section 5, dead `sdk api` handlers). Needs extras_pages (its cut makes those
handlers dead code).
"""
import argparse, copy, importlib.util, json, struct
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SRC = 'patches/ev_iso_step'


def _load(name, path):
    s = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(s)
    s.loader.exec_module(m)
    return m


PL = _load('ep7_pl_build_ev_iso_step', ROOT / 'patches/plugin_loader/build.py')
ST, np = PL.ST, PL.np
STOCK, BASE = PL.STOCK, PL.BASE

DATA_DELTA = 0x61fc27d0 - 0x6025aa90               # .data RAM address - its init image in the flash
PAGE = 'Custom Menu D'
ROWS, ROWS_STOCK = 0x61150b7c, [273, 112, 143, 35]                          # the page's row record {u16 0, u16 count, u32 list of u16 ids}; its stock rows
ADD = ((64, 273), (141, None))                                        # (row, the row it follows; None: at the end)
LIST_A = (0x6114ae6c, 10)                                  # the page kind's list A: entries {0, id, 0} of the inline rows
RECORDS = ((0x6117df2c, 7), (0x61160430, 7))                                # the page's 36-B row records {u16 id, u16 values, ..} in the two menu trees
COLTYPES = (0x61161198, 97)                        # the Custom Menu viewer's value-column types {u16 id, u16 type}; 1: a list
DATA = (0x607e4210, 0x607e4230)                                      # the row list; the claim keeps 16 stock bytes at each end
CLAIM = (DATA[0] - 16, DATA[1] + 16)
DEAD = (0x607b6420, 0x607e87c5)                    # the `sdk api` handlers (docs/CODE_SPACE_SURVEY.md, section 2)
APITAB = (0x60aa2b30, 0x60aa2b30 + 1138 * 8)       # their table, read by the api dispatcher only


def refs_into(im, lo, hi):
    """Sources outside the dead handlers and their table of call / jmp encodings and of address words into [lo, hi)."""
    d = np.frombuffer(im, np.uint8).astype(np.int64)
    pc = np.arange(len(d) - 8, dtype=np.int64) + BASE
    out = []
    for op, n in ((0xdd, 4), (0xdc, 4), (0xcd, 2), (0xcc, 2)):
        disp = d[1:-7] | (d[2:-6] << 8) if n == 2 else d[1:-7] | (d[2:-6] << 8) | (d[3:-5] << 16) | (d[4:-4] << 24)
        disp = np.where(disp >= (1 << (8 * n - 1)), disp - (1 << (8 * n)), disp)
        out += [int(x) + BASE for x in np.nonzero((d[:-8] == op) & (pc + disp >= lo) & (pc + disp < hi))[0]]
    w = d[:-3] | (d[1:-2] << 8) | (d[2:-1] << 16) | (d[3:] << 24)
    out += [int(i) + BASE for off in (0, 0x40000000) for i in np.nonzero((w >= lo + off) & (w < hi + off))[0]]
    return sorted(r for r in out if not DEAD[0] <= r < DEAD[1] and not APITAB[0] <= r < APITAB[1])


def rows_of(im):
    z, n, lst = struct.unpack_from('<HHI', im, ROWS - BASE)
    at = lst - DATA_DELTA if lst >= 0x61fc0000 else lst
    if z or not 0 < n < 8 or not BASE <= at < BASE + len(im):
        raise SystemExit(f'{PAGE} row record: not as studied')
    return list(struct.unpack_from(f'<{n}H', im, at - BASE))


def has(im, table, n, size, fmt, want):
    return want in [struct.unpack_from(fmt, im, table + size * j - BASE) for j in range(n)]


def new_rows(ids):
    ids = list(ids)
    for sid, after in ADD:
        ids.insert(len(ids) if after is None else ids.index(after) + 1, sid)
    return ids


def check_base(spec, stock, im):
    if 'extras_pages' not in spec:
        raise SystemExit('needs extras_pages (its cut makes the sdk api handlers dead code)')
    if 'ev_iso_step' in spec:
        raise SystemExit('ev_iso_step is in the spec already')
    if rows_of(stock) != ROWS_STOCK:
        raise SystemExit(f'{PAGE}: stock rows not as studied')
    ids = rows_of(im)
    if any(s in ids for s, _ in ADD) or any(a is not None and a not in ids for _, a in ADD) or len(ids) + len(ADD) > 7:
        raise SystemExit(f'{PAGE}: rows {ids}')
    for sid, _ in ADD:
        if not has(im, *LIST_A, 12, '<3I', (0, sid, 0)) or not has(im, *COLTYPES, 4, '<HH', (sid, 1)) \
                or not all(sid in [struct.unpack_from('<H', im, r + 36 * j - BASE)[0] for j in range(n)] for r, n in RECORDS):
            raise SystemExit(f'row {sid}: a stock record is missing')
    if not DEAD[0] <= CLAIM[0] < CLAIM[1] <= DEAD[1] or im[CLAIM[0] - BASE:CLAIM[1] - BASE] != stock[CLAIM[0] - BASE:CLAIM[1] - BASE]:
        raise SystemExit('the claim is not stock dead code')
    bad = refs_into(im, *CLAIM)
    if bad:
        raise SystemExit(f'references into the claim: {[hex(r) for r in bad[:8]]}')
    return ids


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
                x['why'] += f' [ev_iso_step: {why}]'
    i = at
    while i < at + len(nw):
        if i in own:
            i += 1
            continue
        j = i
        while j < at + len(nw) and j not in own:
            j += 1
        spec['edits'].append(dict(kind='0x100', addr=hex(i), expect=stock[i - BASE:j - BASE].hex(), new=nw[i - at:j - at].hex(), source=SRC,
                                  why=f'ev_iso_step: {why}'))
        i = j


def apply(spec):
    stock = STOCK.read_bytes()
    spec = copy.deepcopy(spec)
    im = ST.img_of(spec, stock)
    ids = check_base(spec, stock, im)
    new = new_rows(ids)
    data = struct.pack(f'<{len(new)}H', *new)
    if len(data) > DATA[1] - DATA[0]:
        raise SystemExit('.evs is full')
    put(spec, stock, DATA[0], data, f'.evs ({len(data)} B, section 5 dead sdk api handlers): the row list of {PAGE}')
    put(spec, stock, ROWS, struct.pack('<HHI', 0, len(new), DATA[0]), f'{PAGE} row record: {ids} -> {new}')
    spec['ev_iso_step'] = dict(built_by=SRC, rows=new, regions={'.evs': [hex(DATA[0]), hex(DATA[1]), len(data)]}, claim=[hex(CLAIM[0]), hex(CLAIM[1])])
    return spec


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('spec', type=Path)
    ap.add_argument('--out', type=Path, required=True)
    a = ap.parse_args()
    spec = apply(json.loads(a.spec.read_text()))
    a.out.parent.mkdir(parents=True, exist_ok=True)
    a.out.write_text(json.dumps(spec, indent=1))
    print(json.dumps(spec['ev_iso_step']))
