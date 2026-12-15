#!/usr/bin/env python3
"""drive_menu: the sequential and Pro Capture modes' settings on one page of Custom Menu A2. docs/DRIVE_MENU.md.

  python3 -I patches/drive_menu/build.py BASE.json --out NEW.json

Data only, after menu_a2. The firmware has six pages, screens (14, 35) - (14, 40), one a drive mode: Max fps and
Frame Count Limiter of Sequential L (429 / 1171), Sequential H (430 / 1173), silent H (769 / 1169) and silent L
(768 / 1167), and Max fps, Pre-shutter Frames and Frame Count Limiter of Pro Capture L (1159 / 1165 / 1161) and
H (1160 / 1166 / 1163). No list of this body has a transition to them. The six pages' row lists, list A entries
and row records lie one after another, so the first page takes all 14 rows:
  - column mode 108's row count and the list A count of 2CNL kind 35: 2 -> 14;
  - the screen takes item key 26 (Pro Capture L's), whose entry in both menu trees gets the 14 records and the
    title of key 22. The value drawer of keys 26 / 27 (0x60e8a975) writes the numbers of Pre-shutter Frames and
    of the limiter: it picks L's or H's by the page's key. Two code edits in place: it picks by the row (bit 1
    of the row id: 1165 / 1161 clear, 1166 / 1163 set), and a row that is none of the six draws its plain value
    (stock: returns). Row 1166's entry in the table of the keys' rows gets key 26;
  - its list B (the limiters' transitions to their editors) is a new list of the six, in the list B that 2CNL
    kind 85 had before menu_a2 gave the record page A's lists; the other five pages get no list B;
  - the six Max fps records get the names of their drive modes in both trees.
The row that opens the page is one of page A's records that this body lists on no page (5083, no value column):
  - its records in both menu trees get a row id of their own and a label and a help text of the layer's (label
    kind 5, English), which lie in the two list Bs the six pages had;
  - its transitions in page A's lists B and C (which page A2 shares) get the row id and the screen;
  - page A2's row list (column mode 102, menu_a2) gets the row at its end.
Frame Count Limiter of Pro Capture: its number opens in screens (8, 444) / (8, 445), whose viewer (kinds 0x56 /
0x57, layout 219) draws the title and no number on this body. The screens get the viewer of the sequential modes'
limiters (kind 0x61, layout 89, parameters 2 / 4 as screens (8, 48) / (8, 49) have them).
Max fps of Pro Capture: the stock lists (10 / 15 / 18 and 15 / 20 / 30 / 60 fps) become 1 / 5 / 10 and 1 / 5 / 10 /
15 fps, the values in tenths of a frame per second. On the camera L reaches about 10 and H about 15 frames per
second at every stock value. Max fps of Sequential H and silent L: this body stores 8.7 and 6.3 fps, which the
stock lists (10 .. 15; 1 .. 10, 15, 18) lack, so the row shows no value. The lists become 4 / 5 / 6 / 7 / 8 / 8.7
and 1 .. 6 / 6.3 / 7 .. 10 / 15. The entries {u32 value, label} are those of row 768's list in the same tree;
8.7 and 6.3 get a label text of the layer's. The settings' validator records name the values a setting takes (a
list entry of another value is drawn empty): their lists get the same values.
"""
import argparse, copy, importlib.util, json, struct, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SRC = 'patches/drive_menu'


def _load(name, path):
    s = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(s); sys.modules[name] = m; s.loader.exec_module(m)
    return m


A2 = _load('ep7_a2_build_drive_menu', ROOT / 'patches/menu_a2/build.py')
ST, STOCK, BASE, u = A2.ST, A2.STOCK, A2.BASE, A2.u

ROW, DONOR = 5090, 5083                            # the new row id, the stock row of the record it takes
LABEL, HELP = b'Drive Mode Customization\0', b'Frame rate and frame limit\r\nof the sequential and\r\nPro Capture modes\0'
SCREEN, MODE, KEY, KEY_H = 35, 108, 26, 27         # the page's screen key (and 2CNL kind), its column mode; Pro Capture L's and H's item keys
FIRST = 22                                         # the item key whose records and title the page takes
SCREENS = (0x6119cb54, 132)                        # group 14's screens {key, actuator, 2CNL kind, viewer, item key, 0}, 24 B
NUMBERS = (0x60e8a975, 26, 27)                     # the value drawer of item keys 26 / 27 (table 0x611c3ec4)
CODE = ((0x60e8a9a2, '5c0cfad00a07f060a01ac96d', 'f8bc16f8ec02c975cbcbcbcb'),   # which numbers it formats: by the page's item key -> by bit 1 of the row
        (0x60e8ab32, 'dff02c', 'ca6ecb'))          # a row that is none of the six: return -> the plain value (0x60e8aba0)
ROW_KEYS = (27, 1166, 1166)                        # the entry {u16 item key, u16 row, u32 setting} of Pre-shutter Frames H, one a menu tree
OTHERS = (36, 37, 38, 39, 40)                      # the 2CNL kinds of the pages whose rows it takes
ROWS = (429, 1171, 430, 1173, 768, 1167, 769, 1169, 1159, 1165, 1161, 1160, 1166, 1163)      # the six row lists, one after another
RECORDS = (429, 1171, 430, 1173, 769, 1169, 768, 1167, 1159, 1165, 1161, 1160, 1166, 1163)   # list A entries {0, row, 0} and item records
FPS_LABEL = 0xbb5                                  # "Max fps"
NAMES = {429: 0x439, 430: 0x435, 769: 0xa04, 768: 0xa05, 1159: 0xc46, 1160: 0xc45}   # the drive modes' names
LIST_B = (0x61148d24, 6)                           # 2CNL kind 85's stock list B (6 x 24 B): the page's list B
OWN = {87: b'8.7', 63: b'6.3'}                     # Max fps values whose label text the image lacks: the texts, after the label
OLD_B = ((0x611457fc, 4, HELP), (0x61147a64, 2, LABEL + b''.join(t + b'\0' for t in OWN.values())))   # the pages' stock list Bs (entries {2, limiter row, 1, 0, 8, editor}) and the texts each holds
MODES = (0x61150328, 150)                          # column modes {u32 mode, u32 list, u16 n, u16}, 12 B
ITEMS = ((0x611c2c78, 129), (0x611d0444, 129))     # item tables {key, records, n, 0, .., ..}, 24 B, both menu trees
FPS = ((1159, (10, 50, 100)), (1160, (10, 50, 100, 150)),    # Max fps of Pro Capture L / H, Sequential H and silent L: the values offered
       (430, (40, 50, 60, 70, 80, 87)), (768, (10, 20, 30, 40, 50, 60, 63, 70, 80, 90, 100, 150)))
VALID = 0x604cc98c                                 # validator records, 20 B: {u16 setting, u16 0x80, u32 list of u16, u32 0, u16 bytes, u16 2, ..}
FPS_VALID = ((1159, 1065, (100, 150, 180)), (1160, 1066, (150, 200, 300, 600)),   # setting, its record, its stock values
             (430, 387, (100, 110, 120, 130, 140, 150)), (768, 388, (10, 20, 30, 40, 50, 60, 70, 80, 90, 100, 150, 180)))
FPS_SRC = 768                                      # the row whose value list has an entry of each whole value
EDITORS = (0x6119a31c, 0x1ad)                      # group 8's screen descriptors {key, actuator, its parameter, viewer, its parameter, 0}
EDITOR = ((444, (13, 62, 0x56, 3), 48), (445, (13, 63, 0x57, 7), 49))   # screen, its stock descriptor, the screen whose viewer it gets
RECS = tuple(r for _, r in A2.TREES)               # page A's 20 row records (36 B) in the two menu trees
COND, TYPES = (0x60adf518, 611), (0x61161198, 97)  # grey-out table (12 B, u16 id), value-column types (4 B, u16 id)
PAGES = (0x6114b2e0, 156)                          # 2CNL records {kind, type, mode, list A, n, list B, n, list C, n}, 36 B


def lists(b):
    ra = u('<9I', b, A2.REC_A)
    return (ra[5], ra[6] & 0xffff), (ra[7], ra[8] & 0xffff)


def find(b, lst, n, row):
    hits = [lst + 24 * j for j in range(n) if u('<IHH', b, lst + 24 * j) == (1, row, 0)]
    if len(hits) != 1:
        raise SystemExit(f'transition of row {row} in {lst:#x}: {len(hits)}')
    return hits[0]


def page(b, kind):
    return next((PAGES[0] + 36 * j, r) for j, r in ((j, u('<9I', b, PAGES[0] + 36 * j)) for j in range(PAGES[1])) if r[0] == kind)


def check_base(spec, stock, im):
    if 'drive_menu' in spec or 'pc_menu' in spec:
        raise SystemExit('drive_menu (or pc_menu) is in the spec already')
    if 'menu_a2' not in spec:
        raise SystemExit('needs menu_a2 (page A2)')
    ids = {u('<H', im, COND[0] + 12 * j)[0] for j in range(COND[1])} | {u('<H', im, TYPES[0] + 4 * j)[0] for j in range(TYPES[1])}
    for recs in RECS:
        ids |= {u('<H', im, recs + 36 * j)[0] for j in range(20)}
        if [j for j in range(20) if u('<4H', im, recs + 36 * j) == (DONOR, 0, 0, 0)] == []:
            raise SystemExit(f'row {DONOR}: no record without a value list in {recs:#x}')
    if ROW in ids or DONOR in spec['menu_a2']['rows']:
        raise SystemExit(f'row {ROW} / {DONOR}: not as studied')
    sys.path.insert(0, str(ROOT / 'tools'))
    import osd_extract as X
    o = X.OSD(X.COMPONENT, X.MAIN)
    tabs = [t for t in (o.strings(r)[1] for r in o.string_resources()) if len(t) > 0xc46]
    if len(tabs) < 30 or any(not t[s] for t in tabs for s in NAMES.values()):
        raise SystemExit('a name string is empty in a language')
    at, n = LIST_B[0], 24 * LIST_B[1]
    if u('<I', stock, A2.REC + 20)[0] != at or u('<I', stock, A2.REC + 24)[0] & 0xffff != LIST_B[1] \
            or im[at - BASE:at - BASE + n] != stock[at - BASE:at - BASE + n] or any(struct.pack('<I', at + k) in im for k in range(n)):
        raise SystemExit('the list space: not free')
    for (lst, cnt, text), kinds in zip(OLD_B, ((35, 36, 37, 38), (39, 40))):
        refs = sum(im.count(struct.pack('<I', lst + k)) for k in range(24 * cnt))
        if refs != len(kinds) or any(page(im, k)[1][5:7] != (lst, cnt) for k in kinds) or len(text) > 24 * cnt:
            raise SystemExit(f'list B {lst:#x}: not as studied')


def fps_lists(b, sid, label=FPS_LABEL):
    """The value list and the popup list (address, count) of a Max fps row's item record, per menu tree."""
    out, i = [], b.find(struct.pack('<IHH', sid, 4, label))
    while i >= 0:
        r = struct.unpack_from('<9I', b, i)               # {id, label, strings, value list, n, 0, strings, popup list, n}
        if all(BASE < x < BASE + len(b) for x in (r[3], r[7])) and r[4] == r[8] < 64:
            out.append(((r[3], r[4]), (r[7], r[8])))
        i = b.find(struct.pack('<IHH', sid, 4, label), i + 1)
    return out


def apply(spec):
    stock = STOCK.read_bytes()
    spec = copy.deepcopy(spec)
    im = ST.img_of(spec, stock)
    check_base(spec, stock, im)

    def put(a, new, why):
        spec['edits'].append(dict(kind='0x100', addr=hex(a), expect=stock[a - BASE:a - BASE + len(new)].hex(), new=new.hex(), source=SRC,
                                  why='drive_menu: ' + why))
    # the page
    pa, pr = page(im, SCREEN)
    mode = next(MODES[0] + 12 * j for j in range(MODES[1]) if u('<I', im, MODES[0] + 12 * j)[0] == MODE)
    _, lst, n = u('<IIH', im, mode)
    k = len(ROWS)
    if pr[1:3] != (3, MODE) or pr[4] != 2 or pr[7:] != (0, 0) or n != 2 or u(f'<{k}H', im, lst) != ROWS \
            or tuple(u('<3I', im, pr[3] + 12 * j) for j in range(k)) != tuple((0, r, 0) for r in RECORDS):
        raise SystemExit('the page: not as studied')
    put(mode + 8, struct.pack('<H', k), f'column mode {MODE}: {k} rows {list(ROWS)}')
    put(pa + 16, struct.pack('<I', k), f'2CNL kind {SCREEN}: {k} list A entries')
    put(LIST_B[0], b''.join(im[l - BASE:l - BASE + 24 * c] for l, c, _ in OLD_B), f'2CNL kind {SCREEN}: list B, the six limiters\' transitions')
    put(pa + 20, struct.pack('<II', *LIST_B), f'2CNL kind {SCREEN}: list B -> {LIST_B[0]:#x}, {LIST_B[1]} entries')
    for kind in OTHERS:
        put(page(im, kind)[0] + 20, struct.pack('<II', 0, 0), f'2CNL kind {kind}: no list B (its rows are on screen (14, {SCREEN}))')
    for tab, cnt in ITEMS:
        t, f = (next(tab + 24 * j for j in range(cnt) if u('<I', im, tab + 24 * j)[0] == key) for key in (KEY, FIRST))
        first = u('<6I', im, f)
        recs = first[1]
        if first[2:4] != (2, 0) or u('<4I', im, t)[1:] != (recs + 36 * 8, 3, 0) or tuple(u('<I', im, recs + 36 * j)[0] for j in range(k)) != RECORDS:
            raise SystemExit(f'item table {tab:#x}: not as studied')
        put(t + 4, struct.pack('<II', recs, k), f'item table {tab:#x}, key {KEY}: the {k} records from {recs:#x}')
        put(t + 16, struct.pack('<II', *first[4:]), f'item table {tab:#x}, key {KEY}: the title of key {FIRST}')
        for j, row in enumerate(RECORDS):
            if row in NAMES:
                if u('<HH', im, recs + 36 * j + 4) != (4, FPS_LABEL):
                    raise SystemExit(f'record of row {row}: label')
                put(recs + 36 * j + 6, struct.pack('<H', NAMES[row]), f'row {row}: label string {NAMES[row]:#x}')
    sc = next(SCREENS[0] + 24 * j for j in range(SCREENS[1]) if u('<I', im, SCREENS[0] + 24 * j)[0] == SCREEN)
    if u('<6I', im, sc)[2:] != (SCREEN, 0x31, FIRST, 0):
        raise SystemExit('the screen: not as studied')
    put(sc + 16, struct.pack('<I', KEY), f'screen (14, {SCREEN}): item key {KEY} (its value drawer shows the Pro Capture rows\' numbers)')
    for a, old, new in CODE:
        if im[a - BASE:a - BASE + len(old) // 2].hex() != old:
            raise SystemExit(f'code at {a:#x}: not as studied')
        put(a, bytes.fromhex(new), 'value drawer of item keys 26 / 27: ' + ('L\'s or H\'s numbers by the row' if a == CODE[0][0] else 'other rows draw their plain value'))
    pat, hits = struct.pack('<HHI', *ROW_KEYS), []
    i = bytes(im).find(pat)
    while i >= 0:
        hits.append(BASE + i); i = bytes(im).find(pat, i + 1)
    if len(hits) != 2:
        raise SystemExit(f'row key entries: {len(hits)}')
    for a in hits:
        put(a, struct.pack('<H', KEY), f'row {ROW_KEYS[1]}: item key {KEY}')
    # the row that opens it
    (help_at, _, _), (label_at, _, _) = OLD_B
    for l, c, text in OLD_B:
        put(l, text.ljust(24 * c, b'\0'), f'text {text[:24]!r}..')
    for recs in RECS:
        r = next(recs + 36 * j for j in range(20) if u('<H', im, recs + 36 * j)[0] == DONOR)
        if u('<H', im, r + 8)[0] != 4 or u('<H', im, r + 16)[0] != 4:
            raise SystemExit(f'record {r:#x}: label kinds')
        put(r, struct.pack('<H', ROW), f'row record {r:#x}: row {DONOR} -> {ROW}')
        put(r + 8, struct.pack('<H', 5), f'row {ROW}: label kind 5 (own text)')
        put(r + 12, struct.pack('<I', label_at), f'row {ROW}: label -> the text at {label_at:#x}')
        put(r + 16, struct.pack('<HHI', 5, 1123, help_at), f'row {ROW}: help -> the text at {help_at:#x}')
    for lst, n in lists(im):
        t = find(im, lst, n, DONOR)
        put(t + 4, struct.pack('<H', ROW), f'transition {t:#x}: row {DONOR} -> {ROW}')
        put(t + 12, struct.pack('<II', 14, SCREEN), f'row {ROW} opens screen (14, {SCREEN})')
    scr = {u('<I', im, EDITORS[0] + 24 * j)[0]: EDITORS[0] + 24 * j for j in range(EDITORS[1])}
    for key, old, like in EDITOR:
        if u('<5I', im, scr[key])[1:] != old or u('<3I', im, scr[like])[1:2] != (13,):
            raise SystemExit(f'screen (8, {key}): not as studied')
        put(scr[key] + 12, im[scr[like] + 12 - BASE:scr[like] + 20 - BASE], f'screen (8, {key}): the viewer of screen (8, {like})')
    src = fps_lists(im, FPS_SRC)
    for sid, vals in FPS:
        trees = fps_lists(im, sid)
        if len(trees) != 2 or len(src) != 2 or any(n != len(vals) for t in trees for _, n in t):
            raise SystemExit(f'Max fps row {sid}: lists not as studied')
        for t, (sl, sn) in zip(trees, (x[0] for x in src)):
            have = {u('<I', im, sl + 12 * j)[0]: im[sl + 12 * j - BASE:sl + 12 * j - BASE + 12] for j in range(sn)}
            at = label_at + len(LABEL)
            for v, text in OWN.items():
                have[v] = struct.pack('<I', v) + have[10][4:8] + struct.pack('<I', at)
                at += len(text) + 1
            for lst, _ in t:
                put(lst, b''.join(have[v] for v in vals), f'Max fps of row {sid}: {[v / 10 for v in vals]} fps')
    for (sid, idx, old), (_, vals) in zip(FPS_VALID, FPS):
        rsid, attr, lst, alt, nb, size = u('<HHIIHH', im, VALID + 20 * idx)
        if (rsid, attr, alt, nb, size) != (sid, 0x80, 0, 2 * len(old), 2) or u(f'<{len(old)}H', im, lst) != old or len(vals) != len(old) \
                or sum(struct.pack('<I', lst + k) in im for k in range(nb)) != 1:
            raise SystemExit(f'validator of setting {sid}: not as studied')
        put(lst, struct.pack(f'<{len(vals)}H', *vals), f'setting {sid}: values {list(vals)} (validator list)')
    rows = spec['menu_a2']['rows'] + [ROW]
    le = [e for e in spec['edits'] if e['addr'] == hex(A2.ROW_LIST - A2.DATA_DELTA) and e.get('source') == A2.SRC]
    ce = [e for e in spec['edits'] if e['addr'] == hex(A2.ROW_REC + 2) and e.get('source') == A2.SRC]
    if len(le) != 1 or len(ce) != 1 or len(rows) > A2.ROW_ROOM:
        raise SystemExit('menu_a2\'s row list edits not found')
    at = A2.ROW_LIST - A2.DATA_DELTA
    le[0].update(new=struct.pack(f'<{len(rows)}H', *rows).hex(), expect=stock[at - BASE:at - BASE + 2 * len(rows)].hex())
    le[0]['why'] += f' [drive_menu: row {ROW} at the end]'
    ce[0]['new'] = struct.pack('<H', len(rows)).hex()
    ce[0]['why'] += f' [drive_menu: {len(rows)} rows]'
    spec['menu_a2'] = dict(spec['menu_a2'], rows=rows)
    spec['drive_menu'] = dict(built_by=SRC, row=ROW, screen=[14, SCREEN], rows=list(ROWS))
    return spec


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('spec', type=Path)
    ap.add_argument('--out', type=Path, required=True)
    a = ap.parse_args()
    spec = apply(json.loads(a.spec.read_text()))
    a.out.parent.mkdir(parents=True, exist_ok=True)
    a.out.write_text(json.dumps(spec, indent=1))
    print(json.dumps(spec['drive_menu']))
