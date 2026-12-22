#!/usr/bin/env python3
"""screenshot: the button function Screenshot. docs/SCREENSHOT.md.

  python3 -I patches/screenshot/build.py BASE.json --out NEW.json

After custom_modes and ae_bkt (its dead-code helpers). The function table has the code 385 with the action 21
(DIAL_LOCK), a class-2 action with its own entry in the class-2 jump table (0x60f48ed4, index action - 1); no
setting's list has the code. The layer
  - calls sc_evt from the application's event wait (0x602c7f18), which every key event passes in every screen, the
    menus among them: the press of a key whose setting holds 385 writes the three overlay layers' shown buffers
    as one 24-bit BMP of 800 x 600 onto the card, through the stock `file memdump` call. The events are those of
    the table 0x60a690f0 ({event, key code}; key codes 15, 16, 11 = settings 47, 49, 48 in 0x60f389a8);
  - points the table's entry of action 21 at sc_case (sc.s.in): the arrow keys' events are not taken in the event
    wait (they move through the menus), so for them the action writes, in the shooting screens;
  - offers 385 as "Screenshot" before Off in the lists custom_modes extends that have room (settings 47 / 48 / 49;
    56 with lens_fn) and, with btn_arrows and room in it, in the arrow keys' list (settings 51 / 53);
  - gives the code a picker label, a help and two value labels in spare entries of the label tables, which
    patches/btn_labels moves when no layer before has (label kind 5; at most 32 characters each: the label builder
    0x60df250b copies such a text into a field of 66 B without a bound).
"""
import argparse, copy, importlib.util, json, struct, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
SRC = 'patches/screenshot'


def _load(name, path):
    s = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(s); sys.modules[name] = m; s.loader.exec_module(m)
    return m


CM = _load('ep7_cm_build_shot', ROOT / 'patches/custom_modes/build.py')
BK = _load('ep7_bk_build_shot', ROOT / 'patches/ae_bkt/build.py')
BL = _load('ep7_bl_build_shot', ROOT / 'patches/btn_labels/build.py')
ST, STOCK, BASE, u, entry, valid = CM.ST, CM.STOCK, CM.BASE, CM.u, CM.entry, CM.valid

CODE, ACTION = 385, 21                             # the function code, its action (DIAL_LOCK)
ARROWS, ARROW_ROOM = (51, 53), 16                  # the arrow keys' settings (btn_arrows: one list), its room in codes
JUMP = 0x60f48ed4                                  # class-2 action jump table (u32 per action, index action - 1), read at 0x60ce02c1
CASE = 0x60ce03f9                                  # its stock entry for action 21 (action 20's too)
SYMS = dict(ep7_cd423b=0x60cd423b,                 # what every case of the table calls first
            ep7_alloc=0x603dcba7,                  # d0 bytes, a0 a name, a1 the pool (22), (4,sp) a line -> d0 (call ..,[d2,d3,a2,a3],60)
            ep7_free=0x603dccf4,                   # d0 the buffer, d1 0, a0 the pool (call ..,[d2,d3,a2,a3],48)
            ep7_memdump=0x60c4ec4e,                # `file memdump NAME ADR LEN`: d0 address, d1 bytes, a0 name (call ..,[d2,d3,a2,a3],212)
            ep7_tick=0x60022319,                   # the tick counter -> d0 (call ..,[],4)
            ep7_evflt=0x602c88a6,                  # the event wait's filter: d0 event -> d0 (call ..,[],4)
            ep7_sid_get=0x602cbc0a)                # d0 setting -> d0 its value (call ..,[],4)
HOOK = (0x602c80fb, '4210cda9070004')              # the event wait: mov d0,(16,sp); call 0x602c88a6,[],4. No branch goes into it
EVENTS = (0x60a690f0, 64, {0x02001208: 15, 0x02001209: 16, 0x0200120a: 11})   # {u32 event, u32 key code}; the presses sc_evt takes
KEYS = (0x60f389a8, 21, {15: 47, 16: 49, 11: 48})  # 16 B {key code, setting, ..}
LAYERS = (0x606dd2c0, 6)                           # the stock dump's layers: 8 B {u32 buffer, u8 kind, u8 palette, u16}
PALS = 0x60ee3cb4                                  # u32 per palette: its entries {R, G, B, x} (0x60bb0cdd)
VALS = dict(code=CODE, back=0x61fb2938, layers=0xafcec800, p0=0x622f8c04, p1=0x622f8b04, p2=0x622f8304)   # the back buffer's index (docs/RE_DRAW_PLUGIN.md §2.3)
SC = (0x607d7408, 0x607d75f8)                      # .sc; the claim keeps 8 stock bytes at each end
CLAIM = (0x607d7400, 0x607d7600)
API = ((0x60aa2b30, 0x60aa6088), (0x60ac7c98, 0x60ac9f10))  # the api table and the handlers' switch tables (CODE_SPACE_SURVEY §2)


def build_code():
    src = (HERE / 'sc.s.in').read_text()
    for k, v in VALS.items():
        src = src.replace('{%s}' % k, hex(v))
    out, sy, _ = ST.assemble(src, SYMS, {'.sc': SC, '.hk': (HOOK[0], HOOK[0] + 7)})
    if len(out['.hk']) != 7:
        raise SystemExit('.hk: not 7 B')
    if len(out['.sc']) > SC[1] - SC[0]:
        raise SystemExit(f'.sc is full ({len(out[".sc"])} B)')
    for name in ('sc_text', 'sc_help'):
        if len(out['.sc'][sy[name] - SC[0]:].split(b'\0')[0]) > 32:
            raise SystemExit(f'{name}: over 32 characters (label_by_value 0x60df250b copies a kind-5 text into 66 B)')
    sy['.hk'] = out['.hk']
    return out['.sc'], sy


def buttons(spec, im):
    """The settings whose list takes the code: (setting, room)."""
    sids = [(s, CM.SHARED_ROOM) for s in CM.BUTTONS] + ([(CM.LFN, CM.LFN_ROOM)] if 'lens_fn' in spec else [])
    sids += [(s, ARROW_ROOM) for s in ARROWS] if 'btn_arrows' in spec else []
    return [(s, room) for s, room in sids if len(valid(im, s)[2]) + 1 <= room]


def check_base(spec, stock, im):
    if 'screenshot' in spec:
        raise SystemExit('screenshot is in the spec already')
    if 'custom_modes' not in spec or 'ae_bkt' not in spec:
        raise SystemExit('needs custom_modes and ae_bkt')
    for b in (stock, im):
        t = [u('<I', b, JUMP + 4 * j)[0] for j in range(90)]
        if t[ACTION - 1] != CASE:
            raise SystemExit('the class-2 jump table: not as studied')
        if b[0x60ce02bd - BASE:0x60ce02cb - BASE].hex() != '85ffe955fcdcd48ef460f384f0f4':
            raise SystemExit('the class-2 dispatch: not as studied')
        lay = [u('<IBB', b, LAYERS[0] + 8 * j) for j in range(LAYERS[1])]
        if [a for a, _, _ in lay] != [VALS['layers'] + 537600 * j for j in range(6)] or [p for _, _, p in lay] != [2, 2, 1, 1, 0, 0]:
            raise SystemExit('the overlay layers: not as studied')
        if b[HOOK[0] - BASE:HOOK[0] - BASE + 7].hex() != HOOK[1]:
            raise SystemExit('the event wait: not as studied')
        ev = dict(u('<II', b, EVENTS[0] + 8 * j) for j in range(EVENTS[1]))
        key = dict(u('<II', b, KEYS[0] + 16 * j) for j in range(KEYS[1]))
        if any(ev.get(e) != k for e, k in EVENTS[2].items()) or any(key.get(k) != s for k, s in KEYS[2].items()):
            raise SystemExit('the key events: not as studied')
        if u('<3I', b, PALS) != (VALS['p0'], VALS['p1'], VALS['p2']):
            raise SystemExit('the palettes: not as studied')
    if dict(u('<II', im, CM.FUNCS[0] + 12 * j) for j in range(CM.FUNCS[1])).get(CODE) != ACTION:
        raise SystemExit(f'code {CODE}: not as studied')
    if not BK.DEAD[0] <= CLAIM[0] < CLAIM[1] <= BK.DEAD[1] or im[CLAIM[0] - BASE:CLAIM[1] - BASE] != stock[CLAIM[0] - BASE:CLAIM[1] - BASE]:
        raise SystemExit('the claim is not stock dead code')
    bad = [r for r in BK.refs_into(im, *CLAIM) if not any(a <= r < c for a, c in API)]
    if bad:
        raise SystemExit(f'references into the claim: {[hex(r) for r in bad[:8]]}')
    if CODE in BL.used_codes(im, CM.VALID):
        raise SystemExit(f'code {CODE}: a setting\'s list has it')
    if not buttons(spec, im):
        raise SystemExit('no button list has room')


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
                                      source=SRC, why='screenshot: ' + why))
            return
        e, = over
        a0 = int(e['addr'], 16)
        if a < a0:
            raise SystemExit(f'{a:#x}: an edit starts inside the place')
        end = max(a0 + len(e['new']) // 2, a + len(new))
        buf = bytearray(stock[a0 - BASE:end - BASE])
        buf[:len(e['new']) // 2] = bytes.fromhex(e['new'])
        buf[a - a0:a - a0 + len(new)] = new
        e.update(new=bytes(buf).hex(), expect=stock[a0 - BASE:end - BASE].hex(), why=e['why'] + f' [screenshot: {why}]')

    put(SC[0], code, f'.sc: sc_case, sc_evt, shot, the BMP header, texts ({len(code)} B)')
    put(HOOK[0], sy.pop('.hk'), 'the event wait: call sc_evt in place of the store of the event and the filter call')
    put(JUMP + 4 * (ACTION - 1), struct.pack('<I', sy['sc_case']), f'class-2 action {ACTION} -> sc_case')
    BL.ensure(spec, stock, im, put)
    lab = ST.img_of(spec, stock)
    for tab, text in zip(BL.tables(), (sy['sc_text'], sy['sc_help'], sy['sc_text'], sy['sc_text'])):
        put(BL.slot(lab, tab, CODE), struct.pack('<IHHI', CODE, 5, 0, text), f'label table {tab[0]:#x}: code {CODE}')
    done = set()
    sids = buttons(spec, im)
    for sid, room in sids:
        a, lst, codes = valid(im, sid)
        if codes[-1] != CM.OFF:
            raise SystemExit(f'setting {sid}: its list of codes is not as studied')
        if lst not in done:
            done.add(lst)
            new = codes[:-1] + (CODE, CM.OFF)
            put(lst, struct.pack(f'<{len(new)}H', *new), f'codes of setting {sid}: {CODE} before Off')
        put(a + 12, struct.pack('<H', 2 * (len(codes) + 1)), f'setting {sid}: one more code')
    spec['screenshot'] = dict(built_by=SRC, code=CODE, action=ACTION, sc_case=hex(sy['sc_case']), buttons=[s for s, _ in sids], size=len(code))
    return spec


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('spec', type=Path)
    ap.add_argument('--out', type=Path, required=True)
    a = ap.parse_args()
    spec = apply(json.loads(a.spec.read_text()))
    a.out.parent.mkdir(parents=True, exist_ok=True)
    a.out.write_text(json.dumps(spec, indent=1))
    print(json.dumps(spec['screenshot']))
