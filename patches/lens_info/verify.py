#!/usr/bin/env python3
"""lens_info checks (static, offline).

  python3 -I patches/lens_info/verify.py BASE.json NEW.json

BASE = the spec the layer went on, NEW = the built spec.
  R  reproducible: NEW == lens_info.apply(BASE).
  D  delta: every byte that differs between the BASE and NEW images lies in the stock list's 16 slots, the row
     record, the two row records or the two transitions.
  O  no two edits of NEW overlap.
  M  the menu: page A's row list is BASE's with 5053 at its end, at most 7 rows, in the stock list's place; no
     word of the image names an address after the list's first, up to its 16th slot; both trees' records are their stock records of row 5053; both transitions send row 5053 to (14, 92).
"""
import importlib.util, json, struct, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent


def _load(name, path):
    s = importlib.util.spec_from_file_location(name, path); m = importlib.util.module_from_spec(s); s.loader.exec_module(m); return m


LI = _load('ep7_li_build_v', HERE / 'build.py')
ST, BASE = LI.ST, LI.BASE


def fail(msg):
    raise SystemExit('FAILED ' + msg)


def main():
    if len(sys.argv) != 3:
        raise SystemExit(__doc__)
    base, new = (json.loads(Path(p).read_text()) for p in sys.argv[1:])
    stock = LI.STOCK.read_bytes()
    if json.dumps(LI.apply(base), sort_keys=True) != json.dumps(new, sort_keys=True):
        fail('R: NEW is not lens_info.apply(BASE)')
    print('R ok')
    ib, im = ST.img_of(base, stock), ST.img_of(new, stock)
    sites = [(LI.LIST - LI.DATA_DELTA, 2 * LI.SLOTS), (LI.ROWS, 8)] + [(r, 36) for r in LI.RECS] + [(o, 24) for o in LI.OPENS]
    diff = [i + BASE for i in range(len(im)) if im[i] != ib[i]]
    bad = [a for a in diff if not any(s <= a < s + n for s, n in sites)]
    if bad:
        fail(f'D: {len(bad)} bytes outside the sites, first {bad[0]:#x}')
    print(f'D ok ({len(diff)} bytes)')
    spans = sorted((int(x['addr'], 16), int(x['addr'], 16) + len(x['new']) // 2) for x in new['edits']
                   if x['kind'] == '0x100' and not x['addr'].startswith('off:'))
    if any(a[1] > b[0] for a, b in zip(spans, spans[1:])):
        fail('O: edits overlap')
    print('O ok')
    rd = lambda a, n: im[a - BASE:a - BASE + n]
    z, cnt, lst = struct.unpack('<HHI', rd(LI.ROWS, 8))
    ids = list(struct.unpack(f'<{cnt}H', rd(lst - LI.DATA_DELTA, 2 * cnt)))
    if z or lst != LI.LIST or ids != LI.rows_of(ib) + [LI.SID] or cnt > 7 or LI.pointed(im):
        fail(f'M: rows {ids}')
    for r, s in zip(LI.RECS, LI.SRCS):
        if rd(r, 36) != stock[s - BASE:s - BASE + 36] or struct.unpack('<H', rd(r, 2))[0] != LI.SID:
            fail(f'M: record {r:#x}')
    for o in LI.OPENS:
        if rd(o, 24) != LI.OPEN_NEW:
            fail(f'M: transition {o:#x}')
    print(f'M ok: rows {ids}')
    print('static checks passed')


if __name__ == '__main__':
    main()
