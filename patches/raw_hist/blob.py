#!/usr/bin/env python3
"""RAWHIST.BIN for raw_hist's loader. docs/RAW_HIST.md.

  python3 -I patches/raw_hist/blob.py OUT.BIN [SOURCE.s]      (no SOURCE: blob.s)

The file: a 16-B header the loader checks (+0 'RWH1', +4 build.build_id(), +8 the file's size, +12 the CRC-32 of the
bytes 16..size-1), then the code the loader enters at +16 with `calls` (a0 = the histogram drawer's buffer) through
the cached alias of the block it was read into. The source starts with the magic (it marks the start; the header
takes its place). The code has to be position-independent: it is assembled at two addresses and the bytes must be
equal; calls and jumps out of the blob, `retf` and `setlb` are rejected. Less than build.BSIZE bytes.
"""
import importlib.util, struct, sys, zlib
from pathlib import Path

HERE = Path(__file__).resolve().parent


def _load(name, path):
    s = importlib.util.spec_from_file_location(name, path); m = importlib.util.module_from_spec(s); s.loader.exec_module(m); return m


RH = _load('ep7_rh_build_b', HERE / 'build.py')
ST, SB3 = RH.ST, RH.SB3


def build(src):
    outs = []
    for at in (0x10000000, 0x23456780):
        out, sy, _ = ST.assemble(src, {}, {'.blob': (at, at + RH.BSIZE)})
        code = out['.blob']
        if sy['blob'] != at or sy['blob_end'] != at + len(code):
            raise SystemExit('layout')
        outs.append((at, code))
    (at, code), (_, other) = outs
    if code != other:
        raise SystemExit('not position-independent')
    if code[:4] != b'RWH1' or RH.HDR + len(code) - 4 >= RH.BSIZE:
        raise SystemExit('magic or size')
    for a, op, args in SB3.disasm(code[4:], at + 4, at + len(code)):
        if op in ('retf', 'setlb', 'trap') or op.startswith('l') and op in ('lne', 'leq', 'lra', 'lcc', 'lcs', 'lge', 'lgt', 'lle', 'llt', 'lhi', 'lls'):
            raise SystemExit(f'{op} at +{a - at:#x}')
        if op in ('call', 'calls', 'jmp', 'jsr') or op.startswith('b') and op not in ('btst', 'bset', 'bclr'):
            t = args.split(',')[0]
            if not t.startswith('0x') or not at + 4 <= int(t, 16) < at + len(code):
                raise SystemExit(f'{op} {args} at +{a - at:#x} leaves the blob')
    return pack(code[4:])


def pack(body, build_id=None):
    """RAWHIST.BIN: the header rh_do checks, then the code."""
    size = RH.HDR + len(body)
    return b'RWH1' + struct.pack('<III', RH.build_id() if build_id is None else build_id, size, zlib.crc32(body) & 0xffffffff) + body


if __name__ == '__main__':
    if len(sys.argv) not in (2, 3):
        raise SystemExit(__doc__)
    code = build(Path(sys.argv[2] if len(sys.argv) == 3 else HERE / 'blob.s').read_text())
    Path(sys.argv[1]).write_bytes(code)
    print(f'wrote {sys.argv[1]}: {len(code)} B')
