#!/usr/bin/env python3
"""Extras Effects page with the one-row Halo (v0.36; emulator, real code on the whole built image). Offline. Minimal + anti-brick.

  .venv/bin/python -I patches/extras_pages/verify.py <base spec (v0.36 before)> <spec> [package dir]

  G  guide labels, Effects sectors 1..12 (and Colour & Light 1..12 == the base build), the real xp_guide (old chain mocked as in
     patches/movie_guide/verify.py), stills COLOR4 and Movie (P2 swapped): old rows renumbered with the right cursor override
     (1 Grain 2 Glow 4 Art 5 Sharp 6 NR 7 VigFix), 3 = `3 Halo <colour> <stage>` / `3 Halo Off` (the effective halo, the look's
     after a pick), Movie `Halo: stills`, 8..12 `Effects: 1-7`
  L  the facade chain (lu_* -> xp_*) for sector 3: value -3..+3, count 7, list -3..+3, available -3..+3, default = value
  U  writes through the real GUI setter site: +52 / +45 per value, plain Glow- gets amber as the +52 bit-4 flag, unchanged writes nothing, Movie
     writes nothing; the other Effects rows write as before (Movie: Sharp / NR / VigFix only)
  R  the halation pass reads it: the slot the UI wrote (CineStill red Med -> Ylw Med) gives the same photo as a look with
     amber Med and not the red one (real hl_lvl / h6 code, patches/halation_h6/verify.py harness)
  P  anti-brick: package = stock + edits, restore == stock; every main byte that differs from the base is inside the UI layers
"""
import importlib.util, json, struct, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'tools'))
sys.path.insert(0, str(ROOT / 'external/oly_fw_analysis/tools'))
import build_package as BP  # noqa: E402
import oly_container as oc  # noqa: E402


def _load(name, path):
    s = importlib.util.spec_from_file_location(name, path); m = importlib.util.module_from_spec(s)
    sys.modules[name] = m; s.loader.exec_module(m); return m


MG = _load('ep7_mg_verify_xp', ROOT / 'patches/movie_guide/verify.py')
V, Bd, Region, execute = MG.V, MG.Bd, MG.Region, MG.execute
BASE, HANDLE, P_AT, P2_AT, SUB = MG.BASE, MG.HANDLE, MG.P_AT, MG.P2_AT, MG.SUB
SITE, MAN, CALLER = MG.SITE, MG.MAN, MG.CALLER
MAP = [0, 1, 0x14, 4, 9, 8, 7, 0x20, 0x20, 0x20, 0x20, 0x20]


def slot(**kv):
    s = bytearray(64)
    for k, v in kv.items():
        s[int(k[1:])] = v & 255
    return bytes(s)


def heap_with(sl):
    def heap(swapped, sub, slot_=None):
        p, q = (bytearray(V.block(bytes(512), HANDLE, True)) for _ in range(2))
        p[224:288] = sl; q[224:288] = sl
        for b in (p, q):
            b[Bd.EM:Bd.EM + 4] = b'EP7E'; b[Bd.AXIS] = 4; b[SUB] = sub
        h = HANDLE + 0x800 if swapped else HANDLE
        return [Region('state', 0x622cbcc0, struct.pack('<HHI', 0, h, 0), 'r'),
                Region('pool', P_AT, bytes(p), 'rw', True), Region('pool2', P2_AT, bytes(q), 'rw', True)]
    return heap


def t_g(spec, im, base_spec, base_im):
    bad, n = [], 0
    xg = int(spec['extras_pages']['symbols']['xp_guide'], 16)
    cases = [(slot(s28=1, s29=4, s45=1), 'Red Med'), (slot(s28=2, s29=1), 'Red Low'), (slot(s28=1, s29=1, s45=3), 'Warm Low'),
             (slot(s28=1, s29=3), 'Off'), (slot(s28=1, s29=3, s52=4), 'Red High'), (slot(s45=2, s52=3), 'Ylw Med'),
             (slot(s28=1, s29=5, s45=2), 'Ylw High'), (slot(s28=1, s29=4, s45=1, s52=1), 'Off'), (slot(s45=4, s52=2), 'Cool Low'),
             (slot(s28=1, s29=3, s52=0x13), 'Ylw Med'), (slot(s28=1, s29=4, s45=1, s52=0x14), 'Ylw High')]
    for sect in range(1, 13):
        for sw in (False, True):
            for sl, col in (cases if sect == 3 else cases[:1]):
                MG.heap = heap_with(sl)
                f, ov, txt, kept, left = MG.guide(spec, im, xg, sect, 0, sw)
                e = MAP[sect - 1]
                if e < 12:
                    want, wov = f'{sect} S', (e + 1) << 4
                elif e == 0x14:
                    want, wov = ('Halo: stills' if sw else f'3 Halo {col}'), 0xc0
                else:
                    want, wov = 'Effects: 1-7', 0xc0
                n += 1
                if f or txt != want or ov != wov or not kept or left != 0:
                    bad.append((sect, 'movie' if sw else 'stills', col, f, txt, hex(ov), kept, left))
    MG.heap = heap_with(slot(s28=1, s29=4, s45=2, s62=0x31, s63=0xe4))        # Colour & Light: == the base build
    for sect in range(1, 13):
        for sw in (False, True):
            got = MG.guide(spec, im, xg, sect, 1, sw)
            ref = MG.guide(base_spec, base_im, int(base_spec['extras_pages']['symbols']['xp_guide'], 16), sect, 1, sw)
            n += 1
            if got != ref or got[0]:
                bad.append(('C&L', sect, 'movie' if sw else 'stills', got[2], ref[2]))
    return not bad, f'{n} runs; {bad[:4]}'


def call(im, entry, sl, d0, d1=0, swapped=False):
    """CALLS entry with d0 / d1 and a1 -> an out word; -> (d0, out)."""
    out = 0x1f000000
    c = MG.asm(f' mov {entry:#x},a2\n mov {out:#x},a1\n calls (a2)\n nop\n nop', CALLER)
    rg = [Region('img', BASE, bytes(im), 'rx'), Region('caller', CALLER, c + b'\xcb' * 8, 'rx'), *heap_with(sl)(swapped, 0),
          Region('out', out, struct.pack('<I', 0xeeeeeeee), 'rw', True), Region('all', 0x61fc3800, bytes(16), 'r'),
          Region('stack', 0x18010000, bytes(0x1000), 'rw')]
    r = execute(rg, dict(pc=CALLER, sp=0x18010800, d0=d0, d1=d1 & 0xffffffff, d2=0x2222, d3=0x3333), CALLER + len(c) - 2, limit=50000)
    mem = {x['name']: bytes.fromhex(x['hex']) for x in r['memory']}
    rr = r['registers']
    ok = r['fault'] is None and (rr['d2'], rr['d3'], rr['sp']) == (0x2222, 0x3333, 0x18010800)
    return ok, rr['d0'], struct.unpack('<i', mem['out'])[0]


def t_l(spec, im):
    bad, n = [], 0
    ls = {k: int(v, 16) for k, v in spec['look_hw_ui']['symbols'].items()}
    ID = 1657                                            # COLOR4, sector 3
    for sl, v, sw in ((slot(s28=1, s29=4, s45=1), 2, False), (slot(s28=1, s29=5, s45=2), -3, False), (slot(s28=1, s29=3), 0, False),
                      (slot(s45=4, s52=2), 1, False), (slot(s28=2, s29=2, s52=1), 0, False), (slot(s28=1, s29=4, s45=1), 0, True)):
        ok, d0, out = call(im, ls['lu_get'], sl, ID, swapped=sw); n += 1
        if not ok or d0 != 0 or out != v:
            bad.append(('get', sl[28], sl[45], sl[52], sw, ok, d0, out))
    sl = slot(s28=1, s29=4, s45=1)
    ok, d0, _ = call(im, ls['lu_cnt'], sl, ID); n += 1
    if not ok or d0 != 7:
        bad.append(('cnt', ok, d0))
    for i in range(7):
        ok, d0, out = call(im, ls['lu_val'], sl, ID, i); n += 1
        if not ok or d0 != (i - 3) & 0xffffffff or out != i - 3:
            bad.append(('val', i, ok, d0, out))
    for v in (-4, -3, 0, 3, 4):
        ok, d0, _ = call(im, ls['lu_av'], sl, ID, v); n += 1
        if not ok or d0 != (1 if -3 <= v <= 3 else 0):
            bad.append(('av', v, ok, d0))
    ok, d0, out = call(im, int(spec['extras_pages']['symbols']['xp_def'], 16), slot(s28=1, s29=5, s45=2), ID); n += 1
    if not ok or d0 != 0 or out != -3:                   # default = the shown value: a reset changes nothing
        bad.append(('def', ok, d0, out))
    return not bad, f'{n} runs; {bad[:4]}'


def setter(im, sl, sect, val, swapped=False):
    rg = [Region('img', BASE, bytes(im), 'rx'), *heap_with(sl)(swapped, 0), Region('all', 0x61fc3800, bytes(16), 'r'),
          Region('stack', 0x18010000, bytes(0x1000), 'rw')]
    r = execute(rg, dict(pc=SITE, sp=0x18010800, d0=1654 + sect, d1=val & 0xffffffff, a0=0x1234, a1=0x5678, d2=1, d3=2, a2=3), MAN, limit=20000)
    mem = {x['name']: bytes.fromhex(x['hex']) for x in r['memory']}
    blk = mem['pool2' if swapped else 'pool']
    return r['fault'] is None and r['registers']['pc'] == MAN, blk[224:288], blk[Bd.DIRTY]


HC = [  # name, slot, value, swapped, {byte: expected} (others unchanged), written (dirty)
    ('CineStill red Med -> Red High', slot(s28=1, s29=4, s45=1), 3, False, {52: 4}, True),
    ('CineStill red Med -> Ylw Med', slot(s28=1, s29=4, s45=1), -2, False, {52: 3, 45: 2}, True),
    ('CineStill -> Off', slot(s28=1, s29=4, s45=1), 0, False, {52: 1}, True),
    ('effect 2 (tint 0) -> Red Low: tint stays 0', slot(s28=2, s29=4), 1, False, {52: 2}, True),
    ('Ylw High -> Red Low', slot(s28=1, s29=5, s45=2), 1, False, {52: 2, 45: 1}, True),
    ('Warm Low -> Red Med', slot(s28=1, s29=1, s45=3), 2, False, {52: 3, 45: 1}, True),
    ('no glow, Off -> Ylw Low', slot(), -1, False, {52: 2, 45: 2}, True),
    ('plain Glow- -> Red Low', slot(s28=1, s29=3), 1, False, {52: 2}, True),
    ('plain Glow- -> Ylw Low: amber flag, +45 stays 0', slot(s28=1, s29=3), -1, False, {52: 0x12}, True),
    ('plain Glow- -> Ylw High: amber flag', slot(s28=1, s29=3), -3, False, {52: 0x14}, True),
    ('plain Glow- Ylw Low -> Red Low: flag cleared', slot(s28=1, s29=3, s52=0x12), 1, False, {52: 2}, True),
    ('plain Glow- Ylw Low unchanged', slot(s28=1, s29=3, s52=0x12), -1, False, {}, False),
    ('plain Glow- Ylw Low -> Off', slot(s28=1, s29=3, s52=0x12), 0, False, {52: 1}, True),
    ('Red Med unchanged', slot(s28=1, s29=4, s45=1), 2, False, {}, False),
    ('out of range', slot(s28=1, s29=4, s45=1), 4, False, {}, False),
    ('Movie: nothing', slot(s28=1, s29=4, s45=1), 3, True, {}, False),
]
ROWS = [('Grain', 1, 2, False), ('Glow', 2, -3, False), ('Halo', 3, 2, False), ('Art', 4, 1, False),
        ('Sharp', 5, 1, True), ('NR', 6, 1, True), ('VigFix', 7, 1, True)]


def t_u(im):
    bad, n = [], 0
    for nm, sl, val, sw, exp, wr in HC:
        ok, row, dirty = setter(im, sl, 3, val, sw); n += 1
        want = bytearray(sl)
        for k, v in exp.items():
            want[k] = v
        if not ok or bytes(row) != bytes(want) or (dirty == 1) != wr:
            bad.append((nm, ok, row[45], row[52], dirty))
    for nm, sect, val, mv in ROWS:
        for sw in (True, False):
            ok, row, dirty = setter(im, bytes(64), sect, val, sw); n += 1
            wrote = any(row) or dirty == 1
            if not ok or wrote != (mv if sw else True) or (nm == 'Sharp' and wrote and row[51] != 1):
                bad.append((nm, 'movie' if sw else 'stills', ok, [(i, row[i]) for i in range(64) if row[i]], dirty))
    return not bad, f'{n} runs; {bad[:4]}'


def t_r(spec, im):
    H6V = _load('ep7_h6_verify_xp', ROOT / 'patches/halation_h6/verify.py')
    gc = spec['grain_cpu']['symbols']
    q = H6V.stub(im, gc)
    ok, row, dirty = setter(MG.image(spec), slot(s28=1, s29=4, s45=1), 3, -2)   # the UI write (SGET / facade stubbed)
    tbl = bytes(row) * 4 + bytes(256)
    w, h, st = 768, 512, 768
    pic = H6V.scene(w, h, st, [(330, 250, 10)], seed=9)
    a = H6V.run(q, gc, pic, w, h, st, tbl)
    b = H6V.run(q, gc, pic, w, h, st, H6V.slots(1, 4, 2))
    c = H6V.run(q, gc, pic, w, h, st, H6V.slots(1, 4, 1))
    good = ok and row[45] == 2 and row[52] == 3 and a['ok'] and b['ok'] and c['ok'] and a['pic'] == b['pic'] != c['pic'] and a['pic'] != pic
    msg = f'UI slot +45 = {row[45]}, +52 = {row[52]}; photo == amber look {a["pic"] == b["pic"]}, != red {a["pic"] != c["pic"]}, halo drawn {a["pic"] != pic}'
    if 'halo_amber' in spec:   # v0.36.1: plain Glow- -> Ylw Med through the UI = the amber flag, rendered amber, +45 kept 0
        ok2, row2, _ = setter(MG.image(spec), slot(s28=1, s29=3), 3, -2)
        d = H6V.run(q, gc, pic, w, h, st, bytes(row2) * 4 + bytes(256))
        e = H6V.run(q, gc, pic, w, h, st, H6V.slots(1, 3, 2, halo=3))
        f = H6V.run(q, gc, pic, w, h, st, H6V.slots(1, 3, 0, halo=3))
        g2 = ok2 and row2[45] == 0 and row2[52] == 0x13 and d['ok'] and e['ok'] and f['ok'] and d['pic'] == e['pic'] != f['pic']
        good = good and g2
        msg += f'; plain Glow- Ylw Med: +45 = {row2[45]}, +52 = {row2[52]:#x}, photo == amber {d["pic"] == e["pic"]}, != red {d["pic"] != f["pic"]}'
    return good, msg


def t_p(spec, base_spec, disk):
    stock = BP.STOCK.read_bytes()
    pkg, rst, info = BP.build(spec, stock)
    sb = {b.kind: b for b in oc.parse(stock)}
    good = True
    for b in oc.parse(pkg):
        exp = bytearray(sb[b.kind].payload)
        for e in spec['edits']:
            if int(e['kind'], 16) == b.kind:
                o = BP.resolve(b.kind, e['addr']); nb = bytes.fromhex(e['new']); exp[o:o + len(nb)] = nb
        good &= bytes(exp) == b.payload
    for b in oc.parse(rst):
        good &= b.payload == sb[b.kind].payload
    new = [b for b in oc.parse(pkg) if b.kind == 0x100][0].payload
    old = V.image(base_spec)
    # the UI layers' claims and the words that point into them
    areas = [(0x607c9420, 0x607c9c20, 'extras_pages code'), (0x607d3400, 0x607d3800, 'extras_pages data'),
             (0x607d4200, 0x607d5000, 'i18n_zh'), (0x607d9300, 0x607d9b00, 'look_hw_ui code'), (0x607e1b00, 0x607e2100, 'i18n_ja code'),
             (0x607ccf62, 0x607cd660, 'i18n_ja tokens'), (0x601e2318, 0x601e2320, 'movie_guide ra words'),
             (0x6025aa98, 0x6025aa9c, 'guide word'), (0x60acb0e4, 0x60acb178, 'facade words'), (0x607fa355, 0x607fa35c, 'GUI setter call'),
             (0x601e3059, 0x601e305f, 'ed_info k_step jmp')]
    if 'halo_amber' in spec:   # v0.36.1: the halation side of the amber flag, and the version string
        ha = spec['halo_amber']; c0 = int(ha['code'][0], 16)
        areas += [(c0, c0 + ha['code'][1], 'halo_amber code'), (0x601de280, 0x601de285, 'halo_amber hl_stg jmp'),
                  (0x601de8b0, 0x601de8bb, 'halo_amber tint jmp'), (0x605b7721 + 52, 0x605b7721 + 53, 'halo_amber loader span'),
                  (int(spec['fw_version']['code_at'], 16), int(spec['fw_version']['code_at'], 16) + spec['fw_version']['code_len'], 'version string'),
                  (0x601e0371, 0x601e0375, 'crash_log build tag')]
    diff = [BASE + i for i in range(len(old)) if old[i] != new[i]]
    where = {}
    for a in diff:
        k = next((nm for lo, hi, nm in areas if lo <= a < hi), 'STRAY')
        where[k] = where.get(k, 0) + 1
    good &= 'STRAY' not in where
    if disk:
        good &= (disk / 'patched.pkg.bin').read_bytes() == pkg and (disk / 'restore-stock.pkg.bin').read_bytes() == rst
    return good, f'{info["edits"]} edits; {len(diff)} main B differ from base: {where}; stray {[hex(a) for a in diff if not any(lo <= a < hi for lo, hi, _ in areas)][:6]}'


def main():
    base_spec, spec = (json.loads(Path(p).read_text()) for p in sys.argv[1:3])
    disk = Path(sys.argv[3]) if len(sys.argv) > 3 else None
    im = MG.image(spec)
    ok = True
    for tag, f in (('G', lambda: t_g(spec, im, base_spec, MG.image(base_spec))), ('L', lambda: t_l(spec, im)), ('U', lambda: t_u(im)),
                   ('R', lambda: t_r(spec, V.image(spec))), ('P', lambda: t_p(spec, base_spec, disk))):
        g, txt = f()
        print(f"{'PASS' if g else 'FAIL'} {tag} {txt}", flush=True)
        ok &= g
    print('ALL PASS' if ok else 'FAILURES')
    sys.exit(0 if ok else 1)


if __name__ == '__main__':
    main()
