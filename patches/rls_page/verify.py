#!/usr/bin/env python3
"""rls_page checks (static, offline). docs/RLS_PRIORITY.md.

  python3 -I patches/rls_page/verify.py BASE.json NEW.json

BASE = the spec the layer went on (with menu_a2 and drive_menu), NEW = the built spec.
  R  reproducible: NEW == rls_page.apply(BASE).
  D  delta: the BASE and NEW images differ inside the layer's edits and the two menu_a2 edits it amends; no two edits
     of NEW overlap.
  P  the page: screen (14, 36) has item key 22, whose entry in both trees names the two records; each record is row
     1171's but for the setting and its label; column mode 109 and list A of 2CNL kind 36 hold settings 79 and 80.
  O  the row that opens it: page A2's row list ends with it; its record in both trees has label and help of kind 5
     whose texts are the layer's; one transition in each of page A's lists B and C to screen (14, 36).
  V  the value column: the viewer's table of value routines has none for item key 22, and no other screen of viewer
     49 has the key; each record has a value list with an entry for every value its setting's validator allows.
  G  the grey-out: row 5150 has one condition record, with setting 80's conditions, each of which is setting 79's;
     row 1303 has none and is on no page's row list.
"""
import importlib.util, json, struct, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent


def _load(name, path):
    s = importlib.util.spec_from_file_location(name, path); m = importlib.util.module_from_spec(s); sys.modules[name] = m; s.loader.exec_module(m); return m


L = _load('ep7_rls_page_build_v', HERE / 'build.py')
A2, ST, BASE, u = L.A2, L.ST, L.BASE, L.u


def fail(msg):
    raise SystemExit('FAILED ' + msg)


def text(im, a):
    return bytes(im[a - BASE:a - BASE + 64]).split(b'\0')[0] + b'\0'


def main():
    if len(sys.argv) != 3:
        raise SystemExit(__doc__)
    base, new = (json.loads(Path(p).read_text()) for p in sys.argv[1:])
    stock = L.STOCK.read_bytes()
    if json.dumps(L.apply(base), sort_keys=True) != json.dumps(new, sort_keys=True):
        fail('R: NEW is not rls_page.apply(BASE)')
    print('R ok')
    ib, im = ST.img_of(base, stock), ST.img_of(new, stock)
    span = lambda x: (int(x['addr'], 16), int(x['addr'], 16) + len(x['new']) // 2)
    own = [span(x) for x in new['edits'] if x['kind'] == '0x100' and (x.get('source') == L.SRC or '[rls_page' in x['why'])]
    diff = [i + BASE for i in range(len(im)) if im[i] != ib[i]]
    if any(not any(a <= x < e for a, e in own) for x in diff):
        fail('D: bytes outside the layer\'s edits')
    spans = sorted(span(x) for x in new['edits'] if x['kind'] == '0x100' and not x['addr'].startswith('off:'))
    if any(a[1] > b[0] for a, b in zip(spans, spans[1:])):
        fail('D: edits overlap')
    print(f'D ok ({len(diff)} bytes in {sum(1 for x in new["edits"] if x.get("source") == L.SRC)} edits)')

    sc = next(u('<6I', im, L.SCREENS[0] + 24 * j) for j in range(L.SCREENS[1]) if u('<I', im, L.SCREENS[0] + 24 * j)[0] == L.SCREEN)
    if sc[1:] != (21, L.KIND, 0x31, L.KEY, 0):
        fail('P: screen')
    k22 = next(L.ITEMS[0][0] + 24 * j for j in range(L.ITEMS[0][1]) if u('<I', ib, L.ITEMS[0][0] + 24 * j)[0] == 22)
    like = next(r for r in (u('<I', ib, k22 + 4)[0] + 36 * j for j in range(2)) if u('<I', ib, r)[0] == L.LIKE)
    recs = set()
    for tab, n in L.ITEMS:
        e = next(u('<6I', im, tab + 24 * j) for j in range(n) if u('<I', im, tab + 24 * j)[0] == L.KEY)
        if e[2:4] != (2, 0):
            fail(f'P: item table {tab:#x}')
        recs.add(e[1])
    if len(recs) != 1:
        fail('P: the two trees name different records')
    r0 = recs.pop()
    for j, (sid, lab) in enumerate(L.SETTINGS):
        r = r0 + 36 * j
        if u('<IHH', im, r) != (sid, 4, lab) or im[r + 8 - BASE:r + 36 - BASE] != ib[like + 8 - BASE:like + 36 - BASE]:
            fail(f'P: record of setting {sid}')
    _, lst, n = next(u('<IIH', im, L.MODES[0] + 12 * j) for j in range(L.MODES[1]) if u('<I', im, L.MODES[0] + 12 * j)[0] == L.MODE)
    _, pr = L.page(im, L.KIND)
    want = tuple(s for s, _ in L.SETTINGS)
    if n != 2 or u('<2H', im, lst) != want or pr[4] != 2 or tuple(u('<3I', im, pr[3] + 12 * j) for j in range(2)) != tuple((0, s, 0) for s in want):
        fail('P: rows')
    print('P ok')

    z, n, lst = u('<HHI', im, A2.ROW_REC)
    rows = u(f'<{n}H', im, lst - A2.DATA_DELTA)
    if rows[-1] != L.ROW or rows[:-1] != tuple(base['menu_a2']['rows']):
        fail(f'O: rows {rows}')
    for recs_a in (r for _, r in A2.TREES):
        r = [recs_a + 36 * j for j in range(20) if u('<H', im, recs_a + 36 * j)[0] == L.ROW]
        if len(r) != 1:
            fail('O: record')
        lk, _, lp, hk, hs, hp = u('<HHIHHI', im, r[0] + 8)
        if (lk, hk, hs) != (5, 5, 1123) or text(im, lp) != L.LABEL or text(im, hp) != L.HELP:
            fail('O: label or help')
    ra = u('<9I', im, A2.REC_A)
    for lst, n in ((ra[5], ra[6] & 0xffff), (ra[7], ra[8] & 0xffff)):
        t = [u('<IHHIII', im, lst + 24 * j) for j in range(n) if u('<IHH', im, lst + 24 * j) == (1, L.ROW, 0)]
        if len(t) != 1 or t[0][4:] != (14, L.SCREEN):
            fail('O: transition')
    print('O ok')

    scr = [(g, u('<6I', im, l + 24 * j)) for g, l, c in (u('<IIH', im, L.GROUPS[0] + 12 * i) for i in range(L.GROUPS[1])) for j in range(c)]
    if [(g, e[0]) for g, e in scr if e[3:5] == (0x31, L.KEY)] != [(14, L.SCREEN)]:
        fail('V: another screen of viewer 49 has the item key')
    if [u('<II', im, L.VALFN[0] + 12 * j + 4) for j in range(L.VALFN[1]) if u('<HH', im, L.VALFN[0] + 12 * j) == (L.KEY, 0)] != [(0, 0)]:
        fail('V: the item key has a value routine')
    for j, (sid, lab) in enumerate(L.SETTINGS):
        lst, n = u('<II', im, r0 + 36 * j + 12)
        vals = {u('<i', im, lst + 12 * q)[0] for q in range(n & 0xffff)}
        if not {0, 1} <= vals or any(u('<H', im, lst + 12 * q + 4)[0] != 4 for q in range(n & 0xffff)):
            fail(f'V: value list of setting {sid}')
    print('V ok')

    cr = {i: [L.COND[0] + 12 * j for j in range(L.COND[1]) if u('<H', im, L.COND[0] + 12 * j)[0] == i] for i in (L.ROW, L.DONOR, 79, 80)}
    if [len(cr[i]) for i in (L.ROW, L.DONOR, 79, 80)] != [1, 0, 1, 1]:
        fail('G: condition records')
    cl = {i: [im[p - BASE + j] for j in range(n)] for i in (L.ROW, 79, 80) for _, _, p, n in (u('<HHIB', im, cr[i][0]),)}
    if cl[L.ROW] != cl[80] or not set(cl[80]) <= set(cl[79]) or not cl[80]:
        fail('G: the row\'s conditions')
    for j in range(L.MODES[1]):                    # the column modes' row lists (some lie in .data)
        _, lst, cnt = u('<IIH', im, L.MODES[0] + 12 * j)
        lst -= A2.DATA_DELTA if lst >= 0x61f00000 else 0
        if BASE <= lst <= BASE + len(im) - 2 * cnt and L.DONOR in u(f'<{cnt}H', im, lst):
            fail(f'G: row {L.DONOR} is on a page')
    print('G ok')
    print('static checks passed')


if __name__ == '__main__':
    main()
