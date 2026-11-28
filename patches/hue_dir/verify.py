#!/usr/bin/env python3
"""hue_dir checks (emulator, real code of the base build and of base + hue_dir). Offline. Minimal + anti-brick.

  .venv/bin/python -I patches/hue_dir/verify.py <base spec> <base + hue_dir spec>

  E  end to end: COLOR selector 0x603b0252 -> bundles hook -> hl, on a synthetic job (tools/ep7_verify_bundles.py
     selector_run, its fixture), COLOR1 enabled with hue -7..+7 over the 12 sectors: each output record's native hue
     == +1000 * ui of its sector (wheel order PERM), lightness and saturation and every other output byte == base,
     registers / stack as base.
  Z  no card table (flashed table, every slot disabled) and hue all 0: output byte-identical to base.
  P  the two specs differ only in the 30 bytes of hue_lut (0x60210b00..0x60210b1d).
"""
import json, struct, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'tools'))
sys.path.insert(0, str(ROOT / 'patches/bundles'))
sys.path.insert(0, str(ROOT / 'external/oly_fw_analysis/tools'))
import ep7_verify_bundles as VB  # noqa: E402
import ep7_color_probe as PR  # noqa: E402
import build as BB  # noqa: E402  (patches/bundles/build.py)

BASE = 0x60020020
STOCK = ROOT / 'analysis/ep7_1100/00_0100_406a0020.decoded.bin'
LUT = 0x60210b00


def img_of(spec, stock):
    im = bytearray(stock)
    for e in spec['edits']:
        if e['kind'] == '0x100' and not e['addr'].startswith('off:'):
            a = int(e['addr'], 16) - BASE; n = bytes.fromhex(e['new']); im[a:a + len(n)] = n
    return bytes(im)


SEC1 = (0x600d7800, 0x60211000)                # later layers chain the reader through section-1 code (dead EVF tables)


def _sec1(main):
    return VB.Region('sec1', SEC1[0], main[SEC1[0] - BASE:SEC1[1] - BASE], 'rx')


VB.tail1 = _sec1                                # selector_run maps tail1(main): widen it to all of section 1 (read/exec)
VB.hlx = lambda main: VB.Region('hlx_none', 0x0fff0000, bytes(16), 'r')   # its hlx span is inside section 1 now


def with_slot(main, hue, light):
    m = bytearray(main)
    t = BB.CODE_AT - BASE
    m[t:t + 512] = bytes(512)                       # all slots disabled
    m[t:t + 12] = struct.pack('<12b', *hue)
    m[t + 12:t + 24] = struct.pack('<12b', *light)
    m[t + 31] = BB.FLAG_HL
    return bytes(m)


def main():
    base_s, new_s = (json.loads(Path(p).read_text()) for p in sys.argv[1:3])
    stock = STOCK.read_bytes()
    bm, nm = img_of(base_s, stock), img_of(new_s, stock)
    ok = True

    diff = [i + BASE for i in range(len(bm)) if bm[i] != nm[i]]
    p = bool(diff) and min(diff) >= LUT and max(diff) < LUT + 30
    print(f"{'PASS' if p else 'FAIL'}  P base vs new differ only in hue_lut: {len(diff)} bytes "
          f"{hex(min(diff)) if diff else '-'}..{hex(max(diff)) if diff else '-'}")
    ok &= p

    hue = [-7, -5, -3, -1, 0, 1, 3, 5, 7, 2, -2, 6]
    light = [1, -1, 2, -2, 3, -3, 0, 4, -4, 5, -5, 0]
    sat = VB.SATS[1]
    ok_b, m_b, r_b = VB.selector_run(with_slot(bm, hue, light), sat, profile=1)
    ok_n, m_n, r_n = VB.selector_run(with_slot(nm, hue, light), sat, profile=1)
    rb, rn = PR.records(m_b['out']), PR.records(m_n['out'])
    exp = [1000 * hue[BB.PERM[r]] for r in range(12)]
    got = [rn[r]['hue'] for r in range(12)]
    got_b = [rb[r]['hue'] for r in range(12)]
    e = (ok_b and ok_n and got == exp and got_b == [-x for x in exp]
         and all(rn[r]['light'] == rb[r]['light'] and rn[r]['sat'] == rb[r]['sat'] for r in range(12))
         and VB.mask_hl(m_b['out']) == VB.mask_hl(m_n['out']) and m_b['job'] == m_n['job']
         and VB.regs_of(r_b) == VB.regs_of(r_n))
    print(f"{'PASS' if e else 'FAIL'}  E COLOR1 hue -7..+7: native {got} (base {got_b}); light/sat/rest/regs == base;"
          f" {r_n['completed']} insns")
    ok &= e

    z = True
    for name, (b_img, n_img) in (('flashed table (no card)', (bm, nm)),
                                 ('slot on, hue all 0', (with_slot(bm, [0] * 12, light), with_slot(nm, [0] * 12, light)))):
        ok_b, m_b, r_b = VB.selector_run(b_img, sat, profile=1)
        ok_n, m_n, r_n = VB.selector_run(n_img, sat, profile=1)
        g = ok_b and ok_n and m_b['out'] == m_n['out'] and m_b['job'] == m_n['job'] and VB.regs_of(r_b) == VB.regs_of(r_n)
        print(f"{'PASS' if g else 'FAIL'}  Z {name}: output == base")
        z &= g
    ok &= z
    print(f"{'PASS' if ok else 'FAIL'}  overall (emulator only; CPU code, not ISP pixels; no camera)")
    sys.exit(0 if ok else 1)


if __name__ == '__main__':
    main()
