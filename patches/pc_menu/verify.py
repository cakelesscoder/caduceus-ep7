#!/usr/bin/env python3
"""pc_menu checks (static, offline). docs/PRO_CAPTURE_MENU.md.

  python3 -I patches/pc_menu/verify.py BASE.json NEW.json

BASE = the spec the layer went on (with menu_a2), NEW = the built spec.
  R  reproducible: NEW == pc_menu.apply(BASE).
  D  delta: the BASE and NEW images differ inside the layer's edits and the two menu_a2 edits it amends; no two edits
     of NEW overlap.
  P  page A2's row list ends with the two rows; each has a record in both menu trees with its label string and a
     help label of kind 5 whose text ends inside the text space, and one transition in each of page A's lists to its
     screen, which group 14 has with the 2CNL kind of the same number.
  S  the settings: each Max fps row's value and popup lists in both trees hold the layer's values with a label, and
     the setting's validator list holds the same values; the limiter screens (8, 444) / (8, 445) have the actuator
     they had and the viewer of screens (8, 48) / (8, 49).
"""
import importlib.util, json, struct, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent


def _load(name, path):
    s = importlib.util.spec_from_file_location(name, path); m = importlib.util.module_from_spec(s); sys.modules[name] = m; s.loader.exec_module(m); return m


L = _load('ep7_pc_menu_build_v', HERE / 'build.py')
A2, ST, BASE, u = L.A2, L.ST, L.BASE, L.u


def fail(msg):
    raise SystemExit('FAILED ' + msg)


def main():
    if len(sys.argv) != 3:
        raise SystemExit(__doc__)
    base, new = (json.loads(Path(p).read_text()) for p in sys.argv[1:])
    stock = L.STOCK.read_bytes()
    if json.dumps(L.apply(base), sort_keys=True) != json.dumps(new, sort_keys=True):
        fail('R: NEW is not pc_menu.apply(BASE)')
    print('R ok')
    ib, im = ST.img_of(base, stock), ST.img_of(new, stock)
    span = lambda x: (int(x['addr'], 16), int(x['addr'], 16) + len(x['new']) // 2)
    own = [span(x) for x in new['edits'] if x['kind'] == '0x100' and (x.get('source') == L.SRC or '[pc_menu' in x['why'])]
    diff = [i + BASE for i in range(len(im)) if im[i] != ib[i]]
    if any(not any(a <= x < e for a, e in own) for x in diff):
        fail('D: bytes outside the layer\'s edits')
    spans = sorted(span(x) for x in new['edits'] if x['kind'] == '0x100' and not x['addr'].startswith('off:'))
    if any(a[1] > b[0] for a, b in zip(spans, spans[1:])):
        fail('D: edits overlap')
    print(f'D ok ({len(diff)} bytes)')

    z, n, lst = u('<HHI', im, A2.ROW_REC)
    rows = u(f'<{n}H', im, lst - A2.DATA_DELTA)
    if rows[-2:] != tuple(r[0] for r in L.ROWS) or rows[:-2] != tuple(base['menu_a2']['rows']):
        fail(f'P: rows {rows}')
    scr = [u('<3I', im, L.SCREENS[0] + 24 * j) for j in range(L.SCREENS[1])]
    for rid, old, label, hlp, key, first in L.ROWS:
        for recs in L.RECS:
            r = [recs + 36 * j for j in range(20) if u('<H', im, recs + 36 * j)[0] == rid]
            if len(r) != 1 or any(u('<H', im, recs + 36 * j)[0] == old for j in range(20)):
                fail(f'P: record of row {rid}')
            rid_, nv, nv2, z, lk, ls, _, hk, hs, hp = u('<4HHHIHHI', im, r[0])
            if (nv, nv2, lk, ls, (hk, hs)) != (0, 0, 4, label, L.HELP) or not L.TEXT[0] <= hp < L.TEXT[0] + L.TEXT[1] \
                    or im[hp - BASE:hp - BASE + len(hlp)] != hlp or hp + len(hlp) > L.TEXT[0] + L.TEXT[1]:
                fail(f'P: label or help of row {rid}')
        for lst, n in L.lists(im):
            if u('<IHHIII', im, L.find(im, lst, n, rid)) != (1, rid, 0, 0, 14, key):
                fail(f'P: transition of row {rid}')
        if (key, 21, key) not in scr:
            fail(f'P: screen (14, {key})')
    print('P ok')

    for (sid, vals), (_, idx, _) in zip(L.FPS, L.FPS_VALID):
        trees = L.fps_lists(im, sid)
        for t in trees:
            for lst, n in t:
                e = [u('<IHHI', im, lst + 12 * j) for j in range(n)]
                if tuple(x[0] for x in e) != vals or any(x[1] != 1 or not im[x[3] - BASE:x[3] - BASE + 1].isdigit() for x in e):
                    fail(f'S: list {lst:#x} of row {sid}')
        rsid, _, lst, _, nb, size = u('<HHIIHH', im, L.VALID + 20 * idx)
        if len(trees) != 2 or rsid != sid or u(f'<{nb // size}H', im, lst) != vals:
            fail(f'S: validator of setting {sid}')
    scr8 = {u('<I', im, L.EDITORS[0] + 24 * j)[0]: u('<6I', im, L.EDITORS[0] + 24 * j) for j in range(L.EDITORS[1])}
    for key, old, like in L.EDITOR:
        if scr8[key][1:3] != old[:2] or scr8[key][3:5] != scr8[like][3:5]:
            fail(f'S: screen (8, {key})')
    print('S ok')
    print('static checks passed')


if __name__ == '__main__':
    main()
