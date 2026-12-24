#!/usr/bin/env python3
"""ettr checks (static, offline). docs/ETTR.md.

  python3 -I patches/ettr/verify.py BASE.json NEW.json

BASE = the spec the layer went on (with custom_modes and ae_bkt), NEW = the built spec.
  R  reproducible: NEW == ettr.apply(BASE).
  D  delta: the BASE and NEW images differ only inside the layer's edits; no two edits of NEW overlap.
  C  code: .et in NEW is et.s.in as assembled; the class-2 jump table sends action 6 to et_case and actions 3 - 5 to
     the custom mode handler; et_case returns through the dispatcher's frame (`ret [d2,d3,a2,a3],60`); every call
     in .et goes to et_case's helpers or ettr.
  L  labels: the label tables are moved as patches/btn_labels builds them (the stock entries, then spare ones; every
     record points at them); code 3473 has one entry in each, kind 5, pointing at the layer's texts; the lists of
     the settings in NEW's `buttons` end with 3473, Off; no other setting's list has 3473.
  A  arithmetic: a model of ettr's rounding gives, for every EV step and target -2000..2000, an entry of setting 2's
     stock list for that step, not above the target unless clamped at -1280.
"""
import importlib.util, json, struct, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent


def _load(name, path):
    s = importlib.util.spec_from_file_location(name, path); m = importlib.util.module_from_spec(s); sys.modules[name] = m; s.loader.exec_module(m); return m


L = _load('ep7_ettr_build_v', HERE / 'build.py')
CM, ST, BASE, u = L.CM, L.ST, L.BASE, L.u


def fail(msg):
    raise SystemExit('FAILED ' + msg)


def model(target, step):
    """ettr from the target compensation on: n steps a stop, k = floor(target x n / 256), k x 256 / n truncated, clamped."""
    n = 256 // step
    k = (target * n) >> 8
    q = abs(k * 256) // n
    v = q if k >= 0 else -q
    return max(-1280, min(1280, v))


def main(base_p, new_p):
    stock = L.STOCK.read_bytes()
    base, new = json.loads(Path(base_p).read_text()), json.loads(Path(new_p).read_text())
    if L.apply(base) != new:
        fail('R: NEW is not ettr.apply(BASE)')
    print('R ok')
    bi, ni = ST.img_of(base, stock), ST.img_of(new, stock)
    own = [(int(e['addr'], 16), len(e['new']) // 2) for e in new['edits'] if e['kind'] == '0x100' and e['addr'].startswith('0x') and 'ettr' in e['why']]
    diff = [i + BASE for i in range(len(bi)) if bi[i] != ni[i]]
    if not diff or any(not any(a <= d < a + n for a, n in own) for d in diff):
        fail('D: a change outside the layer\'s edits')
    spans = sorted((int(e['addr'], 16), int(e['addr'], 16) + len(e['new']) // 2) for e in new['edits'] if e['kind'] == '0x100' and e['addr'].startswith('0x'))
    if any(b0 < a1 for (a0, a1), (b0, b1) in zip(spans, spans[1:])):
        fail('D: edits overlap')
    print(f'D ok ({len(diff)} bytes in {len(own)} edits)')
    code, sy = L.build_code()
    if ni[L.ET[0] - BASE:L.ET[0] - BASE + len(code)] != code:
        fail('C: .et is not et.s.in')
    if [u('<I', ni, L.JUMP + 4 * j)[0] for j in range(2, 6)] != [L.MYSET] * 3 + [sy['et_case']]:
        fail('C: the class-2 jump table')
    _, _, lst = ST.assemble((HERE / 'et.s.in').read_text().replace('{clip}', '0').replace('{margin}', '0')
                            .replace('{mask}', '0').replace('{zones}', '0').replace('{tv}', '0').replace('{av}', '0').replace('{sv}', '0'),
                            L.SYMS, {'.et': L.ET})
    body = lst.split('<et_text>')[0]
    calls = {l.split('<')[1].split('>')[0] for l in body.splitlines() if '\tcall\t' in l}
    if calls != {'ep7_cd423b', 'ettr', 'ep7_sid_get', 'ep7_sid_set'} or 'ret\t[d2,d3,a2,a3],60' not in body or 'ret\t[d2,d3,a2,a3],16' not in body:
        fail(f'C: calls / returns not as designed: {calls}')
    print('C ok')
    bad = L.BL.verify(bi, ni)
    if bad:
        fail(f'L: {bad}')
    for k, tab in enumerate(L.BL.tables()):
        hits = [tab[0] + 12 * j for j in range(tab[1]) if u('<I', ni, tab[0] + 12 * j)[0] == L.CODE]
        if len(hits) != 1:
            fail(f'L: table {tab[0]:#x}: {len(hits)} entries of {L.CODE}')
        _, kind, _, text = u('<IHHI', ni, hits[0])
        if kind != 5 or text != (sy['et_help'] if k == 1 else sy['et_text']):
            fail(f'L: table {tab[0]:#x}: entry not as designed')
    for sid in new['ettr']['buttons']:
        a, lst_a, codes = CM.valid(ni, sid)
        if codes[-2:] != (L.CODE, CM.OFF) or codes.count(L.CODE) != 1:
            fail(f'L: setting {sid}: {codes}')
    if set(CM.BUTTONS) - set(new['ettr']['buttons']) or L.CODE in L.BL.used_codes(bi, CM.VALID):
        fail('L: the settings with the code')
    print('L ok')
    for step, la in L.EC_LISTS.items():
        rec = next(CM.VALID[0] + 20 * j for j in range(CM.VALID[1]) if u('<HH', stock, CM.VALID[0] + 20 * j) == (2, step))
        vals = set(u(f'<{u("<H", stock, rec + 12)[0] // 2}h', stock, la))
        for t in range(-2000, 2001):
            v = model(t, step)
            if v not in vals or (v > t and v != -1280):
                fail(f'A: step {step}, target {t} -> {v}')
    print('A ok')
    print('ALL PASS')


if __name__ == '__main__':
    main(*sys.argv[1:3])
