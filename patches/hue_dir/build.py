#!/usr/bin/env python3
"""Hue direction (issue #63): make a positive per-sector hue move the way the shared look format, the Control Panel
preview and every look in the packs mean it. Data only, 30 bytes. Offline.

  .venv/bin/python -I patches/v032/build.py releases/v0.31d/edits.json ... --extra hue_dir=patches/hue_dir/build.py

The cause. The bundles reader (patches/bundles, 0x60210900) turns a UI hue -7..7 into the COLOR record's native hue
through hue_lut at 0x60210b00 = -1000 * ui (the sign fishcu's PEN-F port used). Both readers use that one table: the
capture reader `hl` (literal at 0x60210c37) and the live-view routine (literal at 0x601e0f18). On the camera a native
-1000 * ui turns a positive hue toward the NEXT sector in the wheel order Y O OR R M V B BC C GC G YG (red + -> magenta,
yellow - -> green, cyan + -> green; issue #63 photos, and the OM-3 port's camera-tested "+ = Yellow -> Orange"). The
shared format (docs/FILM_SIMS.md section 4 "Hue", webapp/src/preview.ts, sim/pipeline.py) and every look were written
for the other way, toward the PREVIOUS sector (red + -> orange, green + -> green-cyan). So big hue values went the
wrong way on the camera: Faux IR's skies and yellows turned flat green, Classic Neg / Cuban Neg cyans went green.

The fix: hue_lut = +1000 * ui. Same table, same size, same address; 0 stays 0, so a profile with no hue (and no
LOOKS.BIN, where every hue is 0) renders exactly as before. The light table and every other byte are unchanged.

apply(spec, version) -> spec: rewrites the 30 bytes inside the existing reader edit at 0x60210900, after checking the
old table and that both literals still point at it.
"""
import struct

BASE = 0x60020020
HUE_LUT = 0x60210b00
LITERALS = (0x60210c37, 0x601e0f18)            # capture reader hl, live-view routine: `mov hue_lut,a1` imm32
OLD = struct.pack('<15h', *[-1000 * u for u in range(-7, 8)])
NEW = struct.pack('<15h', *[1000 * u for u in range(-7, 8)])
TAG = 'hue_dir (#63): hue_lut 0x60210b00 = +1000*ui (positive hue toward the previous sector, as the shared format)'


def _covering(spec, addr, n):
    hits = []
    for e in spec['edits']:
        if e['kind'] != '0x100' or e['addr'].startswith('off:'):
            continue
        a, ln = int(e['addr'], 16), len(e['new']) // 2
        if a <= addr and addr + n <= a + ln:
            hits.append(e)
        elif a < addr + n and addr < a + ln:
            raise SystemExit(f'{addr:#x}: an edit at {e["addr"]} straddles it')
    if len(hits) != 1:
        raise SystemExit(f'{addr:#x}: want one covering edit, found {len(hits)}')
    return hits[0]


def _bytes_at(spec, addr, n):
    e = _covering(spec, addr, n)
    o = addr - int(e['addr'], 16)
    return bytes.fromhex(e['new'])[o:o + n]


def apply(spec, version=None):
    for lit in LITERALS:
        if struct.unpack('<I', _bytes_at(spec, lit, 4))[0] != HUE_LUT:
            raise SystemExit(f'literal {lit:#x} no longer points at hue_lut {HUE_LUT:#x}')
    e = _covering(spec, HUE_LUT, len(OLD))
    o = HUE_LUT - int(e['addr'], 16)
    b = bytearray.fromhex(e['new'])
    if bytes(b[o:o + len(OLD)]) == NEW:
        raise SystemExit('hue_dir already applied')
    if bytes(b[o:o + len(OLD)]) != OLD:
        raise SystemExit(f'hue_lut is not the -1000*ui table: {bytes(b[o:o + len(OLD)]).hex()}')
    b[o:o + len(NEW)] = NEW
    e['new'] = b.hex()
    e['why'] += f' [{TAG}]'
    return spec


if __name__ == '__main__':
    import argparse, json
    from pathlib import Path
    ap = argparse.ArgumentParser()
    ap.add_argument('spec', type=Path)
    ap.add_argument('--out', type=Path, required=True)
    a = ap.parse_args()
    a.out.parent.mkdir(parents=True, exist_ok=True)
    a.out.write_text(json.dumps(apply(json.loads(a.spec.read_text())), indent=1))
