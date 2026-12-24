#!/usr/bin/env python3
"""AF Limiter: row on Custom Menu A and toggle on the lens L-Fn button (data only). Offline. docs/AF_LIMITER.md.

The firmware carries the E-M5 III's AF Limiter: sid 1149 Off / On, 1150 the distance set in use (3 values), 1151-1156
three near / far pairs, 1274 the unit. The focus module reads them as its parameters focus_limit, select_mode,
near_distance, far_distance, unit (0x606bc8a5 ..) and has the limit code (fcs_limit_calc_*, fcs_limit_drive_exec).
The page holds the row's records as it does for the Focus Ring row (patches/focus_ring); only its row list leaves
it out.

Edits (after lens_info and lens_fn):
  row     1149 at the end of the page's row list, which lens_info keeps in the stock list's 16 slots of the .data image
  button  function code 1149 (action 38: toggles sid 1149) after AF Stop in the L-Fn button's list (sid 56, lens_fn);
          the stock list has it
  editor  the range editor of a distance set (screens (8, 428) - (8, 430)) has nine choice-list columns of the modes
          183 (a digit) and 184 (the unit). Their rows in the choice modes' table name their u16 row list a second
          time, in the word of a mode's transition table (12-B records, read with word loads at OK: 0x60dde593). On
          this body the two lists lie at addresses 2 mod 4, so the first Up / Down in the editor, which sends the
          column that event, was a misaligned load and a restart (camera, CRASH.BIN: MISSA, a0 0x6114d982). The two
          words become 0: no transition table, as most modes have it

  python3 -I patches/af_limiter/build.py BASE.json --out NEW.json
  python3 -I patches/af_limiter/verify.py BASE.json NEW.json
"""
import argparse, copy, importlib.util, json, struct, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SRC = 'patches/af_limiter'
SID = 1149
CHOICE, CHOICE_N = 0x6114e4c0, 177                 # choice modes {u32 mode, u16 rows, u16 0, u32 row list, u32 transition table}, 16 B
EDITOR_MODES = (183, 184)                          # the range editor's columns: a digit 9 .. 0, the unit


def _load(name, path):
    s = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(s); sys.modules[name] = m; s.loader.exec_module(m)
    return m


FR = _load('ep7_fr_build_af_limiter', ROOT / 'patches/focus_ring/build.py')
LI = _load('ep7_li_build_af_limiter', ROOT / 'patches/lens_info/build.py')
LF = _load('ep7_lf_build_af_limiter', ROOT / 'patches/lens_fn/build.py')
BASE, ROWS, LIST, SLOTS, DATA_DELTA = FR.BASE, FR.ROWS, LI.LIST, LI.SLOTS, LI.DATA_DELTA


def apply(spec):
    stock = FR.STOCK.read_bytes()
    spec = copy.deepcopy(spec)
    if 'af_limiter' in spec:
        raise SystemExit('af_limiter is in the spec already')
    if 'lens_info' not in spec:
        raise SystemExit('needs lens_info (its row list in the .data image)')
    im = FR.ST.img_of(spec, stock)
    ids = FR.rows_of(im)
    z, n, lst = struct.unpack_from('<HHI', im, ROWS - BASE)
    end = lst - DATA_DELTA + 2 * n
    if lst != LIST or SID in ids or n + 1 > min(7, SLOTS) or im[end - BASE:end + 2 - BASE] != stock[end - BASE:end + 2 - BASE]:
        raise SystemExit(f'{FR.PAGE}: rows {ids} at {lst:#x}')
    if not FR.has(im, *FR.LIST_A, 12, '<3I', (0, SID, 0)) or not FR.has(im, *FR.COLTYPES, 4, '<HH', (SID, 1)) \
            or not all(SID in [struct.unpack_from('<H', im, r + 36 * j - BASE)[0] for j in range(m)] for r, m in FR.RECORDS):
        raise SystemExit(f'row {SID}: a stock record is missing')
    hits = [e for e in spec['edits'] if e['addr'] == hex(ROWS) and len(e['new']) == 16]
    if len(hits) != 1:
        raise SystemExit('row record edit not found')
    codes = (spec.get('lens_fn') or {}).get('codes')
    lst_e = [e for e in spec['edits'] if e['addr'] == hex(LF.CODES) and e.get('source') == LF.SRC]
    cnt_e = [e for e in spec['edits'] if e['addr'] == hex(LF.VAL + 12) and e.get('source') == LF.SRC]
    if not codes or codes[0] != LF.AF_STOP or SID in codes or 2 * (len(codes) + 1) > LF.ROOM or len(lst_e) != 1 or len(cnt_e) != 1 \
            or SID not in struct.unpack('<29H', stock[LF.CODES - BASE:LF.CODES + LF.ROOM - BASE]):
        raise SystemExit('needs lens_fn (the L-Fn button\'s list)')
    codes = codes[:1] + [SID] + codes[1:]
    lst_e[0].update(new=struct.pack('<%dH' % len(codes), *codes).hex(), expect=stock[LF.CODES - BASE:LF.CODES + 2 * len(codes) - BASE].hex())
    lst_e[0]['why'] += ' [af_limiter: AF Limiter after AF Stop]'
    cnt_e[0]['new'] = struct.pack('<H', 2 * len(codes)).hex()
    spec['lens_fn'] = dict(spec['lens_fn'], codes=codes)
    new = ids + [SID]
    spec['edits'].append(dict(kind='0x100', addr=hex(end), expect=stock[end - BASE:end + 2 - BASE].hex(), new=struct.pack('<H', SID).hex(),
                              source=SRC, why=f'af_limiter: row {SID} at the end of the row list of {FR.PAGE} (.data image)'))
    hits[0]['new'] = struct.pack('<HHI', 0, len(new), lst).hex()
    hits[0]['why'] += f' [af_limiter: {ids} -> {new}]'
    words = []
    for m in EDITOR_MODES:
        row = next((CHOICE + 16 * i for i in range(CHOICE_N) if struct.unpack_from('<I', im, CHOICE + 16 * i - BASE)[0] == m), None)
        if row is None:
            raise SystemExit(f'choice mode {m}: no row')
        _, n, z, lst, tr = struct.unpack_from('<IHHII', im, row - BASE)
        if tr != lst or lst % 4 == 0 or z or im[row - BASE:row + 16 - BASE] != stock[row - BASE:row + 16 - BASE]:
            raise SystemExit(f'choice mode {m}: row {row:#x} is not as studied')
        spec['edits'].append(dict(kind='0x100', addr=hex(row + 12), expect=stock[row + 12 - BASE:row + 16 - BASE].hex(), new='00000000', source=SRC,
                                  why=f'af_limiter: choice mode {m} (the range editor\'s columns): no transition table; the word named the '
                                      f'u16 row list {lst:#x}, which a word load cannot read'))
        words.append(hex(row + 12))
    spec['af_limiter'] = dict(built_by=SRC, rows=new, at=hex(end), lens_fn_codes=codes, editor_words=words)
    return spec


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('spec', type=Path)
    ap.add_argument('--out', type=Path, required=True)
    a = ap.parse_args()
    spec = apply(json.loads(a.spec.read_text()))
    a.out.parent.mkdir(parents=True, exist_ok=True)
    a.out.write_text(json.dumps(spec, indent=1))
    print(json.dumps(spec['af_limiter']))
