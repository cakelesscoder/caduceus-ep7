#!/usr/bin/env python3
"""level_line checks (static, offline). docs/LEVEL_LINE.md.

  python3 -I patches/level_line/verify.py BASE.json NEW.json

BASE = the spec the layer went on, NEW = the built spec.
  R  reproducible: NEW == level_line.apply(BASE).
  D  delta: the BASE and NEW images differ only in .ll, .llp, .llq, the three hooks' 6 B, the menu's string numbers
     and the row count of the Grid Settings column mode; no two edits of NEW overlap.
  C  code: .ll, .llp and .llq in NEW are ll.s.in as assembled; each hook is `jmp` to its routine and a nop over the stock
     bytes that the routine holds; the far jumps are the three instructions after the hooks and the panel's
     `ret [a2],8`; every far call names a stock routine (the settings getter is one) with the register list and frame of every
     stock call to it;
     ll_model and ll_draw return with their hosts' `ret [d2,d3,a2,a3],40`; no `calls`; the hooks are in section 6,
     the code in the resident image.
  T  tables: ll_ptrs is 201 words of ll_hdr, ll_ptrs_v 201 words of ll_hdr_v, all at multiples of 4; ll_tan is 101 entries of 2 B at an even
     address, ll_tan[i] = tan(0.2 degree x i) in Q16, and ll_paint reads it with `add d0,d0` and one `movhu (a0),d0`;
     the index maps of palettes 6 and 15 hold the colours' own numbers at the colours used.
  N  menu: the 15 string numbers of setting 1120's row, values and pop-up in NEW are Level Gauge, Style 1, Style 2
     and Line up the image, strings that are not empty in any language; the Grid Settings column mode lists 3 rows.
  A  every sp-relative 4-byte access in .ll is at a multiple of 4, every 2-byte one at a multiple of 2.
  M  ll_model interpreted (a 2- or 4-byte access at an address that is not a multiple of its size fails, as does a
     local at or above its frame's saved registers): the setting is read with its key; with a value other than
     1 or a form outside 2..9 it goes on the stock way with a1 and d0 as the 6 B leave them and nothing stored;
     else the gauge's bytes 0, 5, 6, 7, 8 are form 2, 3, the mark of the form, the step of the angle ((18,sp),
     in portrait (16,sp)) or the step kept, 0, nothing else is stored, and it returns.
  P  ll_draw interpreted for every step, level and upright, at two places: every box it fills is inside the
     picture; the pixels in the line's colour are the two marks and, for each column c from the gap to the
     line's end, two rows at (0x8000 + c x tan(0.2 degree x steps from level) x 65536) >> 16 from the middle,
     mirrored on the other side, with tan from the maths library; upright, the same turned a quarter; green
     within one step of level, else white. A picture with another header goes on the stock way.
  S  ll_panel interpreted: form 2 with a mark shows the step's picture (the stock gauge hidden, the box, icon 0,
     palette 6, the picture, visible; only the picture when the widget holds one of ours in that box; only
     visible when it holds this one) and leaves to the panel's end; otherwise a widget with a picture of ours
     gets none, palette 15, hidden, and the panel goes on with d0 = the form.
"""
import importlib.util, json, math, re, struct, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]


def _load(name, path):
    s = importlib.util.spec_from_file_location(name, path); m = importlib.util.module_from_spec(s); sys.modules[name] = m; s.loader.exec_module(m); return m


L = _load('ep7_ll_build_v', HERE / 'build.py')
SB3 = _load('ep7_ll_blob_v', ROOT / 'patches/high_res/blob.py').SB3
ST, BASE = L.ST, L.BASE


def fail(msg):
    raise SystemExit('FAILED ' + msg)


def stock_calls(stock, target):
    """The register list and frame of every `call` (rel32 or rel16) to target in the stock image."""
    np = L.BK.np
    d = np.frombuffer(stock, np.uint8).astype(np.int64)
    pc = np.arange(len(d) - 8, dtype=np.int64) + BASE
    out = set()
    for op, n in ((0xdd, 4), (0xcd, 2)):
        disp = d[1:-7] | (d[2:-6] << 8) if n == 2 else d[1:-7] | (d[2:-6] << 8) | (d[3:-5] << 16) | (d[4:-4] << 24)
        disp = np.where(disp >= (1 << (8 * n - 1)), disp - (1 << (8 * n)), disp)
        for i in np.nonzero((d[:-8] == op) & (pc + disp == target))[0]:
            a = int(i) + BASE
            out.add(SB3.disasm(stock[i:i + 8], a, a + 3 + n)[0][2].split(',', 1)[1])
    return out


M32 = 0xffffffff
SP0 = 0x7f000000
END = None                                         # the end of the code in .ll (ll_tan)
PROG, NEXT = {}, {}                                # the code as disassembled: {address: (op, operands)}, {address: the next one}


def s32(v):
    v &= M32
    return v - (1 << 32) if v >> 31 else v


def run(img, entry, regs, mem, frame=None, stubs=None):
    """Interprets the layer's code from entry to the `ret` that ends it or a jump out of .ll.
    img: {address: byte} of .ll, .llp and .llq; mem: {address: byte}, read after img and written.
    frame: (register list, size) of the `call` that enters, None for a routine entered by `jmp` in its host's frame.
    stubs: {address: fn(regs, mem) -> d0} for calls out of .ll or to a routine of ours; after one, d1, a0 and a1 hold
    no value (0xdead....). A 2- or 4-byte access at an address that is not a multiple of its size fails, as does
    a local at or above a frame's saved registers.
    -> (regs, where it left to or None, the calls made)."""
    if not PROG:
        ins = SB3.disasm(bytes(img[a] for a in range(L.LL[0], END)), L.LL[0], END)
        PROG.update({a: (op, args) for a, op, args in ins})
        NEXT.update(zip([a for a, _, _ in ins], [a for a, _, _ in ins][1:] + [None]))
    prog, nxt = PROG, NEXT
    r = dict(regs, sp=SP0)
    frames, calls, flags = [], [], (0, 0)
    stubs = stubs or {}

    def rd(a, k):
        a &= M32
        if a % k:
            fail(f'a {k}-byte read at {a:#x}')
        return sum((mem[a + i] if a + i in mem else img.get(a + i, 0)) << 8 * i for i in range(k))

    def wr(a, k, v):
        a &= M32
        if a % k:
            fail(f'a {k}-byte store at {a:#x}')
        if a in img:
            fail(f'a store into the image at {a:#x}')
        for i in range(k):
            mem[a + i] = v >> 8 * i & 0xff

    def ea(t, k, pc):
        m = re.fullmatch(r'\((?:(-?\w+),)?(\w+)\)', t)
        if m is None:
            return None
        if m.group(2) not in r:
            return int(m.group(2), 0) & M32
        off = int(m.group(1) or '0', 0)
        if m.group(2) == 'sp' and frames and off + k > frames[-1][1]:
            fail(f'{pc:#x}: a local at {off} in a frame with {frames[-1][1]} B of them')
        return (r[m.group(2)] + off) & M32

    def val(t):
        return r[t] if t in r else int(t, 0) & M32

    if frame:
        frames.append((frame[0], frame[1] - 4 * len(frame[0]), {x: r[x] for x in frame[0]}, None))
        r['sp'] -= frame[1]
    pc = entry
    for _ in range(200000):
        op, args = prog[pc]
        x = args.split(',') if not args.startswith('(') else None
        if args.startswith('('):
            j = args.index(')') + 1
            x = [args[:j], args[j + 1:]]
        elif '(' in args:
            j = args.index(',')
            x = [args[:j], args[j + 1:]]
        to = nxt[pc]
        k = {'mov': 4, 'movhu': 2, 'movbu': 1}.get(op)
        if k:
            src, dst = x
            if dst.startswith('('):
                wr(ea(dst, k, pc), k, val(src) & ((1 << 8 * k) - 1))
            elif src.startswith('('):
                r[dst] = rd(ea(src, k, pc), k)
            else:
                r[dst] = val(src)
        elif op in ('add', 'sub', 'mul'):
            a, b = val(x[0]), r[x[1]]
            r[x[1]] = (b + a if op == 'add' else b - a if op == 'sub' else b * a) & M32
        elif op == 'cmp':
            flags = (r[x[1]], val(x[0]))
        elif op == 'btst':
            flags = (r[x[1]] & val(x[0]), 0)
        elif op in ('clr', 'inc', 'not', 'exth', 'extbu', 'asl2'):
            v = r[args]
            r[args] = (0 if op == 'clr' else v + 1 if op == 'inc' else ~v if op == 'not' else v << 2 if op == 'asl2'
                       else v & 0xff if op == 'extbu' else (v & 0xffff) - ((v & 0x8000) << 1)) & M32
        elif op == 'lsr':
            r[x[1]] >>= val(x[0]) & 31
        elif op in ('beq', 'bne', 'bge', 'blt', 'bgt', 'ble', 'bcc', 'bra'):
            l, rr = flags
            if {'beq': l == rr, 'bne': l != rr, 'bge': s32(l) >= s32(rr), 'blt': s32(l) < s32(rr), 'bgt': s32(l) > s32(rr),
                    'ble': s32(l) <= s32(rr), 'bcc': l >= rr, 'bra': True}[op]:
                to = int(args, 16)
        elif op == 'jmp':
            return r, int(args, 16), calls
        elif op == 'call':
            t, lst, n = re.fullmatch(r'(\w+),\[([\w,]*)\],(\d+)', args).groups()
            t, lst, n = int(t, 16), [y for y in lst.split(',') if y], int(n)
            wr(r['sp'], 4, to)
            if t in stubs:
                calls.append((t, dict(r)))
                r['d0'] = stubs[t](r, mem) & M32
                r.update(d1=0xdead0001, a0=0xdead0002, a1=0xdead0003)
            else:
                if not L.LL[0] <= t < END:
                    fail(f'{pc:#x}: a call to {t:#x}')
                frames.append((lst, n - 4 * len(lst), {y: r[y] for y in lst}, to))
                r['sp'] -= n
                to = t
        elif op == 'ret':
            lst, n = re.fullmatch(r'\[([\w,]*)\],(\d+)', args).groups()
            lst, n = [y for y in lst.split(',') if y], int(n)
            if not frames:
                return r, None, calls                  # the host's ret
            f = frames.pop()
            if (f[0], f[1]) != (lst, n - 4 * len(lst)):
                fail(f'{pc:#x}: ret {args} in a frame of {f[0]}')
            r['sp'] += n
            r.update(f[2])
            if f[3] is None:
                return r, None, calls
            to = f[3]
        else:
            fail(f'{pc:#x}: {op} {args} is not interpreted')
        pc = to
    fail('no end')


def main(base_p, new_p):
    stock = L.STOCK.read_bytes()
    base, new = json.loads(Path(base_p).read_text()), json.loads(Path(new_p).read_text())
    if L.apply(base) != new:
        fail('R: NEW is not level_line.apply(BASE)')
    print('R ok')
    bi, ni = ST.img_of(base, stock), ST.img_of(new, stock)
    out, sy = L.build_code()
    code, tab, tabv = out['.ll'], out['.llp'], out['.llq']
    hooks = ((L.MODEL, 'll_model'), (L.PANEL, 'll_panel'), (L.DRAW, 'll_draw'))
    words = L.menu_words(bi)
    GP = L.GP
    own = [(L.LL[0], len(code)), (L.LLP[0], len(tab)), (L.LLQ[0], len(tabv)), (GP.grid_mode(bi)[0] + 8, 2)] + [(h[0], 6) for h, _ in hooks] + [(a, 2) for a, _, _ in words]
    diff = [i + BASE for i in range(len(bi)) if bi[i] != ni[i]]
    if not diff or any(not any(a <= d < a + n for a, n in own) for d in diff):
        fail('D: a change outside the layer\'s bytes')
    spans = sorted((int(e['addr'], 16), int(e['addr'], 16) + len(e['new']) // 2) for e in new['edits'] if e['kind'] == '0x100' and e['addr'].startswith('0x'))
    if any(b0 < a1 for (a0, a1), (b0, b1) in zip(spans, spans[1:])):
        fail('D: edits overlap')
    print(f'D ok ({len(diff)} bytes)')

    o = lambda a: a - BASE
    if ni[o(L.LL[0]):o(L.LL[0]) + len(code)] != code or ni[o(L.LLP[0]):o(L.LLP[0]) + len(tab)] != tab or ni[o(L.LLQ[0]):o(L.LLQ[0]) + len(tabv)] != tabv:
        fail('C: the code or its tables')
    ins = SB3.disasm(code, L.LL[0], sy['ll_tan'])
    text = {a: f'{op} {args}'.strip() for a, op, args in ins}
    order = [a for a, _, _ in ins]
    for (site, old, back), name in hooks:
        if ni[o(site):o(site) + 6] != b'\xdc' + struct.pack('<i', sy[name] - site) + b'\xcb' or stock[o(site):o(site) + 6] != old:
            fail(f'C: the hook at {site:#x}')
        # the stock bytes are in the routine, right before its jump back
        j = next((a for a in order if text[a] == f'jmp {back:#x}'), None)
        if j is None or code[j - len(old) - L.LL[0]:j - L.LL[0]] != old:
            fail(f'C: {name} does not hold the stock bytes of {site:#x} before its jmp {back:#x}')
        if L.sec(site) != 6:
            fail('C: a hook outside section 6')
    inside = lambda t: L.LL[0] <= t < L.LL[0] + len(code)
    far_j = sorted(int(args, 16) for _, op, args in ins if op == 'jmp' and not inside(int(args, 16)))
    if far_j != sorted((L.MODEL[2], L.PANEL[2], L.PANEL_DONE, L.DRAW[2])) or stock[o(L.PANEL_DONE):o(L.PANEL_DONE) + 3] != bytes.fromhex('df2008'):
        fail(f'C: far jumps {[hex(x) for x in far_j]}')
    svc = {v[0]: v[1] for v in (*L.SVC.values(), L.PROP)}
    seen = set()
    for a, op, args in ins:
        if op == 'calls':
            fail('C: calls')
        if op == 'call':
            t, conv = args.split(',', 1)
            t = int(t, 16)
            if inside(t):
                continue
            if svc.get(t) != conv or stock_calls(stock, t) != {conv}:
                fail(f'C: the call at {a:#x} to {t:#x} with {conv}')
            seen.add(t)
    if seen != set(svc) or any(L.sec(t) != (0 if t == L.PROP[0] else 6) for t in svc):
        fail('C: the stock routines called')
    for name, nxt in (('ll_model', 'll_panel'), ('ll_draw', 'll_paint')):
        if not any(text[a] == 'ret [d2,d3,a2,a3],40' for a in order if sy[name] <= a < sy[nxt]):
            fail(f'C: {name} without its host\'s ret')
    if any(L.sec(x[0]) != 0 for x in (L.LL, L.LLP, L.LLQ)):
        fail('C: sections')
    print(f'C ok (.ll {len(code)} B, .llp {len(tab)} B, .llq {len(tabv)} B, resident)')

    hdr = struct.pack('<6H3I', 10, L.GEO['w'], L.GEO['h'], 8, 1, 0, 0, 0, 0)
    if any(x % 4 for x in (sy['ll_ptrs'], sy['ll_hdr'])) or sy['ll_hdr'] != sy['ll_ptrs'] + 4 * L.STEPS \
            or tab != struct.pack('<I', sy['ll_hdr']) * L.STEPS + hdr:
        fail('T: ll_ptrs or ll_hdr')
    hdr = struct.pack('<6H3I', 10, L.GEO['h'], L.GEO['wv'], 8, 1, 0, 0, 0, 0)
    if any(x % 4 for x in (sy['ll_ptrs_v'], sy['ll_hdr_v'])) or tabv != struct.pack('<I', sy['ll_hdr_v']) * L.STEPS + hdr or sy['ll_geo'] % 2:
        fail('T: ll_ptrs_v or ll_hdr_v')
    tan = struct.unpack_from(f'<{L.STEPS // 2 + 1}H', code, sy['ll_tan'] - L.LL[0])
    if list(tan) != [round(math.tan(math.radians(0.2 * i)) * 65536) for i in range(L.STEPS // 2 + 1)] or sy['ll_tan'] + 2 * len(tan) != sy['ll_geo'] or sy['ll_geo'] + 16 != L.LL[0] + len(code) or sy['ll_tan'] % 2 \
            or [f'{op} {args}' for _, op, args in ins if sy['ll_paint'] <= _ < sy['ll_run'] and op in ('movhu', 'mov') and args.startswith('(a0)')] != ['movhu (a0),d0'] \
            or not any(op == 'add' and args == 'd0,d0' for a, op, args in ins if sy['ll_paint'] <= a < sy['ll_run']):
        fail('T: ll_tan')
    for m in L.PAL_MAPS:
        if any(stock[o(m) + L.PAL[c]] != L.PAL[c] for c in ('white', 'green', 'dark')):
            fail(f'T: the palette map at {m:#x}')
    print(f'T ok ({L.STEPS} steps)')

    sys.path.insert(0, str(ROOT / 'tools'))
    import osd_extract as X
    osd = X.OSD(X.COMPONENT, X.MAIN)
    tabs = [osd.strings(r)[1] for r in osd.string_resources()]
    en = next(t for t in tabs if len(t) > 0xca0 and t[0xca0] == 'Grid Settings')
    if [en[i] for i in (L.S_LABEL, L.S_V0, L.S_V1, L.S_HELP, L.O_LABEL)] != ['Level Gauge', 'Style 1', 'Style 2', 'Line up the image.', 'Apply Settings to EVF'] \
            or any(not t[i] for t in tabs if len(t) > 0xca0 for i in (L.S_LABEL, L.S_V0, L.S_V1, L.S_HELP)):
        fail('N: the strings')
    if any(struct.unpack_from('<H', ni, o(a))[0] != new_ for a, _, new_ in words) or GP.grid_mode(ni)[2] != 3 \
            or struct.unpack_from('<3H', ni, o(GP.grid_mode(ni)[1])) != L.GRID_ROWS or len(words) != 15:
        fail('N: the menu words')
    print(f'N ok ({len(words)} string numbers, 3 rows)')

    n = 0
    for a, op, args in ins:
        for off in re.findall(r'\((\d+),sp\)', args):
            k = 4 if op == 'mov' else 2 if op in ('movhu', 'movh') else 1 if op in ('movbu', 'movb') else None
            if k is None or int(off) % k:
                fail(f'A: {op} {args} at {a:#x}')
            n += 1
    print(f'A ok ({n} accesses)')

    global END
    END = sy['ll_tan']
    img = {L.LL[0] + i: b for i, b in enumerate(code)}
    img.update({L.LLP[0] + i: b for i, b in enumerate(tab)})
    img.update({L.LLQ[0] + i: b for i, b in enumerate(tabv)})
    G, MK = L.GEO, (L.GEO['mark'], L.GEO['markv'])
    GA, PANEL, WID, GC, HDR = 0x72000000, 0x73000000, 0x74000000, 0x75000000, 0x76000000
    put = lambda mem, a, k, v: mem.update({a + i: v >> 8 * i & 0xff for i in range(k)})
    get = lambda mem, a, k: sum(mem.get(a + i, 0) << 8 * i for i in range(k))
    n = 0
    for setting in (0, 1, 2):
        def prop(r, mem):
            if (r['d0'], r['d1'], r['a0']) != (L.KEY, 0, 0):
                fail('M: the read of the setting')
            return 0x5500 | setting                  # the getter's d0 above the byte holds no value
        for form in range(11):
            for prev in ((3, 9), (MK[0], 0), (MK[0], 100), (MK[0], 137), (MK[1], 100), (MK[1], 61), (MK[1], 200)):
                for ang in (0, 1, 2, 3, -1, -2, -3, 73, 74, 75, 76, -77, -78, -79, -80, 199, 200, 201, 450, -199, -200, -201, -900, 0x7fff, -0x8000):
                    for other in (0, 555, -333):
                        mem = {}
                        gauge = [form, 1, 2, 3, 4, 9, prev[0], prev[1], 7, 8, 1]
                        for i, v in enumerate(gauge):
                            mem[GA + i] = v
                        f = form - 4 if form >= 6 else form
                        up = f in (3, 4)
                        put(mem, SP0 + 18, 2, (other if up else ang) & 0xffff)
                        put(mem, SP0 + 16, 2, (ang if up else other) & 0xffff)
                        before = dict(mem)
                        r, left, calls = run(img, sy['ll_model'], dict(d0=1, d1=2, d2=GA + 10, d3=4, a0=5, a1=6, a2=GA, a3=7), mem, stubs={L.PROP[0]: prop})
                        stored = {a for a in mem if mem[a] != before.get(a)}
                        if r['sp'] != SP0 or (r['a2'], r['a3']) != (GA, 7) or len(calls) != 1:
                            fail('M: registers')
                        if setting != 1 or not 2 <= form <= 9:
                            if left != L.MODEL[2] or (r['a1'], r['d0']) != (GA + 5, 3) or not stored <= set(range(SP0, SP0 + 4)):
                                fail(f'M: setting {setting}, form {form}: not the stock way on')
                            continue
                        v = -ang if L.NEG >> f & 1 else ang
                        v = max(-200, min(200, v))
                        mark = MK[1] if up else MK[0]
                        keep = prev[0] == mark and (form >= 6 or abs(prev[1] * 2 - 200 - v) <= 1)
                        want = list(gauge)
                        want[0], want[5], want[6], want[7], want[8] = 2, 3, mark, prev[1] if keep else (v + 201) >> 1, 0
                        if left is not None or [mem[GA + i] for i in range(11)] != want or not stored <= set(range(SP0, SP0 + 4)) | {GA + i for i in (0, 5, 6, 7, 8)}:
                            fail(f'M: form {form}, angle {ang}, before {prev}: {[mem[GA + i] for i in range(11)]}, not {want}')
                        if not keep and abs((want[7] - 100) * 2 - v) > 1:
                            fail('M: the step')
                        n += 1
    print(f'M ok ({n} lines set)')

    tanq = [round(math.tan(math.radians(0.2 * i)) * 65536) for i in range(101)]
    n = 0
    for up in (0, 1):
        w, h = (G['h'], G['wv']) if up else (G['w'], G['h'])
        half, length = (G['wv'] // 2, G['lenv']) if up else (G['w'] // 2, G['len'])
        hdr, ptrs = (sy['ll_hdr_v'], sy['ll_ptrs_v']) if up else (sy['ll_hdr'], sy['ll_ptrs'])
        for x0, y0 in ((99, 150), (-7, 3)):
            cx, cy = (x0 + G['h'] // 2, y0 + G['wv'] // 2 - 1) if up else (x0 + G['w'] // 2, y0 + G['h'] // 2 - 1)
            for step in range(L.STEPS):
                rects = []

                def fill(r, mem):
                    if r['a0'] != GC:
                        fail('P: the gc')
                    rects.append((tuple(get(mem, r['a1'] + 2 * i, 2) - (get(mem, r['a1'] + 2 * i, 2) >> 15 << 16) for i in range(4)), r['d0']))
                    return 0
                mem = {}
                put(mem, SP0 + 20, 4, hdr)
                r, left, calls = run(img, sy['ll_draw'], dict(d0=1, d1=2, d2=y0 & 0xffff | 0x10000, d3=x0 & 0xffff | 0x30000, a0=5, a1=ptrs + 4 * step, a2=6, a3=GC),
                                     mem, stubs={sy['fill_rect']: fill})
                if left is not None or r['sp'] != SP0 or any(a < SP0 - 400 or a >= SP0 + 4 for a in mem if not SP0 + 20 <= a < SP0 + 24):
                    fail('P: ll_draw')
                k, sgn = abs(step - 100), 1 if step >= 100 else -1
                colour = L.PAL['green'] if k <= 1 else L.PAL['white']
                virt = {(dx, e) for lo in (-half + 2, half - 16) for dx in range(lo, lo + 14) for e in (0, 1)}
                for c in range(G['gap'], length):
                    row = sgn * ((0x8000 + c * tanq[k]) >> 16)
                    virt |= {(c, row + e) for e in (0, 1)} | {(-c - 1, -row + e) for e in (0, 1)}
                want = {(cx + dy, cy - dx) if up else (cx + dx, cy + dy) for dx, dy in virt}
                got = set()
                for (ax, ay, bx, by), col in rects:
                    if not (x0 <= ax <= bx < x0 + w and y0 <= ay <= by < y0 + h):
                        fail(f'P: a box {ax, ay, bx, by} outside the picture, step {step}, upright {up}')
                    if col not in (colour, L.PAL['dark']):
                        fail(f'P: colour {col:#x} at step {step}')
                    if col == colour:
                        got |= {(px, py) for px in range(ax, bx + 1) for py in range(ay, by + 1)}
                if got != want:
                    fail(f'P: the pixels of step {step}, upright {up}: {len(got)} drawn, {len(want)} wanted, {len(got ^ want)} differ')
                n += 1
    mem = {}
    put(mem, SP0 + 20, 4, HDR)
    put(mem, HDR + 16, 4, 0x12345678)
    r, left, calls = run(img, sy['ll_draw'], dict(d0=1, d1=2, d2=3, d3=0x1fff0, a0=5, a1=sy['ll_ptrs'], a2=6, a3=GC), mem)
    if (left, r['a1'], r['d3'], r['d1'], calls) != (L.DRAW[2], HDR, 0xfffffff0, 0x12345678, []):
        fail('P: a picture of another kind')
    print(f'P ok ({n} pictures, each pixel)')

    names = {v[0]: k for k, v in L.SVC.items()}
    BX = 229
    n = 0
    for form in (0, 2, 3, 6):
        for mark in (3, MK[0], MK[1]):
            for step in (0, 100, 200, 255):
                for old in ('none', 'same', 'level', 'upright'):
                    for old_left in ('ours', 'other'):
                        up = mark == MK[1]
                        ptrs = sy['ll_ptrs_v'] if up else sy['ll_ptrs']
                        new = ptrs + 4 * min(step, 200)
                        w, h = (G['h'], G['wv']) if up else (G['w'], G['h'])
                        left_edge, top = BX + 131 - w // 2, 240 - h // 2
                        pic = {'none': 0x61234560, 'same': new, 'level': sy['ll_ptrs'] + 4 * 7, 'upright': sy['ll_ptrs_v'] + 4 * 9}[old]
                        mem = {}
                        put(mem, L.BAR_RECT, 4, 0x77000000); put(mem, 0x77000000, 2, BX)
                        put(mem, PANEL + 908, 4, WID); mem[PANEL + 1020] = form; mem[PANEL + 1026] = mark; mem[PANEL + 1027] = step
                        put(mem, WID + 172, 4, pic); put(mem, WID + 8, 2, left_edge if old_left == 'ours' else 229)
                        log = []

                        def stub(name):
                            def f(r, m):
                                log.append((name, r['a0'], r['d0'], r['d1'], r['a1'], tuple(get(m, r['a1'] + 2 * i, 2) for i in range(4)) if name == 'ep7_set_rect' else None))
                                return 0xdead0000
                            return f
                        r, left, calls = run(img, sy['ll_panel'], dict(d0=1, d1=2, d2=3, d3=4, a0=PANEL, a1=6, a2=PANEL, a3=7), mem,
                                             stubs={a: stub(k) for a, k in names.items()})
                        short = [(c[0],) + tuple(c[1:4] if c[0] in ('ep7_set_palette',) else c[1:3] if c[0] in ('ep7_set_visible', 'ep7_select_icon') else
                                                 (c[1], c[2], c[4]) if c[0] == 'ep7_set_image' else (c[1], c[5]) if c[0] == 'ep7_set_rect' else (c[1],)) for c in log]
                        ours = old != 'none'
                        if form == 2 and mark in MK:
                            show = [('ep7_set_image', WID, 0, new), ('ep7_set_visible', WID, 1)]
                            full = [('ep7_gauge_hide', PANEL), ('ep7_set_rect', WID, (left_edge, top, left_edge + w - 1, top + h - 1)),
                                    ('ep7_select_icon', WID, 0), ('ep7_set_palette', WID, 0, L.PAL['pal'])] + show
                            want = show[1:] if pic == new and old_left == 'ours' else show if ours and old_left == 'ours' else full
                            if left != L.PANEL_DONE or short != want:
                                fail(f'S: form {form}, mark {mark:#x}, step {step}, picture {old}, box {old_left}: {short}')
                        else:
                            want = [('ep7_set_image', WID, 0, 0), ('ep7_set_palette', WID, 0, L.PAL['pal_stock']), ('ep7_set_visible', WID, 0)] if ours else []
                            if left != L.PANEL[2] or short != want or r['d0'] != form:
                                fail(f'S: form {form}, mark {mark:#x}, picture {old}: {short}')
                        if (r['a2'], r['sp']) != (PANEL, SP0):
                            fail('S: registers')
                        n += 1
    print(f'S ok ({n} panel passes)')
    print('level_line: all checks passed')


if __name__ == '__main__':
    main(*sys.argv[1:3])
