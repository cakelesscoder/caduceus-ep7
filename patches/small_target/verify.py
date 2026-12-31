#!/usr/bin/env python3
"""small_target checks (static, offline). docs/SMALL_TARGET.md.

  python3 -I patches/small_target/verify.py BASE.json NEW.json

  R  reproducible: NEW == small_target.apply(BASE).
  D  delta: the BASE and NEW images differ only in the layer's edits; no two edits of NEW overlap.
  V  the value: setting 163's validator record names four rows of 64 B and four values; the rows give {163, 1557} =
     all (0, 0), single (1, 0), small (1, 1), group (2, 0); the link record pairs 163 with 1557.
  W  the windows: the three sites are `mov WINDOW,d3`, `mov WINDOW,a3`, `mov WINDOW,d2`, the four of the drawn box
     `add +-(230 - 5 x WINDOW) / 2, ..` (left, right) and `add +-(160 - 5 x WINDOW) / 2, ..` (top, bottom).
  T  the tables: each of the 43 has one row for each of the values 0..3 of its stock rows (0, 1, 3 and the row that
     was 4's), and Small's result is Single's; in the icon table it is 3, and the two slots of that result's
     picture hold the icon's number.
  C  code: .st and .stp in NEW are st.s.in as assembled; each of the seven hooks is `jmp` to its routine and a nop
     over the 6 stock bytes, which the routine holds at its start (st_box_b: around its call); the far jumps are the
     places the sites name; the only far call is the settings object's with the register list and frame of every
     stock call to it; the sites are in section 6, the code in the resident image; st_boxes lists stock picture
     numbers and ours. st_touch_a / b (sites in section 4): the flag's read, then the site's two loads or the same
     two with WINDOW, and a jmp to the site's `bra` target.
  P  pictures: the four headers are {14, width, height, 8, 0, 0, bytes, the picture's address without the cache, 0};
     st_ptrs names them; each picture, decoded by tools/osd_extract.py, is the icon (44 x 32, colours of picture
     0x435), the yellow box, the corners and the frame (29 x 29, colours of pictures 0x14e8, 0x15dc, 0x15e0); the
     stock pictures of st_boxes exist and number 0x14ab is an empty one.
  F  st_frame interpreted on rects of the touch frame: with the flag 1, the frame shown and magnification 1400 a
     rect of 46 x 34 units (in any scale) becomes one of WINDOW x WINDOW around the same middle, to a unit; in
     every other state no byte of the rect changes; d0, a0, a1 are as on entry, a2 = d0, the routine's two stores
     of its first instructions are made, and it leaves to the routine's fourth instruction.
"""
import importlib.util, json, re, struct, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]


def _load(name, path):
    s = importlib.util.spec_from_file_location(name, path); m = importlib.util.module_from_spec(s); sys.modules[name] = m; s.loader.exec_module(m); return m


L = _load('ep7_st_build_v', HERE / 'build.py')
SB3 = _load('ep7_st_blob_v', ROOT / 'patches/high_res/blob.py').SB3
ST, BASE, u = L.ST, L.BASE, L.u


def fail(msg):
    raise SystemExit('FAILED ' + msg)


def main(base_p, new_p):
    stock = L.STOCK.read_bytes()
    base, new = json.loads(Path(base_p).read_text()), json.loads(Path(new_p).read_text())
    if L.apply(base) != new:
        fail('R: NEW is not small_target.apply(BASE)')
    print('R ok')
    bi, ni = ST.img_of(base, stock), ST.img_of(new, stock)
    own = [(int(e['addr'], 16), len(e['new']) // 2) for e in new['edits'] if e.get('source') == L.SRC]
    diff = [i + BASE for i in range(len(bi)) if bi[i] != ni[i]]
    if not diff or any(not any(a <= d < a + n for a, n in own) for d in diff):
        fail('D: a change outside the layer\'s edits')
    spans = sorted((int(e['addr'], 16), int(e['addr'], 16) + len(e['new']) // 2) for e in new['edits'] if e['kind'] == '0x100' and e['addr'].startswith('0x'))
    if any(b0 < a1 for (a0, a1), (b0, b1) in zip(spans, spans[1:])):
        fail('D: edits overlap')
    print(f'D ok ({len(diff)} bytes in {len(own)} edits)')

    key, rows, values, size, typ = u('<5I', ni, L.VREC)
    vals = u('<4I', ni, values)
    got = {v: u('<16I', ni, rows + 64 * i) for i, v in enumerate(vals)}
    if (key, size, typ) != (0x800000 | L.AREA, 0x40 << 16 | 4 * 64, 0x600) or got != {v: r + (0,) * 14 for v, r in L.ROWS.items()} \
            or u('<4H', ni, L.LINK) != (L.AREA, L.AREA, L.SMALL_FLAG, 3200) or any(stock[a - BASE] != ni[a - BASE] for a in range(rows, rows + 256)):
        fail('V: setting 163')
    print('V ok')

    w = L.WINDOW
    one = lambda a: ' '.join(SB3.disasm(ni[a - BASE:a - BASE + 8], a, a + 2)[0][1:])
    if [one(a) for a, _, _ in L.WINDOW_SITES] != [f'mov {w},d3', f'mov {w},a3', f'mov {w},d2']:
        fail('W: the windows')
    dx, dy = (230 - 5 * w) // 2, (160 - 5 * w) // 2
    if [int(one(a).split()[1].split(',')[0]) for a, _, _, _ in L.DRAWN_SITES] != [dx, dy, -dx, -dy] or any(not one(a).startswith('add ') for a, _, _, _ in L.DRAWN_SITES):
        fail('W: the drawn box')
    print(f'W ok ({w} x {w}; drawn {5 * w} x {5 * w})')

    n = 0
    for t, k in [(t, 4) for t in (*L.TABLES4, L.ICON_TABLE)] + [(t, 3) for t in L.TABLES3]:
        old, cur = [u('<II', stock, t + 8 * i) for i in range(k)], [u('<II', ni, t + 8 * i) for i in range(k)]
        want = [(L.SMALL, 3 if t == L.ICON_TABLE else dict(old)[1]) if key_ == L.FIVE else (key_, r) for key_, r in old]
        if cur != want or len({key_ for key_, _ in cur}) != k:
            fail(f'T: table {t:#x}')
        n += 1
    if any(u('<I', ni, a)[0] != L.RID0 or u('<I', stock, a)[0] != L.ICON_SLOT_STOCK for a in L.ICON_SLOTS):
        fail('T: the icon\'s slots')
    print(f'T ok ({n} tables)')

    out, sy = L.build_code()
    code, icon = out['.st'], out['.stp']
    o = lambda a: a - BASE
    if ni[o(L.STR[0]):o(L.STR[0]) + len(code)] != code or ni[o(L.STP[0]):o(L.STP[0]) + len(icon)] != icon:
        fail('C: the code or the pictures')
    ins = SB3.disasm(code, L.STR[0], sy['st_boxes'])
    fins = SB3.disasm(icon[sy['st_frame'] - L.STP[0]:], sy['st_frame'], L.STP[0] + len(icon))
    fins = fins[:next(i for i, (a, op, args) in enumerate(fins) if op == 'jmp') + 1]       # to its jmp; padding follows
    text = [(a, f'{op} {args}'.strip()) for a, op, args in ins + fins]
    far = lambda t: not L.STR[0] <= t < L.STR[0] + len(code)
    want_j = sorted(v for name, (_, _, d) in L.SITES for v in d.values() for _ in range(2 if name.startswith('st_touch') else 1))
    if sorted(int(t.split()[1], 16) for _, t in text if t.startswith('jmp ')) != want_j:
        fail('C: the far jumps')
    calls = [t for _, t in text if t.startswith('call ') and far(int(t.split()[1].split(',')[0], 16))]
    if calls != [f'call {L.SETTINGS[0]:#x},{L.SETTINGS[1]}'] or [t for _, t in text if t.startswith('calls')] != ['calls (a2)']:
        fail(f'C: the far calls {calls}')
    np = L.BK.np
    d = np.frombuffer(stock, np.uint8).astype(np.int64)
    disp = d[1:-7] | (d[2:-6] << 8) | (d[3:-5] << 16) | (d[4:-4] << 24)
    disp = np.where(disp >= 1 << 31, disp - (1 << 32), disp)
    conv = {(int(d[i + 5]), int(d[i + 6])) for i in np.nonzero((d[:-8] == 0xdd) & (np.arange(len(d) - 8) + BASE + disp == L.SETTINGS[0]))[0]}
    if conv != {(0, 4)}:
        fail(f'C: the stock calls of the settings object {conv}')
    for name, (site, old, places) in L.SITES:
        if name == 'st_frame':
            end = L.STP[0] + len(icon)
            if ni[o(site):o(site) + 6] != b'\xdc' + struct.pack('<i', sy[name] - site) + b'\xcb' or stock[o(site):o(site) + 6] != old or not 0x60ba7000 <= site < 0x61243000 \
                    or places != dict(ep7_frame_next=site + 6) or (f'jmp {site + 6:#x}' not in [t for _, t in text if _ >= sy[name]]) \
                    or [t for _, t in text if _ >= sy[name]][-4 - [t for _, t in text if _ >= sy[name]][::-1].index(f'jmp {site + 6:#x}') + 0:][:3] != ['mov a1,(8,sp)', 'mov a0,(16,sp)', 'mov d0,a2']:
                fail('C: st_frame')
            continue
        touch = name.startswith('st_touch')
        lo, hi = (0x605baa00, 0x60748000) if touch else (0x60ba7000, 0x61243000)      # section 4 (the AF driver), section 6
        if ni[o(site):o(site) + 6] != b'\xdc' + struct.pack('<i', sy[name] - site) + b'\xcb' or stock[o(site):o(site) + 6] != old \
                or not lo <= site < hi or any(not lo <= v < hi for v in places.values()):
            fail(f'C: the hook at {site:#x}')
        if touch:
            # the site is two loads and a `bra`; the routine holds the two loads before a jmp to the bra's target, and the same two with WINDOW
            nxt, = places.values()
            body = [t for a, t in text if sy[name] <= a < sy[name] + 28]
            regs = [SB3.disasm(old[i:i + 2], 0, 2)[0][2].split(',')[1] for i in (0, 2)]
            if old[4] != 0xca or nxt != site + 4 + old[5] or body != [f'movbu ({L.SMALL_BYTE:#x}),d0', 'cmp 1,d0', f'beq {sy[name] + 19:#x}', f'mov 46,{regs[0]}', f'mov 34,{regs[1]}',
                                                                      f'jmp {nxt:#x}', f'mov {L.WINDOW},{regs[0]}', f'mov {L.WINDOW},{regs[1]}', f'jmp {nxt:#x}']:
                fail(f'C: {name}: {body}')
            continue
        at = sy[name] - L.STR[0]
        nxt = [v for k, v in places.items() if k.endswith('_next')][0]
        if name == 'st_box_b':
            if code[at:at + 2] != old[:2] or f'mov (24,sp),a0' not in [t for a, t in text if sy[name] <= a < sy['st_box_c']]:
                fail('C: st_box_b does not hold its site\'s instructions')
        elif code[at:at + 4] != old[:4]:
            fail(f'C: {name} does not start with its site\'s instructions')
        if (places['ep7_bitmap_none'] if name == 'st_bitmap' else nxt) != site + 6:
            fail(f'C: {name} goes on at {nxt:#x}')
    if not 0x60020020 <= L.STR[0] < 0x600d7800 or not 0x60020020 <= L.STP[0] < 0x600d7800:
        fail('C: sections')
    boxes = [struct.unpack_from('<4H', code, sy['st_boxes'] - L.STR[0] + 8 * i) for i in range(len(L.BOXES) + 1)]
    if boxes != [(lo, hi, L.RID0 + i, 0) for lo, hi, i in L.BOXES] + [(0, 0, 0, 0)]:
        fail('C: st_boxes')
    print(f'C ok (.st {len(code)} B, .stp {len(icon)} B, resident)')

    sys.path.insert(0, str(ROOT / 'tools'))
    import osd_extract as X
    osd = X.OSD(X.COMPONENT, X.MAIN)
    pics = L.pictures()
    img = {L.STR[0] + i: b for i, b in enumerate(code)}
    img.update({L.STP[0] + i: b for i, b in enumerate(icon)})
    rd = lambda a, n: bytes(img[a + i] for i in range(n))
    if [(len(p[0]), len(p)) for p in pics] != [(L.ICON_W, L.ICON_H)] + [(L.BOX, L.BOX)] * 3 or osd.bitmap_count != L.PICTURES:
        fail('P: sizes')
    for i, rows in enumerate(pics):
        h = struct.unpack('<I', rd(sy['st_ptrs'] + 4 * i, 4))[0]
        fmt, w, hh, bits, z1, z2, n, at, z3 = struct.unpack('<6H3I', rd(h, 24))
        if (h, fmt, w, hh, bits, z1, z2, z3) != (sy[f'st_hdr{i}'], 14, len(rows[0]), len(rows), 8, 0, 0, 0) or at != sy[f'st_pic{i}'] + L.UNCACHED or at % 4:
            fail(f'P: header {i}')
        px, pw, ph, mode, used = X.decode_rle(rd(at - L.UNCACHED, n), w, hh)
        if (pw, ph, mode, used) != (w, hh, 11, n) or list(px) != [c for row in rows for c in row]:
            fail(f'P: picture {i}')
    colours = lambda k: set(osd.decode_bitmap(osd.descriptor(k))[0]) - {0}
    if colours(0x14e8) != {L.YELLOW} or colours(0x15e0) != {L.FRAME} or colours(0x15dc) != {L.CORNER, L.CORNER_SHADOW} or not {L.ICON_FILL, L.ICON_EDGE} <= colours(0x435) \
            or osd.descriptor(L.ICON_SLOT_STOCK)['kind'] != 'placeholder' or any(osd.descriptor(k)['kind'] != 'rle' for lo, hi, _ in L.BOXES for k in range(lo, hi + 1)):
        fail('P: the stock pictures')
    print(f'P ok ({len(pics)} pictures)')

    prog = {a: (op, args) for a, op, args in fins}
    order = [a for a, _, _ in fins]
    nxt = dict(zip(order, order[1:] + [None]))
    M32, SP, RECT = 0xffffffff, 0x7f000000, 0x72000000

    def frame(flag, state, mag, rect):
        mem = {L.SMALL_BYTE: flag, L.FRAME_STATE: state, L.FRAME_MAG: mag & 0xff, L.FRAME_MAG + 1: mag >> 8}
        for i, v in enumerate(rect):
            mem[RECT + 2 * i], mem[RECT + 2 * i + 1] = v & 0xff, v >> 8 & 0xff
        r = dict(d0=5, d1=0x111, d2=0x222, d3=0x333, a0=0x444, a1=RECT, a2=0x555, a3=0x666, sp=SP)
        pc, fl = sy['st_frame'], (0, 0)
        for _ in range(200):
            op, args = prog[pc]
            x = [args[:args.index(')') + 1], args[args.index(')') + 2:]] if args.startswith('(') else args.split(',', 1) if '(' in args else args.split(',')
            to = nxt[pc]
            k = {'mov': 4, 'movhu': 2, 'movbu': 1}.get(op)

            def ea(t):
                m = re.fullmatch(r'\((?:(-?\w+),)?(\w+)\)', t)
                a = (r[m.group(2)] + int(m.group(1) or '0', 0)) & M32 if m.group(2) in r else int(m.group(2), 0)
                if a % k:
                    fail(f'F: a {k}-byte access at {a:#x}')
                return a
            if k and x[1].startswith('('):
                a = ea(x[1])
                for i in range(k):
                    mem[a + i] = r[x[0]] >> 8 * i & 0xff
            elif k and x[0].startswith('('):
                a = ea(x[0])
                r[x[1]] = sum(mem.get(a + i, 0) << 8 * i for i in range(k))
            elif k:
                r[x[1]] = r[x[0]] if x[0] in r else int(x[0], 0) & M32
            elif op in ('add', 'sub', 'mul'):
                a, b = r[x[0]], r[x[1]]
                r[x[1]] = (b + a if op == 'add' else b - a if op == 'sub' else b * a) & M32
            elif op == 'lsr':
                r[x[1]] >>= int(x[0])
            elif op == 'cmp':
                fl = (r[x[1]], int(x[0], 0) & M32)
            elif op == 'bne':
                to = int(args, 16) if fl[0] != fl[1] else to
            elif op == 'jmp':
                return r, mem, int(args, 16)
            else:
                fail(f'F: {op} {args}')
            pc = to
        fail('F: no end')
    n = 0
    for scale in (1, 2, 3, 7):
        for cx, cy in ((320, 240), (23 * scale + 40, 17 * scale + 30), (600 * scale, 450 * scale)):
            x0, y0 = cx - 23 * scale, cy - 17 * scale
            rect = [x0, y0, 0xaaaa, 0xbbbb, 0xcccc, 0xdddd, x0 + 46 * scale, y0 + 34 * scale]
            for flag, state, mag in ((1, 1, 1400), (0, 1, 1400), (1, 0, 1400), (1, 2, 1400), (1, 1, 1000), (1, 1, 300), (0, 0, 100)):
                r, mem, left = frame(flag, state, mag, rect)
                got = [mem[RECT + 2 * i] | mem[RECT + 2 * i + 1] << 8 for i in range(8)]
                if left != L.FRAME_FN[2]['ep7_frame_next'] or (r['d0'], r['a0'], r['a1'], r['a2'], r['sp']) != (5, 0x444, RECT, 5, SP) \
                        or sum(mem.get(SP + 8 + i, 0) << 8 * i for i in range(4)) != RECT or sum(mem.get(SP + 16 + i, 0) << 8 * i for i in range(4)) != 0x444:
                    fail('F: registers or the two stores')
                if (flag, state, mag) != (1, 1, 1400):
                    if got != rect:
                        fail(f'F: the rect changed in state {flag, state, mag}')
                    continue
                w, h = got[6] - got[0], got[7] - got[1]
                if got[2:6] != rect[2:6] or abs(w - L.WINDOW * scale) > 2 or abs(h - L.WINDOW * scale) > 2 \
                        or abs(got[0] + got[6] - 2 * cx) > 1 or abs(got[1] + got[7] - 2 * cy) > 1:
                    fail(f'F: scale {scale}: {rect} -> {got}')
                n += 1
    print(f'F ok ({n} rects made smaller)')
    print('small_target: all checks passed')


if __name__ == '__main__':
    main(*sys.argv[1:3])
