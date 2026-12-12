"""Model check of `qrow` and `mot` (blob.s, the High Res motion blend of the mode HR Motion). Offline.

  python3 -I patches/high_res/mot_check.py

Synthetic frames of one scene, sampled at each frame's offset: static (exact and with noise) almost no cell may take frame 1's
values and every cell's two greens agree (a static scene); on a ramp frame 1's bilinear value (`frw`, `bl2`) at a cell equals the merged
sample there; with a band that moves 1.5 px a frame each of its cell pairs is blended. `mot`'s result
must equal a model of it on the cells before it (the green site of the other parity, which the merge does not
read, keeps its value).
"""
import sys, re, struct, random, importlib.util
from pathlib import Path
W = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location('bl', W / 'patches/high_res/blob.py'); BL = importlib.util.module_from_spec(spec); spec.loader.exec_module(BL)
ST, SB3 = BL.ST, BL.SB3
AT, M32 = 0x10000000, 0xffffffff
s = (W / 'patches/high_res/blob.s').read_text()
src = ' .am33_2\n .section .blob,"ax"\n' + s[s.index('\ngnb:') + 1:s.index('\nrst:') + 1] + s[s.index('\nblob_data:') + 1:s.index('\ng_map:') + 1]
o, sy, _ = ST.assemble(src, {}, {'.blob': (AT, AT + 0x2000)})
blob = o['.blob']
ins = SB3.disasm(blob, AT, AT + sy['blob_data'] - AT)
code = {a: (op, args) for a, op, args in ins}; order = [a for a, _, _ in ins]; after = dict(zip(order, order[1:] + [None]))
mem = {}
def rb(a, n):
    out = bytearray()
    for k in range(n):
        pg = mem.get((a + k) >> 12); out.append(pg[(a + k) & 4095] if pg else 0)
    return bytes(out)
def wb(a, bs):
    for k, x in enumerate(bs):
        p = (a + k) >> 12
        if p not in mem: mem[p] = bytearray(4096)
        mem[p][(a + k) & 4095] = x
wb(AT, blob)
sg = lambda v: v - (1 << 32) if v & 0x80000000 else v
def run(entry, regs, skip=(), ret_d0=False):
    r = dict(d0=0, d1=0, d2=0, d3=0, a0=0, a1=0, a2=0, a3=0, sp=0x5000000); r.update(regs)
    pc = entry; z = c = False; sv = (0, 0); stack = []; n = 0; r['mdr'] = 0
    val = lambda x: r[x] if x in r else int(x, 0) & M32
    def ea(x):
        m = re.fullmatch(r'\((?:(-?\w+),)?(\w+)\)', x)
        if not m.group(1) and m.group(2) not in r: return int(m.group(2), 0)
        return (r[m.group(2)] + (int(m.group(1), 0) if m.group(1) else 0)) & M32
    while True:
        op, args = code[pc]; a = [x.strip() for x in re.split(r',(?![^(\[]*[\)\]])', args)] if args else []
        nx = after[pc]; n += 1
        if op == 'mov' and a[0].startswith('('): r[a[1]] = struct.unpack('<I', rb(ea(a[0]), 4))[0]
        elif op == 'mov' and a[1].startswith('('): wb(ea(a[1]), struct.pack('<I', r[a[0]] & M32))
        elif op == 'mov': r[a[1]] = val(a[0])
        elif op == 'movhu' and a[0].startswith('('): r[a[1]] = struct.unpack('<H', rb(ea(a[0]), 2))[0]
        elif op == 'movhu': wb(ea(a[1]), struct.pack('<H', r[a[0]] & 0xffff))
        elif op == 'movbu' and a[0].startswith('('): r[a[1]] = rb(ea(a[0]), 1)[0]
        elif op == 'movbu': wb(ea(a[1]), bytes([r[a[0]] & 0xff]))
        elif op == 'and': r[a[1]] &= val(a[0]); z = r[a[1]] == 0; sv = (sg(r[a[1]]), 0)
        elif op == 'or': r[a[1]] |= val(a[0])
        elif op == 'lsr': r[a[1]] >>= (val(a[0]) & 31)
        elif op == 'asr': r[a[1]] = (sg(r[a[1]]) >> (val(a[0]) & 31)) & M32
        elif op == 'asl': r[a[1]] = (r[a[1]] << (val(a[0]) & 31)) & M32
        elif op == 'asl2': r[a[0]] = (r[a[0]] << 2) & M32
        elif op == 'add':
            v = r[a[1]] + val(a[0]); r[a[1]] = v & M32; z = r[a[1]] == 0; c = v > M32; sv = (sg(r[a[1]]), 0)
        elif op == 'sub': c = r[a[1]] < val(a[0]); r[a[1]] = (r[a[1]] - val(a[0])) & M32; z = r[a[1]] == 0
        elif op == 'inc': r[a[0]] = (r[a[0]] + 1) & M32
        elif op == 'clr': r[a[0]] = 0
        elif op == 'exth': r[a[0]] = (r[a[0]] & 0xffff) - (0x10000 if r[a[0]] & 0x8000 else 0) & M32
        elif op == 'extbu': r[a[0]] &= 0xff
        elif op == 'btst': z = (r[a[1]] & val(a[0])) == 0
        elif op == 'cmp': v = val(a[0]); z = r[a[1]] == v; c = r[a[1]] < v; sv = (sg(r[a[1]]), sg(v))
        elif op in ('beq', 'bne', 'bcs', 'bcc', 'bra', 'bge', 'bgt', 'blt', 'bhi', 'bls'):
            t = int(a[0], 16)
            if {'bra': True, 'beq': z, 'bne': not z, 'bcs': c, 'bcc': not c, 'bge': sv[0] >= sv[1], 'bgt': sv[0] > sv[1], 'blt': sv[0] < sv[1], 'bhi': not c and not z, 'bls': c or z}[op]: nx = t
        elif op == 'jmp': nx = int(a[0], 16)
        elif op == 'mul':
            v = sg(r[a[1]]) * sg(r[a[0]]); r[a[1]] = v & M32; r['mdr'] = (v >> 32) & M32
        elif op == 'mulu':
            v = r[a[1]] * r[a[0]]; r[a[1]] = v & M32; r['mdr'] = v >> 32
        elif op == 'divu':
            v = (r['mdr'] << 32 | r[a[1]]); r[a[1]] = (v // r[a[0]]) & M32; r['mdr'] = v % r[a[0]]
        elif op == 'call' and int(a[0], 16) in skip: pass
        elif op == 'call':                          # the return address goes to (sp), as on the camera
            wb(r['sp'], struct.pack('<I', nx))
            stack.append((nx, {k: r[k] for k in ('d2', 'd3', 'a2', 'a3')}, r['sp'])); r['sp'] -= int(a[-1], 0); nx = int(a[0], 16)
        elif op in ('ret', 'rets'):
            if not stack: return (r['d0'], r['d1']) if ret_d0 else n
            nx, sv0, sp = stack.pop(); r.update(sv0); r['sp'] = sp
        else: raise SystemExit(f'not modelled {op} {args}')
        pc = nx
def pack(px):
    out = b''
    for g in range(0, len(px), 10):
        p = px[g:g + 10]
        out += struct.pack('<4I', p[0] | p[1] << 12 | (p[2] & 0xff) << 24, p[2] >> 8 | p[3] << 4 | p[4] << 16 | (p[5] & 15) << 28, p[5] >> 4 | p[6] << 8 | p[7] << 20, p[8] | p[9] << 12)
    return out
# buffer order of q_tab: frame (ey, ex) in half pixels from frame 1
QT = [(0xb0000000, (0, 0)), (0xb3df4000, (-2, -4)), (0xb7be8000, (-2, 2)), (0xb9ae2000, (-4, 2)),
      (0xb1efa000, (1, -3)), (0xb5cee000, (-3, -1)), (0xbb9dc000, (-5, -1)), (0xbd8d6000, (-5, -3))]
NX = 5200
LINEAR = False
def scene(P, Q, t, move):
    if LINEAR: return 500 + P // 2 + Q                 # a smooth ramp, for the geometry
    if move and 4100 <= Q < 4300: Q += 3 * t          # a band that moves 1.5 px a frame
    return 300 + (P * 37 + Q * 53 + (P * Q) % 211) % 3000
def setup(Y, move, noise):
    random.seed(Y)
    order = {0xb0000000 + k * 0x1efa000: k for k in range(8)}
    for base, (ey, ex) in QT:
        t = order[base]
        for y in range(max(0, Y // 2 - 6), Y // 2 + 6):
            row = [min(4095, max(0, scene(2 * y - ey, 2 * x - ex + 1, t, move) + (random.randint(-noise, noise) if noise else 0))) for x in range(NX)]
            wb(base - 0x40000000 + 8320 * y, pack(row))
    return order
BUF = 0x30000000
FRW = BUF + 8192
def frame0(y, x):
    g = rb(0x70000000 + 8320 * y + 16 * (x // 10), 16); v = int.from_bytes(g, 'little'); return v >> (12 * (x % 10)) & 4095
def f0(y, x):
    while y < 0: y += 2
    while y > 3903: y -= 2
    while x < 0: x += 2
    while x > 5199: x -= 2
    return frame0(y, x)
def bil(P, Q, oy, ox):
    ry, rx = P - 2 * oy, Q - 2 * ox
    y0, wy, x0, wx = oy + 2 * (ry >> 2), ry & 3, ox + 2 * (rx >> 2), rx & 3
    def row(y):
        a = f0(y, x0); b = f0(y, x0 + 2) if wx else a
        return 4 * a + wx * (b - a)
    t = row(y0)
    v = 4 * t if not wy else 4 * t + wy * (row(y0 + 2) - t)
    return (v + 8) >> 4
def col(Y, strip, j):
    return 2 * (strip * 200 + j - 16) - (Y & 1)
def weight(c):
    hi, lo = max(c[1], c[2]), min(c[1], c[2])
    e = 32 * (hi - lo) - (1536 + hi)
    return 0 if e <= 0 else min(256, (e << 7) // (1536 + hi))
def cells(Y, strip, skip=()):
    off = (strip * 320 - 16 - 0x40000000) & M32
    n = run(sy['qrow'], dict(d0=Y & M32, d1=off, a0=BUF, a1=FRW), skip)
    return [struct.unpack('<4H', rb(BUF + 8 * j, 8)) for j in range(232)], n
ok = True
# every read of the mode byte takes its ND bits (and 3, btst 3), its 14-bit bit (lsr 2) or its motion bit (btst 8)
for f in ('blob.s', 'hr.s.in'):
    ls = (W / 'patches/high_res' / f).read_text().split('\n')
    for i, l in enumerate(ls):
        if l.startswith(' movbu (0x6250f941),') and not re.match(r' (and 3|btst 3|lsr 2|btst 8),', ls[i + 1]):
            print(f'{f}:{i + 1}: the mode byte is read whole'); ok = False
# the mode's getters for every value of the menu: ND, frames, rows, width, row bytes, 14 bit
gs = s[s.index('\nndm:') + 1:s.index('\nnch:') + 1]
go, gy, _ = ST.assemble(' .am33_2\n .section .blob,"ax"\n' + gs, {}, {'.blob': (AT + 0x4000, AT + 0x5000)})
gi = SB3.disasm(go['.blob'], AT + 0x4000, AT + 0x4000 + len(go['.blob']))
code.update({a: (op, args) for a, op, args in gi}); after.update(dict(zip([a for a, _, _ in gi], [a for a, _, _ in gi][1:] + [None])))
for m, nd, fr, rows, wid, rb_, b14 in ((0, 0, 8, 7792, 10400, 16640, 0), (8, 0, 8, 7792, 10400, 16640, 0),
                                      (1, 1, 2, 3904, 5200, 8320, 0), (2, 1, 4, 3904, 5200, 8320, 0),
                                      (3, 1, 8, 3904, 5200, 8320, 0), (5, 1, 2, 3904, 5220, 9280, 1),
                                      (6, 1, 4, 3904, 5220, 9280, 1), (7, 1, 8, 3904, 5220, 9280, 1)):
    wb(0x6250f941, bytes([m]))
    g = lambda nm, i: run(gy[nm], {}, ret_d0=True)[i]
    got = (g('ndm', 0), g('nfr', 1), g('hgt', 1), g('wdt', 1), g('rwb', 0), g('n14', 0))
    if got != (nd, fr, rows, wid, rb_, b14): print(f'mode {m}: getters give {got}'); ok = False
wb(0x6250f941, b'\x00')                # High Res: no `mot`, the partial unpack
setup(100, False, 0)
n_fast = cells(100, 10)[1]
print(f'High Res (mode 0): {n_fast} instructions for qrow')
wb(0x6250f941, b'\x08')                # HR Motion
LINEAR = True                         # geometry: on a ramp, frame 1's bilinear value at a cell is the merged sample there
for Y, strip in ((100, 10), (101, 10), (-1, 0), (7792, 25), (102, 0), (103, 25)):
    setup(min(max(Y, 0), 7790), False, 0)
    pre, _ = cells(Y, strip, skip={sy['mot']})
    wb(FRW + 3712 + 328, struct.pack('<2i', -2**31, -2**31))     # no rows held, as at a strip's first cell row
    run(sy['frw'], dict(d0=Y & M32, d1=(strip * 320 - 16 - 0x40000000) & M32, a0=FRW))
    worst = 0
    for j in range(14, 218, 2):
        for st, (oy, ox) in enumerate(((0, 0), (0, 1), (1, 0), (1, 1))):
            two = run(sy['bl2'], dict(d0=(Y - 2 * oy) & 3, d1=(2 * (j - 6) - (Y & 1) - 2 * ox) & M32, a0=FRW + 4 * oy, a1=ox), ret_d0=True)
            for jj, got in zip((j, j + 1), two):
                if got != bil(Y, col(Y, strip, jj), oy, ox): print('bl2 differs from the model', Y, jj, st); ok = False
                if 0 < Y < 7000 and 20 <= jj < 212: worst = max(worst, abs(got - pre[jj][st]))  # the image's edges: clamped
    print(f'Y={Y}: frame 1 bilinear vs merged sample on a ramp: largest difference {worst}')
    ok &= worst <= 1
LINEAR = False
OFF = (10 * 320 - 16 - 0x40000000) & M32
def strip_pass(Y0, rows, move, noise):
    """mch's order: rows Y0 - 1 and Y0, then for each row Y the cell row Y + 1, after which row Y is final.
    -> each row's cells as the merge reads them, each row's cells before `mot`, instructions."""
    setup(Y0 + rows // 2, move, noise)
    pre = {}
    for r in range(Y0 - 1, Y0 + rows + 1):
        run(sy['qrow'], dict(d0=r & M32, d1=OFF, a0=BUF + 0x10000, a1=FRW), {sy['mot']})
        pre[r] = [struct.unpack('<4H', rb(BUF + 0x10000 + 8 * j, 8)) for j in range(232)]
    got, n = {}, 0
    for r in range(Y0 - 1, Y0 + rows + 1):
        n += run(sy['qrow'], dict(d0=r & M32, d1=OFF, a0=BUF + 1856 * ((r - Y0 + 1) % 3), a1=FRW + (r == Y0 - 1)))
        if r > Y0:
            b = BUF + 1856 * ((r - 1 - Y0 + 1) % 3)
            got[r - 1] = [struct.unpack('<4H', rb(b + 8 * j, 8)) for j in range(232)]
    return got, pre, n
for move, noise in ((False, 0), (False, 40), (True, 0), (True, 40)):
    Y0, R = 100, 4
    got, pre, n = strip_pass(Y0, R, move, noise)
    dz = lambda w: w if w >= 8 else 0     # a weight below 16 / 256 counts as none
    wr = {r: [0] + [dz(max(weight(pre[r][14 + 2 * k]), weight(pre[r][15 + 2 * k])) >> 1) for k in range(102)] + [0]
          for r in pre}
    exact = True; full = part = top = 0
    for Y in range(Y0, Y0 + R):
        want = list(pre[Y])
        for k in range(102):
            w = 2 * max(wr[r][kk] for r in (Y - 1, Y, Y + 1) for kk in (k, k + 1, k + 2))
            if not w: continue
            full += w == 256; part += w < 256; top = max(top, w)
            for jj in (14 + 2 * k, 15 + 2 * k):
                f = [bil(Y, col(Y, 10, jj), oy, ox) for oy, ox in ((0, 0), (0, 1), (1, 0), (1, 1))]
                want[jj] = tuple(m if st == 2 - (Y & 1) else m + (((fv - m) * w) >> 8)
                                 for st, (m, fv) in enumerate(zip(pre[Y][jj], f)))
        exact &= got[Y][14:218] == want[14:218]
    print(f'move={move} noise={noise} rows {Y0}..{Y0 + R - 1}: pairs blended fully {full}, partly {part}; '
          f'largest weight {top}; as the model: {exact}; {n // (R + 2)} instructions a row (qrow and mot)')
    ok &= exact
    if not move: ok &= full + part == 0  # noise of +-40 blends nothing
    if move: ok &= full + part >= 4 * 52
print('OK' if ok else 'FAILED')
