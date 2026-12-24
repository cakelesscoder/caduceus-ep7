#!/usr/bin/env python3
"""focus_bkt checks (static, offline).

  python3 -I patches/focus_bkt/verify.py BASE.json NEW.json

BASE = the spec the layer went on, NEW = the built spec.
  R  reproducible: NEW == focus_bkt.apply(BASE).
  D  delta: every byte that differs between the BASE and NEW images lies in .fbc, .fbn, .fbu, the rel32 of one of
     the three calls, the planner's split table, its jump for a count outside 3..15 or the Focus BKT page's list fields.
  C  the calls: the two reads of key 0x96e2 call fb_get, the planner's calls fb_cal, each `call ..,[d2,d3],12`;
     the planner's path for a count outside 3..15 is `jmp` to its output tail;
     fb_k ends in `jmp prop_get`; .fbc and .fbn lie in r2 pieces BASE lists as unused and NEW no longer lists.
  M  the page: list B = the 3 stock transitions and {1, 865, fb_dif, 0, 0, 0}; list C = {1, 865, fb_dn, 0, 0, 0}; the
     split table gives 0 frames before and n - 1 after for n = 3..15.
"""
import importlib.util, json, struct, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent


def _load(name, path):
    s = importlib.util.spec_from_file_location(name, path); m = importlib.util.module_from_spec(s); s.loader.exec_module(m); return m


FB = _load('ep7_fb_build_v', HERE / 'build.py')
ST, BASE = FB.ST, FB.BASE


def fail(msg):
    raise SystemExit('FAILED ' + msg)


def main():
    if len(sys.argv) != 3:
        raise SystemExit(__doc__)
    base, new = (json.loads(Path(p).read_text()) for p in sys.argv[1:])
    stock = FB.STOCK.read_bytes()
    if json.dumps(FB.apply(base), sort_keys=True) != json.dumps(new, sort_keys=True):
        fail('R: NEW is not focus_bkt.apply(BASE)')
    print('R ok')
    ib, im = ST.img_of(base, stock), ST.img_of(new, stock)
    info = new['focus_bkt']
    sy = {k: int(v, 16) for k, v in info['symbols'].items()}
    reg = {k: (int(a, 16), n) for k, (a, n) in info['regions'].items()}
    sites = [(a, n) for a, n in reg.values()] + [(a + 1, 4) for a in FB.SITES + (FB.CALSITE,)] + [(FB.SPLIT + 4, 26), (FB.PAGE + 20, 16), (FB.ROWREC + 4, 8), (FB.STSITE, 6), (FB.BSITE, 5)]
    diff = [i + BASE for i in range(len(im)) if im[i] != ib[i]]
    bad = [a for a in diff if not any(s <= a < s + n for s, n in sites)]
    if bad:
        fail(f'D: {len(bad)} bytes outside the sites, first {bad[0]:#x}')
    print(f'D ok ({len(diff)} bytes)')
    rd = lambda a, n: im[a - BASE:a - BASE + n]
    for a in FB.SITES:
        if rd(a, 7) != FB.call(a, sy['fb_get']):
            fail(f'C: site {a:#x}')
    if rd(FB.STSITE, 6) != b'\xdc' + struct.pack('<i', sy['fb_st'] - FB.STSITE) + b'\xcb':
        fail('C: the planner\'s step store')
    if rd(FB.CALSITE, 7) != FB.call(FB.CALSITE, sy['fb_cal']):
        fail('C: the planner site')
    if rd(FB.BSITE, 5) != b'\xdc' + struct.pack('<i', FB.TAIL - FB.BSITE):
        fail('C: the planner\'s path for a count outside 3..15')
    k = sy['fb_k']
    if rd(k, 3) != bytes.fromhex('900004') or rd(k + 3, 5) != b'\xdc' + struct.pack('<i', FB.PROP_GET - (k + 3)):
        fail('C: fb_k')
    free_b = [(int(a, 16), int(c, 16)) for a, c in base['grain_g2']['unused_r2']]
    free_n = [(int(a, 16), int(c, 16)) for a, c in new['grain_g2']['unused_r2']]
    for name in ('.fbc', '.fbn'):
        a, n = reg[name]
        if not any(lo <= a and a + n <= hi for lo, hi in free_b) or any(lo < a + n and a < hi for lo, hi in free_n):
            fail(f'C: {name} and the unused r2 pieces')
    print('C ok')
    p = struct.unpack('<9I', rd(FB.PAGE, 36))
    lb = int(info['list_b'], 16)
    if p[:3] != (124, 3, 139) or p[5:] != (lb, 4, lb + 96, 1):
        fail(f'M: page record {p}')
    if rd(lb, 72) != stock[FB.LIST_B - BASE:FB.LIST_B + 72 - BASE] or rd(lb + 72, 48) != struct.pack('<IHHIIII', 1, 865, 0, sy['fb_dif'], 0, 0, 0) + struct.pack('<IHHIIII', 1, 865, 0, sy['fb_dn'], 0, 0, 0):
        fail('M: list B')
    if [tuple(rd(FB.SPLIT + 2 * n - 2, 2)) for n in range(3, 16)] != [(0, n - 1) for n in range(3, 16)]:
        fail('M: split table')
    print('M ok')
    print('static checks passed')


if __name__ == '__main__':
    main()
