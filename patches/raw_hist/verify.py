#!/usr/bin/env python3
"""raw_hist checks (static, offline). docs/RAW_HIST.md.

  python3 -I patches/raw_hist/verify.py BASE.json NEW.json

BASE = the spec the layer went on, NEW = the built spec.
  R  reproducible: NEW == raw_hist.apply(BASE).
  D  delta: every byte that differs between the BASE and NEW images lies in .rha or the site.
  X  the site decodes in NEW as `jmp rh_hg; nop; nop` between the stock `mov a1,(24,sp)` and `cmp 0,d0`.
  T  .rha's tail jump goes back behind the site; its calls outside go to ap_P, fopen, malloc, fread, fclose, free and
     fm_crc, whose first 8 bytes are the same in BASE and NEW.
"""
import importlib.util, json, struct, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent


def _load(name, path):
    s = importlib.util.spec_from_file_location(name, path); m = importlib.util.module_from_spec(s); s.loader.exec_module(m); return m


RH = _load('ep7_rh_build_v', HERE / 'build.py')
ST, SB3, BASE = RH.ST, RH.SB3, RH.BASE


def fail(msg):
    raise SystemExit('FAILED ' + msg)


def main():
    if len(sys.argv) != 3:
        raise SystemExit(__doc__)
    base, new = (json.loads(Path(p).read_text()) for p in sys.argv[1:])
    stock = RH.STOCK.read_bytes()
    if json.dumps(RH.apply(base), sort_keys=True) != json.dumps(new, sort_keys=True):
        fail('R: NEW is not raw_hist.apply(BASE)')
    print('R ok')
    ib, im = ST.img_of(base, stock), ST.img_of(new, stock)
    n = len(RH.HGSITE_BYTES)
    allowed = [RH.RHA, (RH.HGSITE, RH.HGSITE + n)]
    diff = [i + BASE for i in range(len(im)) if im[i] != ib[i]] if len(im) == len(ib) else fail('D: image sizes differ')
    bad = [a for a in diff if not any(lo <= a < hi for lo, hi in allowed)]
    if bad:
        fail(f'D: {len(bad)} bytes outside the regions, first {bad[0]:#x}')
    print(f'D ok ({len(diff)} bytes)')
    sy = {k: int(v, 16) for k, v in new['raw_hist']['symbols'].items()}
    site = im[RH.HGSITE - 2 - BASE:RH.HGSITE + n + 2 - BASE]
    if site != RH.HG_BEFORE + bytes([0xdc]) + struct.pack('<i', sy['rh_hg'] - RH.HGSITE) + b'\xcb\xcb' + RH.HG_AFTER:
        fail('X: the site')
    print('X ok')
    ins = SB3.disasm(im[RH.RHA[0] - BASE:sy['rh_path'] - BASE], RH.RHA[0], sy['rh_path'])
    inside = lambda t: RH.RHA[0] <= t < sy['rh_path']
    tails = [int(a, 16) for _, op, a in ins if op == 'jmp' and not inside(int(a, 16))]
    far = sorted(int(a.split(',')[0], 16) for _, op, a in ins if op == 'call' and not inside(int(a.split(',')[0], 16)))
    want = sorted(RH.PL.SYMS[k] for k in ('ep7_ap_p', 'ep7_fopen', 'ep7_malloc', 'ep7_fread', 'ep7_fclose', 'ep7_fm_crc', 'ep7_free'))
    if tails != [RH.HGSITE + n] or far != want or any(im[t - BASE:t - BASE + 8] != ib[t - BASE:t - BASE + 8] for t in want):
        fail(f'T: tails {tails}, calls {far}')
    print('T ok')
    print('static checks passed')


if __name__ == '__main__':
    main()
