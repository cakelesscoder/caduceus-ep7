#!/usr/bin/env python3
"""Checks for af_limiter. Offline.

  python3 -I patches/af_limiter/verify.py BASE.json NEW.json

  D  against BASE: one new edit (2 B in the .data image, expect = stock), the row record's count and lens_fn's list
     and its size; every edit's expect equals stock; no two edits overlap
  R  in the patched image: the page's rows are BASE's rows + 1149, inside the stock list's 16 slots; the row's stock records exist
     (list A entry, value-column type 1, row record in both menu trees with two values)
  B  sid 56's validator list is BASE's with 1149 after AF Stop, within its room; 1149 has a label and action 38
  E  the range editor's columns (choice modes 183 / 184): the transition-table word of their rows is 0, the rest of the rows stock
"""
import importlib.util, json, struct, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
s = importlib.util.spec_from_file_location('af_limiter_build', ROOT / 'patches/af_limiter/build.py')
AL = importlib.util.module_from_spec(s); s.loader.exec_module(AL)
FR, B = AL.FR, AL.BASE


def main():
    base, new = (json.loads(Path(p).read_text()) for p in sys.argv[1:3])
    stock = FR.STOCK.read_bytes()
    key = lambda e: json.dumps({k: e[k] for k in ('addr', 'new')}, sort_keys=True)
    old = {key(e) for e in base['edits']}
    diff = [e for e in new['edits'] if key(e) not in old]
    words = new['af_limiter']['editor_words']
    assert sorted(e['addr'] for e in diff) == sorted([new['af_limiter']['at'], hex(AL.ROWS), hex(AL.LF.CODES), hex(AL.LF.VAL + 12)] + words) \
        and len(new['edits']) == len(base['edits']) + 1 + len(words), 'D: edits'
    a = int(new['af_limiter']['at'], 16)
    e = [x for x in diff if x['addr'] == hex(a)][0]
    assert e['expect'] == stock[a - B:a + 2 - B].hex() and e['source'] == AL.SRC, 'D: expect'
    for x in new['edits']:
        if not x['addr'].startswith('off:') and x.get('source') == AL.LF.SRC:
            xa = int(x['addr'], 16)
            assert x['expect'] == stock[xa - B:xa - B + len(x['new']) // 2].hex(), f'D: expect at {xa:#x}'
    iv = sorted((int(x['addr'], 16), int(x['addr'], 16) + len(x['new']) // 2) for x in new['edits'] if not x['addr'].startswith('off:'))
    assert all(q[0] >= p[1] for p, q in zip(iv, iv[1:])), 'D: edits overlap'
    im0, im = FR.ST.img_of(base, stock), FR.ST.img_of(new, stock)
    rows = FR.rows_of(im)
    lst = struct.unpack_from('<I', im, AL.ROWS + 4 - B)[0]
    assert rows == FR.rows_of(im0) + [AL.SID] and lst == AL.LIST and len(rows) <= min(7, AL.SLOTS), f'R: rows {rows}'
    assert FR.has(im, *FR.LIST_A, 12, '<3I', (0, AL.SID, 0)) and FR.has(im, *FR.COLTYPES, 4, '<HH', (AL.SID, 1)), 'R: records'
    for r, n in FR.RECORDS:
        assert (AL.SID, 2) in [struct.unpack_from('<HH', im, r + 36 * j - B) for j in range(n)], f'R: row record {r:#x}'
    i, p, _, n = struct.unpack_from('<IIIH', im, AL.LF.VAL - B)
    codes = list(struct.unpack_from('<%dH' % (n // 2), im, p - B))
    old = base['lens_fn']['codes']
    assert p == AL.LF.CODES and n <= AL.LF.ROOM and codes == old[:1] + [AL.SID] + old[1:], f'B: {codes}'
    assert AL.LF.table(stock, [AL.SID])[AL.SID][0] == 38 and AL.LF.table(stock, [AL.SID])[AL.SID][1], 'B: label / action'
    # E  the range editor's columns: the choice modes 183 / 184 have no transition table, and no row of the choice modes' table that
    #    the range editor can make names a table a word load cannot read
    for m in AL.EDITOR_MODES:
        row = next(AL.CHOICE + 16 * i for i in range(AL.CHOICE_N) if struct.unpack_from('<I', im, AL.CHOICE + 16 * i - B)[0] == m)
        mode, n, z, lst, tr = struct.unpack_from('<IHHII', im, row - B)
        assert tr == 0 and hex(row + 12) in words and (mode, n, z, lst) == struct.unpack_from('<IHHI', stock, row - B), f'E: choice mode {m}'
    print(f'af_limiter OK: {FR.PAGE} rows {rows}, L-Fn list {len(codes)} codes, range editor columns {list(AL.EDITOR_MODES)} without a transition table')


if __name__ == '__main__':
    main()
