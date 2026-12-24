#!/usr/bin/env python3
"""menu_a2 checks (static, offline). docs/MENU_A2.md.

  python3 -I patches/menu_a2/verify.py BASE.json NEW.json

BASE = the spec the layer went on, NEW = the built spec.
  R  reproducible: NEW == menu_a2.apply(BASE).
  D  delta: the BASE and NEW images differ inside the layer's edits only; no two edits of NEW overlap.
  T  the tab lists 11 pages, 5072 after 3324; each has a transition in both of the tab's lists, a 2CNL kind, a
     column mode, a title, icons in both icon tables, a node in both menu trees and a case in 0x60ddc3c1, found the
     way the firmware searches (first match inside each table's bound); the other ten get what BASE gives them.
     5072 has page A's icon numbers; A and 5072 are the tab's first two pages and its ninth and tenth have other
     numbers; the first two places' twelve lists name the "A1" and "A2" bitmaps for that number; the four
     redrawn bitmaps decode with their glyph's pixel count. Page A's title is string 0xb6f in the
     title table and both tree nodes.
     The five-step scale's entry names the bitmap its other layout names; the bitmap decodes with its five ticks'
     rows and two arrows of 13 rows in the badges' rows, from column 14.
  P  page 5072: 2CNL kind 85 with page A's lists and column mode 102; the mode's rows have a record in the page's
     node of both trees, and a value column or a transition in the lists.
"""
import importlib.util, json, struct, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent


def _load(name, path):
    s = importlib.util.spec_from_file_location(name, path); m = importlib.util.module_from_spec(s); s.loader.exec_module(m); return m


L = _load('ep7_menu_a2_build_v', HERE / 'build.py')
ST, BASE, u = L.ST, L.BASE, L.u

# table, entry size, bound, format of the entry
TABLES = dict(kind=(0x61158180, 12, 15, '<II'), icons=(0x611610d8, 8, 14, '<4H'), mode=(0x6117eb7a, 4, 11, '<HH'),
              icons2=(0x6117eba6, 6, 11, '<3H'), title=(0x6117b278, 12, 12, '<HHHH'),
              tree1=(0x6117e994, 20, 24, '<HHHHII'), tree2=(0x61160f34, 20, 24, '<HHHHII'))
TAB_2CNL = 0x6114c114                              # the tab's 2CNL record (kind 66)


def fail(msg):
    raise SystemExit('FAILED ' + msg)


def find(b, name, pid):
    a, size, bound, fmt = TABLES[name]
    return next((r for r in (u(fmt, b, a + size * j) for j in range(bound)) if r[0] == pid), None)


def case(b, pid):
    """The target 0x60ddc3c1 jumps to for a page id."""
    key, j = pid - 3323, (pid - 3323) & 15
    for _ in range(17):
        k, f = u('<II', b, L.SWITCH + 8 * j)
        if k == key:
            return f
        if k == 0:
            return None
        j = (j + 1) & 15
    return None


def opens(b, pid):
    rec = u('<9I', b, TAB_2CNL)
    return [next((u('<6I', b, lst + 24 * j)[2:5] for j in range(n & 0xffff) if u('<I', b, lst + 24 * j + 4)[0] == pid), None)
            for lst, n in ((rec[5], rec[6]), (rec[7], rec[8]))]


def page(b, pid):
    return dict({k: find(b, k, pid) for k in TABLES}, case=case(b, pid), opens=opens(b, pid))


def main():
    if len(sys.argv) != 3:
        raise SystemExit(__doc__)
    base, new = (json.loads(Path(p).read_text()) for p in sys.argv[1:])
    stock = L.STOCK.read_bytes()
    if json.dumps(L.apply(base), sort_keys=True) != json.dumps(new, sort_keys=True):
        fail('R: NEW is not menu_a2.apply(BASE)')
    print('R ok')
    ib, im = ST.img_of(base, stock), ST.img_of(new, stock)
    own = [(int(x['addr'], 16), int(x['addr'], 16) + len(x['new']) // 2) for x in new['edits'] if x.get('source') == L.SRC and x['kind'] == '0x100']
    diff = [i + BASE for i in range(len(im)) if im[i] != ib[i]] if len(ib) == len(im) else fail('D: image sizes differ')
    if any(not any(a <= x < e for a, e in own) for x in diff):
        fail('D: bytes outside the layer\'s edits')
    spans = sorted((int(x['addr'], 16), int(x['addr'], 16) + len(x['new']) // 2) for x in new['edits']
                   if x['kind'] == '0x100' and not x['addr'].startswith('off:'))
    if any(a[1] > b[0] for a, b in zip(spans, spans[1:])):
        fail('D: edits overlap')
    print(f'D ok ({len(diff)} bytes in {len(own)} edits)')

    z, n, lst = u('<HHI', im, L.TAB_REC)
    tab = u(f'<{n}H', im, lst)
    if (z, n, lst) != (0, 11, L.TAB_LIST) or tab != L.TAB_STOCK[:1] + (L.A2,) + L.TAB_STOCK[1:]:
        fail(f'T: tab list {tab}')
    for pid in L.TAB_STOCK:
        if pid == L.A and (page(im, pid)['title'][2:], page(im, pid)['tree1'][2:4], page(im, pid)['tree2'][2:4]) != ((4, L.TITLE_A[2]),) * 3:
            fail('T: page A\'s title')
        if {k: v for k, v in page(im, pid).items() if pid != L.A or k not in ('title', 'tree1', 'tree2')} \
                != {k: v for k, v in page(ib, pid).items() if pid != L.A or k not in ('title', 'tree1', 'tree2')} or None in page(im, pid).values() or None in page(im, pid)['opens']:
            fail(f'T: page {pid}')
    p, pa = page(im, L.A2), page(im, L.A)
    if None in p.values() or None in p['opens'] or p['opens'] != pa['opens']:
        fail(f'T: page {L.A2}: {p}')
    if p['kind'][1] != L.KIND or p['mode'][1] != L.MODE or p['case'] != 0x60ddc440 or p['title'][2:] != (4, L.STR_A2) \
            or p['icons'][1:] != pa['icons'][1:] or p['icons2'][1:] != pa['icons2'][1:] or tab[:2] != (L.A, L.A2) \
            or any(page(im, q)['icons'][1] == pa['icons'][1] for q in tab[8:10]):
        fail(f'T: page {L.A2}: {p}')
    d = page(im, L.DONOR)
    if any(d[k] is not None for k in ('kind', 'icons', 'mode', 'icons2', 'title', 'case')) or d['opens'] != [None, None]:
        fail(f'T: page {L.DONOR} keeps entries')
    for at, old, nw in L.STRIPS:
        if u('<4I', im, at - 12) != (0xffff, 7, 7, nw):
            fail(f'T: icon strip {at:#x}')
    import osd_extract as X
    o = X.OSD(X.COMPONENT, X.MAIN)
    if u('<4I', im, L.SCALE[0] - 12) != u('<4I', im, L.SCALE[2] - 12) or o.descriptor(L.SCALE[3])['kind'] != 'rle':
        fail('T: the five-step scale')
    data = bytearray(o.data)
    for x in new['edits']:
        if x['kind'] == '0x101' and x.get('source') == L.SRC:
            at, nb = int(x['addr'][4:], 16), bytes.fromhex(x['new'])
            if bytes(data[at:at + len(nb)]) != bytes.fromhex(x['expect']):
                fail('T: an OSD edit\'s expect')
            data[at:at + len(nb)] = nb
    tmp = Path(sys.argv[2]).with_suffix('.osd.tmp')
    tmp.write_bytes(data)
    o = X.OSD(tmp, X.MAIN, check_hash=False)
    tmp.unlink()
    rs = o.descriptor(L.SCALE[3])
    ps = X.decode_rle(o.read(rs['payload'], rs['encoded_bytes']), *L.SCALE_SIZE)[0]
    w = L.SCALE_SIZE[0]
    rows = [y for y in range(L.SCALE_SIZE[1]) if any(ps[y * w:(y + 1) * w])]
    ends = [y for y in rows if any(y0 <= y < y1 for y0, y1 in L.BADGES)]
    if len(rows) - len(ends) != 110 or len(ends) != 26 or any(any(ps[y * w:y * w + L.ARROW_X]) for y in ends):
        fail(f'T: bitmap {L.SCALE[3]}')
    o0 = X.OSD(X.COMPONENT, X.MAIN)
    rl = o0.descriptor(L.LIKE[1])
    fill = set(X.decode_rle(o0.read(rl['payload'], rl['encoded_bytes']), *L.SIZE)[0])
    for icon, shape, _ in L.ICONS:
        r, rs = o.descriptor(icon), o0.descriptor(shape)
        px, ph = (X.decode_rle(q.read(d['payload'], d['encoded_bytes']), *L.SIZE)[0] for q, d in ((o, r), (o0, rs)))
        if r['encoded_bytes'] > o0.descriptor(icon)['encoded_bytes'] or not set(px) <= fill or sum(1 for v in px if v) != sum(1 for v in ph if v):
            fail(f'T: bitmap {icon}')
    for icon, shape, _ in L.CURSOR:
        r, rs = o.descriptor(icon), o0.descriptor(shape)
        px, ph = (X.decode_rle(q.read(d['payload'], d['encoded_bytes']), *L.SIZE)[0] for q, d in ((o, r), (o0, rs)))
        if r['encoded_bytes'] > o0.descriptor(icon)['encoded_bytes'] or sum(1 for v in px if v == L.INK) != sum(1 for v in ph if v == 22):
            fail(f'T: bitmap {icon}')
    print('T ok')

    ra, r = u('<9I', im, L.REC_A), u('<9I', im, L.REC)
    if r[:3] != (L.KIND, 4, L.MODE) or r[3:] != ra[3:]:
        fail('P: the 2CNL record')
    z, n, lst = u('<HHI', im, L.ROW_REC)
    rows = u(f'<{n}H', im, lst - L.DATA_DELTA)
    if (z, lst) != (0, L.ROW_LIST) or rows != L.ROWS:
        fail(f'P: rows {rows}')
    la = [u('<IHH', im, ra[3] + 12 * j)[1] for j in range(ra[4] & 0xffff)]
    op = [u('<IHH', im, ra[5] + 24 * j)[1] for j in range(ra[6] & 0xffff)]
    for t in ('tree1', 'tree2'):
        recs = [u('<H', im, p[t][5] + 36 * j)[0] for j in range(p[t][1])]
        if any(x not in recs or x not in la + op for x in rows):
            fail(f'P: a row without a record ({t}) or without a value column or transition')
    print('P ok')
    print('static checks passed')


if __name__ == '__main__':
    main()
