#!/usr/bin/env python3
"""halo_800t checks (emulator: real h6 code of BASE and of BASE + halo_800t, patches/halation_h6/verify.py harness). Offline.
Minimal + the cost comparison the owner asked for ("be careful not to kill camera speed").

  .venv/bin/python -I patches/halo_800t/verify.py BASE NEW [--frames]

  M  NEW == the integer model with halo_800t's TUNE (sim/halation_compare.py model), red High and amber Med, on the h6
     verifier's three-light scene; BASE == the same model with h6's TUNE (so the model is the camera's, both ways).
  H  a dim light at Y 231: both halo it, NEW wider (== model); an area at Y 227 (under the start): untouched by both.
  G  Halo Off on a halation look, and no halation in the slot: photo untouched, as BASE.
  I  cost, BASE vs NEW, instructions / locks / flushes per pass: the three-light scene, the worst row under one lock
     (every pair glows and clamps; pass A every sample adds), and with --frames the camera frames and a wash
     (every cell glows) at 5184 x 3888 on the camera's bus address. NEW must stay within h6's shipped envelope on the camera frames
     (h6's worst at cap 4/5 in §24, 357.8 M); the per-frame BASE / NEW ratio is printed,
     nor in pass C on the wash (each build gets its own wash; pass A's worst, every sample adds, is the masked-row check).
  P  BASE and NEW images differ only inside the h6 code edit.
"""
import importlib.util, json, sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]


def _load(name, path):
    s = importlib.util.spec_from_file_location(name, path); m = importlib.util.module_from_spec(s); s.loader.exec_module(m); return m


HV6 = _load('h6_verify_800t', ROOT / 'patches/halation_h6/verify.py')
SIM = _load('halation_compare_800t', ROOT / 'sim/halation_compare.py')
L8 = _load('halo_800t_build_v', ROOT / 'patches/halo_800t/build.py')
H6, HB, BASE = HV6.H6, HV6.HB, HV6.BASE
OLD_T, NEW_T = H6.TUNE, L8.TUNE
ENVELOPE = 357_800_000                     # h6 at cap 4/5, its worst measured frame under the cap (the 80 % "patch" frame, docs/HALATION_RED.md §24: 357.8 M; PA211089 342.25 M)


def img_of(spec):
    im = bytearray(H6.STOCK.read_bytes())
    for e in spec['edits']:
        if e['kind'] == '0x100' and not e['addr'].startswith('off:'):
            a = int(e['addr'], 16) - BASE; n = bytes.fromhex(e['new']); im[a:a + len(n)] = n
    return bytes(im)


def mdl(pic, w, h, st, tune, tint, gmax):
    return SIM.model(pic, w, h, gmax, tune['thr'], tune['shift'], tune['tints'][tint], 2, cover=HV6.COVER, st=st)[0]


def phases(spec):
    sn = {k: int(v, 16) for k, v in spec['halation_h6']['symbols'].items()}
    return [sn[k] for k in ('h6_pa', 'h6_pb', 'h6_pc', 'h6_exit')]


def fmt(r):
    return ', '.join(f'{p} {i:,} / {l} / {f}' for p, (i, l, f) in zip('ABC', r['per'][1:4])) + f'; total {r["n"]:,}'


def wash(speck, w=5184, h=3888):
    """h6's adversarial wash (HALATION_RED §24) for a threshold: a clipped sky over the top third, and two specks per cell
    that each add 1 (BASE: Y 228, NEW: Y 242), so every cell glows under the cap and every pair is walked; both chroma
    bytes at the clamp edge for red (Cb 0, Cr 255)."""
    y = np.full((h, w), 90, np.int64)
    y[:h // 3] = 252
    y[2::64, 0::64] = speck; y[34::64, 32::64] = speck
    a = np.empty((h, 2 * w), np.uint8); a[:, 0::2] = y; a[:, 1::4] = 0; a[:, 3::4] = 255
    return a.tobytes()


def main():
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    base_s, new_s = (json.loads(Path(p).read_text()) for p in args[:2])
    if 'halo_800t' in base_s or 'halo_800t' not in new_s:
        raise SystemExit('BASE without the layer, NEW with it')
    HV6.COVER = tuple(new_s['halation_h6'].get('cover', (1, 3)))
    old, new = img_of(base_s), img_of(new_s)
    gc = new_s['grain_cpu']['symbols']
    qo, q = HV6.stub(old, gc), HV6.stub(new, gc)
    ph = phases(new_s)
    ok = True

    at, n = int(new_s['halation_h6']['code'][0], 16), new_s['halation_h6']['code'][1]
    diff = [BASE + i for i in np.nonzero(np.frombuffer(old, np.uint8) != np.frombuffer(new, np.uint8))[0]]
    good = bool(diff) and all(at <= a < at + n for a in diff)
    print(f"{'PASS' if good else 'FAIL'} P {len(diff)} B differ, all inside the h6 code {at:#x}+{n}", flush=True); ok &= good

    w, h, st = 2048, 1536, 2064
    pic = HV6.scene(w, h, st, HV6.LIGHTS)
    bad = []
    for name, tbl, tint, gmax in (('red High', HV6.slots(2, 5, 1), 'red', HB.GMAX[2]), ('amber Med', HV6.slots(1, 3, 2), 'amber', HB.GMAX[1])):
        rn = HV6.run(q, gc, pic, w, h, st, tbl)
        ro = HV6.run(qo, gc, pic, w, h, st, tbl)
        wn, wo = mdl(pic, w, h, st, NEW_T, tint, gmax), mdl(pic, w, h, st, OLD_T, tint, gmax)
        if not (rn['ok'] and ro['ok'] and rn['pic'] == wn != pic and ro['pic'] == wo and rn['mallocs'] == 0):
            bad.append((name, rn['fault'], rn['pic'] == wn, ro['pic'] == wo))
    print(f"{'PASS' if not bad else 'FAIL'} M NEW == model(halo_800t), BASE == model(h6): {2 - len(bad)}/2", bad or '', flush=True); ok &= not bad

    # H: a dim light (Y 231 disc, r 10) on a dark frame: both halo it, NEW more strongly (soft start, steeper ramp);
    #    a flat area at Y 227, under the start of both: untouched by both
    rng = np.random.default_rng(7)
    a = np.zeros((h, 2 * st), np.uint8); a[:, 0::2] = 30 + rng.integers(0, 6, size=(h, st)); a[:, 1::2] = 128
    yy, xx = np.mgrid[0:h, 0:st]
    a[:, 0::2] = np.where((yy - 700) ** 2 + (xx - 900) ** 2 <= 100, 231, a[:, 0::2])
    dim = a.tobytes()
    rn = HV6.run(q, gc, dim, w, h, st, HV6.slots(2, 5, 1)); ro = HV6.run(qo, gc, dim, w, h, st, HV6.slots(2, 5, 1))
    d_n = int((np.frombuffer(rn['pic'], np.uint8) != np.frombuffer(dim, np.uint8)).sum())
    d_o = int((np.frombuffer(ro['pic'], np.uint8) != np.frombuffer(dim, np.uint8)).sum())
    good = rn['ok'] and ro['ok'] and rn['pic'] == mdl(dim, w, h, st, NEW_T, 'red', HB.GMAX[2]) and d_n > d_o > 0
    a = np.zeros((h, 2 * st), np.uint8); a[:, 0::2] = 30; a[:, 1::2] = 128; a[600:1000, 2 * 400:2 * 1200:2] = 227
    flat = a.tobytes()
    rn2 = HV6.run(q, gc, flat, w, h, st, HV6.slots(2, 5, 1)); ro2 = HV6.run(qo, gc, flat, w, h, st, HV6.slots(2, 5, 1))
    good = good and rn2['pic'] == flat == ro2['pic']
    print(f"{'PASS' if good else 'FAIL'} H dim light at Y 231: bytes changed BASE {d_o:,} NEW {d_n:,}; area at Y 227 untouched by both: {rn2['pic'] == flat == ro2['pic']}", flush=True); ok &= good

    bad = []
    for name, tbl in (('Halo Off on CineStill', HV6.slots(1, 4, 1, halo=1)), ('no halation', HV6.slots(0, 0))):
        rn = HV6.run(q, gc, pic, w, h, st, tbl); ro = HV6.run(qo, gc, pic, w, h, st, tbl)
        if not (rn['ok'] and rn['pic'] == pic == ro['pic'] and rn['locks'] == ro['locks']):
            bad.append(name)
    print(f"{'PASS' if not bad else 'FAIL'} G off cases untouched: {2 - len(bad)}/2", bad or '', flush=True); ok &= not bad

    out, good = [], True
    ro = HV6.run(qo, gc, pic, w, h, st, HV6.slots(2, 5, 1), phases=ph); rn = HV6.run(q, gc, pic, w, h, st, HV6.slots(2, 5, 1), phases=ph)
    out.append(f'      three lights 2048 x 1536, BASE: {fmt(ro)}'); out.append(f'      three lights 2048 x 1536, NEW:  {fmt(rn)}')
    good &= rn['n'] <= ENVELOPE      # a few % more pairs glow than on h6 by design (soft start); the bound is h6's envelope
    W = 5184
    pc = HV6.worst_c()
    pa = (np.zeros((64, 2 * W), np.uint8) + np.tile(np.array([255, 128], np.uint8), W)).tobytes()
    mo = HV6.masked(qo, gc, pc, W, 1280, W, HV6.slots(2, 5, 1), ph[2], 120)
    mn = HV6.masked(q, gc, pc, W, 1280, W, HV6.slots(2, 5, 1), ph[2], 120)
    ao = HV6.masked(qo, gc, pa, W, 64, W, HV6.slots(2, 5, 1), ph[0], 1)
    an = HV6.masked(q, gc, pa, W, 64, W, HV6.slots(2, 5, 1), ph[0], 1)
    cap = new_s['halation_h6']['cap']
    out.append(f'      one lock at its worst: pass C BASE {mo} NEW {mn}; pass A (every sample adds) BASE {ao} NEW {an}; cap {cap}')
    good &= None not in (mo, mn, ao, an) and mn <= mo and an <= ao and mn <= cap and an <= cap
    if '--frames' in sys.argv:
        frames = [(n_, next(iter(sorted(ROOT.glob(f))), None)) for n_, f in HV6.FRAMES + (('sunrise (no halo on h6)', 'testdata/PA221251*.JPG'), ('cockatoo (75 %, h6 worst real)', 'testdata/PA211089*.JPG'))] + [('wash, each build its own (every pair glows)', 'wash')]
        worst = []
        for name, path in frames:
            if path is None:
                out.append(f'      {name}: not here, skipped'); continue
            rr = []
            for tag, qq in (('BASE', qo), ('NEW', q)):
                fr = wash(OLD_T['thr'] + 4 if tag == 'BASE' else NEW_T['thr'] + 2) if path == 'wash' else HV6.frame_from_jpeg(path)
                r = HV6.run(qq, gc, fr, 5184, 3888, 5184, HV6.slots(2, 5, 1), bus=HV6.REAL_BUS, phases=ph)
                rr.append(r); out.append(f'      {name}, {tag}: {fmt(r)}; ok {r["ok"]}')
            want = mdl(fr, 5184, 3888, 5184, NEW_T, 'red', HB.GMAX[2])
            same = rr[1]['ok'] and rr[1]['pic'] == want
            out.append(f'      {name}: NEW == model {same}; NEW/BASE instructions {rr[1]["n"] / rr[0]["n"]:.2f}')
            if path == 'wash':      # two different frames (each build's own specks): compare the per-pair pass, where the worst case is
                good &= same and rr[1]['per'][3][0] <= rr[0]['per'][3][0] and rr[1]['per'][3][1:] == rr[0]['per'][3][1:]
            else:                   # the same camera frame: within the shipped h6 envelope (§24 at cap 4/5)
                worst.append(rr[1]['n']); good &= same
        good &= all(x <= ENVELOPE for x in worst)
        out.append(f'      NEW worst real frame {max(worst):,} vs shipped h6 envelope {ENVELOPE:,} (h6 at cap 4/5, §24)')
    print(f"{'PASS' if good else 'FAIL'} I cost (instructions / locks / flushes)"); print('\n'.join(out), flush=True); ok &= good
    print('ALL PASS' if ok else 'FAILURES')
    sys.exit(0 if ok else 1)


if __name__ == '__main__':
    main()
