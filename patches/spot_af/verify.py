#!/usr/bin/env python3
"""spot_af checks (static, offline). docs/SPOT_AF.md.

  python3 -I patches/spot_af/verify.py BASE.json NEW.json

BASE = the spec the layer went on, NEW = the built spec.
  R  reproducible: NEW == spot_af.apply(BASE).
  D  delta: every byte that differs between the BASE and NEW images lies in .spa or one of the sites.
  K  the three reads of the spot settings equal Spot's read of key 0x9681.
  M  the menu in NEW: the row list is BASE's with 1075 after 1 and ends inside .spa; list A, label, help, both value
     lists and one value-column type entry (type 1, as row 1038's) name 1075; the value list holds 0 and 1; every text pointer ends at a NUL-terminated ASCII text in .spa.
"""
import importlib.util, json, struct, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent


def _load(name, path):
    s = importlib.util.spec_from_file_location(name, path); m = importlib.util.module_from_spec(s); s.loader.exec_module(m); return m


SA = _load('ep7_sa_build_v', HERE / 'build.py')
ST, BASE = SA.ST, SA.BASE


def fail(msg):
    raise SystemExit('FAILED ' + msg)


def main():
    if len(sys.argv) != 3:
        raise SystemExit(__doc__)
    base, new = (json.loads(Path(p).read_text()) for p in sys.argv[1:])
    stock = SA.STOCK.read_bytes()
    if json.dumps(SA.apply(base), sort_keys=True) != json.dumps(new, sort_keys=True):
        fail('R: NEW is not spot_af.apply(BASE)')
    print('R ok')
    ib, im = ST.img_of(base, stock), ST.img_of(new, stock)
    if len(ib) != len(im):
        fail('D: image sizes differ')
    allowed = [SA.SPA] + [(a, a + 12) for a, _, _ in SA.KEY_SITES] + [(SA.LIST_A, SA.LIST_A + 12), (SA.ITEM, SA.ITEM + 12),
                                                                    (SA.HELP, SA.HELP + 12), (SA.ROWS, SA.ROWS + 8), (SA.COLTYPE, SA.COLTYPE + 4)] + [(v, v + 8) for v in SA.VALS]
    diff = [i + BASE for i in range(len(im)) if im[i] != ib[i]]
    bad = [a for a in diff if not any(lo <= a < hi for lo, hi in allowed)]
    if bad:
        fail(f'D: {len(bad)} bytes outside the regions, first {bad[0]:#x}')
    print(f'D ok ({len(diff)} bytes)')
    rd = lambda a, n: im[a - BASE:a - BASE + n]
    if any(rd(a, 12) != rd(SA.KEY_HEAD[0], 12) for a, _, _ in SA.KEY_SITES) or rd(SA.KEY_HEAD[0], 12) != SA.KEY:
        fail('K: the key reads')
    print('K ok')
    inspa = lambda a, n=1: SA.SPA[0] <= a and a + n <= SA.SPA[1]

    def text(p):
        if not inspa(p):
            fail(f'M: text pointer {p:#x}')
        t = rd(p, SA.SPA[1] - p).split(b'\0')[0]
        if not t or any(not 32 <= c < 127 and c not in (13, 10) for c in t) or not inspa(p, len(t) + 1):
            fail(f'M: text at {p:#x}')
        return t.decode()

    old = SA.rows_of(ib)
    z, n, lst = struct.unpack('<HHI', rd(SA.ROWS, 8))
    ids = list(struct.unpack(f'<{n}H', rd(lst, 2 * n)))
    k = old.index(SA.SID_AFTER) + 1
    if z or not inspa(lst, 2 * n) or ids != old[:k] + [SA.SID] + old[k:] or n > 7:
        fail(f'M: rows {ids}')
    if rd(SA.LIST_A, 12) != struct.pack('<3I', 0, SA.SID, 0):
        fail('M: list A')
    types = [struct.unpack('<HH', rd(SA.COLTYPE - 9 * 4 + 4 * j, 4)) for j in range(19)]
    if [t for i, t in types if i == SA.SID] != [1] or types[14] != (1038, 1):
        fail(f'M: value-column types {types}')
    i, kind, _, p = struct.unpack('<IHHI', rd(SA.ITEM, 12))
    if (i, kind) != (SA.SID, 5):
        fail('M: label')
    label = text(p)
    i, kind, _, p = struct.unpack('<IHHI', rd(SA.HELP, 12))
    if (i, kind) != (SA.SID, 5) or max(map(len, text(p).split('\r\n'))) > 26:
        fail('M: help')
    vals = []
    for v in SA.VALS:
        i, c, p = struct.unpack('<HHI', rd(v, 8))
        if (i, c) != (SA.SID, 2) or not inspa(p, 24):
            fail(f'M: value list {v:#x}')
        es = [struct.unpack('<IHHI', rd(p + 12 * j, 12)) for j in range(2)]
        if [e[0] for e in es] != [0, 1] or any(e[1] != 5 for e in es):
            fail(f'M: values {es}')
        vals = [text(e[3]) for e in es]
    print(f'M ok (rows {ids}; "{label}": {vals})')
    print('static checks passed')


if __name__ == '__main__':
    main()
