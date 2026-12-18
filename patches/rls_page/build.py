#!/usr/bin/env python3
"""rls_page: Rls Priority S and Rls Priority C on a page behind Custom Menu A2. docs/RLS_PRIORITY.md.

  python3 -I patches/rls_page/build.py BASE.json --out NEW.json

Data only, after menu_a2, ae_bkt (its dead-code helpers) and drive_menu. The firmware has the settings 79 (key
0x8df1, release priority in S-AF, default Off) and 80 (0x8e01, in C-AF, default On), read by the focus and release
code, and the strings "Rls Priority S" / "Rls Priority C". No row of this body names them. A Custom Menu row of
either opens no list: the menu's cursor mode of a row's list is the row's number, and modes 79 / 80 are other
screens here. The layer puts them on a page of the kind drive_menu uses, screen (14, 36), whose rows drive_menu
moved to screen (14, 35):
  - .rpd (dead `sdk api` handlers): two item records {u32 setting, u16 4, u16 label, ...}, each a copy of row
    1171's (Off / On) with the setting and its label string, the rows' list A entries {0, setting, 0}, their row
    list, and the A2 row's label and help texts;
  - column mode 109: the row list; 2CNL kind 36: list A; screen (14, 36): item key 22 (drive_menu moved its page
    to key 26), whose entry in both menu trees gets the two records;
  - page A's record of Preset MF distance (1303, no value column; no page of this body lists it) becomes row 5150
    "Release Priority" in both menu trees (label and help of kind 5); its transitions in page A's lists B and C open
    screen (14, 36); page A2's row list (menu_a2) gets the row at its end.
"""
import argparse, copy, importlib.util, json, struct, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SRC = 'patches/rls_page'


def _load(name, path):
    s = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(s); sys.modules[name] = m; s.loader.exec_module(m)
    return m


A2 = _load('ep7_a2_build_rls_page', ROOT / 'patches/menu_a2/build.py')
BK = _load('ep7_bk_build_rls_page', ROOT / 'patches/ae_bkt/build.py')
ST, STOCK, BASE, u = A2.ST, A2.STOCK, A2.BASE, A2.u

SETTINGS = ((79, 0xde), (80, 0xdd))                # setting, label string ("Rls Priority S" / "C")
LIKE = 1171                                        # the item record (Off / On) both rows copy
SCREEN, KIND, MODE, KEY = 36, 36, 109, 22          # the page: screen key, 2CNL kind, column mode, item key (drive_menu moved the page of key 22 to key 26)
SCREENS = (0x6119cb54, 132)                        # group 14's screens {key, actuator, 2CNL kind, viewer, item key, 0}, 24 B
PAGES, MODES = (0x6114b2e0, 156), (0x61150328, 150)
ITEMS = ((0x611c2c78, 129), (0x611d0444, 129))     # item tables {key, records, n, 0, title, title 2}, 24 B
DONOR, ROW = 1303, 5150                            # page A's record that opens the page; its row id
LABEL = b'Release Priority\0'
HELP = b'Release priority in S-AF\r\nand C-AF\0'
RPD = (0x607d6f08, 0x607d6ff8)                     # .rpd; the claim keeps 8 stock bytes at each end
CLAIM = (0x607d6f00, 0x607d7000)
API = ((0x60aa2b30, 0x60aa6088), (0x60ac7c98, 0x60ac9f10))  # the api table and the handlers' switch tables (CODE_SPACE_SURVEY §2)
COND, TYPES, INIT = (0x60adf518, 611, 12), (0x61161198, 97, 4), (0x61151474, 314, 8)   # tables by row id (u16 first)


def page(b, kind):
    return next((PAGES[0] + 36 * j, r) for j, r in ((j, u('<9I', b, PAGES[0] + 36 * j)) for j in range(PAGES[1])) if r[0] == kind)


def apply(spec):
    stock = STOCK.read_bytes()
    spec = copy.deepcopy(spec)
    if 'rls_page' in spec:
        raise SystemExit('rls_page is in the spec already')
    if 'menu_a2' not in spec or 'drive_menu' not in spec:
        raise SystemExit('needs menu_a2 and drive_menu')
    im = ST.img_of(spec, stock)
    if not BK.DEAD[0] <= CLAIM[0] < CLAIM[1] <= BK.DEAD[1] or im[CLAIM[0] - BASE:CLAIM[1] - BASE] != stock[CLAIM[0] - BASE:CLAIM[1] - BASE]:
        raise SystemExit('the claim is not stock dead code')
    bad = [r for r in BK.refs_into(im, *CLAIM) if not any(a <= r < c for a, c in API)]
    if bad:
        raise SystemExit(f'references into the claim: {[hex(r) for r in bad[:8]]}')
    if any(u('<H', im, t + s * j)[0] == ROW for t, n, s in (COND, TYPES, INIT) for j in range(n)) or struct.pack('<IHH', 1, ROW, 0) in im:
        raise SystemExit(f'row {ROW}: named by a table')
    pa, pr = page(im, KIND)
    if pr[1:3] != (3, MODE) or pr[5:] != (0, 0, 0, 0):
        raise SystemExit('2CNL kind 36: not as studied (needs drive_menu)')
    sc = next(SCREENS[0] + 24 * j for j in range(SCREENS[1]) if u('<I', im, SCREENS[0] + 24 * j)[0] == SCREEN)
    if u('<6I', im, sc)[1:] != (21, KIND, 0x31, 23, 0):
        raise SystemExit(f'screen (14, {SCREEN}): not as studied')
    mode = next(MODES[0] + 12 * j for j in range(MODES[1]) if u('<I', im, MODES[0] + 12 * j)[0] == MODE)

    def put(a, new, why):
        spec['edits'].append(dict(kind='0x100', addr=hex(a), expect=stock[a - BASE:a - BASE + len(new)].hex(), new=new.hex(), source=SRC,
                                  why='rls_page: ' + why))
    # .rpd: records (4-aligned), list A, row list, texts
    keys = [next(tab + 24 * j for j in range(n) if u('<I', im, tab + 24 * j)[0] == KEY) for tab, n in ITEMS]
    k22 = next(ITEMS[0][0] + 24 * j for j in range(ITEMS[0][1]) if u('<I', im, ITEMS[0][0] + 24 * j)[0] == 22)
    src = next(r for r in (u('<I', im, k22 + 4)[0] + 36 * j for j in range(14)) if u('<I', im, r)[0] == LIKE)
    if u('<HH', im, src + 4)[0] != 4 or u('<I', im, src + 16)[0] != 2:
        raise SystemExit(f'the item record of row {LIKE}: not as studied')
    at = RPD[0]
    recs = b''.join(struct.pack('<I', s) + struct.pack('<HH', 4, lab) + im[src + 8 - BASE:src + 36 - BASE] for s, lab in SETTINGS)
    lista = b''.join(struct.pack('<3I', 0, s, 0) for s, _ in SETTINGS)
    rows = struct.pack('<2H', *(s for s, _ in SETTINGS))
    o_rec, o_la, o_rows = at, at + len(recs), at + len(recs) + len(lista)
    o_label = o_rows + 4
    o_help = o_label + len(LABEL)
    blob = recs + lista + rows + LABEL + HELP
    if at + len(blob) > RPD[1]:
        raise SystemExit('.rpd is full')
    put(at, blob, f'.rpd ({len(blob)} B, section 5 dead sdk api handlers): item records of settings 79 / 80 (copies of row {LIKE}\'s), '
                  'list A, row list, the A2 row\'s texts')
    put(mode + 4, struct.pack('<IH', o_rows, 2), f'column mode {MODE}: rows 79, 80 (.rpd)')
    put(sc + 16, struct.pack('<I', KEY), f'screen (14, {SCREEN}): item key {KEY}')
    put(pa + 12, struct.pack('<II', o_la, 2), f'2CNL kind {KIND}: list A (.rpd), 2 entries')
    for k in keys:
        put(k + 4, struct.pack('<II', o_rec, 2), f'item table entry {k:#x}, key {KEY}: the 2 records (.rpd)')
    # the row that opens it
    for recs_a in (r for _, r in A2.TREES):
        r, = [recs_a + 36 * j for j in range(20) if u('<4H', im, recs_a + 36 * j) == (DONOR, 0, 0, 0)]
        if u('<H', im, r + 8)[0] != 4 or u('<H', im, r + 16)[0] != 4:
            raise SystemExit(f'record {r:#x}: label kinds')
        put(r, struct.pack('<H', ROW), f'row record {r:#x}: row {DONOR} -> {ROW}')
        put(r + 8, struct.pack('<H', 5), f'row {ROW}: label kind 5 (own text)')
        put(r + 12, struct.pack('<I', o_label), f'row {ROW}: label -> "Release Priority"')
        put(r + 16, struct.pack('<HHI', 5, 1123, o_help), f'row {ROW}: help -> the text at {o_help:#x}')
    ra = u('<9I', im, A2.REC_A)
    for lst, n in ((ra[5], ra[6] & 0xffff), (ra[7], ra[8] & 0xffff)):
        t, = [lst + 24 * j for j in range(n) if u('<IHH', im, lst + 24 * j) == (1, DONOR, 0)]
        put(t + 4, struct.pack('<H', ROW), f'transition {t:#x}: row {DONOR} -> {ROW}')
        put(t + 12, struct.pack('<II', 14, SCREEN), f'row {ROW} opens screen (14, {SCREEN})')
    rws = spec['menu_a2']['rows'] + [ROW]
    le = [e for e in spec['edits'] if e['addr'] == hex(A2.ROW_LIST - A2.DATA_DELTA) and e.get('source') == A2.SRC]
    ce = [e for e in spec['edits'] if e['addr'] == hex(A2.ROW_REC + 2) and e.get('source') == A2.SRC]
    if len(le) != 1 or len(ce) != 1 or len(rws) > A2.ROW_ROOM:
        raise SystemExit('menu_a2\'s row list edits not found')
    a = A2.ROW_LIST - A2.DATA_DELTA
    le[0].update(new=struct.pack(f'<{len(rws)}H', *rws).hex(), expect=stock[a - BASE:a - BASE + 2 * len(rws)].hex())
    le[0]['why'] += f' [rls_page: row {ROW} at the end]'
    ce[0]['new'] = struct.pack('<H', len(rws)).hex()
    ce[0]['why'] += f' [rls_page: {len(rws)} rows]'
    spec['menu_a2'] = dict(spec['menu_a2'], rows=rws)
    spec['rls_page'] = dict(built_by=SRC, row=ROW, screen=[14, SCREEN], settings=[s for s, _ in SETTINGS], claim=[hex(CLAIM[0]), hex(CLAIM[1])])
    return spec


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('spec', type=Path)
    ap.add_argument('--out', type=Path, required=True)
    a = ap.parse_args()
    spec = apply(json.loads(a.spec.read_text()))
    a.out.parent.mkdir(parents=True, exist_ok=True)
    a.out.write_text(json.dumps(spec, indent=1))
    print(json.dumps(spec['rls_page']))
