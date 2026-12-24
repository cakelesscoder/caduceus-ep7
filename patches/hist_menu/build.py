#!/usr/bin/env python3
"""hist_menu: a Custom Menu C2 row "Histogram" (Standard / RAW / ETTR) for the raw histogram. docs/RAW_HIST.md.

  python3 -I patches/hist_menu/build.py BASE.json --out NEW.json

Data only. The row edits setting 1076, which is stored, saved and reset as any setting and which spot_af leaves
without a reader. The raw_hist blob reads it from its bank byte (0x6250f940) when it finds 1076 in list A of the
Custom Menu C pages (0x6114ae4c), that is, when this layer is built.
  - setting 1076's validator record gets the value list {0, 1, 2};
  - the Custom Menu C pages' records of row 318 (Histogram Settings, a row the pages carry and this body does not
    list; both menu trees) become the row of 1076: label, help, value lists;
  - the inline entry of row 310 (Mode Guide, likewise not listed) in the pages' list A and its entry in the Custom
    Menu viewer's table of value-column types become those of 1076;
  - page C2's row list (column mode 92) gets 1076 at its end;
  - .hma (section 5, dead `sdk api` handlers): the row list, the validator's values, the value list and the texts.
Needs raw_hist and spot_af.
"""
import argparse, copy, importlib.util, json, struct
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SRC = 'patches/hist_menu'


def _load(name, path):
    s = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(s)
    s.loader.exec_module(m)
    return m


SA = _load('ep7_sa_build_hm', ROOT / 'patches/spot_af/build.py')
ST, STOCK, BASE = SA.ST, SA.STOCK, SA.BASE

SID = 1076
DATA_DELTA = 0x61fc27d0 - 0x6025aa90               # .data RAM address - its init image in the flash
ROWS, ROWS_STOCK = 0x61150b74, [1043, 3447, 82]    # page C2's row record {u16 0, u16 count, u32 list of u16 ids}
RECS = (0x6117dc80 + 13 * 36, 0x61160184 + 13 * 36)   # row 318's record in the two menu trees: {u16 id, u16 values, u16 values,
STRTAB = (0x611799dc, 0x6115d8b8)                     # the trees' pointer of string-table (kind 4) entries
REC_OLD = 318                                         # u16 0, label, help {u16 kind, u16 string, u32 ptr}, u32 list, u32 0, u32 list}
LIST_A, LIST_A_OLD = 0x6114ae48, 310               # 2CNL kinds 73 / 74, list A: the entry {0, id, 0} of row 310
COLTYPE = 0x61161214                               # the Custom Menu viewer's value-column types {u16 id, u16 type}: {310, 1}
VAL_REC = 0x604cc98c + 20 * 1040                   # validator record of setting 1076: {u16 sid, u16 attr, u32 list, u32 alt, u16 bytes, ..}
VAL_STOCK = bytes.fromhex('340480000ec34c60000000000200010000010000')
HMA = (0x607e52c0, 0x607e5420)                     # data; the claim keeps 16 stock bytes at each end
CLAIM = (0x607e52b0, 0x607e5430)
LABEL = b'Histogram\0'
HELP = b'RAW needs RAWHIST.BIN on\r\nthe card. ETTR adds the\r\nclipping line and marks.\0'
VALUES = (264, 299, b'ETTR\0')                     # the stock strings "Standard" and "RAW", and a literal text


def rows_of(im):
    z, n, lst = struct.unpack_from('<HHI', im, ROWS - BASE)
    at = lst - DATA_DELTA if lst >= 0x61fc0000 else lst
    if z or not 3 <= n <= 6 or not BASE <= at < BASE + len(im):
        raise SystemExit('page C2 rows: not as studied')
    ids = list(struct.unpack_from(f'<{n}H', im, at - BASE))
    if SID in ids or REC_OLD in ids or LIST_A_OLD in ids:
        raise SystemExit(f'page C2 rows {ids}')
    return ids


def edits(im, ids):
    new = ids + [SID]
    out = struct.pack(f'<{len(new)}H', *new)
    out += b'\0' * (-len(out) % 4)
    at = lambda: HMA[0] + len(out)
    a = dict(rows=HMA[0])
    a['label'] = at(); out += LABEL
    a['help'] = at(); out += HELP
    a['valid'] = at(); out += bytes(range(len(VALUES)))
    tx = {}
    for i, v in enumerate(VALUES):
        if isinstance(v, bytes):
            tx[i] = at(); out += v
    out += b'\0' * (-len(out) % 4)
    a['vals'] = []
    for st in STRTAB:
        a['vals'].append(at())
        out += b''.join(struct.pack('<IHHI', i, 5, 0, tx[i]) if i in tx else struct.pack('<IHHI', i, 4, v, st) for i, v in enumerate(VALUES))
    if len(out) > HMA[1] - HMA[0]:
        raise SystemExit('.hma is full')
    n = len(VALUES)
    rec = lambda t: struct.pack('<4H', SID, n, n, 0) + struct.pack('<HHI', 5, 144, a['label']) + struct.pack('<HHI', 5, 1123, a['help']) \
        + struct.pack('<3I', a['vals'][t], 0, a['vals'][t])
    e = {ROWS: (struct.pack('<HHI', 0, len(new), HMA[0]), f'page C2 row record: {ids} -> {new}'),
         LIST_A: (struct.pack('<3I', 0, SID, 0), f'Custom Menu C list A: inline row {LIST_A_OLD} -> {SID}'),
         COLTYPE: (struct.pack('<HH', SID, 1), f'Custom Menu value-column type 1 (list): row {LIST_A_OLD} -> {SID}'),
         VAL_REC + 4: (struct.pack('<IIH', a['valid'], 0, n), f'setting {SID} validator list -> {list(range(n))}')}
    for t, r in enumerate(RECS):
        e[r] = (rec(t), f'Custom Menu C row record {r:#x}: row {REC_OLD} -> {SID}, "Histogram" with its texts and value list')
    return out, a, new, e


def check_base(spec, stock, im):
    for need in ('raw_hist', 'spot_af', 'extras_pages'):
        if need not in spec:
            raise SystemExit(f'needs {need}')
    if 'hist_menu' in spec:
        raise SystemExit('hist_menu is in the spec already')
    for b in (stock, im):
        if b[VAL_REC - BASE:VAL_REC - BASE + 20] != VAL_STOCK:
            raise SystemExit('the validator record of setting 1076: not as studied')
        if b[LIST_A - BASE:LIST_A - BASE + 12] != struct.pack('<3I', 0, LIST_A_OLD, 0) or b[COLTYPE - BASE:COLTYPE - BASE + 4] != struct.pack('<HH', LIST_A_OLD, 1):
            raise SystemExit('list A: not as studied')
        for r in RECS:
            if struct.unpack_from('<4H', b, r - BASE) != (REC_OLD, 0, 0, 0) or struct.unpack_from('<HH', b, r + 8 - BASE) != (4, 144):
                raise SystemExit(f'row record {r:#x}: not as studied')
    if rows_of(stock) != ROWS_STOCK:
        raise SystemExit('page C2: stock rows not as studied')
    if not SA.DEAD[0] <= CLAIM[0] < CLAIM[1] <= SA.DEAD[1] or im[CLAIM[0] - BASE:CLAIM[1] - BASE] != stock[CLAIM[0] - BASE:CLAIM[1] - BASE]:
        raise SystemExit('the claim is not stock dead code')
    bad = SA.refs_into(im, *CLAIM)
    if bad:
        raise SystemExit(f'references into the claim: {[hex(r) for r in bad[:8]]}')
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
                x['why'] += f' [hist_menu: {why}]'
    i = at
    while i < at + len(nw):
        if i in own:
            i += 1
            continue
        j = i
        while j < at + len(nw) and j not in own:
            j += 1
        spec['edits'].append(dict(kind='0x100', addr=hex(i), expect=stock[i - BASE:j - BASE].hex(), new=nw[i - at:j - at].hex(), source=SRC,
                                  why=f'hist_menu: {why}'))
        i = j


def apply(spec):
    stock = STOCK.read_bytes()
    spec = copy.deepcopy(spec)
    im = ST.img_of(spec, stock)
    ids = check_base(spec, stock, im)
    data, a, new, e = edits(im, ids)
    put(spec, stock, HMA[0], data, f'.hma ({len(data)} B, section 5 dead sdk api handlers): row list, validator values, value list, texts')
    for at in sorted(e):
        put(spec, stock, at, *e[at])
    spec['hist_menu'] = dict(built_by=SRC, sid=SID, rows=new, regions={'.hma': [hex(HMA[0]), hex(HMA[1]), len(data)]},
                             claim=[hex(CLAIM[0]), hex(CLAIM[1])], data={k: [hex(x) for x in v] if isinstance(v, list) else hex(v) for k, v in a.items()}, sites=[hex(x) for x in sorted(e)])
    return spec


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('spec', type=Path)
    ap.add_argument('--out', type=Path, required=True)
    a = ap.parse_args()
    spec = apply(json.loads(a.spec.read_text()))
    a.out.parent.mkdir(parents=True, exist_ok=True)
    a.out.write_text(json.dumps(spec, indent=1))
    print(json.dumps(spec['hist_menu']))
