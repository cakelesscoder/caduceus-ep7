#!/usr/bin/env python3
"""pc_menu: the Pro Capture settings pages on Custom Menu A2. docs/PRO_CAPTURE.md "Settings pages".

  python3 -I patches/pc_menu/build.py BASE.json --out NEW.json

Data only, after menu_a2. The firmware has the two pages, screens (14, 39) and (14, 40): Max fps (1159 / 1160),
Pre-shutter Frames (1165 / 1166) and Frame Count Limiter (1161 / 1163) of Pro Capture L / H. No list of this body
has a transition to them. Page A's records hold rows this body lists on no page; two of them (5083, 1413, both
without a value column) become the rows that open the pages:
  - their records in both menu trees get a row id of their own, the label "Pro Capture Low" / "Pro Capture High" and
    a help text of the layer's (kind 5, English; the Pro Capture modes' own help strings are empty in all languages
    but two). The texts lie in the list B that 2CNL kind 85 had before menu_a2 gave the record page A's lists;
  - their transitions in page A's lists B and C (which page A2 shares) get the row id and the screen;
  - page A2's row list (column mode 102, menu_a2) gets the two rows at its end.
Frame Count Limiter: its number opens in screens (8, 444) / (8, 445), whose viewer (kinds 0x56 / 0x57, layout 219)
draws the title and no number on this body. The screens get the viewer of the sequential modes' limiters (kind
0x61, layout 89, parameters 2 / 4 as screens (8, 48) / (8, 49) have them), which draws and edits the number.
Max fps: the stock lists (10 / 15 / 18 and 15 / 20 / 30 / 60 fps) become 1 / 5 / 10 and 1 / 5 / 10 / 15 fps, the
values in tenths of a frame per second. On the camera L reaches about 10 and H about 15 frames per second at every
stock value. The entries {u32 value, label} are those of row 768's list (1 .. 10, 15, 18 fps) in the same tree. The
settings' validator records name the values a setting takes (a list entry of another value is drawn empty): their
lists get the same values.
"""
import argparse, copy, importlib.util, json, struct, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SRC = 'patches/pc_menu'


def _load(name, path):
    s = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(s); sys.modules[name] = m; s.loader.exec_module(m)
    return m


A2 = _load('ep7_a2_build_pc_menu', ROOT / 'patches/menu_a2/build.py')
ST, STOCK, BASE, u = A2.ST, A2.STOCK, A2.BASE, A2.u

# row id, the record's stock row, label string, help text, screen key, the page's first row
ROWS = ((5090, 5083, 0xc46, b'Pro Capture L: frame rate,\r\npre-shutter frames, frame limit\0', 39, 1159),
        (5091, 1413, 0xc45, b'Pro Capture H: frame rate,\r\npre-shutter frames, frame limit\0', 40, 1160))
TEXT = (0x61148d24, 144)                           # 2CNL kind 85's stock list B (6 x 24 B)
FPS = ((1159, (10, 50, 100)), (1160, (10, 50, 100, 150)))   # Max fps of Pro Capture L / H: the values offered
VALID = 0x604cc98c                                 # validator records, 20 B: {u16 setting, u16 0x80, u32 list of u16, u32 0, u16 bytes, u16 2, ..}
FPS_VALID = ((1159, 1065, (100, 150, 180)), (1160, 1066, (150, 200, 300, 600)))   # setting, its record, its stock values
FPS_SRC = 768                                      # the row whose value list has an entry of each value
EDITORS = (0x6119a31c, 0x1ad)                      # group 8's screen descriptors {key, actuator, its parameter, viewer, its parameter, 0}
EDITOR = ((444, (13, 62, 0x56, 3), 48), (445, (13, 63, 0x57, 7), 49))   # screen, its stock descriptor, the screen whose viewer it gets
HELP = (5, 1123)                                   # a help label with its own text: {u16 5, u16 1123, u32 text}
RECS = tuple(r for _, r in A2.TREES)               # page A's 20 row records (36 B) in the two menu trees
COND, TYPES = (0x60adf518, 611), (0x61161198, 97)  # grey-out table (12 B, u16 id), value-column types (4 B, u16 id)
PAGES = (0x6114b2e0, 156)                          # 2CNL records
SCREENS = (0x6119cb54, 132)                        # group 14's screen descriptors {key, actuator, 2CNL kind, ..}, 24 B


def lists(b):
    ra = u('<9I', b, A2.REC_A)
    return (ra[5], ra[6] & 0xffff), (ra[7], ra[8] & 0xffff)


def find(b, lst, n, row):
    hits = [lst + 24 * j for j in range(n) if u('<IHH', b, lst + 24 * j) == (1, row, 0)]
    if len(hits) != 1:
        raise SystemExit(f'transition of row {row} in {lst:#x}: {len(hits)}')
    return hits[0]


def check_base(spec, stock, im):
    if 'pc_menu' in spec:
        raise SystemExit('pc_menu is in the spec already')
    if 'menu_a2' not in spec:
        raise SystemExit('needs menu_a2 (page A2)')
    ids = {u('<H', im, COND[0] + 12 * j)[0] for j in range(COND[1])} | {u('<H', im, TYPES[0] + 4 * j)[0] for j in range(TYPES[1])}
    for recs in RECS:
        ids |= {u('<H', im, recs + 36 * j)[0] for j in range(20)}
    scr = [u('<3I', im, SCREENS[0] + 24 * j) for j in range(SCREENS[1])]
    kinds = {u('<I', im, PAGES[0] + 36 * j)[0]: u('<9I', im, PAGES[0] + 36 * j) for j in range(PAGES[1])}
    for rid, old, label, hlp, key, first in ROWS:
        if rid in ids or (key, 21, key) not in scr or key not in kinds or u('<IHH', im, kinds[key][3])[1] != first:
            raise SystemExit(f'row {rid} / screen (14, {key}): not as studied')
        for recs in RECS:
            if [j for j in range(20) if u('<4H', im, recs + 36 * j) == (old, 0, 0, 0)] == []:
                raise SystemExit(f'row {old}: no record without a value list in {recs:#x}')
    sys.path.insert(0, str(ROOT / 'tools'))
    import osd_extract as X
    o = X.OSD(X.COMPONENT, X.MAIN)
    tabs = [t for t in (o.strings(r)[1] for r in o.string_resources()) if len(t) > 0xc46]
    if len(tabs) < 30 or any(not t[r[2]] for t in tabs for r in ROWS):
        raise SystemExit('a label string is empty in a language')
    if u('<I', stock, A2.REC + 20)[0] != TEXT[0] or u('<I', stock, A2.REC + 24)[0] & 0xffff != TEXT[1] // 24 \
            or im[TEXT[0] - BASE:TEXT[0] - BASE + TEXT[1]] != stock[TEXT[0] - BASE:TEXT[0] - BASE + TEXT[1]] \
            or any(struct.pack('<I', TEXT[0] + k) in im for k in range(TEXT[1])) or sum(len(r[3]) for r in ROWS) > TEXT[1]:
        raise SystemExit('the text space: not free')
    if any(old in spec['menu_a2']['rows'] for _, old, *_ in ROWS):
        raise SystemExit('a donor row is on page A2')


def fps_lists(b, sid):
    """The value list and the popup list (address, count) of a Max fps row's item record, per menu tree."""
    out, i = [], b.find(struct.pack('<IHH', sid, 4, 0xbb5))
    while i >= 0:
        r = struct.unpack_from('<9I', b, i)               # {id, label, strings, value list, n, 0, strings, popup list, n}
        if all(BASE < x < BASE + len(b) for x in (r[3], r[7])) and r[4] == r[8] < 64:
            out.append(((r[3], r[4]), (r[7], r[8])))
        i = b.find(struct.pack('<IHH', sid, 4, 0xbb5), i + 1)
    return out


def apply(spec):
    stock = STOCK.read_bytes()
    spec = copy.deepcopy(spec)
    im = ST.img_of(spec, stock)
    check_base(spec, stock, im)

    def put(a, new, why):
        spec['edits'].append(dict(kind='0x100', addr=hex(a), expect=stock[a - BASE:a - BASE + len(new)].hex(), new=new.hex(), source=SRC,
                                  why='pc_menu: ' + why))
    at = TEXT[0]
    for rid, old, label, hlp, key, _ in ROWS:
        put(at, hlp, f'row {rid}: help text')
        for recs in RECS:
            r = next(recs + 36 * j for j in range(20) if u('<H', im, recs + 36 * j)[0] == old)
            if u('<H', im, r + 8)[0] != 4 or u('<H', im, r + 16)[0] != 4:
                raise SystemExit(f'record {r:#x}: label kinds')
            put(r, struct.pack('<H', rid), f'row record {r:#x}: row {old} -> {rid}')
            put(r + 10, struct.pack('<H', label), f'row {rid}: label string {label:#x}')
            put(r + 16, struct.pack('<HHI', *HELP, at), f'row {rid}: help -> the text at {at:#x}')
        for lst, n in lists(im):
            t = find(im, lst, n, old)
            put(t + 4, struct.pack('<H', rid), f'transition {t:#x}: row {old} -> {rid}')
            put(t + 12, struct.pack('<II', 14, key), f'row {rid} opens screen (14, {key})')
        at += len(hlp)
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
            for lst, _ in t:
                put(lst, b''.join(have[v] for v in vals), f'Max fps of row {sid}: {[v / 10 for v in vals]} fps')
    for (sid, idx, old), (_, vals) in zip(FPS_VALID, FPS):
        rsid, attr, lst, alt, nb, size = u('<HHIIHH', im, VALID + 20 * idx)
        if (rsid, attr, alt, nb, size) != (sid, 0x80, 0, 2 * len(old), 2) or u(f'<{len(old)}H', im, lst) != old or len(vals) != len(old) \
                or sum(struct.pack('<I', lst + k) in im for k in range(nb)) != 1:
            raise SystemExit(f'validator of setting {sid}: not as studied')
        put(lst, struct.pack(f'<{len(vals)}H', *vals), f'setting {sid}: values {list(vals)} (validator list)')
    rows = spec['menu_a2']['rows'] + [r[0] for r in ROWS]
    le = [e for e in spec['edits'] if e['addr'] == hex(A2.ROW_LIST - A2.DATA_DELTA) and e.get('source') == A2.SRC]
    ce = [e for e in spec['edits'] if e['addr'] == hex(A2.ROW_REC + 2) and e.get('source') == A2.SRC]
    if len(le) != 1 or len(ce) != 1 or len(rows) > A2.ROW_ROOM:
        raise SystemExit('menu_a2\'s row list edits not found')
    at = A2.ROW_LIST - A2.DATA_DELTA
    le[0].update(new=struct.pack(f'<{len(rows)}H', *rows).hex(), expect=stock[at - BASE:at - BASE + 2 * len(rows)].hex())
    le[0]['why'] += f' [pc_menu: rows {[r[0] for r in ROWS]} at the end]'
    ce[0]['new'] = struct.pack('<H', len(rows)).hex()
    ce[0]['why'] += f' [pc_menu: {len(rows)} rows]'
    spec['menu_a2'] = dict(spec['menu_a2'], rows=rows)
    spec['pc_menu'] = dict(built_by=SRC, rows=[r[0] for r in ROWS], screens=[r[4] for r in ROWS])
    return spec


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('spec', type=Path)
    ap.add_argument('--out', type=Path, required=True)
    a = ap.parse_args()
    spec = apply(json.loads(a.spec.read_text()))
    a.out.parent.mkdir(parents=True, exist_ok=True)
    a.out.write_text(json.dumps(spec, indent=1))
    print(json.dumps(spec['pc_menu']))
