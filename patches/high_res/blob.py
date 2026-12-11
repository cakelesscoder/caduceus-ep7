#!/usr/bin/env python3
"""HIGHRES.BIN with a code blob for high_res's loader. docs/HIGH_RES.md.

  python3 -I patches/high_res/blob.py OUT.BIN MODE [SOURCE.s]      (no SOURCE: the loader test blob)
  python3 -I patches/high_res/blob.py --plain OUT.BIN MODE          (init writes two markers and returns)

File: a 16-B header (+0 'EP7H', +4 the build ID of build.py's build_id(), +8 the file's size, +12 the CRC-32 of bytes
16..size-1; the loader's hr_chk refuses the file unless all match), byte 16 the card mode (e.g. '0'), bytes 17..19 zero,
then the blob. The loader reads the file into its 16 KB block at +1004, so the blob sits at +1024 (uncached B + 1024; it runs from the cached alias B + 1024 - 0x40000000).

Blob: +0 magic 'PSX1', +4 init. The loader enters init with `calls` through the block's uncached alias (d0 = B
uncached). init applies the relocation table `rtab` (pairs of u32: offset in the blob, absolute target; ended by a zero
offset): every d32 call / jmp (`dd` / `dc`) whose target lies outside the blob is a firmware call, and its displacement
is rewritten for the blob's cached address. Only then does init enter `body` through the cached alias (`calls`,
d0 = B uncached), so no cached line of the blob is fetched before it is patched. body keeps sp and returns with `rets` (d2, d3, a2, a3 are saved by init).
A second table follows rtab's end mark (pairs of u32: offset in the blob, value relative to the blob; ended by a zero
offset): every `mov` whose 32-bit operand is an address inside the blob gets the blob's cached address added, so
blob code can pass pointers to its own code and data (callbacks, handler tables) and reach its variables without B.
d16 calls to firmware cannot be relocated and are rejected; so are fb-prefixed forms, mul/div/setlb and trap, unless
the source has a line `/* ported */` (code carried over from another body as its own bytes). A line `/* mul div */`
allows mul / mulu / div / divu alone (they change MDR: for code that is entered by a call and makes calls itself,
so that nothing above it returns by MDR). With a label
`blob_data`, only the bytes before it are read as code. A line `/* blob end B+N */` limits the blob with its tables to
the block below B+N (the blob's own areas start there).
Firmware targets are symbols: PL.SYMS, plus lines `/* fw NAME = 0xADDR */` in the source (a bare number as a call
target is not an absolute address).
"""
import importlib.util, re, struct, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]


def _load(name, path):
    s = importlib.util.spec_from_file_location(name, path); m = importlib.util.module_from_spec(s); s.loader.exec_module(m); return m


HR = _load('ep7_hr_build_b', HERE / 'build.py')
ST, SB3 = HR.ST, HR.SB3
PH = 0x10000000                       # placeholder base: far from the firmware, so every firmware call is d32
CODE = 0x6000                         # blob room in the block after the file header: 16384 - 1024, kept below

RELOC = """
 .section .blob,"ax"
blob:
 .ascii "PSX1"
init:                                 /* calls; d0 = B (uncached) */
 movm [d2,d3,a2,a3],(sp)
 add -4,sp
 mov d0,a2                            /* a2 = B, uncached */
 mov a2,a3
 add {rt},a3                          /* a3 = rtab (uncached) */
r_next:
 mov (a3),d0                          /* site offset in the blob; 0 ends the table */
 cmp 0,d0
 beq r_done
 mov (4,a3),d1                        /* absolute target */
 mov a2,d2
 add {cached},d2                      /* cached address of the blob */
 add d0,d2                            /* the instruction's cached address */
 sub d2,d1                            /* displacement */
 mov a2,a0
 add 1025,a0
 add d0,a0                            /* uncached address of the displacement */
 movbu d1,(a0)
 lsr 8,d1
 movbu d1,(1,a0)
 lsr 8,d1
 movbu d1,(2,a0)
 lsr 8,d1
 movbu d1,(3,a0)
 add 8,a3
 bra r_next
r_done:
 add 8,a3                             /* the second table: words that hold blob-relative addresses */
a_next:
 mov (a3),d0                          /* offset of the word in the blob; 0 ends the table */
 cmp 0,d0
 beq a_done
 mov (4,a3),d1                        /* its value, relative to the blob */
 add a2,d1
 add {cached},d1                      /* the cached address */
 mov a2,a0
 add 1024,a0
 add d0,a0                            /* uncached address of the word */
 movbu d1,(a0)
 lsr 8,d1
 movbu d1,(1,a0)
 lsr 8,d1
 movbu d1,(2,a0)
 lsr 8,d1
 movbu d1,(3,a0)
 add 8,a3
 bra a_next
a_done:
 mov a2,a1
 add {bodyc},a1                       /* body's cached address */
 mov a2,d0                            /* d0 = B */
 calls (a1)
 add 4,sp
 movm (sp),[d2,d3,a2,a3]
 clr d0
 rets
"""

GAP = ''

TEST = """
body:                                 /* calls (cached); d0 = B (uncached). The loader test: a relocated firmware call */
 add -8,sp                            /* (0,sp): return slot of the inner call */
 mov d0,a3                            /* (init saved d2, d3, a2, a3) */
 mov 0x21,d0
 movbu d0,(1021,a3)                   /* '!': body ran from the cached alias */
 call ep7_ap_p,[d2],8                 /* relocated: d0 1, a0 P with a card table */
 movbu d0,(1022,a3)                   /* 1: the relocated call returned */
 mov 0x3f,d0
 movbu d0,(1023,a3)                   /* '?': back from it */
 add 8,sp
 rets
"""


def build(body_src, syms):
    """-> blob bytes (rtab appended), from the body source (label `body`, entered with `calls` through the cached
    alias, d0 = B uncached; keeps sp; returns with `rets`; d2, d3, a2, a3 free)."""
    rt_off = body_off = 0
    for attempt in range(3):
        src = RELOC.format(rt=1024 + rt_off, cached=hex(1024 - 0x40000000),
                           bodyc=hex((1024 + body_off - 0x40000000) & 0xffffffff)) + GAP + body_src + '\n .balign 4\nrtab:\n'
        out, sy, lst = ST.assemble(src, syms, {'.blob': (PH, PH + CODE)})
        code = out['.blob']
        rt_off, body_off = sy['rtab'] - PH, sy['body'] - PH
    end = sy.get('blob_data', sy['rtab'])
    ins = SB3.disasm(code[:end - PH], PH, end)
    ported = '/* ported */' in body_src
    muldiv = ('mul', 'mulu', 'div', 'divu') if '/* mul div */' in body_src else ()
    bad = [(hex(a - PH), op) for a, op, _ in ins
           if (op in HR.BAD and not ported and op not in muldiv) or op.startswith('.') or op == '(bad)']
    if bad:
        raise SystemExit(f'forbidden or undecodable instructions: {bad[:6]}')
    if not ported and any(code[a - PH] == 0xfb for a, _, _ in ins):
        raise SystemExit('fb-prefixed form')
    rel, absr = [], []
    for (a, op, args), nxt in zip(ins, [x[0] for x in ins[1:]] + [end]):
        if op == 'mov' and nxt - a >= 6:
            v = struct.unpack_from('<I', code, nxt - 4 - PH)[0]
            if PH <= v < PH + len(code):
                absr.append((nxt - 4 - PH, v - PH))
    for a, op, args in ins:
        if op in ('call', 'jmp', 'calls') and args.split(',')[0].startswith('0x'):
            t = int(args.split(',')[0], 16)
            if PH <= t < PH + CODE:
                continue
            if code[a - PH] not in (0xdd, 0xdc):
                raise SystemExit(f'{op} {t:#x} at +{a - PH:#x}: not a d32 form, cannot be relocated')
            rel.append((a - PH, t))
    tab = b''.join(struct.pack('<II', o, t) for o, t in rel) + struct.pack('<II', 0, 0)
    tab += b''.join(struct.pack('<II', o, v) for o, v in absr) + struct.pack('<II', 0, 0)
    blob = code + tab
    if HR.HDR + 4 + len(blob) >= HR.FMAX:
        raise SystemExit(f'blob {len(blob)} B too large')
    m = re.search(r'/\* blob end B\+(\d+) \*/', body_src)
    if m and HR.BOFS + len(blob) > int(m.group(1)):
        raise SystemExit(f'blob ends at B+{HR.BOFS + len(blob)}, past its declared end B+{m.group(1)}')
    if blob[:4] != HR.BMAGIC:
        raise SystemExit('magic')
    return blob, rel + [(o, PH + v) for o, v in absr]


PLAIN = """
 .section .blob,"ax"
 .ascii "PSX1"
init:                                 /* calls; d0 = B (uncached). No relocation, no call: markers only */
 mov d0,a0
 mov 0x21,d1
 movbu d1,(1021,a0)
 mov 0x3f,d1
 movbu d1,(1023,a0)
 clr d0
 rets
"""


def card_file(mode, blob):
    """HIGHRES.BIN: the 16-B header hr_chk checks ('EP7H', build ID, size, CRC-32 of bytes 16..size-1), the mode byte and
    three zero bytes, the blob."""
    import zlib
    body = mode + b'\0\0\0' + blob
    size = HR.HDR + len(body)
    return HR.HMAGIC + struct.pack('<III', HR.build_id(), size, zlib.crc32(body) & 0xffffffff) + body


def main():
    if len(sys.argv) >= 2 and sys.argv[1] == '--plain':
        out, mode = Path(sys.argv[2]), sys.argv[3].encode()
        o, sy, _ = ST.assemble(PLAIN, {}, {'.blob': (PH, PH + 0x100)})
        out.write_bytes(card_file(mode, o['.blob']))
        print(f'wrote {out}: {out.stat().st_size} B (plain test blob)')
        return
    if len(sys.argv) not in (3, 4) or len(sys.argv[2]) != 1:
        raise SystemExit(__doc__)
    out, mode = Path(sys.argv[1]), sys.argv[2].encode()
    body = Path(sys.argv[3]).read_text() if len(sys.argv) == 4 else TEST
    syms = dict(HR.PL.SYMS, **{k: int(v, 16) for k, v in re.findall(r'/\*\s*fw\s+(\w+)\s*=\s*(0x[0-9a-fA-F]+)\s*\*/', body)})
    blob, rel = build(body, syms)
    out.write_bytes(card_file(mode, blob))
    print(f'wrote {out}: {out.stat().st_size} B, {len(rel)} relocations: ' + ', '.join(f'+{o:#x}->{t:#x}' for o, t in rel))


if __name__ == '__main__':
    main()
