#!/usr/bin/env python3
"""menu_a2: Custom Menu page A2 with five AF/MF rows. docs/MENU_A2.md.

  python3 -I patches/menu_a2/build.py BASE.json --out NEW.json

Data only. Page A's records hold 20 rows; its row list shows a few of them. The menu tree has a second page with the
same records, 5072 "A2. AF/MF", that no table of this body wires up, and a page that is wired up and not listed on
the Custom Menu tab, 5076 "H. EVF" (2CNL kind 85, column mode 102). The layer
  - gives 5076's entries to 5072: the tab's two transitions, the page's 2CNL kind, column mode, title, icons and the
    case of the function that opens a page;
  - gives the 2CNL record of kind 85 page A's three lists, and column mode 102 the rows 1101 AF Scanner, 598 C-AF Lock,
    1039 MF Clutch, 169 Bulb/Time Focusing, 570 AF Area Pointer;
  - gives the page page A's icon numbers and, in the lists of the icon strip's first two places, where the strip
    shows pages A and A2, puts "A1" and "A2" for that number: 4773 and 4774, the lineage's letters of the open
    pages' set, and 4793 and 4775, its "J2" and "A3", which the main program has no reference to and which are
    redrawn in place as the "A1" and "A2" of the other set. A third list of each place has the icon under the
    cursor (dark on green); there the number names 4745 and 4746, two bitmaps of that set no list names, redrawn in
    place with the "A1" and "A2" glyphs. The strip shows the pages eight at a time, so the two places hold pages 1
    and 2 or 9 and 10 of the tab; pages 9 and 10 have other numbers;
  - titles page A "A1. AF/MF" (string 0xb6f, in every language table);
  - names the scale bitmap in the layout of the five-step value column (C-AF Lock's): a placeholder there, bitmap 631
    in the layout's other copy. 631 has a "Hi" and a "Lo" badge at its ends, for Battery Warning Level, the other row
    of this column type, which no page of this body lists; the bitmap is redrawn in place with the two end arrows of the scale bitmap 2992
    in their place;
  - lists 5072 after 3324 on the tab. The tab's list grows by one into the first slot of the list of its key-11
    record, which nothing reads (the column takes the key-0 record, 0x60de2628).
"""
import argparse, copy, importlib.util, json, struct, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SRC = 'patches/menu_a2'


def _load(name, path):
    s = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(s)
    s.loader.exec_module(m)
    return m


PL = _load('ep7_pl_build_menu_a2', ROOT / 'patches/plugin_loader/build.py')
ST, STOCK, BASE = PL.ST, PL.STOCK, PL.BASE

A, A2, DONOR = 3324, 5072, 5076                    # page ids: A, A2, the page whose entries A2 takes
ROWS = (1101, 598, 1039, 169, 570)
KIND_A, KIND, MODE = 69, 85, 102                   # 2CNL kinds of page A and of the donor, the donor's column mode
DATA_DELTA = 0x61fc27d0 - 0x6025aa90               # .data RAM address - its init image in the flash
TAB_REC, TAB_LIST = 0x61150ad4, 0x61150a64         # the tab's key-0 record {u16 0, u16 n, u32 list}, its list of page ids
TAB_STOCK = (3324, 3325, 3326, 5067, 3327, 5068, 3328, 3329, 3330, 3332)
KEY11 = (0x61150adc, struct.pack('<HHI', 11, 20, TAB_LIST + 20))   # the record after it, whose list follows the tab's
REC_A, REC = 0x6114c1ec, 0x6114c330                # 2CNL records {kind, 4, mode, list A, n, list B, n, list C, n}
ROW_REC, ROW_LIST, ROW_ROOM = 0x61150ba4, 0x61fc2514, 38   # mode 102's row record, its list (RAM), slots up to the next address in use
STR_A2 = 0xb70                                     # string "A2. AF/MF"
TREES = ((0x6117e9e4, 0x6117d824), (0x61160f48, 0x6115fd28))   # page 5072's node and page A's 20 row records, both menu trees
SWITCH = 0x6114d128                                # 16 x {u32 page id - 3323, u32 target}, the cases of 0x60ddc3c1

# site, stock bytes, new bytes, what
REKEY = (
    (0x61147b70, struct.pack('<I', DONOR), struct.pack('<I', A2), 'the tab\'s transition (list B)'),
    (0x61147c90, struct.pack('<I', DONOR), struct.pack('<I', A2), 'the tab\'s transition (list C)'),
    (0x611581ec, struct.pack('<II', DONOR, KIND), struct.pack('<II', A2, KIND), 'page id -> 2CNL kind'),
    (0x61161120, struct.pack('<4H', DONOR, 10, 24, 8), struct.pack('<4H', A2, 1, 15, 1), 'page icon numbers (page A\'s)'),
    (0x6117b2e4, struct.pack('<HHHH', DONOR, 0, 4, 0xd1d), struct.pack('<HHHH', A2, 0, 4, STR_A2), 'page title'),
    (0x6117eb9e, struct.pack('<HH', DONOR, MODE), struct.pack('<HH', A2, MODE), 'page id -> column mode'),
    (0x6117ebdc, struct.pack('<3H', DONOR, 10, 24), struct.pack('<3H', A2, 1, 15), 'page icon numbers, second table (page A\'s)'),
    (SWITCH + 8 * 9, struct.pack('<II', DONOR - 3323, 0x60ddc440), struct.pack('<II', A2 - 3323, 0x60ddc440), 'the case of 0x60ddc3c1 that gives column mode 102'),
)

# the icon strip's first and second place: the bitmap of icon number 1 in the place's list for the open page, for the
# others and for the page under the cursor, in two layouts (a place's list: 11 entries {0xffff, 7, 7, bitmap}, a
# number's entry is the number - 1 or - 15): site, stock, new
STRIPS = ((0x60fd9dc8, 7256, 4773), (0x60fda408, 7234, 4793), (0x60fdaa48, 7231, 4745),
          (0x6100ec8c, 7234, 4773), (0x6100e64c, 7234, 4793), (0x6100df44, 7231, 4745),
          (0x60fd9e90, 7256, 4774), (0x60fda4d0, 7234, 4775), (0x60fdab10, 7231, 4746),
          (0x6100ed54, 7256, 4774), (0x6100e714, 7234, 4775), (0x6100e00c, 7231, 4746))
TITLE_A = ((0x6117b27e, 0x6117e9d6, 0x61160f3a), 0x210, 0xb6f)   # page A's title string in the title table and the two tree nodes
SCALE = (0x610dc1f4, 1712, 0x610fe8a4, 631)        # the five-step scale's list entry {0xffff, 7, 7, bitmap}: site, stock, the other copy's
SCALE_SIZE, BADGES = (64, 290), ((0, 28), (262, 290))   # bitmap 631 and the rows of its "Hi" and "Lo" badges
ARROWS, ARROW_ROWS, ARROW_X = 2992, (14, 263), 14  # the bitmap with the arrows (its first and last rows), their first rows and column in 631
ICONS, SIZE = ((4793, 4773, 'A1'), (4775, 4774, 'A2')), (42, 38)   # the bitmap redrawn, the bitmap with the glyph, the glyph
CURSOR = ((4745, 4773, 'A1'), (4746, 4774, 'A2'))  # the same for the set under the cursor
CURSOR_SET = (7231, 4734, 4735, 4736, 4737, 4738, 7232, 4744, 6753, 7233)   # that set's ten icons; CURSOR_SET[1] is its "B"
INK = 16                                           # the glyphs' index in that set
LIKE = ((4776, 4755), 7234)                        # "B" of both sets (the glyph's shift), "A" of the other set (its fill, row by row)


def u(fmt, b, a):
    return struct.unpack_from(fmt, b, a - BASE)


def check_base(spec, stock, im):
    if 'menu_a2' in spec:
        raise SystemExit('menu_a2 is in the spec already')
    for b in (stock, im):
        for a, old, _, what in REKEY:
            if b[a - BASE:a - BASE + len(old)] != old:
                raise SystemExit(f'{what} ({a:#x}): not as studied')
        if u('<HHI', b, TAB_REC) != (0, 10, TAB_LIST) or u('<10H', b, TAB_LIST) != TAB_STOCK or b[KEY11[0] - BASE:KEY11[0] - BASE + 8] != KEY11[1]:
            raise SystemExit('the Custom Menu tab\'s page list: not as studied')
        ra = u('<9I', b, REC_A)
        if ra[:3] != (KIND_A, 4, 87) or u('<3I', b, REC) != (KIND, 4, MODE) or u('<HHI', b, ROW_REC) != (0, 2, ROW_LIST):
            raise SystemExit('the 2CNL records of kinds 69 / 85: not as studied')
        img = ROW_LIST - DATA_DELTA
        if b[img - BASE:img - BASE + 2 * len(ROWS)] != stock[img - BASE:img - BASE + 2 * len(ROWS)] \
                or any(struct.pack('<I', ROW_LIST + k) in b for k in range(1, 2 * ROW_ROOM)):
            raise SystemExit('mode 102\'s row list: not as studied')
        for node, recs in TREES:
            pid, n, kind, s, _, rows = u('<HHHHII', b, node)
            if (pid, n, kind, s, rows) != (A2, 20, 4, STR_A2, recs) or not set(ROWS) <= {u('<H', b, recs + 36 * j)[0] for j in range(20)}:
                raise SystemExit(f'page 5072\'s node {node:#x}: not as studied')
        # the probe of 0x60ddc3c1 for 5072 starts at slot (5072 - 3323) & 15 and reaches slot 9 over used slots
        if any(u('<I', b, SWITCH + 8 * k)[0] in (0, A2 - 3323) for k in range((A2 - 3323) & 15, 9)):
            raise SystemExit('the cases of 0x60ddc3c1: not as studied')
        la = [u('<IHH', b, ra[3] + 12 * j)[1] for j in range(ra[4] & 0xffff)]
        op = [u('<IHH', b, ra[5] + 24 * j)[1] for j in range(ra[6] & 0xffff)]
        if not set(ROWS) <= set(la) | set(op):
            raise SystemExit('page A\'s lists: a row has neither a value column nor a transition')
        for a, old, _ in STRIPS:
            if u('<4I', b, a - 12) != (0xffff, 7, 7, old) or u('<I', b, a + 160)[0] not in (4791, 4770, 4749):
                raise SystemExit(f'icon strip {a:#x}: not as studied')
        if u('<4I', b, SCALE[0] - 12) != (0xffff, 7, 7, SCALE[1]) or u('<4I', b, SCALE[2] - 12) != (0xffff, 7, 7, SCALE[3]) \
                or any(u('<4I', b, SCALE[k] - 12 + 20 * j) != (0xffff, 7, 7, 4804) for k in (0, 2) for j in range(1, 6)):
            raise SystemExit('the five-step scale\'s layouts: not as studied')
        if any(struct.pack('<4I', 0xffff, 7, 7, i) in b for ic in ICONS + CURSOR for i in ic[:2]):
            raise SystemExit('the letter bitmaps: in a list already')
        if any(u('<HH', b, a - 2) != (4, TITLE_A[1]) for a in TITLE_A[0]):
            raise SystemExit('page A\'s title: not as studied')
    return u('<9I', im, REC_A)


def osd_edits(spec):
    """Two bitmaps redrawn in place, each a new stream over the stock one (zero-padded to its length) and the
    descriptor's encoded size. The ICONS: the glyph bitmap's glyph, moved as the two sets' "B" differ, each row filled
    with the most frequent index of that row of the other set's "A". The CURSOR icons: the pixels the set's ten
    icons share, the set's most frequent index elsewhere, with the glyph, moved as the "B" of that set and of the open pages' set
    differ, in INK and its edge in the set's most frequent index between ground and INK. The scale: its badge rows cleared, then ARROWS' two arrows
    there, their fill in the scale's most frequent index. Returns kind-0x101 edits."""
    import numpy as np
    sys.path.insert(0, str(ROOT / 'tools'))
    sys.path.insert(0, str(ROOT / 'patches/aspect'))
    import osd_extract as X, osd_icons as OI
    o = X.OSD(X.COMPONENT, X.MAIN)
    out = []

    def redraw(i, size, a, what):
        r = o.descriptor(i)
        if r['kind'] != 'rle' or r['fmt'] != 14 or r['field6'] != 8 or (r['width'], r['height']) != size:
            raise SystemExit(f'bitmap {i}: {r}')
        st = OI.encode(a.tobytes(), *size)
        if X.decode_rle(st, *size)[0] != a.tobytes() or len(st) > r['encoded_bytes']:
            raise SystemExit(f'bitmap {i}: stream of {len(st)} B')
        cap, po, dp = r['encoded_bytes'], r['payload_offset'], r['descriptor_offset']
        for at, nb, why in ((po, st + bytes(cap - len(st)), f'bitmap {i} -> {what}, in place, {len(st)}/{cap} B'),
                            (dp + 12, struct.pack('<I', len(st)), f'bitmap {i} descriptor encoded size {cap} -> {len(st)}')):
            if any(e['kind'] == '0x101' and int(e['addr'][4:], 16) < at + len(nb) and at < int(e['addr'][4:], 16) + len(e['new']) // 2 for e in spec['edits']):
                raise SystemExit(f'bitmap {i}: an edit is in the way')
            out.append(dict(kind='0x101', addr=f'off:{at:#x}', expect=o.data[at:at + len(nb)].hex(), new=nb.hex(), source=SRC, why='menu_a2: ' + why))

    box = [np.argwhere(np.array(OI.bitmap(o, i)) > 0).min(0) for i in LIKE[0]]
    dy, dx = box[1] - box[0]
    rows = [int(np.bincount(v[v > 0]).argmax()) if (v > 0).any() else 0 for v in np.array(OI.bitmap(o, LIKE[1]))]
    nz = [y for y, v in enumerate(rows) if v]
    for icon, shape, name in ICONS:
        a = np.zeros(SIZE[::-1], np.uint8)
        for y, x in np.argwhere(np.array(OI.bitmap(o, shape)) > 0):
            a[y + dy, x + dx] = rows[min(max(y + dy, nz[0]), nz[-1])]
        redraw(icon, SIZE, a, f'"{name}" of the set of the pages that are not open')
    cs = np.array([OI.bitmap(o, i) for i in CURSOR_SET], np.uint8)
    fill = int(np.bincount(cs.ravel()).argmax())
    ground = np.where((cs == cs[0]).all(0), cs[0], fill).astype(np.uint8)
    edge = int(np.bincount(cs[(cs != ground) & (cs != INK)]).argmax())
    dy, dx = np.argwhere(cs[1] == INK).min(0) - np.argwhere(np.array(OI.bitmap(o, LIKE[0][0])) == 22).min(0)
    for icon, shape, name in CURSOR:
        a, g = ground.copy(), np.array(OI.bitmap(o, shape))
        for y, x in np.argwhere(g > 0):
            a[y + dy, x + dx] = INK if g[y, x] == 22 else edge
        redraw(icon, SIZE, a, f'"{name}" of the set of the page under the cursor')
    s = np.array(OI.bitmap(o, SCALE[3]), np.uint8)
    for y0, y1 in BADGES:
        if not s[y0:y1].any() or s[y0 - 1 if y0 else y1].any():
            raise SystemExit(f'bitmap {SCALE[3]}: the badges are not where studied')
        s[y0:y1] = 0
    fill = int(np.bincount(s[s > 18]).argmax())
    t = np.array(OI.bitmap(o, ARROWS), np.uint8)
    used = np.flatnonzero(t.any(1))
    h = int(np.argmax(np.diff(used) > 1)) + 1          # rows of the first arrow; the last has as many
    if not 8 <= h <= 14 or ARROW_X + t.shape[1] > SCALE_SIZE[0] or used[-h] - used[-h - 1] < 2:
        raise SystemExit(f'bitmap {ARROWS}: the arrows are not where studied')
    for src, y in zip((used[0], used[-h]), ARROW_ROWS):
        s[y:y + h, ARROW_X:ARROW_X + t.shape[1]] = np.where(t[src:src + h] > 18, fill, t[src:src + h])
    redraw(SCALE[3], SCALE_SIZE, s, f'the five-step scale with the arrows of bitmap {ARROWS} for its "Hi" and "Lo" badges')
    return out


def apply(spec):
    stock = STOCK.read_bytes()
    spec = copy.deepcopy(spec)
    ra = check_base(spec, stock, ST.img_of(spec, stock))

    def put(a, new, why):
        spec['edits'].append(dict(kind='0x100', addr=hex(a), expect=stock[a - BASE:a - BASE + len(new)].hex(), new=new.hex(), source=SRC,
                                  why='menu_a2: ' + why))
    for a, _, new, what in REKEY:
        put(a, new, f'page {DONOR} -> {A2}: {what}')
    put(REC + 12, struct.pack('<6I', *ra[3:]), f'2CNL kind {KIND}: page A\'s lists A, B and C')
    put(ROW_LIST - DATA_DELTA, struct.pack(f'<{len(ROWS)}H', *ROWS), f'column mode {MODE}: rows {list(ROWS)} (.data image)')
    put(ROW_REC + 2, struct.pack('<H', len(ROWS)), f'column mode {MODE}: {len(ROWS)} rows')
    tab = TAB_STOCK[:1] + (A2,) + TAB_STOCK[1:]
    put(TAB_LIST + 2, struct.pack(f'<{len(tab) - 1}H', *tab[1:]), f'Custom Menu tab: pages {list(tab)}')
    put(TAB_REC + 2, struct.pack('<H', len(tab)), f'Custom Menu tab: {len(tab)} pages')
    for k, (a, old, new) in enumerate(STRIPS):
        put(a, struct.pack('<I', new), f'icon strip, place {k // 6 + 1}, icon number 1: bitmap {old} -> {new}')
    for a in TITLE_A[0]:
        put(a, struct.pack('<H', TITLE_A[2]), f'page {A}: title string {TITLE_A[1]:#x} -> {TITLE_A[2]:#x} ("A1. AF/MF")')
    put(SCALE[0], struct.pack('<I', SCALE[3]), f'five-step value column: scale bitmap {SCALE[1]} (placeholder) -> {SCALE[3]}')
    spec['edits'] += osd_edits(spec)
    spec['menu_a2'] = dict(built_by=SRC, page=A2, rows=list(ROWS), tab=list(tab))
    return spec


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('spec', type=Path)
    ap.add_argument('--out', type=Path, required=True)
    a = ap.parse_args()
    spec = apply(json.loads(a.spec.read_text()))
    a.out.parent.mkdir(parents=True, exist_ok=True)
    a.out.write_text(json.dumps(spec, indent=1))
    print(json.dumps(spec['menu_a2']))
