#!/usr/bin/env python3
"""drive_menu checks (static, offline). docs/DRIVE_MENU.md.

  python3 -I patches/drive_menu/verify.py BASE.json NEW.json

BASE = the spec the layer went on (with menu_a2), NEW = the built spec.
  R  reproducible: NEW == drive_menu.apply(BASE).
  D  delta: the BASE and NEW images differ inside the layer's edits and the two menu_a2 edits it amends; no two edits
     of NEW overlap.
  P  the page: column mode 108 and list A of 2CNL kind 35 have the 14 rows; its list B has one transition of each
     limiter to its editor screen; the other five 2CNL kinds have no list B; the screen has item key 26, whose
     entry in both menu trees has the 14 records and the title of key 22; each Max fps record has its mode's name.
  C  the value drawer: the table of drawers has 0x60e8a975 for keys 26 and 27; the two code edits are the layer's
     bytes, the first one's branch ends at H's block and the second one's at the plain value; rows 1165 / 1161
     have bit 1 clear and 1166 / 1163 set; rows 1165 and 1166 have an entry of key 26 in both trees' tables.
  O  the row that opens it: page A2's row list ends with it; its record in both menu trees has label and help of
     kind 5 whose texts lie in the two former list Bs; one transition in each of page A's lists to the screen.
  S  the settings: Max fps of Pro Capture L / H, Sequential H and silent L has the layer's values, each with a
     label text of its number, in its value and popup lists in both trees and in its validator list; the limiter screens (8, 444) / (8, 445) have the actuator they had and the
     viewer of screens (8, 48) / (8, 49).
"""
import importlib.util, json, struct, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent


def _load(name, path):
    s = importlib.util.spec_from_file_location(name, path); m = importlib.util.module_from_spec(s); sys.modules[name] = m; s.loader.exec_module(m); return m


L = _load('ep7_drive_menu_build_v', HERE / 'build.py')
A2, ST, BASE, u = L.A2, L.ST, L.BASE, L.u
DRAWERS = (0x611c3ec4, 8)                          # {u32 item key, u32 value drawer, u32 0}, 12 B
H_BLOCK, PLAIN = 0x60e8aa1d, 0x60e8aba0            # the drawer's block that writes H's numbers; its plain value draw


def fail(msg):
    raise SystemExit('FAILED ' + msg)


def main():
    if len(sys.argv) != 3:
        raise SystemExit(__doc__)
    base, new = (json.loads(Path(p).read_text()) for p in sys.argv[1:])
    stock = L.STOCK.read_bytes()
    if json.dumps(L.apply(base), sort_keys=True) != json.dumps(new, sort_keys=True):
        fail('R: NEW is not drive_menu.apply(BASE)')
    print('R ok')
    ib, im = ST.img_of(base, stock), ST.img_of(new, stock)
    span = lambda x: (int(x['addr'], 16), int(x['addr'], 16) + len(x['new']) // 2)
    own = [span(x) for x in new['edits'] if x['kind'] == '0x100' and (x.get('source') == L.SRC or '[drive_menu' in x['why'])]
    diff = [i + BASE for i in range(len(im)) if im[i] != ib[i]]
    if any(not any(a <= x < e for a, e in own) for x in diff):
        fail('D: bytes outside the layer\'s edits')
    spans = sorted(span(x) for x in new['edits'] if x['kind'] == '0x100' and not x['addr'].startswith('off:'))
    if any(a[1] > b[0] for a, b in zip(spans, spans[1:])):
        fail('D: edits overlap')
    print(f'D ok ({len(diff)} bytes in {sum(1 for x in new["edits"] if x.get("source") == L.SRC)} edits)')

    k = len(L.ROWS)
    pa, pr = L.page(im, L.SCREEN)
    mode = next(L.MODES[0] + 12 * j for j in range(L.MODES[1]) if u('<I', im, L.MODES[0] + 12 * j)[0] == L.MODE)
    _, lst, n = u('<IIH', im, mode)
    if n != k or u(f'<{k}H', im, lst) != L.ROWS or pr[4] != k or tuple(u('<3I', im, pr[3] + 12 * j)[1] for j in range(k)) != L.RECORDS:
        fail('P: rows')
    editors = {u('<I', im, L.EDITORS[0] + 24 * j)[0] for j in range(L.EDITORS[1])}
    tr = [u('<IHHIII', im, pr[5] + 24 * j) for j in range(pr[6])]
    limiters = tuple(r for r in L.ROWS if r not in L.NAMES and r not in (1165, 1166))
    if pr[5:7] != L.LIST_B or sorted(t[1] for t in tr) != sorted(limiters) or any(t[0] != 2 or t[4] != 8 or t[5] not in editors for t in tr) \
            or len({t[5] for t in tr}) != len(tr) or any(L.page(im, kind)[1][5:7] != (0, 0) for kind in L.OTHERS):
        fail('P: list B')
    sc = next(u('<6I', im, L.SCREENS[0] + 24 * j) for j in range(L.SCREENS[1]) if u('<I', im, L.SCREENS[0] + 24 * j)[0] == L.SCREEN)
    if sc[1:] != (21, L.SCREEN, 0x31, L.KEY, 0):
        fail('P: screen')
    for tab, cnt in L.ITEMS:
        e = {u('<I', im, tab + 24 * j)[0]: u('<6I', im, tab + 24 * j) for j in range(cnt)}
        recs = e[L.KEY][1]
        if e[L.KEY][2:] != (k, 0) + e[L.FIRST][4:] or recs != e[L.FIRST][1] or tuple(u('<I', im, recs + 36 * j)[0] for j in range(k)) != L.RECORDS:
            fail(f'P: item table {tab:#x}')
        for j, row in enumerate(L.RECORDS):
            if u('<HH', im, recs + 36 * j + 4) != (4, L.NAMES.get(row, u('<H', ib, recs + 36 * j + 6)[0])):
                fail(f'P: label of row {row}')
    print('P ok')

    dr = {u('<I', im, DRAWERS[0] + 12 * j)[0]: u('<I', im, DRAWERS[0] + 12 * j + 4)[0] for j in range(DRAWERS[1])}
    (a1, _, n1), (a2, _, n2) = L.CODE
    c1, c2 = (im[a - BASE:a - BASE + len(nw) // 2] for a, _, nw in L.CODE)
    if dr.get(26) != L.NUMBERS[0] or dr.get(27) != L.NUMBERS[0] or c1.hex() != n1 or c2.hex() != n2:
        fail('C: drawer')
    if c1[:6] != bytes.fromhex('f8bc16f8ec02') or c1[6] != 0xc9 or a1 + 6 + c1[7] != H_BLOCK or set(c1[8:]) != {0xcb} \
            or c2[0] != 0xca or a2 + c2[1] != PLAIN or c2[2] != 0xcb:
        fail('C: code')
    if any(r & 2 for r in (1165, 1161)) or not all(r & 2 for r in (1166, 1163)):
        fail('C: rows')
    for row in (1165, 1166):
        if bytes(im).count(struct.pack('<HHI', L.KEY, row, row)) != 2:
            fail(f'C: row key entry of {row}')
    print('C ok')

    z, n, lst = u('<HHI', im, A2.ROW_REC)
    rows = u(f'<{n}H', im, lst - A2.DATA_DELTA)
    if rows[-1] != L.ROW or rows[:-1] != tuple(base['menu_a2']['rows']):
        fail(f'O: rows {rows}')
    (help_at, hc, htext), (label_at, lc, ltext) = L.OLD_B
    for at, c, text in L.OLD_B:
        if im[at - BASE:at - BASE + 24 * c] != text.ljust(24 * c, b'\0') or not text.endswith(b'\0'):
            fail(f'O: text at {at:#x}')
    for recs in L.RECS:
        r = [recs + 36 * j for j in range(20) if u('<H', im, recs + 36 * j)[0] == L.ROW]
        if len(r) != 1 or any(u('<H', im, recs + 36 * j)[0] == L.DONOR for j in range(20)):
            fail('O: record')
        _, nv, nv2, z, lk, _, lp, hk, hs, hp = u('<4HHHIHHI', im, r[0])
        if (nv, nv2, z, lk, lp, hk, hs, hp) != (0, 0, 0, 5, label_at, 5, 1123, help_at):
            fail('O: label or help')
    for lst, n in L.lists(im):
        if u('<IHHIII', im, L.find(im, lst, n, L.ROW)) != (1, L.ROW, 0, 0, 14, L.SCREEN):
            fail('O: transition')
    print('O ok')

    for (sid, vals), (_, idx, _) in zip(L.FPS, L.FPS_VALID):
        trees = L.fps_lists(im, sid, L.NAMES[sid])
        for t in trees:
            for lst, n in t:
                e = [u('<IHHI', im, lst + 12 * j) for j in range(n)]
                text = lambda x: bytes(im[x[3] - BASE:x[3] - BASE + 4]).split(b'\0')[0]
                if tuple(x[0] for x in e) != vals or any(x[1] != 1 or float(text(x)) * 10 != x[0] for x in e):
                    fail(f'S: list {lst:#x} of row {sid}')
        rsid, _, lst, _, nb, size = u('<HHIIHH', im, L.VALID + 20 * idx)
        if len(trees) != 2 or rsid != sid or u(f'<{nb // size}H', im, lst) != vals:
            fail(f'S: validator of setting {sid}')
    scr8 = {u('<I', im, L.EDITORS[0] + 24 * j)[0]: u('<6I', im, L.EDITORS[0] + 24 * j) for j in range(L.EDITORS[1])}
    for key, old, like in L.EDITOR:
        if scr8[key][1:3] != old[:2] or scr8[key][3:5] != scr8[like][3:5]:
            fail(f'S: screen (8, {key})')
    print('S ok')
    print('static checks passed')


if __name__ == '__main__':
    main()
