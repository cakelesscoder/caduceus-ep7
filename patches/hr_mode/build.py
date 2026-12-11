#!/usr/bin/env python3
"""hr_mode: a Custom Menu C2 row "Computational Mode" (High Res / ND2 / ND4 / ND8 / the three ND with a 14-bit ORF) for
the High Res blob's mode. docs/HIGH_RES.md.

  python3 -I patches/hr_mode/build.py BASE.json --out NEW.json

The row edits setting 1077, which is stored, saved and reset as any setting and which
spot_af leaves without a reader. The high_res layer and its blob read it from its bank byte (0x6250f941).
  - setting 1077's validator record gets the value list {0, 8, 1, 2, 3, 5, 6, 7} (bit 2: a 14-bit ORF; 8: High Res
    with its motion blend);
  - the Custom Menu C pages' records of row 310 (Mode Guide, a row the pages carry and this body does not list; both
    menu trees) become the row of 1077: label, help, value lists;
  - the inline entry of row 681 (likewise not listed) in the pages' list A and its entry in the Custom Menu
    viewer's table of value-column types become those of 1077;
  - page C2's row list (column mode 92) gets 1077 at its end;
  - the row is greyed while High Res Shot (setting 775) is Off: the menu's condition record of row 310 becomes that
    of 1077, with one condition, the predicate table's entry 103 (which no row's conditions use), which becomes a
    routine in .hmb: 1 when setting 775 is 0;
  - .hmb (section 5, dead `sdk api` handlers): the row list, the validator's values, the value list, the texts, the
    condition and its routine.
Needs high_res and spot_af.
"""
import argparse, copy, importlib.util, json, struct
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SRC = 'patches/hr_mode'


def _load(name, path):
    s = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(s)
    s.loader.exec_module(m)
    return m


SA = _load('ep7_sa_build_hrm', ROOT / 'patches/spot_af/build.py')
ST, STOCK, BASE = SA.ST, SA.STOCK, SA.BASE

SID = 1077
DATA_DELTA = 0x61fc27d0 - 0x6025aa90               # .data RAM address - its init image in the flash
ROWS, ROWS_STOCK = 0x61150b74, [1043, 3447, 82]    # page C2's row record {u16 0, u16 count, u32 list of u16 ids}
RECS = (0x6117dc80 + 14 * 36, 0x61160184 + 14 * 36)   # row 310's record in the two menu trees: {u16 id, u16 values, u16 values,
STRTAB = (0x611799dc, 0x6115d8b8)                     # the trees' pointer of string-table (kind 4) entries
REC_OLD = 310                                         # u16 0, label, help {u16 kind, u16 string, u32 ptr}, u32 list, u32 0, u32 list}
LIST_A, LIST_A_OLD = 0x6114ae30, 681               # 2CNL kinds 73 / 74, list A: the entry {0, id, 0} of row 681
COLTYPE = 0x61161234                               # the Custom Menu viewer's value-column types {u16 id, u16 type}: {681, 1}
VAL_REC = 0x604cc98c + 20 * 1041                   # validator record of setting 1077: {u16 sid, u16 attr, u32 list, u32 alt, u16 bytes, ..}
VAL_STOCK = bytes.fromhex('3504800010c34c60000000000200010000010000')
HMA = (0x607e6810, 0x607e6a30)                     # data; the claim keeps 16 stock bytes at each end
CLAIM = (0x607e6800, 0x607e6a40)
PINS = ((0x607ec66e, 'fccc0ca3ac60'), (0x607ec688, 'fccc04a3ac60'))   # `mov imm32,d0` (0x60aca30c, 0x60aca304): their
                                                   # bytes from +1 read as a call d16 into the claim
COND_REC = 0x60adf518 + 12 * 212                   # the menu's condition records {u16 id, u16 0, u32 condition bytes, u8 count, 3 x 0}: row 310's
COND_OLD = bytes.fromhex('360100006cecad6001000000')
PRED, PRED_N = 0x60ade144, 103                     # the conditions' routines (entered with `calls`, d0 = 1: the row is greyed); entry 103
PRED_OLD = 0x60829c7d
SID_ON, SID_GET = 775, 0x602cbc0a                  # High Res Shot; a setting's value (d0 = the setting; `call ..,[],4`)
LABEL = b'Computational Mode\0'
HELP = (b"HR Motion: slower, moving\r\nparts from frame 1.\r\nND2/4/8: 2, 4 or 8 of the\r\nburst's frames averaged\r\n"
        b"(blur, less noise), 20 MP.\r\n14-bit: needs LibRaw 0.22.\0")
VALUES = ((0, b'High Res\0'), (8, b'HR Motion\0'), (1, b'ND2\0'), (2, b'ND4\0'), (3, b'ND8\0'),
          (5, b'ND2 14-bit\0'), (6, b'ND4 14-bit\0'), (7, b'ND8 14-bit\0'))   # (value, literal text)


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
    a['valid'] = at(); out += bytes(v for v, _ in VALUES)
    a['cond'] = at(); out += bytes([PRED_N])
    a['off'] = at()                                # movm [d2],(sp); add -4,sp; clr d2; mov 775,d0; call SID_GET,[],4;
    out += bytes.fromhex('cf80f8fefc08') + b'\x2c' + struct.pack('<H', SID_ON)   # cmp 0,d0; bne +4; mov 1,d2; mov d2,d0; exthu d0; ret [d2],8
    out += b'\xdd' + struct.pack('<i', SID_GET - at()) + bytes.fromhex('0004a000c9048a01881cdf8008')
    tx = {}
    for i, (_, t) in enumerate(VALUES):
        tx[i] = at(); out += t
    out += b'\0' * (-len(out) % 4)
    a['vals'] = []
    for st in STRTAB:
        a['vals'].append(at())
        out += b''.join(struct.pack('<IHHI', v, 5, 0, tx[i]) for i, (v, _) in enumerate(VALUES))
    if len(out) > HMA[1] - HMA[0]:
        raise SystemExit('.hmb is full')
    n = len(VALUES)
    rec = lambda t: struct.pack('<4H', SID, n, n, 0) + struct.pack('<HHI', 5, 144, a['label']) + struct.pack('<HHI', 5, 1123, a['help']) \
        + struct.pack('<3I', a['vals'][t], 0, a['vals'][t])
    e = {ROWS: (struct.pack('<HHI', 0, len(new), HMA[0]), f'page C2 row record: {ids} -> {new}'),
         LIST_A: (struct.pack('<3I', 0, SID, 0), f'Custom Menu C list A: inline row {LIST_A_OLD} -> {SID}'),
         COLTYPE: (struct.pack('<HH', SID, 1), f'Custom Menu value-column type 1 (list): row {LIST_A_OLD} -> {SID}'),
         VAL_REC + 4: (struct.pack('<IIH', a['valid'], 0, n), f'setting {SID} validator list -> {[v for v, _ in VALUES]}'),
         COND_REC: (struct.pack('<HHIB', SID, 0, a['cond'], 1) + b'\0' * 3, f'menu condition record: row {REC_OLD} -> {SID}, one condition ({PRED_N})'),
         PRED + 4 * PRED_N: (struct.pack('<I', a['off']), f'menu condition routine {PRED_N} -> .hmb: setting {SID_ON} is 0')}
    for t, r in enumerate(RECS):
        e[r] = (rec(t), f'Custom Menu C row record {r:#x}: row {REC_OLD} -> {SID}, "Computational Mode" with its texts and value list')
    return out, a, new, e


def check_base(spec, stock, im):
    for need in ('high_res', 'spot_af', 'extras_pages'):
        if need not in spec:
            raise SystemExit(f'needs {need}')
    if 'hr_mode' in spec:
        raise SystemExit('hr_mode is in the spec already')
    for b in (stock, im):
        if b[VAL_REC - BASE:VAL_REC - BASE + 20] != VAL_STOCK or b[0x604cc310 - BASE:0x604cc312 - BASE] != b'\0\1':
            raise SystemExit('the validator record of setting 1077: not as studied')
        if b[LIST_A - BASE:LIST_A - BASE + 12] != struct.pack('<3I', 0, LIST_A_OLD, 0) or b[COLTYPE - BASE:COLTYPE - BASE + 4] != struct.pack('<HH', LIST_A_OLD, 1):
            raise SystemExit('list A: not as studied')
        if b[COND_REC - BASE:COND_REC - BASE + 12] != COND_OLD or struct.unpack_from('<I', b, PRED + 4 * PRED_N - BASE)[0] != PRED_OLD:
            raise SystemExit('the menu conditions: not as studied')
        for r in RECS:
            if struct.unpack_from('<4H', b, r - BASE) != (REC_OLD, 2, 2, 0):
                raise SystemExit(f'row record {r:#x}: not as studied')
    if rows_of(stock) != ROWS_STOCK:
        raise SystemExit('page C2: stock rows not as studied')
    if not SA.DEAD[0] <= CLAIM[0] < CLAIM[1] <= SA.DEAD[1] or im[CLAIM[0] - BASE:CLAIM[1] - BASE] != stock[CLAIM[0] - BASE:CLAIM[1] - BASE]:
        raise SystemExit('the claim is not stock dead code')
    bad = [r for r in SA.refs_into(im, *CLAIM)
           if not any(r == a + 1 and im[a - BASE:a + 6 - BASE].hex() == b for a, b in PINS)]
    if bad:
        raise SystemExit(f'references into the claim: {[hex(r) for r in bad[:8]]}')
    for i in range(611):                           # no row's conditions use the routine's entry
        _, _, p, n = struct.unpack_from('<HHIB', im, 0x60adf518 + 12 * i - BASE)
        if PRED_N in im[p - BASE:p - BASE + n]:
            raise SystemExit(f'condition routine {PRED_N} is in use')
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
                x['why'] += f' [hr_mode: {why}]'
    i = at
    while i < at + len(nw):
        if i in own:
            i += 1
            continue
        j = i
        while j < at + len(nw) and j not in own:
            j += 1
        spec['edits'].append(dict(kind='0x100', addr=hex(i), expect=stock[i - BASE:j - BASE].hex(), new=nw[i - at:j - at].hex(), source=SRC,
                                  why=f'hr_mode: {why}'))
        i = j


def apply(spec):
    stock = STOCK.read_bytes()
    spec = copy.deepcopy(spec)
    im = ST.img_of(spec, stock)
    ids = check_base(spec, stock, im)
    data, a, new, e = edits(im, ids)
    put(spec, stock, HMA[0], data, f'.hmb ({len(data)} B, section 5 dead sdk api handlers): row list, validator values, value list, texts')
    for at in sorted(e):
        put(spec, stock, at, *e[at])
    spec['hr_mode'] = dict(built_by=SRC, sid=SID, rows=new, regions={'.hmb': [hex(HMA[0]), hex(HMA[1]), len(data)]},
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
    print(json.dumps(spec['hr_mode']))
