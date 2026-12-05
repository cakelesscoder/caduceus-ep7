#!/usr/bin/env python3
"""ev_iso_step checks (static, offline). docs/EV_ISO_STEP.md.

  python3 -I patches/ev_iso_step/verify.py BASE.json NEW.json

BASE = the spec the layer went on, NEW = the built spec.
  R  reproducible: NEW == ev_iso_step.apply(BASE).
  D  delta: every byte that differs between the BASE and NEW images lies in .evs or the row record.
  O  no two edits of NEW overlap.
  L  the row list in NEW lies in .evs and is BASE's with the new rows, each id once, seven at most; every new row
     has its inline entry in list A, its value-column type 1 and its 36-B record in both menu trees.
"""
import importlib.util, json, struct, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent


def _load(name, path):
    s = importlib.util.spec_from_file_location(name, path); m = importlib.util.module_from_spec(s); s.loader.exec_module(m); return m


L = _load('ep7_ev_iso_step_build_v', HERE / 'build.py')
ST, BASE = L.ST, L.BASE


def fail(msg):
    raise SystemExit('FAILED ' + msg)


def main():
    if len(sys.argv) != 3:
        raise SystemExit(__doc__)
    base, new = (json.loads(Path(p).read_text()) for p in sys.argv[1:])
    stock = L.STOCK.read_bytes()
    if json.dumps(L.apply(base), sort_keys=True) != json.dumps(new, sort_keys=True):
        fail('R: NEW is not ev_iso_step.apply(BASE)')
    print('R ok')
    ib, im = ST.img_of(base, stock), ST.img_of(new, stock)
    if len(ib) != len(im):
        fail('D: image sizes differ')
    diff = [i + BASE for i in range(len(im)) if im[i] != ib[i]]
    bad = [a for a in diff if not L.DATA[0] <= a < L.DATA[1] and not L.ROWS <= a < L.ROWS + 8]
    if bad:
        fail(f'D: {len(bad)} bytes outside the regions, first {bad[0]:#x}')
    print(f'D ok ({len(diff)} bytes)')
    spans = sorted((int(x['addr'], 16), int(x['addr'], 16) + len(x['new']) // 2) for x in new['edits']
                   if x['kind'] == '0x100' and not x['addr'].startswith('off:'))
    if any(a[1] > b[0] for a, b in zip(spans, spans[1:])):
        fail('O: edits overlap')
    print('O ok')
    z, n, lst = struct.unpack_from('<HHI', im, L.ROWS - BASE)
    ids, old = L.rows_of(im), L.rows_of(ib)
    if z or lst < L.DATA[0] or lst + 2 * n > L.DATA[1] or ids != L.new_rows(old) or len(set(ids)) != len(ids) or n > 7:
        fail(f'L: rows {ids}')
    for sid, _ in L.ADD:
        if not L.has(im, *L.LIST_A, 12, '<3I', (0, sid, 0)) or not L.has(im, *L.COLTYPES, 4, '<HH', (sid, 1)) \
                or not all(sid in [struct.unpack_from('<H', im, r + 36 * j - BASE)[0] for j in range(c)] for r, c in L.RECORDS):
            fail(f'L: records of row {sid}')
    print(f'L ok: {L.PAGE} {ids}')
    print('static checks passed')


if __name__ == '__main__':
    main()
