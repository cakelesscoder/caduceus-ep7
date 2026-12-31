#!/usr/bin/env python3
"""small_target: AF area Small, one focus point with a smaller focus area than Single. docs/SMALL_TARGET.md.

  python3 -I patches/small_target/build.py BASE.json --out NEW.json
  python3 -I patches/small_target/verify.py BASE.json NEW.json

Ported from feature_small_target of Caduceus for the E-M10 Mark IV (hessius/Caduceus-EM10IV, pull request 185 by
jbierling, Apache-2.0); see NOTICE. Of that module this layer has the value, the window sizes, the screens' table rows, the icon and
the boxes; its grid of the AF target screen is not ported.

The firmware has the AF area's value 2 (setting 163: 0 all, 1 single, 2 small, 3 group), the small-target flag
(setting 1557) and the AF driver's small windows; the validator record of setting 163 lists three values. Data and
immediates only:
  - the validator record points at the stock rows that have the four values;
  - the AF driver's small focus and evaluation windows and the box the AF routine draws get the size WINDOW;
  - in the screens' tables {value, result} the row of value 4 (five points, which this body cannot choose) becomes
    the row of Small with the result of Single; in the icon table with result 3, whose picture slots (an empty
    picture in stock) get the icon's number.
Code and pictures (st.s.in, .st in the resident image's unused 0xff run): the picture lookup answers four numbers
above the stock ones (the icon, a yellow box, corners, a frame, each 29 x 29 but the icon), and three `jmp` hooks
where a target's box is set swap Single's box pictures for these and make the box's rect 29 x 29 while setting
1557 is 1. Two more hooks in the AF driver give the touch frame's smallest step (14x, 46 x 34) the window of Small
while the driver's small-target flag is 1, and a hook at the start of the routine that takes the touch frame's rect
into the live-view model makes that rect as much smaller.
"""
import argparse, copy, importlib.util, json, struct, sys
from itertools import groupby
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SRC = 'patches/small_target'


def _load(name, path):
    s = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(s); sys.modules[name] = m; s.loader.exec_module(m)
    return m


BK = _load('ep7_bk_build_st', ROOT / 'patches/ae_bkt/build.py')
ST, STOCK, BASE = BK.ST, BK.STOCK, BK.BASE
HERE = Path(__file__).resolve().parent

AREA, SMALL_FLAG = 163, 1557                       # AF area, small target (0 / 1)
SMALL, FIVE = 2, 4
# setting 163's validator record {key, member rows (64 B each), values, bytes | element size << 16, type}
VREC = 0x604ccfb8
VREC_STOCK = (0x8000a3, 0x604bec3c, 0x604ae1fc, 0x4000c0, 0x600)
VREC_NEW = (0x8000a3, 0x604ba03c, 0x604490ac, 0x400100, 0x600)   # stock rows with the four values
ROWS = {3: (2, 0), 0: (0, 0), 1: (1, 0), 2: (1, 1)}             # value: the row's {163, 1557}
LINK = 0x60430d92                                  # {163, 163, 1557, 3200}
# AF driver, 640 x 480 units: the small windows are 34 x 34 in stock (Single: 47 x 33 focus, 46 x 30 evaluation)
WINDOW, WINDOW_STOCK = 26, 34
WINDOW_SITES = ((0x60662cce, 0x8f, 'focus window, height'),       # mov imm8,d3
                (0x60662cd0, 0x9f, 'focus window, width'),        # mov imm8,a3
                (0x6068637a, 0x8a, 'evaluation window, both sides'))   # mov imm8,d2
# the box the AF routine draws (230 x 160): the stock small box is 180 x 180; by WINDOW 26 it is 130 x 130
DRAWN_SITES = ((0x6087a592, 25, 50, 'left'), (0x6087a59a, -10, 15, 'top'), (0x6087a5a0, -25, -50, 'right'), (0x6087a5a9, 10, -15, 'bottom'))
# the screens' tables {u32 value, u32 result}
TABLES4 = (0x61162820, 0x6116db24, 0x61170c94, 0x6118db74, 0x6116da14, 0x61170b84, *range(0x61162008, 0x61162468, 32))
TABLES3 = (0x6118d8dc,)
ICON_TABLE = 0x61162868                            # result = 1 + the area's icon on the AF target screen; 3 = the slots below
ICON_SLOTS, ICON_SLOT_STOCK = (0x6105dd60, 0x6105f270), 0x14ab   # the picture of result 3: an empty one in stock

HOLE = (0x600c8010, 0x600d0000)                    # the resident image's unused 0xff run
STR = (0x600cb90c, 0x600cbce8)                     # .st; 16 B of 0xff kept on both sides
STP = (0x600cede0, 0x600cf0c4)                     # .stp: the icon's picture, st_frame; the same
UNCACHED = 0x40000000                              # 0x6xxxxxxx is 0xaxxxxxxx without the cache; the OSD engine reads pictures there
RID0, PICTURES = 0x7e10, 0x1d98                    # our first picture number; the stock pictures' count
BOX = 29                                           # 26 units on the AF points' grid of 51 x 37 pixels
# stock pictures of one target {first, last} -> ours: the yellow box, the corners, the frame
BOXES = ((0x14e8, 0x14ef, 1), (0x15dc, 0x15df, 2), (0x15e0, 0x15e3, 3), (0x1850, 0x1854, 2), (0x1aca, 0x1ace, 3))
YELLOW, FRAME, CORNER, CORNER_SHADOW = 0x55, 0x56, 0x7c, 0x7e   # the colours of pictures 0x14e8, 0x15e0, 0x15dc
BOX_LINE, CORNER_ARM = 3, 6
ICON_W, ICON_H, ICON_FILL, ICON_EDGE = 44, 32, 0x04, 0x10        # as picture 0x435, Single's icon
ICON_SHAPE = """
#####..............#####............
#####..............#####............
###..................###............
###..................###............
###..................###............
###..................###............
###..................###............
###..................###............
###..................###............
###..................###............
###.......####.......###............
###.......####.......###............
###.......####.......###.....#####..
###.......####.......###....#######.
###..................###....##...##.
###..................###....###.....
###..................###.....#####..
###..................###.......####.
###..................###....##...##.
###..................###....#######.
#####..............#####.....#####..
#####..............#####............
"""
# the sites: 6 stock bytes each, and where they go on
BITMAP = (0x60d10ba1, bytes.fromhex('811da500c906'), dict(ep7_bitmap_none=0x60d10ba7, ep7_bitmap_next=0x60d10bab, ep7_bitmap_end=0x60d10bb5))
BOX_A = (0x60dc4c1d, bytes.fromhex('821eaa01c818'), dict(ep7_a_next=0x60dc4c23, ep7_a_none=0x60dc4c39))
BOX_B = (0x60dc5e42, bytes.fromhex('aa01c8185c18'), dict(ep7_b_next=0x60dc5e48, ep7_b_none=0x60dc5e5c))
BOX_C = (0x60dc614f, bytes.fromhex('821eaa01c818'), dict(ep7_c_next=0x60dc6155, ep7_c_none=0x60dc616b))
# the touch frame's focus window at its smallest step, in the AF driver's two ladders by magnification: `mov 46,..; mov 34,..; bra`
TOUCH_A = (0x60663b90, bytes.fromhex('8a2e8522ca40'), dict(ep7_ta_next=0x60663bd4))
TOUCH_B = (0x606644cc, bytes.fromhex('9a2e8f22ca07'), dict(ep7_tb_next=0x606644d7))
# the touch frame's rect on its way into the live-view model: the routine's first 6 B, where it goes on, and the AF driver's
# copies of the touch frame's state (1 = shown) and magnification x 100
FRAME_FN = (0x60e3e3b3, bytes.fromhex('47084310f1e2'), dict(ep7_frame_next=0x60e3e3b9))
FRAME_STATE, FRAME_MAG = 0xa2787d86, 0xa2787d84
SMALL_BYTE = 0xa2787ab7                            # the AF driver's small-target flag (its focus window reads it at 0x60662cbe)
SITES = (('st_bitmap', BITMAP), ('st_box_a', BOX_A), ('st_box_b', BOX_B), ('st_box_c', BOX_C), ('st_touch_a', TOUCH_A), ('st_touch_b', TOUCH_B), ('st_frame', FRAME_FN))
SETTINGS = (0x607f9062, '[],4')                    # the settings object: (a0) its table, +8 the getter (d0 = setting, a1 = &value)


def pictures():
    """The four pictures as rows of colour numbers: the icon, the yellow box, the corners, the frame."""
    shape = ICON_SHAPE.split()
    px = {(x + 4, y + 5) for y, r in enumerate(shape) for x, c in enumerate(r) if c == '#'}
    edge = {(x + a, y + b) for x, y in px for a in (-1, 0, 1) for b in (-1, 0, 1)}
    icon = [[ICON_FILL if (x, y) in px else ICON_EDGE if (x, y) in edge else 0 for x in range(ICON_W)] for y in range(ICON_H)]
    frame = lambda colour: [[colour if min(x, y, BOX - 1 - x, BOX - 1 - y) < BOX_LINE else 0 for x in range(BOX)] for y in range(BOX)]
    w = BOX - 1                                    # the corners' lines, with a shadow one pixel to the right and below
    line = {(x, y) for x in range(w) for y in range(w)
            if (x in (0, w - 1) and min(y, w - 1 - y) < CORNER_ARM) or (y in (0, w - 1) and min(x, w - 1 - x) < CORNER_ARM)}
    corners = [[CORNER if (x, y) in line else CORNER_SHADOW if (x - 1, y - 1) in line else 0 for x in range(BOX)] for y in range(BOX)]
    return [icon, frame(YELLOW), corners, frame(FRAME)]


def encode(rows):
    """The OSD engine's run format 0x0b of the stock box pictures: 4 B {height - 1, width - 1 (12 bits each), 0x0b}, then
    tokens colour << 4 | run - 1 of 12 bits, five to a 64-bit word; no run crosses a row's end."""
    w, h = len(rows[0]), len(rows)
    tokens = [colour << 4 | min(n, 16) - 1 for row in rows for colour, run in ((c, len(list(g))) for c, g in groupby(row)) for n in range(run, 0, -16)]
    out = bytes([h - 1 & 0xff, h - 1 >> 8 | (w - 1 & 0xf) << 4, w - 1 >> 4, 0x0b])
    for i in range(0, len(tokens), 5):
        group = tokens[i:i + 5]
        out += sum(t << 12 * k for k, t in enumerate(group)).to_bytes(8 if len(group) == 5 else (12 * len(group) + 7) // 8, 'little')
    return out


def build_code():
    src = (HERE / 'st.s.in').read_text()
    pics = pictures()
    for k, v in dict(s_bitmap=BITMAP[0], s_a=BOX_A[0], s_b=BOX_B[0], s_c=BOX_C[0], s_ta=TOUCH_A[0], s_tb=TOUCH_B[0], flag=SMALL_BYTE, window=WINDOW, s_fr=FRAME_FN[0], fstate=FRAME_STATE, fmag=FRAME_MAG,
                     kx=round((46 - WINDOW) / 2 / 46 * 65536), ky=round((34 - WINDOW) / 2 / 34 * 65536), rid0=RID0, nrid=len(pics), box_w=BOX, box_h=BOX).items():
        src = src.replace('{%s:#x}' % k, hex(v)).replace('{%s}' % k, hex(v) if v > 4096 else str(v))
    src = src.replace('{boxes}', '\n'.join(f' .short {lo:#x}, {hi:#x}, {RID0 + i:#x}, 0' for lo, hi, i in BOXES))
    data, heads = [], []
    for i, rows in enumerate(pics):
        p = encode(rows)
        data.append((' .section .stp,"ax"\n' if i == 0 else '') + f'st_pic{i}:\n .byte ' + ','.join(map(str, p)) + '\n .balign 4' + ('\n .section .st' if i == 0 else ''))
        heads.append(f'st_hdr{i}:\n .short 14, {len(rows[0])}, {len(rows)}, 8, 0, 0\n .long {len(p)}, st_pic{i} + {UNCACHED:#x}, 0')
    src = src.replace('{pics}', '\n'.join(data + heads) + '\nst_ptrs:\n' + '\n'.join(f' .long st_hdr{i}' for i in range(len(pics))))
    syms = dict(ep7_settings=SETTINGS[0])
    for _, (_, _, d) in SITES:
        syms.update(d)
    out, sy, _ = ST.assemble(src, syms, {'.st': STR, '.stp': STP})
    if len(out['.st']) > STR[1] - STR[0] or len(out['.stp']) > STP[1] - STP[0]:
        raise SystemExit(f'.st or .stp is full: {len(out[".st"])}, {len(out[".stp"])} B')
    return out, sy


def u(fmt, b, a):
    return struct.unpack_from(fmt, b, a - BASE)


def table_edits(im):
    """[(address of the row of value 4, its 8 stock bytes, the row of Small)]."""
    out = []
    for t, n in [(t, 4) for t in (*TABLES4, ICON_TABLE)] + [(t, 3) for t in TABLES3]:
        rows = [u('<II', im, t + 8 * i) for i in range(n)]
        keys = [k for k, _ in rows]
        if keys.count(FIVE) != 1 or keys.count(1) != 1 or SMALL in keys:
            raise SystemExit(f'table {t:#x}: not as studied')
        i = keys.index(FIVE)
        out.append((t + 8 * i, struct.pack('<II', *rows[i]), struct.pack('<II', SMALL, 3 if t == ICON_TABLE else dict(rows)[1])))
    return out


def apply(spec):
    stock = STOCK.read_bytes()
    spec = copy.deepcopy(spec)
    im = ST.img_of(spec, stock)
    if 'small_target' in spec:
        raise SystemExit('small_target: once')
    values = u('<4I', im, VREC_NEW[2])
    if u('<5I', im, VREC) != VREC_STOCK or u('<4H', im, LINK) != (AREA, AREA, SMALL_FLAG, 3200) or sorted(values) != [0, 1, 2, 3] \
            or [u('<16I', im, VREC_NEW[1] + 64 * i) for i in range(4)] != [ROWS[v] + (0,) * 14 for v in values] \
            or sorted(u('<3I', im, VREC_STOCK[2])) != [0, 1, 3]:
        raise SystemExit('setting 163: its validator record or the rows of the four values are not as studied')
    edits = [(VREC, struct.pack('<5I', *VREC_STOCK), struct.pack('<5I', *VREC_NEW), 'setting 163: the rows of four values, Small among them')]
    for a, op, why in WINDOW_SITES:
        edits.append((a, bytes([op, WINDOW_STOCK]), bytes([op, WINDOW]), f'{why}: {WINDOW_STOCK} -> {WINDOW}'))
    for a, old, new, why in DRAWN_SITES:
        edits.append((a + 1, bytes([old & 0xff]), bytes([new & 0xff]), f'the drawn box, {why}: {old:+d} -> {new:+d}'))
    edits += [(a, old, new, 'a screen\'s table: the row of value 4 -> Small, with the result of Single (the icon table: 3)') for a, old, new in table_edits(im)]
    edits += [(a, struct.pack('<I', ICON_SLOT_STOCK), struct.pack('<I', RID0), 'the icon of result 3: ours') for a in ICON_SLOTS]
    o = lambda a: a - BASE
    for lo, hi in (STR, STP):
        if not HOLE[0] <= lo - 16 < hi + 16 <= HOLE[1] or set(stock[o(lo - 16):o(hi + 16)]) != {0xff} \
                or im[o(lo - 16):o(hi + 16)] != stock[o(lo - 16):o(hi + 16)] or BK.refs_into(im, lo - 16, hi + 16):
            raise SystemExit(f'{lo:#x}: not unused resident space')
    if u('<I', im, ICON_TABLE + 8 * 2) != (FIVE,) or max(hi for _, hi, _ in BOXES) >= PICTURES or RID0 < PICTURES:
        raise SystemExit('the icon table or the picture numbers: not as studied')
    out, sy = build_code()
    code, icon = out['.st'], out['.stp']
    edits.append((STR[0], stock[o(STR[0]):o(STR[0]) + len(code)], code, f'.st ({len(code)} B, the resident image\'s unused run): st_bitmap, st_box_a/b/c, st_shrink, st_touch_a/b, st_boxes, the boxes\' pictures, the headers, st_ptrs'))
    edits.append((STP[0], stock[o(STP[0]):o(STP[0]) + len(icon)], icon, f'.stp ({len(icon)} B, the same run): the icon\'s picture, st_frame'))
    edits += [(site, old, b'\xdc' + struct.pack('<i', sy[name] - site) + b'\xcb', f'jmp {name}, nop') for name, (site, old, _) in SITES]
    for a, old, new, why in edits:
        if im[a - BASE:a - BASE + len(old)] != old or stock[a - BASE:a - BASE + len(old)] != old:
            raise SystemExit(f'{a:#x}: not stock')
        spec['edits'].append(dict(kind='0x100', addr=hex(a), expect=old.hex(), new=new.hex(), source=SRC, why=f'small_target: {why}'))
    spec['small_target'] = dict(built_by=SRC, window=WINDOW, edits=len(edits), regions=[[hex(STR[0]), len(code)], [hex(STP[0]), len(icon)]], symbols={k: hex(v) for k, v in sy.items() if k.startswith('st_')})
    return spec


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('spec', type=Path)
    ap.add_argument('--out', type=Path, required=True)
    a = ap.parse_args()
    spec = apply(json.loads(a.spec.read_text()))
    a.out.parent.mkdir(parents=True, exist_ok=True)
    a.out.write_text(json.dumps(spec, indent=1))
    print(json.dumps(spec['small_target']))
