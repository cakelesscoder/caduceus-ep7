#!/usr/bin/env python3
"""peaking_page checks (static, offline). docs/PEAKING_PAGE.md.

  python3 -I patches/peaking_page/verify.py BASE.json NEW.json

BASE = the spec the layer went on, NEW = the built spec.
  R  reproducible: NEW == peaking_page.apply(BASE).
  D  delta: the BASE and NEW images differ in the group and key words of the two transitions only.
  O  no two edits of NEW overlap.
  P  both transitions are {1, 566, 0, 14, 84, 0}; screen (14, 84) is a 2CNL page of kind 114, whose list B holds rows
     566, 756 and 757 with their pickers.
"""
import importlib.util, json, struct, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent


def _load(name, path):
    s = importlib.util.spec_from_file_location(name, path); m = importlib.util.module_from_spec(s); s.loader.exec_module(m); return m


L = _load('ep7_peaking_page_build_v', HERE / 'build.py')
ST, BASE = L.ST, L.BASE


def fail(msg):
    raise SystemExit('FAILED ' + msg)


def main():
    if len(sys.argv) != 3:
        raise SystemExit(__doc__)
    base, new = (json.loads(Path(p).read_text()) for p in sys.argv[1:])
    stock = L.STOCK.read_bytes()
    if json.dumps(L.apply(base), sort_keys=True) != json.dumps(new, sort_keys=True):
        fail('R: NEW is not peaking_page.apply(BASE)')
    print('R ok')
    ib, im = ST.img_of(base, stock), ST.img_of(new, stock)
    diff = [i + BASE for i in range(len(im)) if im[i] != ib[i]] if len(ib) == len(im) else fail('D: image sizes differ')
    if any(not any(a + 12 <= x < a + 20 for a in L.SITES) for x in diff):
        fail('D: bytes outside the transitions')
    print(f'D ok ({len(diff)} bytes)')
    spans = sorted((int(x['addr'], 16), int(x['addr'], 16) + len(x['new']) // 2) for x in new['edits']
                   if x['kind'] == '0x100' and not x['addr'].startswith('off:'))
    if any(a[1] > b[0] for a, b in zip(spans, spans[1:])):
        fail('O: edits overlap')
    print('O ok')
    if any(im[a - BASE:a - BASE + 24] != L.NEW for a in L.SITES):
        fail('P: the transitions')
    lst = struct.unpack_from('<I', im, L.PAGE[0] + 20 - BASE)[0]
    scr = [struct.unpack_from('<3I', im, L.SCREENS[0] + 24 * j - BASE) for j in range(L.SCREENS[1])]
    if [struct.unpack_from('<6I', im, lst + 24 * j - BASE)[1:5] for j in range(3)] != L.PAGE_ROWS or (84, 21, 114) not in scr:
        fail('P: the peaking page')
    print('P ok')
    print('static checks passed')


if __name__ == '__main__':
    main()
