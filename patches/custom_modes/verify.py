#!/usr/bin/env python3
"""custom_modes checks (static, offline). docs/CUSTOM_MODES.md.

  python3 -I patches/custom_modes/verify.py BASE.json NEW.json

  R  reproducible: NEW == custom_modes.apply(BASE).
  D  delta: the BASE and NEW images differ inside the layer's edits and the edits it amends; no two edits of NEW
     overlap.
  P  Shooting Menu 1's Reset row opens screen (14, 2) in both lists; that page's Reset row opens the dialog the menu's
     row opens in BASE; its Assign and Recall rows open their pages, whose three rows open their confirm screens.
  B  button functions: each code has its action in the function table and one entry in the picker's label table,
     its help table (kind 4 with its string) and both value label tables (kind 5 with the text C1 - C3); the donors have none; each button
     setting's list is BASE's with the three codes before Off, inside its room, and its record counts them.
"""
import importlib.util, json, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent


def _load(name, path):
    s = importlib.util.spec_from_file_location(name, path); m = importlib.util.module_from_spec(s); s.loader.exec_module(m); return m


L = _load('ep7_custom_modes_build_v', HERE / 'build.py')
ST, BASE, u = L.ST, L.BASE, L.u


def fail(msg):
    raise SystemExit('FAILED ' + msg)


def main():
    if len(sys.argv) != 3:
        raise SystemExit(__doc__)
    base, new = (json.loads(Path(p).read_text()) for p in sys.argv[1:])
    stock = L.STOCK.read_bytes()
    if json.dumps(L.apply(base), sort_keys=True) != json.dumps(new, sort_keys=True):
        fail('R: NEW is not custom_modes.apply(BASE)')
    print('R ok')
    ib, im = ST.img_of(base, stock), ST.img_of(new, stock)
    span = lambda x: (int(x['addr'], 16), int(x['addr'], 16) + len(x['new']) // 2)
    own = [span(x) for x in new['edits'] if x['kind'] == '0x100' and (x.get('source') == L.SRC or '[custom_modes' in x['why'])]
    diff = [i + BASE for i in range(len(im)) if im[i] != ib[i]]
    if any(not any(a <= x < e for a, e in own) for x in diff):
        fail('D: bytes outside the layer\'s edits')
    spans = sorted(span(x) for x in new['edits'] if x['kind'] == '0x100' and not x['addr'].startswith('off:'))
    if any(a[1] > b[0] for a, b in zip(spans, spans[1:])):
        fail('D: edits overlap')
    print(f'D ok ({len(diff)} bytes in {len(own)} edits)')
    tgt = lambda b, kind, row: [u('<II', b, a + 12) for a in L.transitions(b, kind, row)]
    if tgt(im, L.MENU, L.RESET) != [(14, L.PAGE[0])] * 2 or tgt(im, L.PAGE[1], L.RESET) != tgt(ib, L.MENU, L.RESET):
        fail('P: the Reset rows')
    for row, key, kind, confirm in L.SUB:
        if tgt(im, L.PAGE[1], row) != [(14, key)] * 2 or any(tgt(im, kind, s) != [(8, c)] * 2 for s, c in zip(L.SLOTS, confirm)):
            fail(f'P: row {row}')
    print('P ok')
    funcs = dict(u('<II', im, L.FUNCS[0] + 12 * j) for j in range(L.FUNCS[1]))
    for (code, action, label, donor), (text, t) in zip(L.CODES, L.SHORT):
        if funcs.get(code) != action:
            fail(f'B: code {code}')
        for tab, s in ((L.PICKER, label), (L.HELPS, L.HELP)):
            if u('<IHH', im, L.entry(im, tab, code)) != (code, 4, s) or any(u('<I', im, tab[0] + 12 * j)[0] == donor for j in range(tab[1])):
                fail(f'B: table {tab[0]:#x}, code {code}')
        for tab in L.VALUES:
            if u('<IHHI', im, L.entry(im, tab, code)) != (code, 5, label, text) or im[text - L.BASE:text - L.BASE + 3] != t + b'\0' \
                    or any(u('<I', im, tab[0] + 12 * j)[0] == donor for j in range(tab[1])):
                fail(f'B: table {tab[0]:#x}, code {code}')
    sids = new['custom_modes']['buttons']
    if sids[:3] != list(L.BUTTONS) or (L.LFN in sids) != ('lens_fn' in base):
        fail(f'B: settings {sids}')
    for sid in sids:
        a, lst, codes = L.valid(im, sid)
        old = L.valid(ib, sid)[2]
        if codes != old[:-1] + tuple(c[0] for c in L.CODES) + (L.OFF,) or len(codes) > (L.LFN_ROOM if sid == L.LFN else L.SHARED_ROOM):
            fail(f'B: codes of setting {sid}')
    print('B ok')
    print('static checks passed')


if __name__ == '__main__':
    main()
