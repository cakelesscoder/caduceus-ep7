#!/usr/bin/env python3
"""CineStill 800T halation (issue #67): the same h6 code, a stronger pull from near-white lights and a red-orange colour.
Parameters only: no instruction is added or moved, no new memory.
Halo in more scenes (the owner: lights where CineStill would halo got none at T 240) and a red-orange colour. Layer after halation_h6. Offline.

  .venv/bin/python -I patches/v032/build.py ... --extra halation_h6=patches/halation_h6/build.py \\
      --extra halo_800t=patches/halo_800t/build.py

What changes (patches/halation_h6 build.py TUNE, sim/halation_compare.py shows before / after):
  - Pass A: cell += (Y - 226) >> 1 instead of h6's (Y - 224) >> 2. A soft start with a steeper ramp: Y 228 adds 1 (as h6),
    232 adds 3 (h6 2), 240 adds 7 (h6 4), a clipped sample 14 (h6 7). Near-white lights and specular edges count about
    twice as much, so small and dim lights get a halo where h6's was faint or none; the start stays at 228, so nothing
    below it feeds the halo. The OR test of eight samples is T + 2^S = 228, the same as h6, so pass A does the same work.
    (A first try, T 240, missed lights and speculars that a look's curve leaves at 228..239: 21 of 259 test frames lost
    their halo. Y alone cannot tell a lamp at 232 from a wall at 232.)
  - The red tint row (dY, dCb, dCr) 48 / -24 / 72 -> 54 / -36 / 64: on black at full glow, from a crimson red
    (RGB about 149, 4, 5) to CineStill's red-orange (about 144, 21, 0). Amber, warm, cool are unchanged.
  - The coverage cap stays 4/5 (docs/HALATION_RED.md section 25: frames above it cost 354..411 M without it, over the
    shipped h6 envelope, and the halo is invisible on near-white frames anyway).
Cost: the per-sample and per-pair code is the same instructions, so h6's worst cases (pass A every sample adds, pass C
every pair glows and clamps) and its lock bounds are unchanged; real frames glow on a few % more pairs (verify.py).

apply(spec, version) -> spec: rebuilds h6 with h6's TUNE (must equal the spec's h6 bytes), then with this TUNE; the
two must have the same length and symbols and differ only inside the three threshold instructions' operands and the
red tint row.
"""
import copy, importlib.util
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SRC = 'patches/halo_800t'


def _load(name, path):
    s = importlib.util.spec_from_file_location(name, path); m = importlib.util.module_from_spec(s); s.loader.exec_module(m); return m


H6 = _load('h6_build_halo800t', ROOT / 'patches/halation_h6/build.py')
TUNE = dict(thr=226, shift=1, tints=dict(H6.TUNE['tints'], red=(54, -36, 64)))


def apply(spec, version=None):
    spec = copy.deepcopy(spec)
    if 'halation_h6' not in spec:
        raise SystemExit('needs halation_h6')
    if 'halo_800t' in spec:
        raise SystemExit('halo_800t already applied')
    at = int(spec['halation_h6']['code'][0], 16)
    hits = [e for e in spec['edits'] if e['kind'] == '0x100' and not e['addr'].startswith('off:') and int(e['addr'], 16) == at]
    if len(hits) != 1:
        raise SystemExit(f'h6 code edit at {at:#x}: {len(hits)}')
    e = hits[0]
    old, sy0, _ = H6.build_code(spec)
    if old.hex() != e['new']:
        raise SystemExit('h6 rebuilt with its own TUNE != the spec\'s h6 bytes')
    new, sy1, _ = H6.build_code(spec, TUNE)
    if len(new) != len(old) or sy0 != sy1:
        raise SystemExit('code moved')
    # every changed byte: inside a threshold instruction (cmp T_HIT / add -T_THR / lsr T_SH) or the red tint row
    ins = {a: (op, args) for a, op, args in H6.B3.disasm(old, at, sy0['h6_tint'])}
    starts = sorted(ins)
    red = sy0['h6_tint'] + 12 * H6.HB.ORDER.index('red')
    allowed_txt = (('cmp', str(H6.TUNE['thr'] + 4)), ('add', str(-H6.TUNE['thr'])), ('lsr', str(H6.TUNE['shift'])))   # cmp: same at 226/1
    seen = set()
    for i in range(len(old)):
        if old[i] == new[i]:
            continue
        a = at + i
        if red <= a < red + 12:
            seen.add('tint'); continue
        s = max(x for x in starts if x <= a)
        op, args = ins[s]
        k = next((op_ for op_, v in allowed_txt if op == op_ and args.split(',')[0] in (v, hex(int(v) & 0xffff), hex(int(v) & 0xffffffff), hex(int(v)))), None)
        if k is None:
            raise SystemExit(f'{a:#x}: unexpected change in `{op} {args}`')
        seen.add(f'{k}@{s:#x}')
    n_thr = sum(1 for x in seen if x != 'tint')
    if 'tint' not in seen or n_thr < 5:
        raise SystemExit(f'expected the tint row and every threshold instruction to change: {sorted(seen)}')
    e['new'] = new.hex()
    e['why'] += ' [halo_800t (#67): pass A (Y - 226) >> 1 (OR test 228); red row 54/-36/64]'
    spec['halo_800t'] = dict(built_by=SRC, version=version, thr=TUNE['thr'], shift=TUNE['shift'], red=list(TUNE['tints']['red']),
                             changed=sorted(seen), code=[hex(at), len(new)])
    return spec


if __name__ == '__main__':
    import argparse, json
    ap = argparse.ArgumentParser()
    ap.add_argument('spec', type=Path)
    ap.add_argument('--out', type=Path, required=True)
    a = ap.parse_args()
    s = apply(json.loads(a.spec.read_text()))
    a.out.parent.mkdir(parents=True, exist_ok=True)
    a.out.write_text(json.dumps(s, indent=1))
    print(json.dumps(s['halo_800t']))
