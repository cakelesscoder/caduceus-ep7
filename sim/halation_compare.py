#!/usr/bin/env python3
"""Before / after of the camera's halation (patches/halation_h6, before) and with patches/halo_800t (after, issue #67) on a test frame, from its integer model. Offline.

  .venv/bin/python -I sim/halation_compare.py OUT_DIR [--frame JPEG] [--stage 0|1|2]

The model is patches/halation_h6/verify.py model_np (the camera's integers) with the knobs as arguments: THR (pass A
threshold), the sample shift, the tint row (dY, dCb, dCr) and the [1 2 1] blur passes per axis. With h6's values it is
model_np itself (checked at start-up on a small frame). Writes full-frame and 1:1 crop PNGs: before | after.
Default frame: a synthetic night street (dark wall, point lights of several sizes, a lit window, a neon line, a pale
wall at Y 232 that is bright but not clipped). --frame takes a 5184 x 3888 camera JPEG instead.
"""
import argparse, importlib.util, sys
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]


def _load(name, path):
    s = importlib.util.spec_from_file_location(name, path); m = importlib.util.module_from_spec(s); s.loader.exec_module(m); return m


H6 = dict(thr=224, shift=2, tint=(48, -24, 72), passes=2)


def model(pic, w, h, gmax, thr, shift, tint, passes=2, cover=(4, 5), st=None):
    """h6's passes A, B, C with the knobs above (the strips of pass C as model_np: v = 64 a + 2 (b - a) j)."""
    a = np.frombuffer(pic, dtype=np.uint8).reshape(h, (st or w) * 2)
    gw, gh = (w + 63) >> 6, (h + 63) >> 6
    ys = np.arange(2, h, 4)
    e = np.maximum(a[2:h:4, 0:2 * w:4].astype(np.int64) - thr, 0) >> shift
    tmp = np.zeros((len(ys), gw), dtype=np.int64)
    np.add.at(tmp, (slice(None), np.arange(0, w, 2) >> 6), e)
    g = np.zeros((gh, gw), dtype=np.int64)
    np.add.at(g, (ys >> 6, slice(None)), tmp)
    g = np.minimum(g, 248)
    for axis in (1, 0):
        for _ in range(passes):
            t = np.pad(g, [(0, 0), (1, 1)] if axis else [(1, 1), (0, 0)])
            g = (t[:, :-2] + 2 * t[:, 1:-1] + t[:, 2:] + 2) >> 2 if axis else (t[:-2] + 2 * t[1:-1] + t[2:] + 2) >> 2
    u = np.minimum(255, (21 * g) >> 3)
    g = (((u * (511 - u)) >> 8) * gmax) >> 8
    cnt = int((g >= 16).sum())
    if cnt == 0 or cover[1] * cnt > cover[0] * gw * gh:
        return pic, 0
    fy = np.arange(h) - 32
    g0 = np.where(fy >= 0, fy >> 6, 0); t = np.where(fy >= 0, fy & 63, 0); g1 = np.minimum(g0 + 1, gh - 1)
    lv = (64 * g[g0] + (g[g1] - g[g0]) * t[:, None]) >> 6
    A, Bv = lv[:, np.clip(np.arange(gw + 1) - 1, 0, gw - 1)], lv[:, np.clip(np.arange(gw + 1), 0, gw - 1)]
    v = 64 * A[:, :, None] + 2 * (Bv - A)[:, :, None] * np.arange(32)[None, None, :]
    gp = ((v >> 6) & 0xff).reshape(h, (gw + 1) * 32)[:, 16:16 + w // 2].astype(np.int32)
    rowany = g.any(axis=1)
    gp = np.where((rowany[g0] | rowany[g1])[:, None], gp, 0)
    dy, d0, d1 = tint
    out = a.copy()
    y0 = a[:, 0:2 * w:4].astype(np.int32); c0 = a[:, 1:2 * w:4].astype(np.int32)
    y1 = a[:, 2:2 * w:4].astype(np.int32); c1 = a[:, 3:2 * w:4].astype(np.int32)
    t0 = (255 - y0) * gp
    out[:, 0:2 * w:4] = y0 + ((dy * t0) >> 16)
    out[:, 2:2 * w:4] = y1 + ((dy * ((255 - y1) * gp)) >> 16)
    out[:, 1:2 * w:4] = np.clip(c0 + ((d0 * t0) >> 16), 0, 255)
    out[:, 3:2 * w:4] = np.clip(c1 + ((d1 * t0) >> 16), 0, 255)
    return out.tobytes(), int((gp > 0).sum())


def night(w=5184, h=3888):
    """Synthetic night street as the 0x0302 buffer (Y0 Cb Y1 Cr)."""
    rng = np.random.default_rng(5)
    yy, xx = np.mgrid[0:h, 0:w]
    y = 26 + rng.integers(-5, 6, size=(h, w)) + (xx // 200 % 2) * 6          # dark wall, faint panels
    cb = np.full((h, w), 134); cr = np.full((h, w), 124)                      # slightly cool shadows
    y = np.where((yy > 2900) & (xx > 300) & (xx < 2300), 232, y)              # pale wall in light: bright, not clipped
    cb = np.where((yy > 2900) & (xx > 300) & (xx < 2300), 126, cb)
    for cx, cy, r in ((900, 700, 4), (1500, 700, 9), (2200, 700, 20), (3100, 700, 45), (4300, 800, 90)):
        d = np.hypot(xx - cx, yy - cy)
        y = np.where(d <= r, 255, np.where(d <= r + 3, 200, y))               # clipped point lights, 1-3 px soft edge
        cb = np.where(d <= r + 3, 128, cb); cr = np.where(d <= r + 3, 128, cr)
    win = (yy > 1600) & (yy < 2300) & (xx > 3300) & (xx < 4500)              # lit window (clipped), with a mullion
    win &= ~((xx > 3880) & (xx < 3920))
    y = np.where(win, 250, y); cb = np.where(win, 120, cb); cr = np.where(win, 136, cr)
    d = np.abs((yy - 1900) - 0.25 * (xx - 600))                               # neon tube, 4 px
    on = (xx > 600) & (xx < 2700) & (d <= 2)
    y = np.where(on, 245, y); cb = np.where(on, 110, cb); cr = np.where(on, 170, cr)
    a = np.empty((h, w * 2), dtype=np.uint8)
    a[:, 0::2] = np.clip(y, 0, 255)
    a[:, 1::4] = np.clip(cb[:, 0::2], 0, 255)
    a[:, 3::4] = np.clip(cr[:, 0::2], 0, 255)
    return a.tobytes()


def to_rgb(pic, w, h):
    a = np.frombuffer(pic, dtype=np.uint8).reshape(h, w * 2)
    y = a[:, 0::2].astype(np.float32)
    cb = np.repeat(a[:, 1::4], 2, axis=1).astype(np.float32) - 128
    cr = np.repeat(a[:, 3::4], 2, axis=1).astype(np.float32) - 128
    rgb = np.stack([y + 1.402 * cr, y - 0.344136 * cb - 0.714136 * cr, y + 1.772 * cb], -1)
    return Image.fromarray(np.clip(rgb + 0.5, 0, 255).astype(np.uint8))


def side(a, b, label_h=0):
    out = Image.new('RGB', (a.width * 2 + 8, a.height), (255, 255, 255))
    out.paste(a, (0, 0)); out.paste(b, (a.width + 8, 0))
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('out', type=Path)
    ap.add_argument('--frame', type=Path)
    ap.add_argument('--stage', type=int, default=2, help='0 Low, 1 Med, 2 High')
    ap.add_argument('--crop', default='', help='x,y,w,h of the 1:1 crop (default: per frame)')
    a = ap.parse_args()
    HV = _load('h6v_sim', ROOT / 'patches/halation_h6/verify.py')
    HB = _load('hl_build_sim', ROOT / 'patches/halation/build.py')
    NEW = dict(_load('h800_sim', ROOT / 'patches/halo_800t/build.py').TUNE, passes=2)
    # self-check: the knobs at h6's values are model_np
    small = night(512, 384)
    if model(small, 512, 384, HB.GMAX[2], **H6, cover=(4, 5))[0] != HV.model_np(small, 512, 384, 512, HB.TINTS['red'], HB.GMAX[2], cover=(4, 5))[0]:
        raise SystemExit('model != h6 verify model_np')
    w, h = 5184, 3888
    pic = HV.frame_from_jpeg(a.frame) if a.frame else night(w, h)
    gm = HB.GMAX[a.stage]
    before, nb = model(pic, w, h, gm, **H6)
    after, na = model(pic, w, h, gm, thr=NEW['thr'], shift=NEW['shift'], tint=NEW['tints']['red'], passes=NEW['passes'])
    print(f'pairs with glow: h6 {nb:,}  new {na:,}')
    a.out.mkdir(parents=True, exist_ok=True)
    rb, ra = to_rgb(before, w, h), to_rgb(after, w, h)
    stem = a.frame.stem.split(' ')[0] if a.frame else 'night'
    side(rb.resize((1296, 972)), ra.resize((1296, 972))).save(a.out / f'{stem}_full.png')
    x, y, cw, ch = [int(v) for v in a.crop.split(',')] if a.crop else ((2700, 300, 1000, 900) if not a.frame else (1600, 1400, 1000, 900))
    side(rb.crop((x, y, x + cw, y + ch)), ra.crop((x, y, x + cw, y + ch))).save(a.out / f'{stem}_crop.png')
    print('wrote', a.out / f'{stem}_full.png', a.out / f'{stem}_crop.png')


if __name__ == '__main__':
    main()
