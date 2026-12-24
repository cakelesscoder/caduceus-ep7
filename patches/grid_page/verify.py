#!/usr/bin/env python3
"""grid_page checks (static, offline). docs/GRID_PAGE.md.

  python3 -I patches/grid_page/verify.py BASE.json NEW.json

  R  reproducible: NEW == grid_page.apply(BASE).
  D  delta: the BASE and NEW images differ inside the layer's edits only; no two edits of NEW overlap.
  P  C1's row list has the new row where BASE has Displayed Grid and is otherwise BASE's; the row has one record in
     each menu tree, without a value list, with its label and Displayed Grid's help, and one transition in each of
     page C's lists to screen (14, 56); the grid page lists Display Color and Displayed Grid.
"""
import importlib.util, json, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent


def _load(name, path):
    s = importlib.util.spec_from_file_location(name, path); m = importlib.util.module_from_spec(s); s.loader.exec_module(m); return m


L = _load('ep7_grid_page_build_v', HERE / 'build.py')
ST, BASE, u = L.ST, L.BASE, L.u


def fail(msg):
    raise SystemExit('FAILED ' + msg)


def main():
    if len(sys.argv) != 3:
        raise SystemExit(__doc__)
    base, new = (json.loads(Path(p).read_text()) for p in sys.argv[1:])
    stock = L.STOCK.read_bytes()
    if json.dumps(L.apply(base), sort_keys=True) != json.dumps(new, sort_keys=True):
        fail('R: NEW is not grid_page.apply(BASE)')
    print('R ok')
    ib, im = ST.img_of(base, stock), ST.img_of(new, stock)
    span = lambda x: (int(x['addr'], 16), int(x['addr'], 16) + len(x['new']) // 2)
    own = [span(x) for x in new['edits'] if x.get('source') == L.SRC]
    diff = [i + BASE for i in range(len(im)) if im[i] != ib[i]]
    if any(not any(a <= x < e for a, e in own) for x in diff):
        fail('D: bytes outside the layer\'s edits')
    spans = sorted(span(x) for x in new['edits'] if x['kind'] == '0x100' and not x['addr'].startswith('off:'))
    if any(a[1] > b[0] for a, b in zip(spans, spans[1:])):
        fail('D: edits overlap')
    print(f'D ok ({len(diff)} bytes in {len(own)} edits)')
    if L.c1_list(im)[1] != tuple(L.ROW if x == L.GRID else x for x in L.c1_list(ib)[1]):
        fail('P: C1\'s row list')
    for recs in L.RECS:
        r, g = L.record(im, recs, L.ROW), L.record(im, recs, L.GRID)
        if u('<4HHH', im, r)[1:] != (0, 0, 0, 4, L.LABEL) or im[r + 16 - BASE:r + 24 - BASE] != im[g + 16 - BASE:g + 24 - BASE]:
            fail(f'P: the record in {recs:#x}')
    if any(u('<IHHIII', im, t) != (1, L.ROW, 0, 0, 14, L.SCREEN) for t in L.transitions(im, L.ROW)):
        fail('P: the transitions')
    at, lst, n = L.grid_mode(im)
    if u(f'<{n}H', im, lst) != L.PAGE_ROWS[:2]:
        fail('P: the grid page\'s rows')
    print('P ok')
    print('static checks passed')


if __name__ == '__main__':
    main()
