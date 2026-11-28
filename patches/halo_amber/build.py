#!/usr/bin/env python3
"""Amber halo on a plain Glow- look (v0.36.1): the halation side of the Halo dial's amber flag. Layer after halo_800t. Offline.

  .venv/bin/python -I patches/v032/build.py ... --extra halo_800t=patches/halo_800t/build.py --extra halo_amber=patches/halo_amber/build.py

The problem (owner, v0.36): on a slot whose look is a plain Glow- bloom (+28 = 1, +45 = 0) the Halo dial gave Red only.
Amber is +45 = 2, and +45 is also the bloom's own tint, so the dial refused it rather than recolour the glow.

The fix: slot +52 bit 4 (0x10) = amber halo, whatever +45 holds. +52 & 15 stays the override (0 look, 1 Off, 2..4 Low /
Med / High). The extras_pages Halo dial writes the flag only where it used to refuse (plain Glow-); any other write of +52
overwrites the whole byte and so clears it. Here:
  - hl_stg (0x601de280, halation .hlf): its first 5 B -> jmp hl_s2; hl_s2 is hl_stg with +52 & 15 (bad values still 0).
  - hl_lvl's tint (0x601de8b0, 11 B: movbu (45,a0),d3 .. inc d3) -> jmp hl_tn + nops; hl_tn: flag -> tint 2 (amber), else
    the old +45 rule; back to 0x601de8bb. hl_lvl is the only reader of the tint (h6 gets tint << 4 | stage from it).
  - Both helpers in hl_run's h2 bytes that h6 left unused (0x601de91c.., halation_h6 reclaim '.hlb'), section 1 as hl_stg.
  - SD loader v3 range: slot +52 span 4 -> 20, so a card the camera saved with the flag loads (0x605b7721 + 52).
Speed: one byte read and a test per capture. No new memory.

apply(spec, version) -> spec.
"""
import struct, subprocess, tempfile
from pathlib import Path

BASE = 0x60020020
SRC = 'patches/halo_amber'
TC = Path.home() / 'ep7fw-toolchains/mn10300/bin'
HL_STG, HL_AUTO = 0x601de280, 0x601de291
STG_OLD = bytes.fromhex('f84034a000')                       # movbu (52,a0),d0; cmp 0,d0
TINT_AT, TINT_BACK = 0x601de8b0, 0x601de8bb
TINT_OLD = bytes.fromhex('f84c2d2bffaf04c4030c4c')         # movbu (45,a0),d3; add -1,d3; cmp 4,d3; bcs; clr d3; inc d3
AT, END = 0x601de91c, 0x601dea3a                            # halation_h6 reclaim '.hlb'
SPAN52 = 0x605b7721 + 52
NOP = b'\xcb'

ASM = """
 .text
hl_s2:                            /* hl_stg with +52 & 15 (bit 4 = the amber flag) */
 movbu (52,a0),d0
 and 15,d0
 cmp 0,d0
 bne 1f
 jmp ep7_hl_auto
1:
 add -1,d0
 cmp 4,d0
 bcs 9f
 clr d0
9:
 retf [],0
hl_tn:                            /* hl_lvl's tint: d3 = 1..4 (a0 = slot); +52 bit 4 -> 2 amber, else +45 1..4, else 1 red */
 movbu (52,a0),d3
 btst 0x10,d3
 bne 2f
 movbu (45,a0),d3
 add -1,d3
 cmp 4,d3
 bcs 3f
 clr d3
3:
 inc d3
 jmp ep7_tint_back
2:
 mov 2,d3
 jmp ep7_tint_back
"""


def assemble():
    with tempfile.TemporaryDirectory() as t:
        t = Path(t)
        (t / 'p.s').write_text(ASM)
        subprocess.run([TC / 'mn10300-elf-as', '-o', t / 'p.o', t / 'p.s'], check=True)
        subprocess.run([TC / 'mn10300-elf-ld', '-e', '0', '-Ttext', hex(AT), f'--defsym=ep7_hl_auto={HL_AUTO:#x}', f'--defsym=ep7_tint_back={TINT_BACK:#x}', '-o', t / 'p.elf', t / 'p.o'], check=True)
        subprocess.run([TC / 'mn10300-elf-objcopy', '-O', 'binary', '-j', '.text', t / 'p.elf', t / 'p.bin'], check=True)
        nm = subprocess.run([TC / 'mn10300-elf-nm', t / 'p.elf'], check=True, capture_output=True, text=True).stdout
        sy = {n: int(a, 16) for a, ty, n in (l.split() for l in nm.splitlines() if len(l.split()) == 3) if ty in 'tT' and n.startswith('hl_')}
        return (t / 'p.bin').read_bytes(), sy


def _edit(spec, addr, n):
    for e in spec['edits']:
        if e['kind'] != '0x100' or e['addr'].startswith('off:'):
            continue
        a, ln = int(e['addr'], 16), len(e['new']) // 2
        if a <= addr and addr + n <= a + ln:
            return e, addr - a
        if a < addr + n and addr < a + ln:
            raise SystemExit(f'{addr:#x}: the edit at {e["addr"]} straddles it')
    raise SystemExit(f'{addr:#x}: no edit covers it')


def put(spec, addr, old, new, why):
    e, o = _edit(spec, addr, len(new))
    b = bytearray.fromhex(e['new'])
    if bytes(b[o:o + len(old)]) != old:
        raise SystemExit(f'{addr:#x}: {bytes(b[o:o + len(old)]).hex()} != {old.hex()} ({why})')
    b[o:o + len(new)] = new
    e['new'] = b.hex()
    e['why'] += f' [halo_amber: {why}]'


def jmp(at, to):
    return b'\xdc' + struct.pack('<i', to - at)


def apply(spec, version=None):
    if 'halo_800t' not in spec or 'halo_amber' in spec:
        raise SystemExit('needs halo_800t, once')
    rec = {r[0]: (int(r[1], 16), int(r[2], 16)) for r in spec['halation_h6']['reclaim']}
    if rec.get('.hlb') != (AT, END):
        raise SystemExit(f'halation_h6 reclaim .hlb is {rec.get(".hlb")}')
    code, sy = assemble()
    if AT + len(code) > END:
        raise SystemExit(f'{len(code)} B does not fit')
    e, o = _edit(spec, AT, len(code))
    put(spec, AT, bytes.fromhex(e['new'])[o:o + len(code)], code, f'hl_s2 / hl_tn ({len(code)} B) in hl_run\'s unused h2 bytes')
    put(spec, HL_STG, STG_OLD, jmp(HL_STG, sy['hl_s2']), 'hl_stg -> jmp hl_s2 (+52 & 15)')
    put(spec, TINT_AT, TINT_OLD, jmp(TINT_AT, sy['hl_tn']) + NOP * (len(TINT_OLD) - 5), 'hl_lvl tint -> jmp hl_tn (+52 bit 4 = amber)')
    put(spec, SPAN52, b'\x04', b'\x14', 'SD loader v3 range slot +52 span 4 -> 20 (the amber flag)')
    end = (AT + len(code) + 15) & ~15
    spec['halation_h6']['reclaim'] = [[r[0], hex(end), *r[2:]] if r[0] == '.hlb' else r for r in spec['halation_h6']['reclaim']]
    spec['halo_amber'] = dict(built_by=SRC, version=version, flag='slot +52 bit 4 (0x10) = amber halo; +52 & 15 = override',
                              code=[hex(AT), len(code)], symbols={k: hex(v) for k, v in sy.items()},
                              sites={hex(HL_STG): 'hl_s2', hex(TINT_AT): 'hl_tn'}, loader_span52=20)
    return spec


if __name__ == '__main__':
    import argparse, json
    ap = argparse.ArgumentParser()
    ap.add_argument('spec', type=Path)
    ap.add_argument('--out', type=Path, required=True)
    ap.add_argument('--version')
    a = ap.parse_args()
    a.out.parent.mkdir(parents=True, exist_ok=True)
    a.out.write_text(json.dumps(apply(json.loads(a.spec.read_text()), a.version), indent=1))
