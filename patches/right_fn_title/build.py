#!/usr/bin/env python3
"""right_fn_title: the Button Function picker's title of the right arrow key's row. docs/BUTTONS.md.

  python3 -I patches/right_fn_title/build.py BASE.json --out NEW.json
  python3 -I patches/right_fn_title/build.py BASE.json --check NEW.json

Data only, after btn_arrows. btn_arrows gives the row of setting 53 the text "Right Fn" (0x61242ff0) in place of
'@A027@Function', whose key icon is another body's. The picker that the row opens takes its title from its own
label (0x611d7884, {u16 kind, u16 string, u32 text}; picker record 12 of 0x611d7dd0, row id 3) with the same
string 381. The layer gives that label kind 5 and the same text.
"""
import argparse, copy, importlib.util, json, struct, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SRC = 'patches/right_fn_title'


def _load(name, path):
    s = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(s); sys.modules[name] = m; s.loader.exec_module(m)
    return m


PL = _load('ep7_pl_build_rft', ROOT / 'patches/plugin_loader/build.py')
ST, STOCK, BASE = PL.ST, PL.STOCK, PL.BASE
TITLE, STRING = 0x611d7884, 381                    # the picker's title label of the row; '@A027@Function'
TEXT_AT, TEXT = 0x61242ff0, b'Right Fn\0'          # btn_arrows' text
RECORDS = (0x611d7dd0, 21)                         # picker records, 28 B: the title's pointer at +8


def u(fmt, b, a):
    return struct.unpack_from(fmt, b, a - BASE)


def apply(spec):
    stock = STOCK.read_bytes()
    spec = copy.deepcopy(spec)
    im = ST.img_of(spec, stock)
    if 'right_fn_title' in spec or 'btn_arrows' not in spec:
        raise SystemExit('needs btn_arrows, once')
    users = [j for j in range(RECORDS[1]) if u('<I', im, RECORDS[0] + 28 * j + 8)[0] == TITLE]
    if u('<HHI', stock, TITLE)[:2] != (4, STRING) or im[TITLE - BASE:TITLE - BASE + 8] != stock[TITLE - BASE:TITLE - BASE + 8] \
            or im[TEXT_AT - BASE:TEXT_AT - BASE + len(TEXT)] != TEXT or len(users) != 1:
        raise SystemExit('the picker title or the text: not as studied')
    new = struct.pack('<HHI', 5, STRING, TEXT_AT)
    spec['edits'].append(dict(kind='0x100', addr=hex(TITLE), expect=stock[TITLE - BASE:TITLE - BASE + 8].hex(), new=new.hex(),
                              source=SRC, why='right_fn_title: the picker title of setting 53\'s row: kind 5, "Right Fn"'))
    spec['right_fn_title'] = dict(built_by=SRC, title=hex(TITLE), text=hex(TEXT_AT))
    return spec


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('spec', type=Path)
    ap.add_argument('--out', type=Path)
    ap.add_argument('--check', type=Path)
    a = ap.parse_args()
    spec = apply(json.loads(a.spec.read_text()))
    if a.check:
        stock = STOCK.read_bytes()
        base, new = ST.img_of(json.loads(a.spec.read_text()), stock), ST.img_of(json.loads(a.check.read_text()), stock)
        diff = [i + BASE for i in range(len(base)) if base[i] != new[i]]
        ok = json.loads(a.check.read_text()) == spec and diff and all(TITLE <= d < TITLE + 8 for d in diff) \
            and u('<HHI', new, TITLE) == (5, STRING, TEXT_AT)
        print('ALL PASS' if ok else 'FAILED')
        sys.exit(0 if ok else 1)
    a.out.parent.mkdir(parents=True, exist_ok=True)
    a.out.write_text(json.dumps(spec, indent=1))
    print(json.dumps(spec['right_fn_title']))
