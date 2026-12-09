#!/usr/bin/env python3
"""Model check of the blob's `nad` and `npk` (blob.s, the mode ND). Offline.

  python3 -I patches/high_res/nd_check.py

Assembles the two routines, interprets their instructions (the few forms they use) on 8 strips of 200 random 12-bit
samples, packed as the frames are (10 samples in 4 words), and compares: the sums after 8 `nad` with the samples'
sums, `npk`'s 320 B with the packed (sum + 4) / 8, and that neither wrote past its buffer.
"""
import importlib.util, random, re, struct
from pathlib import Path

HERE = Path(__file__).resolve().parent


def _load(name, path):
    s = importlib.util.spec_from_file_location(name, path); m = importlib.util.module_from_spec(s); s.loader.exec_module(m); return m


BL = _load('ep7_hr_nd_check', HERE / 'blob.py')
ST, SB3 = BL.ST, BL.SB3
AT, M32 = 0x10000000, 0xffffffff


def pack(px):
    out = b''
    for g in range(0, len(px), 10):
        p = px[g:g + 10]
        out += struct.pack('<4I', p[0] | p[1] << 12 | (p[2] & 0xff) << 24, p[2] >> 8 | p[3] << 4 | p[4] << 16 | (p[5] & 15) << 28,
                           p[5] >> 4 | p[6] << 8 | p[7] << 20, p[8] | p[9] << 12)
    return out


def main():
    s = (HERE / 'blob.s').read_text()
    src = ' .am33_2\n .section .blob,"ax"\n' + s[s.index('\nnad:') + 1:s.index('\nmch:') + 1]
    o, sy, _ = ST.assemble(src, {}, {'.blob': (AT, AT + 0x800)})
    ins = SB3.disasm(o['.blob'], AT, AT + len(o['.blob']))
    code = {a: (op, args) for a, op, args in ins}
    order = [a for a, _, _ in ins]
    after = dict(zip(order, order[1:] + [None]))

    def run(entry, regs, mem):
        pc, r, z, n = entry, dict(regs), False, 0

        def val(x):
            return r[x] if x in r else int(x, 0) & M32

        def ea(x):
            m = re.fullmatch(r'\((?:(-?\w+),)?(\w+)\)', x)
            return (r[m.group(2)] + (int(m.group(1), 0) if m.group(1) else 0)) & M32

        while True:
            op, args = code[pc]
            a = [x.strip() for x in re.split(r',(?![^(]*\))', args)] if args else []
            n, nx = n + 1, after[pc]
            if op == 'mov' and a[0].startswith('('):
                r[a[1]] = struct.unpack_from('<I', mem, ea(a[0]))[0]
            elif op == 'mov' and a[1].startswith('('):
                struct.pack_into('<I', mem, ea(a[1]), r[a[0]])
            elif op == 'mov':
                r[a[1]] = val(a[0])
            elif op == 'movhu' and a[0].startswith('('):
                r[a[1]] = struct.unpack_from('<H', mem, ea(a[0]))[0]
            elif op == 'movhu':
                struct.pack_into('<H', mem, ea(a[1]), r[a[0]] & 0xffff)
            elif op == 'and':
                r[a[1]] &= val(a[0])
            elif op == 'or':
                r[a[1]] |= val(a[0])
            elif op == 'lsr':
                r[a[1]] >>= val(a[0])
            elif op == 'asl':
                r[a[1]] = (r[a[1]] << val(a[0])) & M32
            elif op == 'add':
                r[a[1]] = (r[a[1]] + val(a[0])) & M32
            elif op == 'extbu':
                r[a[0]] &= 0xff
            elif op == 'cmp':
                z = r[a[1]] == val(a[0])
            elif op in ('bne', 'beq'):
                nx = int(a[0], 16) if z == (op == 'beq') else nx
            elif op == 'jmp':
                nx = int(a[0], 16)
            elif op == 'ret':
                return n
            else:
                raise SystemExit(f'instruction not modelled: {op} {args}')
            pc = nx

    random.seed(1)
    frames = [[random.choice([0, 4095, random.randrange(4096)]) for _ in range(200)] for _ in range(8)]
    mem, sums, out, n = bytearray(0x8000), 0x6000, 0x7000, 0
    for f in range(8):
        mem[0x1000 + 0x200 * f:0x1000 + 0x200 * f + 320] = pack(frames[f])
    zero = dict(d0=0, d1=0, d2=0, d3=0, a2=0, a3=0)
    for f in range(8):
        n += run(sy['nad'], dict(zero, a0=0x1000 + 0x200 * f, a1=sums), mem)
    got = list(struct.unpack_from('<200H', mem, sums))
    if got != [sum(frames[f][i] for f in range(8)) for i in range(200)] or any(mem[sums + 400:sums + 416]):
        raise SystemExit('FAILED nad')
    n += run(sy['npk'], dict(zero, a0=sums, a1=out), mem)
    if bytes(mem[out:out + 320]) != pack([(v + 4) >> 3 for v in got]) or any(mem[out + 320:out + 336]):
        raise SystemExit('FAILED npk')
    print(f'nad, npk ok: {n / 200:.1f} instructions a pixel for 8 frames')


if __name__ == '__main__':
    main()
