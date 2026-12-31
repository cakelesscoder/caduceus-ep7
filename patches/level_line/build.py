#!/usr/bin/env python3
"""level_line: a line that turns with the camera in place of the stock level gauge.

  python3 -I patches/level_line/build.py BASE.json --out NEW.json
  python3 -I patches/level_line/verify.py BASE.json NEW.json

Ported from feature_level_line of Caduceus for the E-M10 Mark IV (hessius/Caduceus-EM10IV, pull request 215,
Apache-2.0); see NOTICE. The setting, the menu row and the line in portrait are this layer's. After grid_page.

On the INFO display with the level gauge, with Level Gauge = Style 2, the gauge's bar widget shows a line that stays
level (white, green within 0.3 degree, steps of 0.2 degree, stops at 20 degrees) between two fixed marks: across
the screen in landscape and upside down, up the screen in portrait. Three `jmp` hooks in section 6 (ll.s.in): the
gauge builder, the gauge panel and the icon draw routine.

The setting is 1120 (Apply Settings to EVF; stock reads it only while the display is the viewfinder), the third row
of the Grid Settings page's column mode, which grid_page left out. The row, its pop-up and its two values get the
strings Level Gauge, Style 1 and Style 2, and the help Line up the image, in both menu trees (data only). The code and its tables are in two places of the resident image's unused 0xff run, which is loaded before every
section that reaches it. No RAM.
"""
import argparse, copy, importlib.util, json, math, struct, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
SRC = 'patches/level_line'


def _load(name, path):
    s = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(s); sys.modules[name] = m; s.loader.exec_module(m)
    return m


GP = _load('ep7_gp_build_ll', ROOT / 'patches/grid_page/build.py')
BK = _load('ep7_bk_build_ll', ROOT / 'patches/ae_bkt/build.py')
ST, STOCK, BASE = BK.ST, BK.STOCK, BK.BASE

HOLE = (0x600c8010, 0x600d0000)                    # the resident image's unused 0xff run
SECTIONS = ((0, 0x60020020, 0x600d7800), (1, 0x600d7800, 0x60211000), (2, 0x60280800, 0x6055e800), (3, 0x6057b200, 0x605b7800),
            (4, 0x605baa00, 0x60748000), (5, 0x6075a800, 0x60b9e000), (6, 0x60ba7000, 0x61243000), (7, 0x612c7000, 0x61379000),
            (9, 0x613c1000, 0x6143a800))
ORDER = (0, 1, 7, 2, 3, 4, 5, 6, 8, 9)             # 0 = the resident image; the sections in the order they load

LL = (0x600ce50c, 0x600ceab8)                      # .ll: the code and ll_tan; 16 B of 0xff kept on both sides
LLP = (0x600cc314, 0x600cc7cc)                     # .llp: ll_ptrs and ll_hdr; the same
LLQ = (0x600cfa4c, 0x600cffe0)                     # .llq: ll_ptrs_v and ll_hdr_v; the same
# the hooks: site, its 6 stock bytes, where stock goes on
MODEL = (0x60e3b0f7, bytes.fromhex('9505f1798003'), 0x60e3b0fd)   # gauge builder 0x60e3b06b: mov 5,a1; add a2,a1; mov 3,d0
PANEL = (0x60db7690, bytes.fromhex('fa42fc03a000'), 0x60db7696)   # gauge panel 0x60db768f: movbu (1020,a2),d0; cmp 0,d0
DRAW = (0x60d09f84, bytes.fromhex('5d141bf80510'), 0x60d09f8a)    # icon draw: mov (20,sp),a1; exth d3; mov (16,a1),d1
PANEL_DONE = 0x60db76ed                            # the panel's `ret [a2],8`
BAR_RECT = 0x61fbefd4                              # pointer to the stock bar's box {s16 x0, y0, x1, y1}
# stock routines: address, the register list and frame of every stock call to it
SVC = dict(ep7_set_image=(0x60d48dbf, '[d2,d3,a2,a3],24'), ep7_set_palette=(0x60e847ae, '[d2,d3,a2],16'),
           ep7_set_visible=(0x60e84549, '[d2,d3,a2],16'), ep7_select_icon=(0x60e8456d, '[d2,a2],12'),
           ep7_set_rect=(0x60e8465e, '[d2,d3,a2,a3],48'), ep7_gauge_hide=(0x60db88dd, '[d2,d3,a2,a3],20'),
           ep7_gd_offset=(0x60d10d06, '[],4'), ep7_gd_intersect=(0x60d10c63, '[d2,d3,a2,a3],32'),
           ep7_gd_fill=(0x60d0ca9a, '[d2,d3,a2,a3],60'))
PROP = (0x6005e971, '[d2,d3],12')                 # the settings getter: d0 = key, d1 = index, a0 = 0 -> d0
SID, KEY, SID_KEYS = 1120, 0x5281, 0x604d6c14      # the setting, its key, the table {u16 key, u16 index} by setting
NEG = 1 << 5                                       # bit n: the angle of form n (2 landscape, 3 and 4 portrait, 5 upside down) is negated
PAL = dict(pal=6, pal_stock=15, white=0x53, green=0x07, dark=0x2b)   # palette 6's indices; 15 = the bar widget's own
PAL_MAPS = (0x6111f944, 0x61120244)                # the index maps of palettes 6 and 15 (table 0x61122904, 12 B a palette)
GEO = dict(mark=0x4c, markv=0x4d, w=520, h=180, wv=460, gap=40, len=240, lenv=200)
STEPS = 201
# the menu: strings Level Gauge, Style 1, Style 2, Line up the image; in place of Apply Settings to EVF, Off, On and its two helps
S_LABEL, S_V0, S_V1, S_HELP = 0x362, 0x62f, 0x630, 0x4f8
O_LABEL, O_V0, O_V1, O_H0, O_H1 = 0xbdd, 0x5ae, 0xc6, 0xbde, 0xbdf
INFO = (0x611bfdd8, 0x611cd544)                    # setting 1120's item-info records (36 B) in the two menu trees
POPUP = (0x611dab00, 0x611dab08, 0x611dab20)       # its pop-up: the title label, the two values {u32 value, label}, the two helps
GRID_ROWS = (1118, 155, 1120)


def menu_words(im):
    """[(address, the u16 there, the u16 it gets)]: the string numbers of the row, its values and its pop-up."""
    u = lambda fmt, a: struct.unpack_from(fmt, im, a - BASE)
    out = []
    for rec in INFO:
        sid, kind, label, strings, vals, n, z, text, pop, npop = u('<IHHIIIIIII', rec)
        if (sid, kind, n & 0xffff, npop & 0xffff) != (SID, 4, 2, 2):
            raise SystemExit(f'{rec:#x}: not setting {SID}\'s item-info record')
        out.append((rec + 6, O_LABEL, S_LABEL))
        for lst in (vals, pop):
            if [u('<IH', lst + 12 * j) for j in range(2)] != [(0, 4), (1, 4)] or im.count(struct.pack('<I', lst)) != 1:
                raise SystemExit(f'{lst:#x}: not a value list of its own')
            out += [(lst + 6, O_V0, S_V0), (lst + 18, O_V1, S_V1)]
    title, vals, helps = POPUP
    if any(im.count(struct.pack('<I', a)) != 1 for a in POPUP) or [u('<IH', a + 12 * j) for a in (vals, helps) for j in range(2)] != [(0, 4), (1, 4)] * 2:
        raise SystemExit('the pop-up of setting 1120: not as studied')
    out += [(title + 2, O_LABEL, S_LABEL), (vals + 6, O_V0, S_V0), (vals + 18, O_V1, S_V1), (helps + 6, O_H0, S_HELP), (helps + 18, O_H1, S_HELP)]
    return out


def sec(x):
    return next(n for n, a, b in SECTIONS if a <= x < b)


def loads_before(code_at, hook_at):
    """True when the section of code_at is the section of hook_at or one that loads before it."""
    return ORDER.index(sec(code_at)) <= ORDER.index(sec(hook_at))


def put(spec, stock, a, new, why):
    """Bytes inside an edit of the spec go into that edit, the others into a new edit."""
    over = [e for e in spec['edits'] if e['kind'] == '0x100' and e['addr'].startswith('0x')
            and int(e['addr'], 16) < a + len(new) and a < int(e['addr'], 16) + len(e['new']) // 2]
    if not over:
        spec['edits'].append(dict(kind='0x100', addr=hex(a), expect=stock[a - BASE:a - BASE + len(new)].hex(), new=new.hex(), source=SRC,
                                  why=f'level_line: {why}'))
        return
    e, = over
    a0 = int(e['addr'], 16)
    if not a0 <= a or a + len(new) > a0 + len(e['new']) // 2:
        raise SystemExit(f'{a:#x}: not inside the edit at {a0:#x}')
    buf = bytearray.fromhex(e['new'])
    buf[a - a0:a - a0 + len(new)] = new
    e.update(new=bytes(buf).hex(), why=e['why'] + f' [level_line: {why}]')


def build_code():
    src = (HERE / 'll.s.in').read_text()
    for k, v in dict(s_model=MODEL[0], s_panel=PANEL[0], s_draw=DRAW[0], bar_rect=BAR_RECT, key=KEY, sid=SID, neg=NEG, **PAL, **GEO).items():
        src = src.replace('{%s:#x}' % k, hex(v)).replace('{%s}' % k, hex(v) if v > 4096 else str(v))
    src = src.replace('{ptrs}', '\n'.join(' .long ll_hdr' for _ in range(STEPS))).replace('{ptrs_v}', '\n'.join(' .long ll_hdr_v' for _ in range(STEPS)))
    src = src.replace('{tan}', '\n'.join(' .short %d' % round(math.tan(math.radians(0.2 * i)) * 65536) for i in range(STEPS // 2 + 1)))
    out, sy, _ = ST.assemble(src, dict(ep7_model_back=MODEL[2], ep7_panel_back=PANEL[2], ep7_panel_done=PANEL_DONE, ep7_draw_back=DRAW[2], ep7_prop=PROP[0],
                                       **{k: v[0] for k, v in SVC.items()}), {'.ll': LL, '.llp': LLP, '.llq': LLQ})
    if any(len(out[k]) > r[1] - r[0] for k, r in (('.ll', LL), ('.llp', LLP), ('.llq', LLQ))):
        raise SystemExit('.ll, .llp or .llq is full')
    return out, sy


def apply(spec):
    stock = STOCK.read_bytes()
    spec = copy.deepcopy(spec)
    im = ST.img_of(spec, stock)
    o = lambda a: a - BASE
    if 'level_line' in spec or 'grid_page' not in spec:
        raise SystemExit('level_line: once, after grid_page')
    mode, rows, n = GP.grid_mode(im)
    if n != 2 or struct.unpack_from('<3H', im, o(rows)) != GRID_ROWS or struct.unpack_from('<HH', stock, o(SID_KEYS + 4 * SID)) != (KEY, 0):
        raise SystemExit('the Grid Settings page or the key of setting 1120: not as studied')
    words = menu_words(im)
    if any(struct.unpack_from('<H', im, o(a))[0] != old or im[o(a):o(a) + 2] != stock[o(a):o(a) + 2] for a, old, _ in words):
        raise SystemExit('the strings of setting 1120: not stock')
    for site, old, _ in (MODEL, PANEL, DRAW):
        if im[o(site):o(site) + 6] != old:
            raise SystemExit(f'{site:#x}: not stock')
    for lo, hi in (LL, LLP, LLQ):
        if not HOLE[0] <= lo - 16 < hi + 16 <= HOLE[1] or set(stock[o(lo - 16):o(hi + 16)]) != {0xff} \
                or im[o(lo - 16):o(hi + 16)] != stock[o(lo - 16):o(hi + 16)] or BK.refs_into(im, lo - 16, hi + 16):
            raise SystemExit(f'{lo:#x}: not unused resident space')
    out, sy = build_code()
    code = out['.ll']
    for site, _, _ in (MODEL, PANEL, DRAW):            # a hook may only reach code of its own section or of one loaded before it
        if not all(loads_before(c, site) for c in (LL[0], PROP[0], *(v[0] for v in SVC.values()))):
            raise SystemExit('a hook reaches code of a section that loads after its own')
    put(spec, stock, LL[0], code, f'.ll ({len(code)} B, the resident image\'s unused run): ll_model, ll_panel, ll_show, ll_restore, ll_draw, ll_paint, ll_which, ll_bar, ll_fill, fill_rect, ll_tan, ll_geo')
    put(spec, stock, LLP[0], out['.llp'], f'.llp ({len(out[".llp"])} B, the same run): ll_ptrs ({STEPS} x ll_hdr), ll_hdr')
    put(spec, stock, LLQ[0], out['.llq'], f'.llq ({len(out[".llq"])} B, the same run): ll_ptrs_v ({STEPS} x ll_hdr_v), ll_hdr_v')
    put(spec, stock, mode + 8, struct.pack('<H', 3), 'column mode 120 (Grid Settings): its 3 rows')
    for a, old, new in words:
        put(spec, stock, a, struct.pack('<H', new), f'setting {SID} in the menu: string {old:#x} -> {new:#x}')
    for (site, _, _), name, what in ((MODEL, 'll_model', 'the gauge builder'), (PANEL, 'll_panel', 'the gauge panel'), (DRAW, 'll_draw', 'the icon draw routine')):
        put(spec, stock, site, b'\xdc' + struct.pack('<i', sy[name] - site) + b'\xcb', f'{what}: jmp {name}, nop')
    spec['level_line'] = dict(built_by=SRC, setting=SID, regions=[[hex(LL[0]), len(code)], [hex(LLP[0]), len(out['.llp'])], [hex(LLQ[0]), len(out['.llq'])]], symbols={k: hex(v) for k, v in sy.items() if k.startswith('ll_') or k == 'fill_rect'})
    return spec


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('spec', type=Path)
    ap.add_argument('--out', type=Path, required=True)
    a = ap.parse_args()
    spec = apply(json.loads(a.spec.read_text()))
    a.out.parent.mkdir(parents=True, exist_ok=True)
    a.out.write_text(json.dumps(spec, indent=1))
    print(json.dumps(spec['level_line']))
