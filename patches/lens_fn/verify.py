#!/usr/bin/env python3
"""Checks for lens_fn. Offline.

  python3 -I patches/lens_fn/verify.py BASE.json NEW.json

  D  only lens_fn's edits differ from BASE; every edit's expect equals stock; no two edits overlap
  R  in the patched image: record {42, list, n} -> BASE's rows + 56, list 4-aligned in the sec-6 tail; both item
     records of sid 56 have kind 5 and the text "Lens Fn"; no stock word points into the bytes used
  T  sid 56's validator list is AF Stop + BASE's Fn / REC list, within its room; every code has a label (shared
     list) and an action (function table)
"""
import importlib.util, json, struct, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
s = importlib.util.spec_from_file_location('lens_fn_build', ROOT / 'patches/lens_fn/build.py')
LF = importlib.util.module_from_spec(s); s.loader.exec_module(LF)
B = LF.BASE


def main():
    base, new = (json.loads(Path(p).read_text()) for p in sys.argv[1:3])
    stock = LF.STOCK.read_bytes()
    key = lambda e: json.dumps(e, sort_keys=True)
    diff = [e for e in new['edits'] if key(e) not in {key(x) for x in base['edits']}]
    gone = [e for e in base['edits'] if key(e) not in {key(x) for x in new['edits']}]
    assert all(e['source'] == LF.SRC for e in diff) and len(diff) == 11, 'D: edits other than lens_fn differ'
    assert [e['addr'] for e in gone] == [hex(LF.REC + 4)], 'D: a base edit other than the row record is gone'
    im = bytearray(stock)
    iv = []
    for e in new['edits']:
        if e['addr'].startswith('off:'):
            continue
        a, nw = int(e['addr'], 16), bytes.fromhex(e['new'])
        if e in diff:
            assert stock[a - B:a - B + len(nw)].hex() == e['expect'], f'D: expect at {a:#x}'
        im[a - B:a - B + len(nw)] = nw; iv.append((a, a + len(nw)))
    iv.sort()
    assert all(q[0] >= p[1] for p, q in zip(iv, iv[1:])), 'D: edits overlap'
    rd = lambda a, n: bytes(im[a - B:a - B + n])
    m, p, n = struct.unpack('<IIH', rd(LF.REC, 10))
    rows = list(struct.unpack('<%dH' % n, rd(p, 2 * n)))
    assert m == 42 and p == LF.AT and p % 4 == 0 and rows == base['btn_arrows']['rows'] + [LF.SID], f'R: rows {rows}'
    assert LF.FREE[0] <= p and p + 2 * n <= LF.TEXT_AT and LF.TEXT_AT + len(LF.TEXT) <= LF.FREE[1], 'R: placement'
    for t in LF.TITLES:
        i, k, _, tx = struct.unpack('<IHHI', rd(t, 12))
        assert (i, k, tx) == (LF.SID, 5, LF.TEXT_AT) and rd(tx, len(LF.TEXT)) == LF.TEXT, f'R: title {t:#x}'
    k, _, tx = struct.unpack('<HHI', rd(LF.PICKER_TITLE, 8))
    assert (k, tx) == (5, LF.TEXT_AT), 'R: picker title'
    words = {struct.unpack_from('<I', stock, i)[0] for i in range(0, len(stock) - 3)}
    assert not [a for a in range(LF.FREE[0], LF.FREE[1]) if a in words], 'R: a stock word points into the tail'
    i, p, _, n = struct.unpack('<IIIH', rd(LF.VAL, 14))
    codes = list(struct.unpack('<%dH' % (n // 2), rd(p, n)))
    assert (i, p) == (0x800000 | LF.SID, LF.CODES) and n <= LF.ROOM and codes == [LF.AF_STOP] + base['buttons']['full'], 'T: list'
    tab = LF.table(stock, codes)
    assert all(a is not None and l is not None and (a or c == 3200) for c, (a, l) in tab.items()), 'T'
    print(f'lens_fn OK: rows {rows}, title "{LF.TEXT[:-1].decode()}", {len(tab)} codes')


if __name__ == '__main__':
    main()
