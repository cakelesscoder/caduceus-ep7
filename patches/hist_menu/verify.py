#!/usr/bin/env python3
"""hist_menu checks (static, offline). docs/RAW_HIST.md.

  python3 -I patches/hist_menu/verify.py BASE.json NEW.json

BASE = the spec the layer went on, NEW = the built spec.
  R  reproducible: NEW == hist_menu.apply(BASE).
  D  delta: every byte that differs between the BASE and NEW images lies in .hma or one of the sites.
  O  no two edits of NEW overlap.
  M  the menu in NEW: page C2's row list is BASE's with 1076 at its end and lies in .hma; the row's record in both
     menu trees names 1076 with three values, literal label and help (a help line 26 characters at most) and a value
     list of 0, 1, 2 (string-table entries of the tree or literal texts), all in .hma; list A holds {0, 1076, 0} and the
     value-column types {1076, 1}; the setting's validator record
     lists 0, 1, 2.
  S  the blob's switch: the word the blob reads at 0x6114ae4c is 1076.
"""
import importlib.util, json, struct, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent


def _load(name, path):
    s = importlib.util.spec_from_file_location(name, path); m = importlib.util.module_from_spec(s); s.loader.exec_module(m); return m


HM = _load('ep7_hm_build_v', HERE / 'build.py')
ST, BASE = HM.ST, HM.BASE


def fail(msg):
    raise SystemExit('FAILED ' + msg)


def main():
    if len(sys.argv) != 3:
        raise SystemExit(__doc__)
    base, new = (json.loads(Path(p).read_text()) for p in sys.argv[1:])
    stock = HM.STOCK.read_bytes()
    if json.dumps(HM.apply(base), sort_keys=True) != json.dumps(new, sort_keys=True):
        fail('R: NEW is not hist_menu.apply(BASE)')
    print('R ok')
    ib, im = ST.img_of(base, stock), ST.img_of(new, stock)
    if len(ib) != len(im):
        fail('D: image sizes differ')
    sites = [(HM.ROWS, 8), (HM.LIST_A, 12), (HM.COLTYPE, 4), (HM.VAL_REC + 4, 10)] + [(r, 36) for r in HM.RECS]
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
    for t, r in enumerate(HM.RECS):
        sid, nv, n2, z, lk, _, lp, hk, _, hp, vl, z2, vl2 = struct.unpack('<4HHHIHHI3I', rd(r, 36))
        if (sid, nv, n2, z, lk, hk, z2) != (HM.SID, 3, 3, 0, 5, 5, 0) or vl != vl2 or not inh(vl, 36):
            fail(f'M: record {r:#x}')
        es = [struct.unpack('<IHHI', rd(vl + 12 * j, 12)) for j in range(3)]
        if [e[0] for e in es] != [0, 1, 2] or any(e[1] not in (4, 5) or (e[1] == 4 and e[3] != HM.STRTAB[t]) for e in es) \
                or max(map(len, text(hp).split('\r\n'))) > 26:
            fail(f'M: record {r:#x} lists')
        vals = [text(e[3]) if e[1] == 5 else f'string {e[2]}' for e in es]
        shown = (text(lp), vals)
    if rd(HM.LIST_A, 12) != struct.pack('<3I', 0, HM.SID, 0) or rd(HM.COLTYPE, 4) != struct.pack('<HH', HM.SID, 1):
        fail('M: list A')
    vl, alt, nb = struct.unpack('<IIH', rd(HM.VAL_REC + 4, 10))
    if rd(HM.VAL_REC, 4) != HM.VAL_STOCK[:4] or rd(HM.VAL_REC + 14, 6) != HM.VAL_STOCK[14:] or alt or nb != 3 or not inh(vl, 3) or rd(vl, 3) != bytes(range(3)):
        fail('M: the validator record')
    print(f'M ok: rows {ids}; "{shown[0]}": {shown[1]}')
    if struct.unpack('<H', rd(0x6114ae4c, 2))[0] != HM.SID:
        fail('S: the word the blob reads')
    print('S ok')
    print('static checks passed')


if __name__ == '__main__':
    main()
