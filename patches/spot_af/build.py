#!/usr/bin/env python3
"""spot_af: a Shooting Menu 1 row "Spot Metering" (Center / AF Target). docs/SPOT_AF.md.

  python3 -I patches/spot_af/build.py BASE.json --out NEW.json

The stock exposure code puts the spot of Spot, Spot Highlight and Spot Shadow on the AF target when setting 1075
(key 0x9681), 1076 (0xf931) or 1077 (0xf941) is 1; no menu of this body lists them. This layer, data and
immediates only:
  - the two reads of 0xf931 / 0xf941 in that code read 0x9681: setting 1075 covers the three spot modes;
  - Shooting Menu 1's records of the row of setting 685 (an inline row the page carries and this body does not list)
    become the row of setting 1075: its list-A entry, label, help, the two value-list entries and its entry in the
    viewer's table of value-column types;
  - the page's row list gets 1075 after 1 (Metering);
  - .spa (section 5, dead `sdk api` handlers): the row list, the value list and the texts (label, values, help).
Needs extras_pages (its cut makes the `sdk api` handlers dead code). After high_res, when both are built.
"""
import argparse, copy, importlib.util, json, struct
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
SRC = 'patches/spot_af'


def _load(name, path):
    s = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(s)
    s.loader.exec_module(m)
    return m


PL = _load('ep7_pl_build_sa', ROOT / 'patches/plugin_loader/build.py')
ST, np = PL.ST, PL.np
STOCK, BASE = PL.STOCK, PL.BASE

SID, SID_OLD, SID_AFTER = 1075, 685, 1             # the setting; the row whose records it takes; the row it follows
KEY = bytes.fromhex('fccc81960000fca00c0b2a62')      # mov 0x9681,d0; mov (0x622a0b0c),a0
KEY_SITES = ((0x60428c05, 'fccc31f90000fca0100b2a62', 'Spot Highlight: key 0xf931'),     # in 0x60428b38, which places the spot
             (0x60428c22, 'fccc41f90000fca0140b2a62', 'Spot Shadow: key 0xf941'),
             (0x60428c45, 'fccc41f90000fca0140b2a62', 'Spot Shadow with tracking: key 0xf941'))
KEY_HEAD = (0x60428be5, KEY)                       # Spot's read of 0x9681, the pattern the others get
ROWS = 0x61150ab4                                  # Shooting Menu 1's row record {u16 0, u16 count, u32 list of u16 ids}
LIST_A = 0x6114acb0 + 12                           # 2CNL 62's list A, entry 1: {0, 685, 0} (inline rows)
ITEM = 0x6117a0cc + 6 * 12                         # the page's label entry {u32 id, u16 kind, u16 string, u32 ptr}
HELP = 0x6117a360 + 6 * 12                         # its help entry
VALS = (0x6117af0c + 3 * 8, 0x6117a05c + 1 * 8)    # its value-list entries {u16 id, u16 count, u32 list}
COLTYPE = 0x6117ed0e + 9 * 4                       # Menu_Viewer's value-column types (19 x {u16 id, u16 type}, read at 0x60e109ba): {685, 1}
STRTAB = 0x611799dc                                # the ptr of kind-4 (string table) entries
HELP_STR = 450                                     # the help string of row 1 (Metering), the fallback id of the help text
OFF_ON = (1454, 198)                               # the strings Off / On, the fallback ids of the value texts
SPA = (0x607e3ee0, 0x607e3fc0)                     # data; the claim 0x607e3ed0..0x607e3fd0 keeps 16 stock bytes at each end
CLAIM = (0x607e3ed0, 0x607e3fd0)
DEAD = (0x607b6420, 0x607e87c5)                    # the `sdk api` handlers (docs/CODE_SPACE_SURVEY.md, section 2)
APITAB = (0x60aa2b30, 0x60aa2b30 + 1138 * 8)       # their table, read by the api dispatcher only
TEXTS = dict(label=b'Spot Metering\0', v0=b'Center\0', v1=b'AF Target\0',
             help=b'Spot metering measures at\r\nthe center of the frame\r\nor at the AF target.\0')   # lines as the stock help texts break them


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
    if z or not 5 <= n <= 6 or not BASE <= lst < BASE + len(im):
        raise SystemExit('Shooting Menu 1 rows: not as studied')
    ids = list(struct.unpack_from(f'<{n}H', im, lst - BASE))
    if SID in ids or SID_OLD in ids or SID_AFTER not in ids:
        raise SystemExit(f'Shooting Menu 1 rows {ids}')
    return ids


def site_bytes():
    """{address: (old, new, why)} without the row record, whose old bytes depend on the base."""
    e = {a: (bytes.fromhex(old), KEY, f'exposure spot position {a:#x}, {w} -> key 0x9681 (setting {SID})') for a, old, w in KEY_SITES}
    e[LIST_A] = (struct.pack('<3I', 0, SID_OLD, 0), struct.pack('<3I', 0, SID, 0), f'2CNL 62 list A: inline row {SID_OLD} -> {SID}')
    e[COLTYPE] = (struct.pack('<HH', SID_OLD, 1), struct.pack('<HH', SID, 1), f'Menu_Viewer value-column type 1 (list): row {SID_OLD} -> {SID}')
    return e


def layout(ids):
    """.spa: the row list, the value list, the texts -> (bytes, {name: address})."""
    new = ids[:ids.index(SID_AFTER) + 1] + [SID] + ids[ids.index(SID_AFTER) + 1:]
    at, out, a = SPA[0], b'', {}
    a['rows'] = at
    out += struct.pack(f'<{len(new)}H', *new).ljust(16, b'\0')
    a['vals'] = at + len(out)
    tx = a['vals'] + 24
    for k, t in TEXTS.items():
        a[k] = tx
        tx += len(t)
    out += struct.pack('<IHHI', 0, 5, OFF_ON[0], a['v0']) + struct.pack('<IHHI', 1, 5, OFF_ON[1], a['v1']) + b''.join(TEXTS.values())
    if len(out) > SPA[1] - SPA[0]:
        raise SystemExit('.spa is full')
    return out, a, new


def check_base(spec, stock, im):
    if 'extras_pages' not in spec:
        raise SystemExit('needs extras_pages (its cut makes the sdk api handlers dead code)')
    if 'spot_af' in spec:
        raise SystemExit('spot_af is in the spec already')
    for b in (stock, im):
        if b[KEY_HEAD[0] - BASE:KEY_HEAD[0] - BASE + len(KEY)] != KEY_HEAD[1]:
            raise SystemExit(f'{KEY_HEAD[0]:#x}: not as studied')
        for a, (old, _, _) in site_bytes().items():
            if b[a - BASE:a - BASE + len(old)] != old:
                raise SystemExit(f'{a:#x}: not as studied')
        for a, s in ((ITEM, 1254), (HELP, 1255)):
            if b[a - BASE:a - BASE + 12] != struct.pack('<IHHI', SID_OLD, 4, s, STRTAB):
                raise SystemExit(f'{a:#x}: not as studied')
        for a in VALS:
            if struct.unpack_from('<HH', b, a - BASE) != (SID_OLD, 2):
                raise SystemExit(f'{a:#x}: not as studied')
        if b[HELP - 6 * 12 + 8 * 12 - BASE:HELP - 6 * 12 + 9 * 12 - BASE] != struct.pack('<IHHI', SID_AFTER, 4, HELP_STR, STRTAB):
            raise SystemExit('the help of row 1: not as studied')
    if not DEAD[0] <= CLAIM[0] < CLAIM[1] <= DEAD[1] or im[CLAIM[0] - BASE:CLAIM[1] - BASE] != stock[CLAIM[0] - BASE:CLAIM[1] - BASE]:
        raise SystemExit('the claim is not stock dead code')
    bad = refs_into(im, *CLAIM)
    if bad:
        raise SystemExit(f'references into the claim: {[hex(r) for r in bad[:8]]}')
    return rows_of(im)


def edits(im, ids):
    data, a, new = layout(ids)
    e = site_bytes()
    e[ITEM] = (im[ITEM - BASE:ITEM - BASE + 12], struct.pack('<IHHI', SID, 5, 1254, a['label']), f'page label entry: row {SID_OLD} -> {SID}, the text "Spot Metering"')
    e[HELP] = (im[HELP - BASE:HELP - BASE + 12], struct.pack('<IHHI', SID, 5, HELP_STR, a['help']), f'page help entry: row {SID_OLD} -> {SID}, the text in .spa')
    for v in VALS:
        e[v] = (im[v - BASE:v - BASE + 8], struct.pack('<HHI', SID, 2, a['vals']), f'value list entry {v:#x}: {SID_OLD} -> {SID}, "Center" / "AF Target"')
    e[ROWS] = (im[ROWS - BASE:ROWS - BASE + 8], struct.pack('<HHI', 0, len(new), a['rows']), f'Shooting Menu 1 row record: {ids} -> {new}')
    return data, a, new, e


def apply(spec):
    stock = STOCK.read_bytes()
    spec = copy.deepcopy(spec)
    im = ST.img_of(spec, stock)
    ids = check_base(spec, stock, im)
    data, a, new, e = edits(im, ids)
    spec['edits'].append(dict(kind='0x100', addr=hex(SPA[0]), expect=stock[SPA[0] - BASE:SPA[0] - BASE + len(data)].hex(), new=data.hex(), source=SRC,
                              why=f'spot_af .spa ({len(data)} B, section 5 dead sdk api handlers): row list, value list, texts'))
    for at in sorted(e):
        old, nw, why = e[at]
        hit = [x for x in spec['edits'] if x['kind'] == '0x100' and not x['addr'].startswith('off:')
               and int(x['addr'], 16) <= at and at + len(nw) <= int(x['addr'], 16) + len(x['new']) // 2]
        if hit:
            x = hit[0]
            b = bytearray.fromhex(x['new'])
            o = at - int(x['addr'], 16)
            b[o:o + len(nw)] = nw
            x['new'] = b.hex()
            x['why'] += f' [spot_af: {why}]'
        else:
            spec['edits'].append(dict(kind='0x100', addr=hex(at), expect=stock[at - BASE:at - BASE + len(nw)].hex(), new=nw.hex(), source=SRC,
                                      why=f'spot_af: {why}'))
    spec['spot_af'] = dict(built_by=SRC, sid=SID, rows=new, regions={'.spa': [hex(SPA[0]), hex(SPA[1]), len(data)]},
                           claim=[hex(CLAIM[0]), hex(CLAIM[1])], data={k: hex(v) for k, v in a.items()},
                           sites=[hex(x) for x in sorted(e)])
    return spec


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('spec', type=Path)
    ap.add_argument('--out', type=Path, required=True)
    a = ap.parse_args()
    spec = apply(json.loads(a.spec.read_text()))
    a.out.parent.mkdir(parents=True, exist_ok=True)
    a.out.write_text(json.dumps(spec, indent=1))
    print(json.dumps(spec['spot_af']))
