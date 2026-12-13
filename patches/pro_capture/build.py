#!/usr/bin/env python3
"""Pro Capture: the drive rows Pro Capture H and Pro Capture L. Offline. docs/PRO_CAPTURE.md.

The firmware carries the E-M5 III's Pro Capture: in a drive whose row sets sid 1158 the capture sequence takes
frames from the half-press on (JudgeSeqAtt's "Zero Lag", startZeroLagBuffering), the take module keeps the last
pre-shutter frames (sids 1165 / 1166) and the full press (take command 20) saves them and goes on to the frame
limit (1161-1164). The drive setting's rules map the values 38 (H) and 39 (L) and the control panel's lists have
their entries; only the rows are missing. The take module has the handler of command 20 in its Stl and Cont states
(L); the HsCont states (H) have none.

Edits (after high_res, which leaves the two rows' place free):
  rows    the rows of 38 and 39 after the row of 35: the silent sequential H / L rows with column 9 (sid 1158) = 1;
          the High Res row follows as the last row (a state no row matches reads as the last row); both descriptors
          count two rows more
  rules   value 38 back in the rule maps, whose entry of 38 high_res gave to 36: in each map the last entry that
          maps a value to itself, and is not the only one with that target, becomes the stock entry of 38 (a
          value without an entry maps to itself, 0x602b2d60; a value can be chosen while an entry has it as its
          target, 0x602b2d29; a map whose targets are all the same locks the setting, 0x602b2da2)
  show    the drive list's table of {value, sid that enables, sid that shows} (two copies): the entries of 38 and
          39 without the third sid, as the entry of value 0 has it (the stored flags, sids 1195 / 1199, are 0)
  code    .pcv pc_ev (pc.s.in): the take task's command search -> `jmp pc_ev`, which gives command 20 the Stl /
          Cont states' handler in a zero-time burst of the HsCont states

  python3 -I patches/pro_capture/build.py BASE.json --out NEW.json
  python3 -I patches/pro_capture/verify.py BASE.json NEW.json
"""
import argparse, copy, importlib.util, json, struct, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
SRC = 'patches/pro_capture'
H, L, HRV = 38, 39, 36
COLS, COL, SID = 0x60430426, 9, 1158                # the drive setting's column sids (u16); column 9 is sid 1158
SHOW = ((0x61153648, 'the drive list (read at 0x60de509c)'), (0x60242ed8, 'its copy in the .data image'))
SHOW_N = 20                                         # {u32 value, u32 sid that enables, u32 sid that shows}
SHOW_SIDS = {H: 1195, L: 1199}
PCV = (0x601e3ae4, 0x601e3b33)                      # .pcv: halation h2's .hlc (one halation edit), no longer run since h6
EVSITE, EVOLD = 0x60289a4d, bytes.fromhex('f198c906f1daca14')   # the command search (the state's table at +12):
                                                    # cmp a2,d0; bne EVNEXT; mov a2,d2; bra EVDONE
EVNEXT, EVDONE = 0x60289a55, 0x60289a67             # the search's compare with the command; its exit (d2 the result)
TRIG, TRIG_OLD = 0x602a33ce, bytes.fromhex('8002fc8214e02362')   # the Stl / Cont handler of command 20 after its
                                                    # `add -4,sp`: mov 2,d0; movbu d0,(ZMODE); call ..; ret [],4
ZMODE, CMODE = 0x6223e014, 0x6223dabc               # zero-time mode (1 buffering, 2 triggered); continue mode (3 silent high-speed)


def _load(name, path):
    s = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(s); sys.modules[name] = m; s.loader.exec_module(m)
    return m


FR = _load('ep7_fr_build_pro_capture', ROOT / 'patches/focus_ring/build.py')
HR = _load('ep7_hr_build_pro_capture', ROOT / 'patches/high_res/build.py')
BASE = FR.BASE
(D1, _, R1, V1, N1), (D0, _, R0, V0, N0) = HR.DRV


def rows_of(im, var):
    """[(value, row of 16 u32)] of the drive descriptor `var` (1 or 0) in the image."""
    d = D1 if var else D0
    _, _, r, v, nb, rb = struct.unpack_from('<HHIIHH', im, d - BASE)
    return [(struct.unpack_from('<I', im, v + 4 * k - BASE)[0], struct.unpack_from('<16I', im, r + rb * k - BASE)) for k in range(nb // rb)]


def maps_of(im):
    """{map address: [(value, target)] * 19} of the drive rules."""
    out = {}
    for i in range(HR.DRV_NRULES):
        m, n = struct.unpack_from('<II', im, HR.DRV_RULES + 16 * i + 8 - BASE)
        out[m] = [struct.unpack_from('<Hh', im, m + 4 * k - BASE) for k in range(n)]
    return out


def build_code():
    src = (HERE / 'pc.s.in').read_text().replace('{zmode}', hex(ZMODE)).replace('{cmode}', hex(CMODE)).replace('{evsite}', hex(EVSITE))
    out, sy, _ = HR.ST.assemble(src, dict(ep7_evnext=EVNEXT, ep7_evdone=EVDONE, ep7_trig=TRIG), {'.pcv': PCV})
    if len(out['.pcv']) > PCV[1] - PCV[0]:
        raise SystemExit(f'.pcv is full ({len(out[".pcv"])} B)')
    return out['.pcv'], sy


def apply(spec):
    stock = FR.STOCK.read_bytes()
    spec = copy.deepcopy(spec)
    if 'pro_capture' in spec:
        raise SystemExit('pro_capture is in the spec already')
    if 'high_res' not in spec or 'halation_h6' not in spec:
        raise SystemExit('needs high_res (the drive tables as it leaves them) and halation h6 (h2 code no longer run)')
    im = FR.ST.img_of(spec, stock)
    rows = dict(rows_of(im, 1))
    hr = struct.pack('<16I', *HR.DRV_ROW)
    row = {v: rows[b][:COL] + (1,) + rows[b][COL + 1:] for v, b in ((H, 31), (L, 32))}
    if struct.unpack_from('<H', stock, COLS + 2 * COL - BASE)[0] != SID or [v for v, _ in rows_of(im, 1)][-2:] != [35, HRV] \
            or H in rows or L in rows or any(r[COL] for r in rows.values()) or HR.PLH[0] != R0 + 192 \
            or im[R0 + 64 - BASE:R0 + 192 - BASE] != stock[R0 + 64 - BASE:R0 + 192 - BASE]:
        raise SystemExit('drive tables: not as high_res leaves them')

    def edit(addr, n):
        e = [x for x in spec['edits'] if x['addr'] == hex(addr) and len(x['new']) == 2 * n and x.get('source') == HR.SRC]
        if len(e) != 1:
            raise SystemExit(f'high_res edit at {addr:#x} not found')
        return e[0]

    def amend(e, new, why):
        a = int(e['addr'], 16)
        e.update(new=new.hex(), expect=stock[a - BASE:a - BASE + len(new)].hex())
        e['why'] += f' [pro_capture: {why}]'

    def add(a, new, why):
        spec['edits'].append(dict(kind='0x100', addr=hex(a), expect=stock[a - BASE:a - BASE + len(new)].hex(), new=new.hex(), source=SRC, why=f'pro_capture: {why}'))

    amend(edit(R0, 64), struct.pack('<16I', *row[H]) + struct.pack('<16I', *row[L]) + hr,
          'the rows of 38 and 39 (silent sequential H / L with sid 1158 = 1), then the High Res row, last')
    amend(edit(V0, 4), struct.pack('<3I', H, L, HRV), 'values 38, 39, 36')
    amend(edit(D1 + 12, 2), struct.pack('<H', 64 * (N1 + 3)), f'{N1 + 3} rows')
    amend(edit(D0 + 4, 10), struct.pack('<IIH', R1 + 64, V1 + 4, 64 * (N0 + 3)), f'{N0 + 3} rows')

    smap, done = maps_of(stock), {}
    for m, ent in sorted(maps_of(im).items()):
        t = dict(smap[m])[H]
        if H in dict(ent) or HRV not in dict(ent) or len(ent) != 19:
            raise SystemExit(f'drive rule map {m:#x}: not as high_res leaves it')
        tg = [x for _, x in ent]
        k = next((k for k, (v, x) in reversed(list(enumerate(ent))) if v == x and v != HRV and (tg.count(v) > 1 or len(set(tg + [t])) == 1)), None)
        if k is None:
            raise SystemExit(f'drive rule map {m:#x}: no entry to give up')
        add(m + 4 * k, struct.pack('<Hh', H, t), f'drive rule map {m:#x}: the entry of {ent[k][0]} (itself) becomes 38 -> {t}')
        done[hex(m)] = [ent[k][0], t]
    for tab, what in SHOW:
        ent = [struct.unpack_from('<3I', im, tab + 12 * k - BASE) for k in range(SHOW_N)]
        for v, s in SHOW_SIDS.items():
            if ent.count((v, 0, s)) != 1 or (0, 0, 0) not in ent:
                raise SystemExit(f'show table {tab:#x}: {ent}')
            add(tab + 12 * ent.index((v, 0, s)) + 8, bytes(4), f'{what} {tab:#x}: value {v} is shown without sid {s}')

    code, sy = build_code()
    own = [e for e in spec['edits'] if e['addr'] == hex(PCV[0]) and len(e['new']) == 2 * (PCV[1] - PCV[0]) and e.get('source') == 'patches/halation']
    if len(own) != 1 or own[0]['why'].count('[') or not any(p == PCV[0] and q == PCV[1] for p, q in HR.H2_DEAD) or sy['pc_ev'] != PCV[0]:
        raise SystemExit('.pcv: not halation h2\'s .hlc as halation left it')
    if im[EVSITE - BASE:EVSITE - BASE + 8] != EVOLD or stock[EVSITE - BASE:EVSITE - BASE + 8] != EVOLD or im[TRIG - BASE:TRIG - BASE + 8] != TRIG_OLD:
        raise SystemExit('the command search or the handler of command 20: not as studied')
    b = bytearray.fromhex(own[0]['new']); b[:len(code)] = code
    own[0]['new'] = b.hex()
    own[0]['why'] += f' [pro_capture: .pcv {PCV[0]:#x} ({len(code)} B): pc_ev]'
    add(EVSITE, b'\xdc' + struct.pack('<i', sy['pc_ev'] - EVSITE) + b'\xcb' * 3, f'take task command search {EVSITE:#x} (the table\'s end test) -> jmp pc_ev, 3 nop '
        '(command 20 in a zero-time burst of the HsCont states: the Stl / Cont handler)')
    spec['pro_capture'] = dict(built_by=SRC, rows={H: list(row[H]), L: list(row[L])}, at=hex(R0), maps=done, pcv=[hex(PCV[0]), len(code)], pc_ev=hex(sy['pc_ev']))
    return spec


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('spec', type=Path)
    ap.add_argument('--out', type=Path, required=True)
    a = ap.parse_args()
    spec = apply(json.loads(a.spec.read_text()))
    a.out.parent.mkdir(parents=True, exist_ok=True)
    a.out.write_text(json.dumps(spec, indent=1))
    print(json.dumps(dict(spec['pro_capture'], maps=len(spec['pro_capture']['maps']))))
