#!/usr/bin/env python3
"""A lens's L-Fn button in Custom Menu > Button Function (data only). Offline. docs/LENS_BUTTONS.md.

The body gets the button: the lens code posts 0x02001516 / 0x02011516 for the lens status word's bit 29
(0x600f81d5), the application key is 0x02002202, SEND_KEY_LENS_FN2 ids 0x37 / 0x39 / 0x38 = keycode 0x1e (event table
0x60f3928c) = sid 56 (key table 0x60f389a8). The dispatcher 0x60cc872f runs sid 56's function code as any button's.
Sid 56 has its validator list (0x604cafd4, room for 29 codes), its item records and labels; only the Button Function
screen's row list leaves it out.

Edits (after btn_arrows):
  rows   Cursor_Move mode-42 list -> btn_arrows' rows + 56, at 0x61242fd0 (sec-6 tail before btn_arrows' list)
  title  sid 56 item records 0x611bf908 / 0x611cd074: kind 4 (another body's key icon) -> kind 5 text "Lens Fn"
         the same label in the list of the picker's titles (0x611d78ac): kind 5, the same text
  list   sid 56's validator list -> AF Stop + the Fn / REC buttons' list (omc_buttons 'full'), in its own room
The stored value of sid 56 is untouched.

  python3 -I patches/lens_fn/build.py BASE.json --out NEW.json
  python3 -I patches/lens_fn/verify.py BASE.json NEW.json
"""
import argparse, copy, json, struct
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
STOCK = ROOT / 'analysis/ep7_1100/00_0100_406a0020.decoded.bin'
BASE = 0x60020020
SRC = 'patches/lens_fn'
SID = 56
REC = 0x61150568                    # {u32 42, u32 list, u16 count}
AT = 0x61242fd0                     # row list (u16 x n)
TEXT_AT, TEXT = 0x61242fdc, b'Lens Fn\0'
FREE = (0x61242fcc, 0x61242fe8)     # sec-6 tail between the fw_version label and btn_arrows' list
TITLES = (0x611bf908, 0x611cd074)   # sid 56 item records (tree 1, tree 2): {u32 id, u16 kind, u16 str, u32 text}
PICKER_TITLE = 0x611d78ac           # the picker's title of the row: label {u16 kind, u16 str, u32 text}
VAL, CODES, ROOM = 0x604cdabc, 0x604cafd4, 58   # sid 56 validator record {id, list, 0, u16 bytes, ...}, its list
AF_STOP = 3209
FUNC_TAB, LABELS = 0x60f38af8, 0x611baf8c


def table(stock, codes):
    """code -> (action, label) for the codes, from the stock tables."""
    rd = lambda a, n: stock[a - BASE:a - BASE + n]
    fa, lab = {}, {}
    for i in range(54, -1, -1):
        c, a, _ = struct.unpack('<III', rd(FUNC_TAB + 12 * i, 12)); fa[c] = a
    for i in range(44):
        v, k, s, _ = struct.unpack('<IHHI', rd(LABELS + 12 * i, 12)); lab.setdefault(v, (k, s))
    return {c: (fa.get(c), lab.get(c)) for c in codes}


def apply(spec):
    stock = STOCK.read_bytes()
    rd = lambda a, n: stock[a - BASE:a - BASE + n]
    spec = copy.deepcopy(spec)
    if 'lens_fn' in spec:
        raise SystemExit('base already has lens_fn')
    ba = spec.get('btn_arrows')
    if not ba or ba.get('record') != hex(REC):
        raise SystemExit('base lacks btn_arrows')
    rows = list(ba['rows']) + [SID]
    hits = [e for e in spec['edits'] if e['addr'] == hex(REC + 4) and e.get('source') == 'patches/btn_arrows']
    if len(hits) != 1 or hits[0]['new'] != struct.pack('<IH', int(ba['list_at'], 16), len(ba['rows'])).hex():
        raise SystemExit('btn_arrows record edit not found')
    if set(rd(FREE[0], FREE[1] - FREE[0])) != {0xff}:
        raise SystemExit('sec-6 tail not FF')
    over = [e['addr'] for e in spec['edits'] if not e['addr'].startswith('off:')
            and int(e['addr'], 16) < FREE[1] and FREE[0] < int(e['addr'], 16) + len(e['new']) // 2]
    over += [e['addr'] for e in spec['edits'] if not e['addr'].startswith('off:') for t in TITLES
             if int(e['addr'], 16) < t + 12 and t + 4 < int(e['addr'], 16) + len(e['new']) // 2]
    if over:
        raise SystemExit(f'overlaps {over}')
    if AT % 4 or not (FREE[0] <= AT and AT + 2 * len(rows) <= TEXT_AT and TEXT_AT + len(TEXT) <= FREE[1]):
        raise SystemExit('placement')
    for t in TITLES:
        if struct.unpack('<IHH', rd(t, 8))[:2] != (SID, 4):
            raise SystemExit(f'title record {t:#x} differs')
    if struct.unpack('<IIIH', rd(VAL, 14)) != (0x800000 | SID, CODES, 0, ROOM):
        raise SystemExit('validator record differs')
    full = spec.get('buttons', {}).get('full')
    if not full or full[-1] != 3200:
        raise SystemExit('base lacks the omc_buttons list')
    codes = [AF_STOP] + full
    if 2 * len(codes) > ROOM or len(set(codes)) != len(codes) or AF_STOP not in struct.unpack('<29H', rd(CODES, ROOM)):
        raise SystemExit('code list')
    if [e['addr'] for e in spec['edits'] if not e['addr'].startswith('off:')
            and int(e['addr'], 16) < VAL + 20 and CODES < int(e['addr'], 16) + len(e['new']) // 2
            and not int(e['addr'], 16) + len(e['new']) // 2 <= VAL and not CODES + ROOM <= int(e['addr'], 16)]:
        raise SystemExit('validator list or record already edited')
    tab = table(stock, codes)
    bad = [c for c, (a, l) in tab.items() if a is None or l is None or (a == 0 and c != 3200)]
    if bad:
        raise SystemExit(f'codes without action/label: {bad}')

    def add(addr, new, why):
        spec['edits'].append(dict(kind='0x100', addr=hex(addr), expect=rd(addr, len(new)).hex(), new=new.hex(), source=SRC,
                                  why=f'lens_fn: {why}'))

    add(AT, struct.pack('<%dH' % len(rows), *rows), f'Button Function rows {rows} (mode 42 list, sec-6 tail)')
    hits[0].update(new=struct.pack('<IH', AT, len(rows)).hex(), source=SRC,
                   why=f'lens_fn: mode-42 record list -> {AT:#x}, count {len(rows)}')
    add(TEXT_AT, TEXT, 'lens row title text "Lens Fn"')
    for t in TITLES:
        add(t + 4, struct.pack('<H', 5), f'sid {SID} item {t:#x} label kind 4 -> 5')
        add(t + 8, struct.pack('<I', TEXT_AT), f'sid {SID} item {t:#x} label text -> {TEXT_AT:#x}')
    kind, s = struct.unpack('<HH', rd(PICKER_TITLE, 4))
    if (kind, s) != struct.unpack('<HH', rd(TITLES[0] + 4, 4)) or kind != 4:
        raise SystemExit('picker title differs')
    add(PICKER_TITLE, struct.pack('<H', 5), 'picker title label kind 4 -> 5')
    add(PICKER_TITLE + 4, struct.pack('<I', TEXT_AT), f'picker title text -> {TEXT_AT:#x}')
    add(CODES, struct.pack('<%dH' % len(codes), *codes), f'sid {SID} validator list -> AF Stop + the Fn / REC list')
    add(VAL + 12, struct.pack('<H', 2 * len(codes)), f'sid {SID} validator list bytes {ROOM} -> {2 * len(codes)}')
    spec['lens_fn'] = dict(built_by=SRC, sid=SID, rows=rows, list_at=hex(AT), record=hex(REC), text_at=hex(TEXT_AT),
                           titles=[hex(t) for t in TITLES], codes=list(tab))
    return spec


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('spec', type=Path)
    ap.add_argument('--out', type=Path, required=True)
    a = ap.parse_args()
    spec = apply(json.loads(a.spec.read_text()))
    a.out.parent.mkdir(parents=True, exist_ok=True)
    a.out.write_text(json.dumps(spec, indent=1))
    print(json.dumps(spec['lens_fn']))
