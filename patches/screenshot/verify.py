#!/usr/bin/env python3
"""screenshot checks (static, offline). docs/SCREENSHOT.md.

  python3 -I patches/screenshot/verify.py BASE.json NEW.json

BASE = the spec the layer went on (with custom_modes and ae_bkt), NEW = the built spec.
  R  reproducible: NEW == screenshot.apply(BASE).
  D  delta: the BASE and NEW images differ only inside the layer's edits; no two edits of NEW overlap.
  C  code: .sc in NEW is sc.s.in as assembled, with no instruction of the fb / fd prefixes; the class-2 jump table sends action 21 to sc_case; sc_case returns
     through the dispatcher's frame (`ret [d2,d3,a2,a3],60`); the event wait's 7 B are `call sc_evt,[d2],8`, sc_evt
     stores the event where the replaced store did, calls the replaced filter and returns with `ret [d2],8`;
     sc_sid is 47, 49, 48; the calls in .sc go to sc.s.in's seven stock routines and shot; sc_hdr is the header of a 24-bit BMP of 800 x 600 with 54 + 1440000 B.
  L  labels: the label tables are moved as patches/btn_labels builds them (the stock entries, then spare ones; every
     record points at them); code 385 has one entry in each, kind 5, pointing at the layer's texts; the lists the
     layer extended end with 385, Off; no other setting's list has 385.
  M  model: shot with 2 rows of 3 pixels (the same instructions, four constants changed), interpreted over random
     layers and palettes for both values of the back buffer's index: the header, the rows from the last up, each
     pixel black with layer 1, layer 0 and layer 2 laid over it in that order from their buffers 1 - index: a
     palette entry of alpha 0 changes nothing, else each channel c becomes c + ((entry's - c) x a >> 5) with a =
     alpha + (alpha >> 4); the name the tick as 8 hex digits + ".BMP", one `file memdump` of the buffer and its
     bytes, the buffer freed; no store outside the buffer and shot's frame.
"""
import importlib.util, json, random, re, struct, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]


def _load(name, path):
    s = importlib.util.spec_from_file_location(name, path); m = importlib.util.module_from_spec(s); sys.modules[name] = m; s.loader.exec_module(m); return m


L = _load('ep7_shot_build_v', HERE / 'build.py')
SB3 = _load('ep7_shot_blob_v', ROOT / 'patches/high_res/blob.py').SB3
CM, ST, BASE, u = L.CM, L.ST, L.BASE, L.u
M32 = 0xffffffff


def fail(msg):
    raise SystemExit('FAILED ' + msg)


def model():
    src = (HERE / 'sc.s.in').read_text()
    for a, b in (('mov 600,d0', 'mov 2,d0'), ('mov 800,d3', 'mov 3,d3'), ('+599*896', '+1*896'), ('add -1696,a1', 'add -899,a1')):
        if src.count(a) != 1:
            fail(f'M: {a!r} not once in sc.s.in')
        src = src.replace(a, b)
    for k, v in L.VALS.items():
        src = src.replace('{%s}' % k, hex(v))
    out, sy, _ = ST.assemble(src, L.SYMS, {'.sc': L.SC})
    blob = out['.sc']
    ins = SB3.disasm(blob[:sy['sc_hdr'] - L.SC[0]], L.SC[0], sy['sc_hdr'])
    code = {a: (op, args) for a, op, args in ins}
    order = [a for a, _, _ in ins]
    after = dict(zip(order, order[1:] + [None]))
    rnd = random.Random(7)
    BUF, SP0, TICK = 0x70000000, 0x7f000000, 0x0a1b2c3d
    for back in (0, 1):
        mem = {L.SC[0] + i: b for i, b in enumerate(blob)}
        mem[L.VALS['back']] = back
        lay = {}
        for k in range(3):
            for f in range(2):
                for y in range(2):
                    for x in range(3):
                        v = rnd.randrange(32)
                        lay[k, f, y, x] = v
                        mem[L.VALS['layers'] + (2 * k + f) * 537600 + y * 896 + x] = v
        pal = {}
        for k, p in ((0, 'p2'), (1, 'p1'), (2, 'p0')):
            for i in range(32):
                pal[k, i] = e = bytes(rnd.randrange(256) for _ in range(3)) + bytes([rnd.choice((0, 0, 31, 31, rnd.randrange(1, 31)))])
                for j in range(4):
                    mem[L.VALS[p] + 4 * i + j] = e[j]
        r = dict(d0=0, d1=0, d2=0x11, d3=0x22, a0=0, a1=0, a2=0x33, a3=0x44, sp=SP0)
        stores, calls, pc, z, lt, stack = set(), [], sy['shot'], False, False, []
        sgn = lambda v: v - (1 << 32) if v >> 31 else v

        def rd(a, n):
            return sum(mem.get((a + i) & M32, 0) << 8 * i for i in range(n))

        def wr(a, n, v):
            for i in range(n):
                mem[(a + i) & M32] = v >> 8 * i & 0xff
                stores.add((a + i) & M32)

        def ea(x):
            m = re.fullmatch(r'\((?:(-?\w+),)?(\w+)\)', x)
            if m and m.group(2) in r:
                d = m.group(1)
                return (r[m.group(2)] + (r[d] if d in r else int(d, 0) if d else 0)) & M32
            return int(x.strip('()'), 0) & M32

        n = 0
        while True:
            op, args = code[pc]
            a = [x.strip() for x in re.split(r',(?![^(\[]*[)\]])', args)] if args else []
            nx, n = after[pc], n + 1
            if n > 50000:
                fail('M: runs on')
            val = lambda x: r[x] if x in r else int(x, 0) & M32
            if op in ('mov', 'movbu') and a[0].startswith('('):
                r[a[1]] = rd(ea(a[0]), 4 if op == 'mov' else 1)
            elif op in ('mov', 'movbu') and a[1].startswith('('):
                wr(ea(a[1]), 4 if op == 'mov' else 1, r[a[0]])
            elif op == 'mov':
                r[a[1]] = val(a[0])
            elif op == 'inc':
                r[a[0]] = (r[a[0]] + 1) & M32
            elif op == 'add':
                r[a[1]] = (r[a[1]] + val(a[0])) & M32
                z = r[a[1]] == 0
            elif op == 'asl2':
                r[a[0]] = (r[a[0]] << 2) & M32
            elif op == 'asl':
                r[a[1]] = (r[a[1]] << val(a[0])) & M32
            elif op == 'lsr':
                r[a[1]] >>= val(a[0])
            elif op == 'asr':
                r[a[1]] = (sgn(r[a[1]]) >> val(a[0])) & M32
            elif op == 'sub':
                r[a[1]] = (r[a[1]] - val(a[0])) & M32
            elif op == 'mul':
                r[a[1]] = (sgn(r[a[1]]) * sgn(r[a[0]])) & M32
            elif op == 'clr':
                r[a[0]] = 0
            elif op == 'cmp':
                d = (r[a[1]] - val(a[0])) & M32
                z, lt = d == 0, r[a[1]] < val(a[0])
            elif op in ('bne', 'beq', 'blt', 'bra', 'jmp'):
                if op in ('bra', 'jmp') or (op == 'bne' and not z) or (op == 'beq' and z) or (op == 'blt' and lt):
                    nx = int(a[0].split()[0], 16)
            elif op == 'call':
                t = int(a[0].split()[0], 16)
                if t in (sy['lay'], sy['mix']):
                    stack.append(nx); nx = t
                elif t == L.SYMS['ep7_alloc']:
                    calls.append(('alloc', r['d0'], r['a1'])); r['d0'] = BUF
                elif t == L.SYMS['ep7_tick']:
                    calls.append(('tick',)); r['d0'] = TICK
                elif t == L.SYMS['ep7_memdump']:
                    nm = bytearray()
                    while rd(r['a0'] + len(nm), 1):
                        nm.append(rd(r['a0'] + len(nm), 1))
                    calls.append(('memdump', r['d0'], r['d1'], bytes(nm)))
                elif t == L.SYMS['ep7_free']:
                    calls.append(('free', r['d0'], r['d1'], r['a0']))
                else:
                    fail(f'M: call {t:#x}')
            elif op == 'ret':
                if not stack:
                    break
                nx = stack.pop()
            else:
                fail(f'M: instruction {op} {args}')
            pc = nx
        f = 1 - back
        want = bytearray(blob[sy['sc_hdr'] - L.SC[0]:sy['sc_hdr'] - L.SC[0] + 54])
        for y in (1, 0):
            for x in range(3):
                px = [0, 0, 0]
                for k in (1, 0, 2):
                    e = pal[k, lay[k, f, y, x]]
                    al = e[3] + (e[3] >> 4)
                    if al:
                        px = [c + ((e[2 - j] - c) * al >> 5) for j, c in enumerate(px)]
                want += bytes(px)
        got = bytes(mem.get(BUF + i, 0xee) for i in range(len(want)))
        if got != bytes(want):
            fail(f'M: back {back}: the buffer is not the picture')
        if calls != [('alloc', 1440054, 22), ('tick',), ('memdump', BUF, 1440054, b'0A1B2C3D.BMP'), ('free', BUF, 0, 22)]:
            fail(f'M: back {back}: calls {calls}')
        if any(not (BUF <= s < BUF + len(want) or SP0 + 4 <= s < SP0 + 36) for s in stores):
            fail(f'M: back {back}: a store outside the buffer and the frame')
    return True


def main(base_p, new_p):
    stock = L.STOCK.read_bytes()
    base, new = json.loads(Path(base_p).read_text()), json.loads(Path(new_p).read_text())
    if L.apply(base) != new:
        fail('R: NEW is not screenshot.apply(BASE)')
    print('R ok')
    bi, ni = ST.img_of(base, stock), ST.img_of(new, stock)
    own = [(int(e['addr'], 16), len(e['new']) // 2) for e in new['edits'] if e['kind'] == '0x100' and e['addr'].startswith('0x') and 'screenshot' in e['why']]
    diff = [i + BASE for i in range(len(bi)) if bi[i] != ni[i]]
    if not diff or any(not any(a <= d < a + n for a, n in own) for d in diff):
        fail('D: a change outside the layer\'s edits')
    spans = sorted((int(e['addr'], 16), int(e['addr'], 16) + len(e['new']) // 2) for e in new['edits'] if e['kind'] == '0x100' and e['addr'].startswith('0x'))
    if any(b0 < a1 for (a0, a1), (b0, b1) in zip(spans, spans[1:])):
        fail('D: edits overlap')
    print(f'D ok ({len(diff)} bytes in {len(own)} edits)')
    code, sy = L.build_code()
    hk = sy.pop('.hk')
    if ni[L.HOOK[0] - BASE:L.HOOK[0] - BASE + 7] != hk or hk[:1] != b'\xdd' or L.HOOK[0] + struct.unpack('<i', hk[1:5])[0] != sy['sc_evt'] or hk[5:] != b'\x80\x08':
        fail('C: the event wait\'s call')
    ev = [(op, args) for a, op, args in SB3.disasm(code[sy['sc_evt'] - L.SC[0]:sy['shot'] - L.SC[0]], sy['sc_evt'], sy['shot'])]
    if ev[:2] != [('mov', 'd0,(24,sp)'), ('call', f'{L.SYMS["ep7_evflt"]:#x},[],4')] or ev[-2:] != [('mov', 'd2,d0'), ('ret', '[d2],8')]:
        fail(f'C: sc_evt: {ev[:2]} {ev[-2:]}')
    if code[sy['sc_sid'] - L.SC[0]:sy['sc_sid'] - L.SC[0] + 3] != bytes(L.KEYS[2][L.EVENTS[2][0x02001208 + k]] for k in range(3)):
        fail('C: sc_sid')
    if ni[L.SC[0] - BASE:L.SC[0] - BASE + len(code)] != code:
        fail('C: .sc is not sc.s.in')
    if u('<I', ni, L.JUMP + 4 * (L.ACTION - 1))[0] != sy['sc_case']:
        fail('C: the class-2 jump table')
    ins = SB3.disasm(code[:sy['sc_hdr'] - L.SC[0]], L.SC[0], sy['sc_hdr'])
    if any(code[a - L.SC[0]] in (0xfb, 0xfd) for a, _, _ in ins):
        fail('C: an instruction with the fb / fd prefix')
    calls = {int(args.split(',')[0].split()[0], 16) for _, op, args in ins if op == 'call'}
    rets = [args for _, op, args in ins if op == 'ret']
    if calls != set(L.SYMS.values()) | {sy['shot'], sy['lay'], sy['mix']} or rets != ['[d2,d3,a2,a3],60', '[d2],8', '[d2,d3,a2,a3],56', '[],4', '[],0']:
        fail(f'C: calls / returns not as designed: {sorted(map(hex, calls))} {rets}')
    h = code[sy['sc_hdr'] - L.SC[0]:sy['sc_hdr'] - L.SC[0] + 54]
    if struct.unpack('<2sIHHI', h[:14]) != (b'BM', 1440054, 0, 0, 54) or struct.unpack('<IiiHHIIiiII', h[14:]) != (40, 800, 600, 1, 24, 0, 1440000, 2835, 2835, 0, 0):
        fail('C: sc_hdr')
    print('C ok')
    bad = L.BL.verify(bi, ni)
    if bad:
        fail(f'L: {bad}')
    for k, tab in enumerate(L.BL.tables()):
        _, kind, _, text = u('<IHHI', ni, CM.entry(ni, tab + (5,), L.CODE))
        if kind != 5 or text != (sy['sc_help'] if k == 1 else sy['sc_text']):
            fail(f'L: table {tab[0]:#x}: entry not as designed')
    if set(CM.BUTTONS) - set(new['screenshot']['buttons']) or L.CODE in L.BL.used_codes(bi, CM.VALID):
        fail('L: the settings with the code')
    for sid in new['screenshot']['buttons']:
        codes = CM.valid(ni, sid)[2]
        if codes[-2:] != (L.CODE, CM.OFF) or codes.count(L.CODE) != 1:
            fail(f'L: setting {sid}: {codes}')
    print('L ok')
    model()
    print('M ok')
    print('ALL PASS')


if __name__ == '__main__':
    main(*sys.argv[1:3])
