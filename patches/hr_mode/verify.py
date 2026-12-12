#!/usr/bin/env python3
"""hr_mode checks (static, offline). docs/HIGH_RES.md.

  python3 -I patches/hr_mode/verify.py BASE.json NEW.json

BASE = the spec the layer went on, NEW = the built spec.
  R  reproducible: NEW == hr_mode.apply(BASE).
  D  delta: every byte that differs between the BASE and NEW images lies in .hmb or one of the sites.
  O  no two edits of NEW overlap.
  M  the menu in NEW: page C2's row list is BASE's with 1077 at its end and lies in .hmb; the row's record in both
     menu trees names 1077 with eight values, literal label and help (a help line 26 characters at most) and a value
     list of 0, 8, 1, 2, 3, 5, 6, 7 (literal texts), all in .hmb; list A holds {0, 1077, 0} and the value-column types
     {1077, 1}; the setting's validator record lists the same values.
  C  the row's condition: the menu's condition record of 1077 has one condition, 103; that entry of the routines'
     table points into .hmb, at `movm [d2],(sp); add -4,sp; clr d2; mov 775,d0; call <the settings' getter>,[],4;
     cmp 0,d0; bne; mov 1,d2; mov d2,d0; exthu d0; ret [d2],8`; no other record uses 103.
  S  the mode's readers: the high_res layer's hr_sr reads the setting's bank byte (0x6250f941).
"""
import importlib.util, json, struct, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent


def _load(name, path):
    s = importlib.util.spec_from_file_location(name, path); m = importlib.util.module_from_spec(s); s.loader.exec_module(m); return m


HM = _load('ep7_hrm_build_v', HERE / 'build.py')
ST, BASE = HM.ST, HM.BASE


def fail(msg):
    raise SystemExit('FAILED ' + msg)


def main():
    if len(sys.argv) != 3:
        raise SystemExit(__doc__)
    base, new = (json.loads(Path(p).read_text()) for p in sys.argv[1:])
    stock = HM.STOCK.read_bytes()
    if json.dumps(HM.apply(base), sort_keys=True) != json.dumps(new, sort_keys=True):
        fail('R: NEW is not hr_mode.apply(BASE)')
    print('R ok')
    ib, im = ST.img_of(base, stock), ST.img_of(new, stock)
    if len(ib) != len(im):
        fail('D: image sizes differ')
    sites = [(HM.ROWS, 8), (HM.LIST_A, 12), (HM.COLTYPE, 4), (HM.VAL_REC + 4, 10), (HM.COND_REC, 12), (HM.PRED + 4 * HM.PRED_N, 4)] + [(r, 36) for r in HM.RECS]
    diff = [i + BASE for i in range(len(im)) if im[i] != ib[i]]
    bad = [a for a in diff if not HM.HMA[0] <= a < HM.HMA[1] and not any(s <= a < s + n for s, n in sites)]
    if bad:
        fail(f'D: {len(bad)} bytes outside the regions, first {bad[0]:#x}')
    print(f'D ok ({len(diff)} bytes)')
    spans = sorted((int(x['addr'], 16), int(x['addr'], 16) + len(x['new']) // 2) for x in new['edits']
                   if x['kind'] == '0x100' and not x['addr'].startswith('off:'))
    if any(a[1] > b[0] for a, b in zip(spans, spans[1:])):
        fail('O: edits overlap')
    print('O ok')
    rd = lambda a, n: im[a - BASE:a - BASE + n]
    inh = lambda a, n=1: HM.HMA[0] <= a and a + n <= HM.HMA[1]

    def text(p):
        t = rd(p, HM.HMA[1] - p).split(b'\0')[0] if inh(p) else b''
        if not t or any(not 32 <= c < 127 and c not in (13, 10) for c in t) or not inh(p, len(t) + 1):
            fail(f'M: text at {p:#x}')
        return t.decode()

    z, n, lst = struct.unpack('<HHI', rd(HM.ROWS, 8))
    ids = list(struct.unpack(f'<{n}H', rd(lst, 2 * n)))
    if z or not inh(lst, 2 * n) or ids != HM.rows_of(ib) + [HM.SID] or n > 7:
        fail(f'M: rows {ids}')
    want = [v for v, _ in HM.VALUES]
    nw = len(want)
    for t, r in enumerate(HM.RECS):
        sid, nv, n2, z, lk, _, lp, hk, _, hp, vl, z2, vl2 = struct.unpack('<4HHHIHHI3I', rd(r, 36))
        if (sid, nv, n2, z, lk, hk, z2) != (HM.SID, nw, nw, 0, 5, 5, 0) or vl != vl2 or not inh(vl, 12 * nw):
            fail(f'M: record {r:#x}')
        es = [struct.unpack('<IHHI', rd(vl + 12 * j, 12)) for j in range(nw)]
        if [e[0] for e in es] != want or any(e[1] != 5 for e in es) \
                or max(map(len, text(hp).split('\r\n'))) > 26:
            fail(f'M: record {r:#x} lists')
        vals = [text(e[3]) for e in es]
        shown = (text(lp), vals)
    if rd(HM.LIST_A, 12) != struct.pack('<3I', 0, HM.SID, 0) or rd(HM.COLTYPE, 4) != struct.pack('<HH', HM.SID, 1):
        fail('M: list A')
    vl, alt, nb = struct.unpack('<IIH', rd(HM.VAL_REC + 4, 10))
    if rd(HM.VAL_REC, 4) != HM.VAL_STOCK[:4] or rd(HM.VAL_REC + 14, 6) != HM.VAL_STOCK[14:] or alt or nb != nw or not inh(vl, nw) or rd(vl, nw) != bytes(want):
        fail('M: the validator record')
    print(f'M ok: rows {ids}; "{shown[0]}": {shown[1]}')
    sid, z, cp, cn = struct.unpack('<HHIB', rd(HM.COND_REC, 9))
    fn = struct.unpack('<I', rd(HM.PRED + 4 * HM.PRED_N, 4))[0]
    code = bytes.fromhex('cf80f8fefc08') + b'\x2c' + struct.pack('<H', HM.SID_ON) + b'\xdd' + struct.pack('<i', HM.SID_GET - fn - 9) + bytes.fromhex('0004a000c9048a01881cdf8008')
    users = [i for i in range(611) if HM.PRED_N in rd(struct.unpack('<I', rd(0x60adf518 + 12 * i + 4, 4))[0], rd(0x60adf518 + 12 * i + 8, 1)[0])]
    if (sid, z, cn) != (HM.SID, 0, 1) or not inh(cp) or rd(cp, 1)[0] != HM.PRED_N or not inh(fn, len(code)) or rd(fn, len(code)) != code or users != [212]:
        fail('C: the row\'s condition')
    print('C ok')
    sr = int(new['high_res']['symbols']['hr_sr'], 16) if 'hr_sr' in new['high_res'].get('symbols', {}) else None
    if sr is None or bytes.fromhex('41f95062') not in rd(sr, 64):
        fail('S: hr_sr does not read 0x6250f941')
    print('S ok')
    print('static checks passed')


if __name__ == '__main__':
    main()
