#!/usr/bin/env python3
"""focus_bkt: Focus BKT in P / A / S / M for every lens, and a focus differential that can be set.

  python3 -I patches/focus_bkt/build.py BASE.json --out NEW.json

The body's focus planner (0x6065ff16) plans a bracket's focus positions from the lens's own focus data when the
frame count it reads from key 0x96e2 (setting 1542) is 3..15, and drives the lens to them frame by frame. Nothing on
this body sets 1542 outside AP, so Focus BKT took its frames
with the focus unchanged.
  - the three reads of key 0x96e2 call fb_get (fb.s.in) in place of prop_get, the planner's own one fb_cal: with
    Bracketing and Focus BKT on they get the menu's shots clamped to 3..15, for every lens (v0.37.1: an Olympus lens
    does not bracket by itself either; v0.37 left it out and its frames did not move);
    with more than 15 shots fb_cal ends the burst after the 15th frame through the take sequencer's abort bit;
  - the planner's step (0x622beb2e, pulses: a lens-derived base x the differential) is at least differential x the
    lens's |near - infinity| range / 64 (fb_st at the store 0x60660083): with an OM 14-42 EZ the base is about 1 pulse;
  - from a bracket's second frame on, fb_cal posts one drive step towards infinity (fb_dx: an FCS drive request as
    the stock bracket drive posts it, not past infinity, skipped while the channel is busy). In P / A / S / M the
    stock per-frame drive (TAKE_FOCUS 0x603) is never sent, so without this the lens stayed put (camera, v0.37.1 tests);
  - the planner's table of frames before and after the focus point (per frame count) becomes 0 before, all after:
    the first frame at the focus point, the rest towards infinity, as Focus BKT;
  - the Focus BKT page (2CNL kind 124) has a transition on the row of the focus differential (865), whose stock
    inline list holds the current value alone: ▶ steps it up (fb_dif) and OK down (fb_dn), 1..10 round. Its
    list B moves to .fbu with the ▶ entry after the three stock ones; its list C is the OK entry, after them;
  - .fbc, .fbn (section 1, r2 bytes that grain_g2 lists as unused): fb_get, fb_cal, fb_k, fb_n; .fbu (section 5, dead
    `sdk api` handlers after ae_bkt's claim): fb_dif and the list.
Needs ae_bkt, which lists the Bracketing page; after it.
"""
import argparse, copy, importlib.util, json, struct
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
SRC = 'patches/focus_bkt'


def _load(name, path):
    s = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(s)
    s.loader.exec_module(m)
    return m


KH = _load('ep7_kh_build_fb', ROOT / 'patches/keyhook/build.py')
BK = _load('ep7_bk_build_fb', ROOT / 'patches/ae_bkt/build.py')
ST, np, STOCK, BASE, refs_into, call = BK.ST, BK.np, BK.STOCK, BK.BASE, BK.refs_into, BK.call

PROP_GET = BK.PROP_GET
SITES = (0x602af6a7, 0x606d2caf)                   # reads of key 0x96e2 (`mov 0x96e2,d0` up to 13 bytes before): the sequence's mode, the AF code
CALSITE = 0x6065ff72                               # the focus planner's read of key 0x96e2
KEY = 0x96e2
IS_OLY = 0x601f4694                                # 1 when the mounted lens's maker bytes are 0, 0 (Olympus); call ..,[],4
SID_GET = 0x602cbc0a                               # a setting's value (d0 the setting); call ..,[],4
SID_SET = 0x60ccf98c                               # the menus' setter (d0 the setting, d1 the value); call ..,[d2,a2],20
DONE = 0x622beafe                                  # u16: the frames the planner has planned since its reset
SPLIT = 0x6071688b                                 # u8 pairs {before, after} per frame count n at +2n-2; n 3..15 used
PAGE = 0x6114c6d8                                  # the Focus BKT page's 2CNL record {kind 124, 3, mode 139, A, nA, B, nB, C, nC}
LIST_B, NB = 0x61146d8c, 3
DIF = 865
FBC = (0x601e07c4, 0x601e084d)                     # grain_g2's unused r2 pieces: .fbc after the false-positive jmp target 0x601e07c1 (data at 0x601ca7b5),
FBN = (0x601e0660, 0x601e06b4)                     # .fbn, before ae_bkt's label
FBU = (0x607d6e08, 0x607d6ef8)                     # .fbu and the page's list B; the claim keeps 8 stock bytes at each end
CLAIM = (0x607d6e00, 0x607d6f00)
STSITE, STOLD = 0x60660083, bytes.fromhex('fc8b2eeb2b62')   # the planner: movhu d2,(STEPW) (its step, frame 0)
STEPW = 0x622beb2e
PLANNER = (0x6065ff16, 0x60660428)                   # fcs_calc_focus_bracket_info
FBX = (0x601e09e8, 0x601e0b30)                     # .fbx: halation h2's dead `.text` tail, after high_res's .pld (to 0x601e09e6)
SVC = dict(ep7_lrec=0x601f0120, ep7_fbusy=0x601ffcb8, ep7_fdrv=0x601ffd57)   # lens record; FCS channel busy; FCS drive request                   # dead `sdk api` handlers, after ae_bkt's claim
API = ((0x60aa2b30, 0x60aa6088), (0x60ac7c98, 0x60ac9f10))  # the api table and the handlers' switch tables (CODE_SPACE_SURVEY §2)
PIN = (0x601e1176, 'fcccb1f60000')                # lv_art's `mov 0xf6b1,d0`: its bytes from +1 read as a jmp d16 into .fbc


def build_code():
    src = (HERE / 'fb.s.in').read_text().replace('{done}', hex(DONE)).replace('{abortw}', hex(BK.ABORTW)) \
        .replace('{stepw}', hex(STEPW)).replace('{stsite}', hex(STSITE))
    out, sy, _ = ST.assemble(src, dict(ep7_prop_get=PROP_GET, ep7_is_oly=IS_OLY, ep7_sid_get=SID_GET, ep7_sid_set=SID_SET,
                                       ep7_stback=STSITE + 6, **SVC),
                             {'.fbc': FBC, '.fbn': FBN, '.fbu': FBU, '.fbx': FBX})
    for k, (lo, hi) in (('.fbc', FBC), ('.fbn', FBN), ('.fbu', FBU), ('.fbx', FBX)):
        if len(out[k]) > hi - lo:
            raise SystemExit(f'{k} is full ({len(out[k])} B)')
    return out, sy


def check_base(spec, stock, im):
    if 'ae_bkt' not in spec:
        raise SystemExit('needs ae_bkt')
    if 'focus_bkt' in spec:
        raise SystemExit('focus_bkt is in the spec already')
    key = b'\xfc\xcc' + struct.pack('<I', KEY)
    for b in (stock, im):
        for a in SITES + (CALSITE,):
            if b[a - BASE:a - BASE + 7] != call(a, PROP_GET) or key not in b[a - BASE - 13:a - BASE]:
                raise SystemExit(f'{a:#x}: not as studied')
        if b[SPLIT - BASE + 4:SPLIT - BASE + 30] != bytes.fromhex('0101010201030203020402050305030603070407040804090509'):
            raise SystemExit('the planner\'s split table: not as studied')
        if struct.unpack_from('<3I', b, PAGE - BASE) != (124, 3, 139) or struct.unpack_from('<4I', b, PAGE + 20 - BASE) != (LIST_B, NB, 0, 0):
            raise SystemExit('the Focus BKT page: not as studied')
        if [struct.unpack_from('<IHHIIII', b, LIST_B + 24 * i - BASE)[1] for i in range(NB)] != [1332, 862, 1086]:
            raise SystemExit('the Focus BKT page\'s list B: not as studied')
    free = spec['grain_g2']['unused_r2']
    if not BK.DEAD[0] <= CLAIM[0] < CLAIM[1] <= BK.DEAD[1] or im[CLAIM[0] - BASE:CLAIM[1] - BASE] != stock[CLAIM[0] - BASE:CLAIM[1] - BASE]:
        raise SystemExit('the claim is not stock dead code')
    bad = [r for r in refs_into(im, *CLAIM) if not any(a <= r < c for a, c in API)]
    if bad:
        raise SystemExit(f'references into the claim: {[hex(r) for r in bad[:8]]}')
    for lo, hi in (FBC, FBN):
        if not any(int(a, 16) <= lo and hi <= int(c, 16) for a, c in free):
            raise SystemExit(f'r2 piece {lo:#x}..{hi:#x} is not free')
        bad = [r for r in refs_into(im, lo, hi) if not any(int(a, 16) <= r < int(c, 16) for a, c in free) and not BK.STEP_LO <= r < BK.STEP_HI
               and not (r == PIN[0] + 1 and im[PIN[0] - BASE:PIN[0] + 6 - BASE].hex() == PIN[1])]
        if bad:
            raise SystemExit(f'references into {lo:#x}..{hi:#x}: {[hex(r) for r in bad[:8]]}')


def apply(spec):
    stock = STOCK.read_bytes()
    spec = copy.deepcopy(spec)
    im = ST.img_of(spec, stock)
    check_base(spec, stock, im)
    out, sy = build_code()
    def put(at, nw, why):
        """Write nw at `at`: bytes inside an edit of the spec go into that edit, the others into new edits."""
        own = {}
        for x in spec['edits']:
            if x['kind'] == '0x100' and not x['addr'].startswith('off:'):
                xa, b = int(x['addr'], 16), None
                for i in range(max(at, xa), min(at + len(nw), xa + len(x['new']) // 2)):
                    b = b or bytearray.fromhex(x['new'])
                    b[i - xa] = nw[i - at]
                    own[i] = x
                if b:
                    x['new'] = b.hex()
                    x['why'] += f' [focus_bkt: {why}]'
        i = at
        while i < at + len(nw):
            if i in own:
                i += 1
                continue
            j = i
            while j < at + len(nw) and j not in own:
                j += 1
            spec['edits'].append(dict(kind='0x100', addr=hex(i), expect=stock[i - BASE:j - BASE].hex(), new=nw[i - at:j - at].hex(), source=SRC,
                                      why=f'focus_bkt: {why}'))
            i = j

    put(FBC[0], out['.fbc'], f'.fbc ({len(out[".fbc"])} B, section 1, r2 bytes unused since grain_g2): fb_get, fb_cal')
    put(FBN[0], out['.fbn'], f'.fbn ({len(out[".fbn"])} B, section 1, r2 bytes unused since grain_g2): fb_k, fb_n')
    fbu = out['.fbu'] + b'\0' * (-len(out['.fbu']) % 4)
    lb = FBU[0] + len(fbu)
    fbu += stock[LIST_B - BASE:LIST_B + 24 * NB - BASE] + struct.pack('<IHHIIII', 1, DIF, 0, sy['fb_dif'], 0, 0, 0) \
        + struct.pack('<IHHIIII', 1, DIF, 0, sy['fb_dn'], 0, 0, 0)
    if len(fbu) > FBU[1] - FBU[0]:
        raise SystemExit('.fbu is full')
    put(FBU[0], fbu, f'.fbu ({len(fbu)} B, section 5 dead sdk api handlers): fb_dif, fb_dn; the Focus BKT page\'s list B, its 3 stock transitions and row {DIF}\'s to fb_dif, then list C, row {DIF}\'s to fb_dn')
    put(PAGE + 20, struct.pack('<4I', lb, NB + 1, lb + 24 * (NB + 1), 1), 'the Focus BKT page: list B -> .fbu (4 entries), list C -> the entry after them (1)')
    for a in SITES:
        put(a, call(a, sy['fb_get']), f'{a:#x}, a read of key {KEY:#x} (setting 1542): prop_get -> fb_get')
    put(CALSITE, call(CALSITE, sy['fb_cal']), f'the focus planner\'s read of key {KEY:#x}: prop_get -> fb_cal')
    # .fbx: the tail of halation h2's dead .text after high_res's .pld; only dead h2 code, the dead EVF step-table words
    # and two section-7 data words (hits only on the section-5 alias) refer into it
    pld = spec['high_res']['regions']['.pld']
    if int(pld[0], 16) + pld[2] > FBX[0] or int(pld[1], 16) < FBX[1]:
        raise SystemExit(f'.fbx is not past high_res .pld {pld}')
    _, _, off5 = KH.sec(stock, KH.SEC5)
    dead = [(int(pld[0], 16) + pld[2], 0x601e0b34), (0x601e3b40, 0x601e3d6c)]
    pins = {0x612d5e96: 'f1098680', 0x612d5f08: 'f1098680'}
    bad = [a for _, a in KH.scan(im, *FBX, off5) if not any(x <= a < y for x, y in dead)
           and not (a in pins and im[a - BASE:a - BASE + 4].hex() == pins[a])]
    if bad:
        raise SystemExit(f'references into .fbx: {[hex(a) for a in bad]}')
    if im[STSITE - BASE:STSITE - BASE + 6] != STOLD:
        raise SystemExit(f'{STSITE:#x}: the planner\'s step store is not as studied')
    for a, op, args in BK.PL.SB3.disasm(im[PLANNER[0] - BASE:PLANNER[1] - BASE], *PLANNER):
        t = args.split(',')[0] if args else ''
        if t.startswith('0x') and ' ' not in t and STSITE < int(t, 16) < STSITE + 6:
            raise SystemExit(f'{a:#x} branches into the planner\'s step store ({op} {args})')
    put(FBX[0], out['.fbx'], f'.fbx ({len(out[".fbx"])} B, section 1, halation h2\'s dead .text tail): fb_st, fb_dx')
    put(STSITE, b'\xdc' + struct.pack('<i', sy['fb_st'] - STSITE) + b'\xcb',
        'the focus planner\'s step store (frame 0) -> jmp fb_st + nop: the step at least differential x |near - infinity| / 64')
    split = b''.join(struct.pack('BB', 0, n - 1) for n in range(3, 16))
    put(SPLIT + 4, split, 'the focus planner\'s frames before / after the focus point for 3..15 frames: 0 / n - 1')
    free = []
    for a, c in spec['grain_g2']['unused_r2']:
        a, c = int(a, 16), int(c, 16)
        for lo, hi, n in ((FBC[0], FBC[1], len(out['.fbc'])), (FBN[0], FBN[1], len(out['.fbn']))):
            if a <= lo and hi <= c:
                a = max(a, (lo + n + 3) & ~3) if a >= lo - 4 else a
        if c - a >= 4 and not (a < FBC[0] + len(out['.fbc']) and FBC[0] < c) and not (a < FBN[0] + len(out['.fbn']) and FBN[0] < c):
            free.append([hex(a), hex(c)])
    spec['grain_g2']['unused_r2'] = free
    spec['focus_bkt'] = dict(built_by=SRC, regions={'.fbc': [hex(FBC[0]), len(out['.fbc'])], '.fbn': [hex(FBN[0]), len(out['.fbn'])], '.fbx': [hex(FBX[0]), len(out['.fbx'])], '.fbu': [hex(FBU[0]), len(fbu)]},
                             claim=[hex(CLAIM[0]), hex(CLAIM[1])], list_b=hex(lb),
                             sites=[hex(a) for a in SITES + (CALSITE, STSITE)], symbols={k: hex(v) for k, v in sy.items() if k.startswith('fb_')})
    return spec


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('spec', type=Path)
    ap.add_argument('--out', type=Path, required=True)
    a = ap.parse_args()
    spec = apply(json.loads(a.spec.read_text()))
    a.out.parent.mkdir(parents=True, exist_ok=True)
    a.out.write_text(json.dumps(spec, indent=1))
    print(json.dumps(spec['focus_bkt']))
