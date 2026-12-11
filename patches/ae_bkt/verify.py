#!/usr/bin/env python3
"""ae_bkt checks (static, offline).

  python3 -I patches/ae_bkt/verify.py BASE.json NEW.json

BASE = the spec the layer went on, NEW = the built spec.
  R  reproducible: NEW == ae_bkt.apply(BASE).
  D  delta: every byte that differs between the BASE and NEW images lies in .bka, in .bkg, in the rel32 of one of
     the 19 calls, or in the menu entries the row takes.
  O  no two edits of NEW overlap.
  C  the calls: each site is `call bk_gg,[d2,d3],12`; the index store's site is `call bk_gs,[d2,d3,a2,a3],40` and the three
     EV step sites are `call bk_ge,[d2,d3],12`. Each of the three gates in .bkg is `btst 1,(0xa272e421); bne +7;
     jmp` to the stock target `; jmp` to bk_get / bk_set / bk_evs, and grain_g2's unused r2 piece starts after
     their claim. The code's calls go to prop_get, prop_set (one, in bk_set) and bk_on
     alone, and its only store is the halfword of the sequencer's abort word (in bk_set).
  M  the menu: page C2's row list is BASE's with 605 at its end; the row's records name 605 with the literal label
     "Bracketing" at .bkl, the string 400 and row 310's stock lists; list A, the value-column type and the transition to (14, 31) name 605; the
     Bracketing page lists 476 and 860.
"""
import importlib.util, json, re, struct, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent


def _load(name, path):
    s = importlib.util.spec_from_file_location(name, path); m = importlib.util.module_from_spec(s); s.loader.exec_module(m); return m


BK = _load('ep7_bk_build_v', HERE / 'build.py')
ST, BASE = BK.ST, BK.BASE


def fail(msg):
    raise SystemExit('FAILED ' + msg)


def main():
    if len(sys.argv) != 3:
        raise SystemExit(__doc__)
    base, new = (json.loads(Path(p).read_text()) for p in sys.argv[1:])
    stock = BK.STOCK.read_bytes()
    if json.dumps(BK.apply(base), sort_keys=True) != json.dumps(new, sort_keys=True):
        fail('R: NEW is not ae_bkt.apply(BASE)')
    print('R ok')
    ib, im = ST.img_of(base, stock), ST.img_of(new, stock)
    sy = {k: int(v, 16) for k, v in new['ae_bkt']['symbols'].items()}
    sites = [(a + 1, 4) for a, _ in BK.SITES] + [(BK.SETSITE + 1, 4)] + [(a + 1, 4) for a in BK.EVSITES] + [(r, 36) for r in BK.RECS] + [(BK.LIST_A, 12), (BK.COLTYPE, 4), (BK.OPEN, 24), (BK.ROWS, 8), (BK.LBL, len(BK.LABEL))]
    plst = struct.unpack_from('<I', stock, BK.PAGE + 4 - BASE)[0]
    sites += [(plst + 2, 2), (BK.PAGE + 8, 2)]
    diff = [i + BASE for i in range(len(im)) if im[i] != ib[i]]
    bad = [a for a in diff if not BK.BKA[0] <= a < BK.BKA[1] and not BK.GATE[0] <= a < BK.GATE[1] and not any(s <= a < s + n for s, n in sites)]
    if bad:
        fail(f'D: {len(bad)} bytes outside the regions, first {bad[0]:#x}')
    print(f'D ok ({len(diff)} bytes)')
    spans = sorted((int(x['addr'], 16), int(x['addr'], 16) + len(x['new']) // 2) for x in new['edits']
                   if x['kind'] == '0x100' and not x['addr'].startswith('off:'))
    if any(a[1] > b[0] for a, b in zip(spans, spans[1:])):
        fail('O: edits overlap')
    print('O ok')
    rd = lambda a, n: im[a - BASE:a - BASE + n]
    for a, _ in BK.SITES:
        if rd(a, 7) != BK.call(a, sy['bk_gg']):
            fail(f'C: site {a:#x}')
    for a in BK.EVSITES:
        if rd(a, 7) != BK.call(a, sy['bk_ge']):
            fail(f'C: site {a:#x}')
    if rd(BK.SETSITE, 7) != BK.setcall(sy['bk_gs']):
        fail('C: the index store site')
    for g, stock_t, ours in (('bk_gg', BK.PROP_GET, 'bk_get'), ('bk_gs', BK.PROP_SET, 'bk_set'), ('bk_ge', BK.PROP_GET, 'bk_evs')):
        a = sy[g]
        want = b'\xfe\x02' + struct.pack('<I', BK.SECT + 1) + b'\x01\xc9\x07' + b'\xdc' + struct.pack('<i', stock_t - (a + 9)) + b'\xdc' + struct.pack('<i', sy[ours] - (a + 14))
        if rd(a, 19) != want or not BK.GATE[0] <= a < a + 19 <= BK.GATE[1]:
            fail(f'C: gate {g}')
    if [hex(BK.GATE[1]), hex(BK.LBL)] not in new['grain_g2']['unused_r2'] or BK.GATE_HOLE in new['grain_g2']['unused_r2']:
        fail('C: the unused r2 pieces')
    code = rd(sy['bk_get'], sy['bk_end'] - sy['bk_get'])
    tg = {}
    for m in re.finditer(b'\xdd', code):
        if code[m.start() + 5:m.start() + 7] in (b'\xc0\x0c', b'\xf0\x28'):
            t = sy['bk_get'] + m.start() + struct.unpack('<i', code[m.start() + 1:m.start() + 5])[0]
            tg[t] = tg.get(t, 0) + 1
    for m in re.finditer(b'\xcd', code):                  # call d16
        if code[m.start() + 3:m.start() + 5] == b'\xc0\x0c':
            t = sy['bk_get'] + m.start() + struct.unpack('<h', code[m.start() + 1:m.start() + 3])[0]
            tg[t] = tg.get(t, 0) + 1
    st = sy['bk_set'] - sy['bk_get'], sy['bk_evs'] - sy['bk_get']
    kb = rd(sy['bk_k'], 8)                            # bk_k: mov 0,a0; clr d1; jmp prop_get
    if kb[:4] != b'\x90\x00\x04\xdc' or sy['bk_k'] + 3 + struct.unpack('<i', kb[4:8])[0] != BK.PROP_GET:
        fail(f'C: bk_k {kb.hex()}')
    if tg != {BK.PROP_GET: 2, BK.PROP_SET: 1, sy['bk_on']: 3, sy['bk_k']: 5} or code.count(b'\xfc\x83' + struct.pack('<I', BK.ABORTW)) != 1 \
            or sum(code.count(x) for x in (b'\xfc\x81', b'\xfc\x82', b'\xfc\x83')) != 1 or not st[0] < code.find(b'\xfc\x83') < st[1]:
        fail(f'C: the code ({tg})')
    print(f'C ok ({len(BK.SITES)} + 1 + {len(BK.EVSITES)} sites, {len(code)} B of code)')
    z, cnt, lst = struct.unpack('<HHI', rd(BK.ROWS, 8))
    ids = list(struct.unpack(f'<{cnt}H', rd(lst, 2 * cnt)))
    if z or ids != BK.rows_of(ib) + [BK.SID] or cnt > 7 or not BK.BKA[0] <= lst < BK.BKA[1]:
        fail(f'M: rows {ids}')
    for t, r in enumerate(BK.RECS):
        vl, _, vl2 = struct.unpack_from('<3I', stock, BK.LISTS[t] + 24 - BASE)
        if rd(r, 36) != struct.pack('<4H', BK.SID, 2, 2, 0) + struct.pack('<HHI', 5, BK.STR[0], BK.LBL) + struct.pack('<HHI', 4, BK.STR[1], BK.STRTAB[t]) + struct.pack('<3I', vl, 0, vl2) \
                or rd(BK.LBL, len(BK.LABEL)) != BK.LABEL:
            fail(f'M: record {r:#x}')
    if rd(BK.LIST_A, 12) != struct.pack('<3I', 0, BK.SID, 0) or rd(BK.COLTYPE, 4) != struct.pack('<HH', BK.SID, 1) or rd(BK.OPEN, 24) != BK.OPEN_NEW:
        fail('M: the entries')
    mode, pl, pn = struct.unpack('<IIH', rd(BK.PAGE, 10))
    if (mode, pl) != (27, plst) or struct.unpack(f'<{pn}H', rd(pl, 2 * pn)) != BK.PAGE_NEW:
        fail('M: the Bracketing page rows')
    print(f'M ok: rows {ids}, Bracketing page {list(BK.PAGE_NEW)}')
    print('static checks passed')


if __name__ == '__main__':
    main()
