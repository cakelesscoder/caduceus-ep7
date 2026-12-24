#!/usr/bin/env python3
"""ettr: the button function ETTR. docs/ETTR.md.

  python3 -I patches/ettr/build.py BASE.json --out NEW.json

After custom_modes and ae_bkt (its dead-code helpers). The function table has the code 3473 with the action 6
(MYSET_4), a class-2 action; the class-2 jump table (0x60f48ed4, index action - 1) sends actions 3 - 6 to the
custom mode handler, and this body has no fourth custom mode. The layer
  - points the table's entry of action 6 at et_case (et.s.in): a press sets the exposure compensation so that the
    brightest metering zone sits a margin below the raw file's clipping, as the raw histogram forecasts it;
  - offers 3473 as "ETTR" before Off in the lists custom_modes extends (settings 47 / 48 / 49, and 56 with lens_fn)
    and, with btn_arrows and room in it, in the arrow keys' list (settings 51 / 53). No setting's list has 3473;
  - gives the code a picker label, a help and two value labels in spare entries of the label tables, which
    patches/btn_labels moves when no layer before has (label kind 5; at most 32 characters each: the label builder
    0x60df250b copies such a text into a field of 66 B without a bound).
"""
import argparse, copy, importlib.util, json, struct, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
SRC = 'patches/ettr'


def _load(name, path):
    s = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(s); sys.modules[name] = m; s.loader.exec_module(m)
    return m


CM = _load('ep7_cm_build_ettr', ROOT / 'patches/custom_modes/build.py')
BK = _load('ep7_bk_build_ettr', ROOT / 'patches/ae_bkt/build.py')
BL = _load('ep7_bl_build_ettr', ROOT / 'patches/btn_labels/build.py')
ST, STOCK, BASE, u, entry, valid = CM.ST, CM.STOCK, CM.BASE, CM.u, CM.entry, CM.valid

CODE, ACTION = 3473, 6                             # the function code, its action (MYSET_4)
ARROWS, ARROW_ROOM = (51, 53), 16                  # the arrow keys' settings (btn_arrows: one list), its room in codes
JUMP = 0x60f48ed4                                  # class-2 action jump table (u32 per action, index action - 1), read at 0x60ce02c1
MYSET = 0x60ce036c                                 # its entry for actions 3 - 6: the custom mode handler
SYMS = dict(ep7_cd423b=0x60cd423b, ep7_sid_get=0x602cbc0a, ep7_sid_set=0x60ccf98c)   # what every case calls first; a setting's value (call ..,[],4); the menus' setter (call ..,[d2,a2],20)
VALS = dict(mask=0x62293d44, zones=0x62294518, tv=0x622959e2, av=0x622959ea, sv=0x622959e6,
            clip=870, margin=77)                   # metering masks / zones, the shot's exposure (docs/RAW_HIST.md); raw clipping above tv + av - sv; 0.3 EV
EC_LISTS = {85: 0x604cad40, 128: 0x604cad7e, 256: 0x604cada8}   # setting 2's validator lists by EV step
ET = (0x607d7008, 0x607d71f8)                      # .et; the claim keeps 8 stock bytes at each end
CLAIM = (0x607d7000, 0x607d7200)
API = ((0x60aa2b30, 0x60aa6088), (0x60ac7c98, 0x60ac9f10))  # the api table and the handlers' switch tables (CODE_SPACE_SURVEY §2)


def build_code():
    src = (HERE / 'et.s.in').read_text()
    for k, v in VALS.items():
        src = src.replace('{%s}' % k, str(v) if k in ('clip', 'margin') else hex(v))
    out, sy, _ = ST.assemble(src, SYMS, {'.et': ET})
    if len(out['.et']) > ET[1] - ET[0]:
        raise SystemExit(f'.et is full ({len(out[".et"])} B)')
    for name in ('et_text', 'et_help'):
        if len(out['.et'][sy[name] - ET[0]:].split(b'\0')[0]) > 32:
            raise SystemExit(f'{name}: over 32 characters (label_by_value 0x60df250b copies a kind-5 text into 66 B)')
    return out['.et'], sy


def step_value(k, n):
    """The compensation of step k at n steps a stop, as et.s.in computes it (truncated towards 0)."""
    q = abs(k) * 256 // n
    return q if k >= 0 else -q


def check_base(spec, stock, im):
    if 'ettr' in spec:
        raise SystemExit('ettr is in the spec already')
    if 'custom_modes' not in spec or 'ae_bkt' not in spec:
        raise SystemExit('needs custom_modes and ae_bkt')
    for b in (stock, im):
        if u('<I', b, JUMP + 4 * (ACTION - 1))[0] != MYSET or [u('<I', b, JUMP + 4 * j)[0] for j in (2, 3, 4)] != [MYSET] * 3:
            raise SystemExit('the class-2 jump table: not as studied')
        if b[0x60ce02bd - BASE:0x60ce02cb - BASE].hex() != '85ffe955fcdcd48ef460f384f0f4':
            raise SystemExit('the class-2 dispatch: not as studied')
    if dict(u('<II', im, CM.FUNCS[0] + 12 * j) for j in range(CM.FUNCS[1])).get(CODE) != ACTION:
        raise SystemExit(f'code {CODE}: not as studied')
    for step, lst in EC_LISTS.items():
        rec = next(CM.VALID[0] + 20 * j for j in range(CM.VALID[1]) if u('<HH', im, CM.VALID[0] + 20 * j) == (2, step))
        _, _, l, _, nb, _ = u('<HHIIHH', im, rec)
        n = 256 // step
        if l != lst or list(u(f'<{nb // 2}h', im, l)) != [step_value(k, n) for k in range(-5 * n, 5 * n + 1)]:
            raise SystemExit(f'setting 2 at EV step {step}: its list is not as et.s.in computes it')
    if not BK.DEAD[0] <= CLAIM[0] < CLAIM[1] <= BK.DEAD[1] or im[CLAIM[0] - BASE:CLAIM[1] - BASE] != stock[CLAIM[0] - BASE:CLAIM[1] - BASE]:
        raise SystemExit('the claim is not stock dead code')
    bad = [r for r in BK.refs_into(im, *CLAIM) if not any(a <= r < c for a, c in API)]
    if bad:
        raise SystemExit(f'references into the claim: {[hex(r) for r in bad[:8]]}')
    if CODE in BL.used_codes(im, CM.VALID):
        raise SystemExit(f'code {CODE}: a setting\'s list has it')


def apply(spec):
    stock = STOCK.read_bytes()
    spec = copy.deepcopy(spec)
    im = ST.img_of(spec, stock)
    check_base(spec, stock, im)
    code, sy = build_code()

    def put(a, new, why):
        """Bytes inside an edit of the spec go into that edit, the others into a new edit."""
        over = [e for e in spec['edits'] if e['kind'] == '0x100' and e['addr'].startswith('0x')
                and int(e['addr'], 16) < a + len(new) and a < int(e['addr'], 16) + len(e['new']) // 2]
        if not over:
            spec['edits'].append(dict(kind='0x100', addr=hex(a), expect=stock[a - BASE:a - BASE + len(new)].hex(), new=new.hex(),
                                      source=SRC, why='ettr: ' + why))
            return
        e, = over
        a0 = int(e['addr'], 16)
        if a < a0:
            raise SystemExit(f'{a:#x}: an edit starts inside the place')
        end = max(a0 + len(e['new']) // 2, a + len(new))
        buf = bytearray(stock[a0 - BASE:end - BASE])
        buf[:len(e['new']) // 2] = bytes.fromhex(e['new'])
        buf[a - a0:a - a0 + len(new)] = new
        e.update(new=bytes(buf).hex(), expect=stock[a0 - BASE:end - BASE].hex(), why=e['why'] + f' [ettr: {why}]')

    put(ET[0], code, f'.et: et_case, ettr, texts ({len(code)} B)')
    put(JUMP + 4 * (ACTION - 1), struct.pack('<I', sy['et_case']), f'class-2 action {ACTION} -> et_case')
    BL.ensure(spec, stock, im, put)
    lab = ST.img_of(spec, stock)
    for tab, text in zip(BL.tables(), (sy['et_text'], sy['et_help'], sy['et_text'], sy['et_text'])):
        put(BL.slot(lab, tab, CODE), struct.pack('<IHHI', CODE, 5, 0, text), f'label table {tab[0]:#x}: code {CODE}')
    done = set()
    sids = [(s, CM.SHARED_ROOM) for s in CM.BUTTONS] + ([(CM.LFN, CM.LFN_ROOM)] if 'lens_fn' in spec else [])
    if 'btn_arrows' in spec and len(valid(im, ARROWS[0])[2]) < ARROW_ROOM:
        sids += [(s, ARROW_ROOM) for s in ARROWS]
    for sid, room in sids:
        a, lst, codes = valid(im, sid)
        if codes[-1] != CM.OFF or len(codes) + 1 > room or CODE in codes:
            raise SystemExit(f'setting {sid}: its list of codes is not as studied')
        if lst not in done:
            done.add(lst)
            new = codes[:-1] + (CODE, CM.OFF)
            put(lst, struct.pack(f'<{len(new)}H', *new), f'codes of setting {sid}: {CODE} before Off')
        put(a + 12, struct.pack('<H', 2 * (len(codes) + 1)), f'setting {sid}: one more code')
    spec['ettr'] = dict(built_by=SRC, code=CODE, action=ACTION, et_case=hex(sy['et_case']), buttons=[s for s, _ in sids], size=len(code))
    return spec


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('spec', type=Path)
    ap.add_argument('--out', type=Path, required=True)
    a = ap.parse_args()
    spec = apply(json.loads(a.spec.read_text()))
    a.out.parent.mkdir(parents=True, exist_ok=True)
    a.out.write_text(json.dumps(spec, indent=1))
    print(json.dumps(spec['ettr']))
