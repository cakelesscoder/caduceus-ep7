#!/usr/bin/env python3
"""high_res checks (static, offline). docs/HIGH_RES.md.

  .venv/bin/python -I patches/high_res/verify.py releases/v0.36.1/edits.json generated/high_res/edits.json

BASE = the spec the layer went on, NEW = the built spec.
  R  reproducible: NEW == high_res.apply(BASE).
  D  delta: every byte that differs between the BASE and NEW images lies in the regions, the ap_post call, the
     JudgeSeqAtt call, the sequencer's state table word, the record-layer, take-sequencer, frame-manager, take-proxy,
     parameter-lookup, FILECLBK and quality UI sites, or the menu and drive data; .pla / .plb are stock bytes in BASE, the tails
     of the regions are BASE's.
  X  sites decode as intended in NEW: ap_post `call16 hr_ap,[d2,d3,a2,a3],24`; `mov 758,d0; call hr_sid,[],4` followed by
     the stock `cmp 1,d0; bne`; the state table word = hr_hct; the record-layer sites = `jmp hr_h / hr_j / hr_r`; the
     kept-request site = `jmp hr_c; nop`; the frame-manager sites; the stabiliser position site = `jmp hr_sr; nop`; the take-proxy bytes; the quality UI immediates; the UI model's vtable words = hr_sv / hr_qc.
  T  tail targets in NEW are stock: sid_get, ap_load, HsContTake's entry; malloc's head as pinned.
"""
import importlib.util, json, struct, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def _load(name, path):
    s = importlib.util.spec_from_file_location(name, path); m = importlib.util.module_from_spec(s); s.loader.exec_module(m); return m


HR = _load('ep7_hr_build_v', ROOT / 'patches/high_res/build.py')
PL, ST = HR.PL, HR.ST
BASE = HR.BASE


def fail(msg):
    raise SystemExit(f'FAIL {msg}')


def main():
    if len(sys.argv) != 3:
        raise SystemExit(__doc__)
    base = json.loads(Path(sys.argv[1]).read_text())
    new = json.loads(Path(sys.argv[2]).read_text())
    stock = HR.STOCK.read_bytes()

    # R
    if HR.apply(base, new['high_res']['version']) != new:
        fail('R: NEW != apply(BASE)')
    print('R ok')

    # D
    ib, im = ST.img_of(base, stock), ST.img_of(new, stock)
    s = new['high_res']
    sy = {k: int(v, 16) for k, v in s['symbols'].items()}
    allowed = [(int(lo, 16), int(lo, 16) + n) for lo, hi, n in s['regions'].values()]
    allowed += [(int(s['sites']['ap'], 16), int(s['sites']['ap'], 16) + 5), (int(s['sites']['sid'], 16), int(s['sites']['sid'], 16) + 7)]
    allowed += [(int(s['sites']['hsite'], 16), int(s['sites']['hsite'], 16) + 7)]
    allowed += [(int(s['sites'][k], 16), int(s['sites'][k], 16) + 6) for k in ('srsite', 'fcsite', 'issite')]
    allowed += [(int(s['sites']['csite'], 16), int(s['sites']['csite'], 16) + 6), (int(s['sites']['jsite'], 16), int(s['sites']['jsite'], 16) + 5),
                (int(s['sites']['ksite'], 16), int(s['sites']['ksite'], 16) + 6)]
    allowed += [(int(s['sites']['gasite'], 16), int(s['sites']['gasite'], 16) + 6), (int(s['sites']['gbsite'], 16), int(s['sites']['gbsite'], 16) + 10)]
    allowed += [(int(s['sites']['lsite'], 16), int(s['sites']['lsite'], 16) + 2), (int(s['sites']['qsite'], 16), int(s['sites']['qsite'], 16) + 14),
                (int(s['sites']['rsite'], 16), int(s['sites']['rsite'], 16) + 2)]
    allowed += [(int(s['sites']['lksite'], 16), int(s['sites']['lksite'], 16) + 6), (int(s['sites']['e17site'], 16), int(s['sites']['e17site'], 16) + 10),
                (int(s['sites']['fosite'], 16), int(s['sites']['fosite'], 16) + 8)]
    allowed += [(HR.ROWS, HR.ROWS + 8)] + [(a, a + 24) for a in HR.ROW_LINKS] + [(a, a + 8) for a, _, _ in HR.ROW_TEXTS]
    allowed += [(x, x + len(n)) for x, _, n, _ in HR.drive_edits(stock)]
    allowed += [(HR.DLSITE, HR.DLSITE + 7), (HR.TKSITE, HR.TKSITE + 6), (HR.CLSITE, HR.CLSITE + 11), (HR.HCTW, HR.HCTW + 4)]
    allowed += [(a, a + 3) for a, _, _ in HR.QUAL_SITES] + [(HR.UICNTW, HR.UICNTW + 4), (HR.UIVT, HR.UIVT + 4)]
    allowed += [(HR.HPSITE, HR.HPBACK)]                    # the half-press hook (jmp hr_hp)
    diff = [i + BASE for i in range(len(im)) if im[i] != ib[i]] if len(im) == len(ib) else fail('D: image sizes differ')
    out = [a for a in diff if not any(lo <= a < hi for lo, hi in allowed)]
    if out:
        fail(f'D: bytes changed outside the layer: {[hex(a) for a in out[:8]]} ({len(out)})')
    for k, (lo, hi, n) in s['regions'].items():
        lo, hi = int(lo, 16), int(hi, 16)
        if k not in ('.plc',) + HR.HL_REGIONS and ib[lo - BASE:hi - BASE] != stock[lo - BASE:hi - BASE]:
            fail(f'D: region {lo:#x} not stock in BASE')
        if im[lo + n - BASE:hi - BASE] != ib[lo + n - BASE:hi - BASE]:
            fail(f'D: region {lo:#x} tail changed')
    print(f'D ok ({len(diff)} bytes)')

    # X
    ap = int(s['sites']['ap'], 16)
    if im[ap - BASE:ap + 5 - BASE] != PL.call16_bytes(ap, sy['hr_ap'], PL.AP_FRAME):
        fail('X: ap_post site')
    sid = int(s['sites']['sid'], 16)
    if im[sid - 3 - BASE:sid - BASE] != bytes.fromhex('2cf602') or \
            im[sid - BASE:sid + 7 - BASE] != PL.call_bytes(sid, sy['hr_sid'], 4)[:5] + b'\x00\x04' or \
            im[sid + 7 - BASE:sid + 11 - BASE] != HR.SID_AFTER:
        fail('X: JudgeSeqAtt site')
    a = int(s['sites']['hctw'], 16)
    if struct.unpack_from('<I', im, a - BASE)[0] != sy['hr_hct']:
        fail(f'X: state table word {a:#x}')
    a = int(s['sites']['hsite'], 16)
    if im[a - BASE:a + 7 - BASE] != HR.jmp_nop(a, sy['hr_h']) + b'\xcb':
        fail(f'X: record-layer site {a:#x}')
    a = int(s['sites']['jsite'], 16)
    if im[a - BASE:a + 5 - BASE] != HR.jmp_nop(a, sy['hr_j'])[:5]:
        fail(f'X: job set-up site {a:#x}')
    a = int(s['sites']['ksite'], 16)
    if im[a - BASE:a + 6 - BASE] != HR.jmp_nop(a, sy['hr_r']):
        fail(f'X: record set-up site {a:#x}')
    a = int(s['sites']['csite'], 16)
    if im[a - BASE:a + 6 - BASE] != HR.jmp_nop(a, sy['hr_c']):
        fail(f'X: kept-request site {a:#x}')
    if im[HR.UICNTW - BASE:HR.UICNTW + 4 - BASE] != struct.pack('<I', sy['hr_qc']):
        fail(f'X: UI model vtable word {HR.UICNTW:#x}')
    if im[HR.UIVT - BASE:HR.UIVT + 4 - BASE] != struct.pack('<I', sy['hr_sv']):
        fail(f'X: UI model vtable word {HR.UIVT:#x}')
    a = int(s['sites']['gasite'], 16)
    if im[a - BASE:a + 6 - BASE] != HR.jmp_nop(a, sy['hr_ga']):
        fail(f'X: frame-manager site {a:#x}')
    a = int(s['sites']['srsite'], 16)
    if im[a - BASE:a - BASE + 6] != bytes([0xdc]) + struct.pack('<i', sy['hr_sr'] - a) + b'\xcb':
        fail('X: the stabiliser position site is not `jmp hr_sr; nop`')
    a = int(s['sites']['fcsite'], 16)
    if im[a - BASE:a - BASE + 6] != bytes([0xdc]) + struct.pack('<i', sy['hr_fc'] - a) + b'\xcb':
        fail('X: the frame count site is not `jmp hr_fc; nop`')
    a = int(s['sites']['issite'], 16)
    if im[a - BASE:a - BASE + 6] != bytes([0xdc]) + struct.pack('<i', sy['hr_is'] - a) + b'\xcb':
        fail('X: the stabiliser command site is not `jmp hr_is; nop`')
    a = int(s['sites']['gbsite'], 16)
    if im[a - BASE:a + 10 - BASE] != HR.jmp_nop(a, sy['hr_gb']) + b'\xcb' * 4:
        fail(f'X: frame-manager site {a:#x}')
    for k, b in (('lsite', 'a008'), ('qsite', HR.QSITE_NEW), ('rsite', HR.RSITE_NEW)):
        a = int(s['sites'][k], 16)
        if im[a - BASE:a + len(b) // 2 - BASE] != bytes.fromhex(b):
            fail(f'X: take-proxy site {a:#x}')
    for a, _, b in HR.QUAL_SITES:
        if im[a - BASE:a + 3 - BASE] != bytes.fromhex(b):
            fail(f'X: quality UI site {a:#x}')
    print('X ok')

    # T
    t = {k: int(v, 16) for k, v in s['targets'].items()}
    if im[t['sid_get'] - BASE:t['sid_get'] + 9 - BASE] != stock[t['sid_get'] - BASE:t['sid_get'] + 9 - BASE]:
        fail('T: sid_get edited')
    if im[t['ap_load'] - BASE:t['ap_load'] + 4 - BASE] != ib[t['ap_load'] - BASE:t['ap_load'] + 4 - BASE]:
        fail('T: ap_load changed by the layer')
    if im[t['hct'] - BASE:t['hct'] + 16 - BASE] != stock[t['hct'] - BASE:t['hct'] + 16 - BASE]:
        fail('T: HsContTake entry edited')
    if im[HR.MALLOC - BASE:HR.MALLOC - BASE + len(HR.MALLOC_PIN) // 2].hex() != HR.MALLOC_PIN:
        fail('T: malloc edited')
    print('T ok')
    print('static checks passed')


if __name__ == '__main__':
    main()
