#!/usr/bin/env python3
"""Checks for pro_capture. Offline.

  python3 -I patches/pro_capture/verify.py BASE.json NEW.json

  D  against BASE: the new edits are 4 B each (rule map entries, show table words) and the 8 B of the command
     search, with expect = stock; the changed edits are high_res's four of the drive tables and halation's .hlc;
     no two edits overlap; high_res's code starts after the rows
  R  in the patched image: both descriptors list BASE's rows with 38 and 39 before the last (36); the two rows are
     those of 31 and 32 with column 9 (sid 1158) = 1 and no other row has it; every row is unique
  M  every rule map gives 38 the stock target and every other value its target of BASE (an entry or itself);
     a map has one target for all its entries only where the stock map has; its targets are BASE's and 38's
  S  both show tables: the entries of 38 and 39 have no third sid; nothing else differs from stock
  C  the command search's site is `jmp pc_ev` and 3 nop; .pcv is the freshly assembled code, then halation's bytes; pc_ev's
     three jumps and its call go to the search's compare, its exit (twice) and the stock handler after its
     `add -4,sp`; the handler's bytes are stock; the HsCont states' command tables have no entry of 20
"""
import importlib.util, json, struct, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
s = importlib.util.spec_from_file_location('pro_capture_build', ROOT / 'patches/pro_capture/build.py')
PC = importlib.util.module_from_spec(s); s.loader.exec_module(PC)
FR, HR, B = PC.FR, PC.HR, PC.BASE


def main():
    base, new = (json.loads(Path(p).read_text()) for p in sys.argv[1:3])
    stock = FR.STOCK.read_bytes()
    old = {e['addr']: e for e in base['edits']}
    add = [e for e in new['edits'] if e['addr'] not in old]
    chg = [e for e in new['edits'] if e['addr'] in old and e['new'] != old[e['addr']]['new']]
    assert len(new['edits']) == len(base['edits']) + len(add) and all(e['source'] == PC.SRC for e in add) and sorted(len(e['new']) for e in add) == [8] * (len(add) - 1) + [16], 'D: new edits'
    assert sorted(e['addr'] for e in chg) == sorted(map(hex, (PC.R0, PC.V0, PC.D1 + 12, PC.D0 + 4, PC.PCV[0]))) and all(e['source'] in (HR.SRC, 'patches/halation') for e in chg), 'D: changed edits'
    for e in add + [x for x in chg if x['source'] == HR.SRC]:
        a = int(e['addr'], 16)
        assert e['expect'] == stock[a - B:a - B + len(e['new']) // 2].hex(), f'D: expect at {a:#x}'
    iv = sorted((int(x['addr'], 16), int(x['addr'], 16) + len(x['new']) // 2) for x in new['edits'] if not x['addr'].startswith('off:'))
    assert all(q[0] >= p[1] for p, q in zip(iv, iv[1:])), 'D: edits overlap'
    assert HR.PLH[0] == PC.R0 + 192 and (HR.PLH[0], ) == tuple(a for a, _ in iv if a == HR.PLH[0]), 'D: high_res code after the rows'
    im0, im = FR.ST.img_of(base, stock), FR.ST.img_of(new, stock)
    for var in (1, 0):
        r0, r = PC.rows_of(im0, var), PC.rows_of(im, var)
        assert r == r0[:-1] + [(v, tuple(new['pro_capture']['rows'][str(v)])) for v in (PC.H, PC.L)] + r0[-1:] and r[-1][0] == PC.HRV, f'R: rows (variant {var})'
    rows = dict(PC.rows_of(im, 1))
    for v, b in ((PC.H, 31), (PC.L, 32)):
        assert rows[v] == rows[b][:PC.COL] + (1,) + rows[b][PC.COL + 1:], f'R: row of {v}'
    assert [v for v, r in rows.items() if r[PC.COL]] == [PC.H, PC.L] and len(set(rows.values())) == len(rows) == HR.DRV[0][4] + 3, 'R: rows'
    m0, m, ms = PC.maps_of(im0), PC.maps_of(im), PC.maps_of(stock)
    for a in m:
        get = lambda ent, v: dict(ent).get(v, v)
        assert len(dict(m[a])) == 19 and get(m[a], PC.H) == get(ms[a], PC.H), f'M: 38 in map {a:#x}'
        assert all(get(m[a], v) == get(m0[a], v) for v in rows if v != PC.H), f'M: map {a:#x}'
        assert (len({x for _, x in m[a]}) == 1) == (len({x for _, x in ms[a]}) == 1), f'M: map {a:#x} locks'
        assert {x for _, x in m[a]} == {x for _, x in m0[a]} | {get(ms[a], PC.H)}, f'M: map {a:#x} targets'
    for tab, _ in PC.SHOW:
        e0 = [struct.unpack_from('<3I', stock, tab + 12 * k - B) for k in range(PC.SHOW_N)]
        e = [struct.unpack_from('<3I', im, tab + 12 * k - B) for k in range(PC.SHOW_N)]
        assert e == [(v, s, 0 if v in PC.SHOW_SIDS else x) for v, s, x in e0] and {v for v, _, _ in e} == set(rows), f'S: table {tab:#x}'
    code, sy = PC.build_code()
    n, lo = len(code), PC.PCV[0]
    hl = bytes.fromhex(old[hex(lo)]['new'])
    assert im[PC.EVSITE - B:PC.EVSITE + 8 - B] == b'\xdc' + struct.pack('<i', sy['pc_ev'] - PC.EVSITE) + b'\xcb' * 3 and sy['pc_ev'] == lo, 'C: site'
    assert im[lo - B:lo + n - B] == code and im[lo + n - B:PC.PCV[1] - B] == hl[n:] and n <= PC.PCV[1] - lo, 'C: .pcv'
    rel = lambda at, op: at + struct.unpack_from('<i', im, at + len(op) - B)[0] if im[at - B:at - B + len(op)] == op else None
    jm = [rel(lo + i, b'\xdc') for i in range(n - 4) if im[lo + i - B] == 0xdc and rel(lo + i, b'\xdc') in (PC.EVNEXT, PC.EVDONE)]
    cl = [rel(lo + i, b'\xdd') for i in range(n - 6) if im[lo + i - B] == 0xdd and rel(lo + i, b'\xdd') == PC.TRIG]
    assert jm == [PC.EVNEXT, PC.EVDONE, PC.EVDONE] and cl == [PC.TRIG] and im[PC.TRIG - B:PC.TRIG + 8 - B] == PC.TRIG_OLD == stock[PC.TRIG - B:PC.TRIG + 8 - B], 'C: targets'
    for st in (0x6042d768, 0x6042d77c, 0x6042d790, 0x6042d7a4):
        t = struct.unpack_from('<I', im, st + 8 - B)[0]                   # the command table (the record's +12)
        ev = []
        while (x := struct.unpack_from('<I', im, t + 8 * len(ev) - B)[0]) != 0xffff:
            ev.append(x)
        assert ev and 20 not in ev, f'C: state {st:#x}'
    print(f'pro_capture OK: {len(rows)} drive rows, 38 in {len(new["pro_capture"]["maps"])} rule maps, pc_ev {n} B, {len(add)} new edits')


if __name__ == '__main__':
    main()
