#!/usr/bin/env python3
"""custom_modes: Assign to / Recall from Custom Mode C1 - C3 behind Shooting Menu 1's Reset row. docs/CUSTOM_MODES.md.

  python3 -I patches/custom_modes/build.py BASE.json --out NEW.json

Data only. The firmware has screen (14, 2), a page with the rows Reset (10003), Assign to Custom
Mode (5093) and Recall from Custom Mode (5094), the two pages (14, 3) / (14, 4) that list C1 - C3 (rows 3000 - 3002)
and a confirm screen for each of the six. No list of this body has a transition to (14, 2): the Reset row of Shooting
Menu 1 (2CNL kind 62) opens the reset dialog (8, 133). The layer
  - makes that row open (14, 2);
  - makes the Reset row of (14, 2) (2CNL kind 128) open (8, 133), the dialog this body uses, for its (8, 7) / (8, 12).
Button functions: the function table has the codes 3470 - 3473 (actions MYSET_1 - MYSET_4, handler 0x60ce3739: a
press loads the stored set, a second press of the same one returns), and no button's list of codes and no label
table of the Button Function screen has them. The layer offers 3470 - 3472 as "Custom Mode C1" - "C3":
  - before Off in the code list that the buttons layer gives settings 47 / 48 / 49, and in setting 56's (the lens
    L-Fn button) when lens_fn has given it room;
  - with the picker label, the help and the two value labels of three codes no list of this body's buttons has
    (453 View Selection, 770 S-OVF, 285 Backlit LCD): their entries get the code and a string.
"""
import argparse, copy, importlib.util, json, struct, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SRC = 'patches/custom_modes'


def _load(name, path):
    s = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(s)
    s.loader.exec_module(m)
    return m


PL = _load('ep7_pl_build_custom_modes', ROOT / 'patches/plugin_loader/build.py')
ST, STOCK, BASE = PL.ST, PL.STOCK, PL.BASE

PAGES = (0x6114b2e0, 156)                          # 2CNL records {kind, type, mode, list A, n, list B, n, list C, n}, 36 B
SCREENS = (0x6119cb54, 132)                        # group 14's screens {key, actuator, 2CNL kind, viewer, its parameter, 0}, 24 B
RESET, ASSIGN, RECALL, SLOTS = 10003, 5093, 5094, (3000, 3001, 3002)
MENU, PAGE, DIALOG = 62, (2, 128), (8, 133)        # Shooting Menu 1's 2CNL kind; the page's screen key and 2CNL kind; the reset dialog
# 2CNL kind, row, the targets its transitions have in lists B and C, the target they get
EDITS = ((MENU, RESET, (DIALOG, DIALOG), (14, PAGE[0])), (PAGE[1], RESET, ((8, 7), (8, 12)), DIALOG))
SUB = ((ASSIGN, 3, 2, (8, 9, 10)), (RECALL, 4, 3, (14, 15, 16)))   # row, its screen, that screen's 2CNL kind, the slots' confirm screens

FUNCS = (0x60f38af8, 55)                           # button function table {u32 code, u32 action, u32}
CODES = ((3470, 3, 0xade, 453), (3471, 4, 0xadf, 770), (3472, 5, 0xae0, 285))   # code, its action, label string, the code whose entries it takes
HELP, OFF = 0xc4e, 3200                            # help string "Recall from Custom Mode"; the code of Off
# tables of 12 B {u32 code, u16 kind, u16 string or bitmap, u32 strings}: address, entries, the kind the donors' entries have
PICKER, HELPS = (0x611d78cc, 43, 4), (0x611d7b9c, 43, 4)          # the Button Function picker's labels and helps
VALUES = ((0x611baf8c, 44, 3), (0x611c86f8, 44, 3))              # the rows' value labels, both menu trees
SHORT = ((0x60716ddd, b'C1'), (0x60716de1, b'C2'), (0x60716de5, b'C3'))   # texts the image has (ends of longer ones): the value labels, label kind 5
VALID = (0x604cc98c, 1333)                         # validator records {u16 setting, u16, u32 list, u32, u16 bytes, u16 2, ..}, 20 B
BUTTONS, SHARED, SHARED_ROOM = (47, 48, 49), 0x604cae3c, 36        # the settings with the buttons layer's list, the list, its room in codes
LFN, LFN_ROOM = 56, 29                             # the lens L-Fn button's setting and its list's room


def u(fmt, b, a):
    return struct.unpack_from(fmt, b, a - BASE)


def page(b, kind):
    return next(r for r in (u('<9I', b, PAGES[0] + 36 * j) for j in range(PAGES[1])) if r[0] == kind)


def transitions(b, kind, row):
    """The addresses of a row's transition {1, row, 0, fn, group, key} in the kind's lists B and C."""
    r = page(b, kind)
    out = [[lst + 24 * j for j in range(n & 0xffff) if u('<IHH', b, lst + 24 * j) == (1, row, 0)] for lst, n in ((r[5], r[6]), (r[7], r[8]))]
    if [len(x) for x in out] != [1, 1]:
        raise SystemExit(f'2CNL kind {kind}, row {row}: transitions not as studied')
    return out[0][0], out[1][0]


def entry(b, tab, code):
    hits = [tab[0] + 12 * j for j in range(tab[1]) if u('<I', b, tab[0] + 12 * j)[0] == code]
    if len(hits) != 1:
        raise SystemExit(f'table {tab[0]:#x}: code {code}: {len(hits)} entries')
    return hits[0]


def valid(b, sid):
    """(record address, list address, codes) of a button setting's validator record."""
    a = next(VALID[0] + 20 * j for j in range(VALID[1]) if u('<HHIIHH', b, VALID[0] + 20 * j)[::5] == (sid, 2))
    _, _, lst, _, nb, _ = u('<HHIIHH', b, a)
    return a, lst, u(f'<{nb // 2}H', b, lst)


def poke(spec, stock, a, new, why):
    """Put bytes into the spec: inside the edit that covers the place when one does, as an edit of the layer's else."""
    over = [e for e in spec['edits'] if e['kind'] == '0x100' and e['addr'].startswith('0x')
            and int(e['addr'], 16) < a + len(new) and a < int(e['addr'], 16) + len(e['new']) // 2]
    if not over:
        spec['edits'].append(dict(kind='0x100', addr=hex(a), expect=stock[a - BASE:a - BASE + len(new)].hex(), new=new.hex(), source=SRC,
                                  why='custom_modes: ' + why))
        return
    e, = over
    a0 = int(e['addr'], 16)
    if a < a0:
        raise SystemExit(f'{a:#x}: an edit starts inside the place')
    end = max(a0 + len(e['new']) // 2, a + len(new))
    buf = bytearray(stock[a0 - BASE:end - BASE])
    buf[:len(e['new']) // 2] = bytes.fromhex(e['new'])
    buf[a - a0:a - a0 + len(new)] = new
    e.update(new=bytes(buf).hex(), expect=stock[a0 - BASE:end - BASE].hex(), why=e['why'] + f' [custom_modes: {why}]')


def button_sids(spec, im):
    """The settings whose lists get the codes: (setting, record, list, codes, room)."""
    out = []
    for sid, room in [(s, SHARED_ROOM) for s in BUTTONS] + ([(LFN, LFN_ROOM)] if 'lens_fn' in spec else []):
        a, lst, codes = valid(im, sid)
        if codes[-1] != OFF or len(codes) + len(CODES) > room or (sid in BUTTONS and lst != SHARED) or any(c[0] in codes for c in CODES):
            raise SystemExit(f'setting {sid}: its list of codes is not as studied')
        out.append((sid, a, lst, codes))
    return out


def check_buttons(spec, im):
    funcs = dict(u('<II', im, FUNCS[0] + 12 * j) for j in range(FUNCS[1]))
    used = {c for s in BUTTONS + (LFN,) for c in valid(im, s)[2]} if 'lens_fn' in spec else {c for s in BUTTONS for c in valid(im, s)[2]}
    for code, action, label, donor in CODES:
        if funcs.get(code) != action or donor in used:
            raise SystemExit(f'code {code} / donor {donor}: not as studied')
        for tab in (PICKER, HELPS) + VALUES:
            if u('<H', im, entry(im, tab, donor) + 4)[0] != tab[2] or any(u('<I', im, tab[0] + 12 * j)[0] == code for j in range(tab[1])):
                raise SystemExit(f'table {tab[0]:#x}: donor {donor}: not as studied')
    sys.path.insert(0, str(ROOT / 'tools'))
    import osd_extract as X
    o = X.OSD(X.COMPONENT, X.MAIN)
    tabs = [t for t in (o.strings(r)[1] for r in o.string_resources()) if len(t) > HELP]
    if len(tabs) < 30 or any(not t[i] for t in tabs for i in [c[2] for c in CODES] + [HELP]):
        raise SystemExit('a label or help string is empty in a language')
    return button_sids(spec, im)


def check_base(spec, stock, im):
    if 'custom_modes' in spec:
        raise SystemExit('custom_modes is in the spec already')
    scr = [u('<3I', im, SCREENS[0] + 24 * j) for j in range(SCREENS[1])]
    for b in (stock, im):
        for kind, row, old, _ in EDITS:
            if tuple(u('<II', b, a + 12) for a in transitions(b, kind, row)) != old:
                raise SystemExit(f'2CNL kind {kind}, row {row}: targets not as studied')
        for row, key, kind, confirm in SUB:
            if any(u('<II', b, a + 12) != (14, key) for a in transitions(b, PAGE[1], row)) or (key, 21, kind) not in scr \
                    or any(u('<II', b, a + 12) != (8, c) for s, c in zip(SLOTS, confirm) for a in transitions(b, kind, s)):
                raise SystemExit(f'row {row}: its pages not as studied')
    if (PAGE[0], 21, PAGE[1]) not in scr:
        raise SystemExit('screen (14, 2): not as studied')
    refs = sum(u('<II', im, lst + 24 * j + 12) == (14, PAGE[0]) for r in (u('<9I', im, PAGES[0] + 36 * k) for k in range(PAGES[1]))
               for lst, n in ((r[5], r[6]), (r[7], r[8])) if lst for j in range(n & 0xffff))
    if refs:
        raise SystemExit('a transition to screen (14, 2) exists')


def apply(spec):
    stock = STOCK.read_bytes()
    spec = copy.deepcopy(spec)
    im = ST.img_of(spec, stock)
    check_base(spec, stock, im)
    for kind, row, _, new in EDITS:
        for a in transitions(im, kind, row):
            spec['edits'].append(dict(kind='0x100', addr=hex(a + 12), expect=stock[a + 12 - BASE:a + 20 - BASE].hex(), new=struct.pack('<II', *new).hex(),
                                      source=SRC, why=f'custom_modes: 2CNL kind {kind}, row {row}: opens screen {new}'))
    sids = check_buttons(spec, im)
    for (code, _, label, donor), (text, t) in zip(CODES, SHORT):
        if stock[text - BASE:text - BASE + len(t) + 1] != t + b'\0':
            raise SystemExit(f'{text:#x}: not the text {t}')
        poke(spec, stock, entry(im, PICKER, donor), struct.pack('<IHH', code, 4, label), f'picker label of code {donor} -> code {code}')
        poke(spec, stock, entry(im, HELPS, donor), struct.pack('<IHH', code, 4, HELP), f'help of code {donor} -> code {code}')
        for tab in VALUES:
            poke(spec, stock, entry(im, tab, donor), struct.pack('<IHHI', code, 5, label, text), f'value label of code {donor} -> code {code}, text "{t.decode()}"')
    done = set()
    for sid, a, lst, codes in sids:
        if lst not in done:
            done.add(lst)
            codes = codes[:-1] + tuple(c[0] for c in CODES) + (OFF,)
            poke(spec, stock, lst, struct.pack(f'<{len(codes)}H', *codes), f'codes of setting {sid}: {[c[0] for c in CODES]} before Off')
        poke(spec, stock, a + 12, struct.pack('<H', 2 * (len(valid(im, sid)[2]) + len(CODES))), f'setting {sid}: {len(CODES)} more codes')
    spec['custom_modes'] = dict(built_by=SRC, page=[14, PAGE[0]], codes=[c[0] for c in CODES], buttons=[s[0] for s in sids])
    return spec


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('spec', type=Path)
    ap.add_argument('--out', type=Path, required=True)
    a = ap.parse_args()
    spec = apply(json.loads(a.spec.read_text()))
    a.out.parent.mkdir(parents=True, exist_ok=True)
    a.out.write_text(json.dumps(spec, indent=1))
    print(json.dumps(spec['custom_modes']))
