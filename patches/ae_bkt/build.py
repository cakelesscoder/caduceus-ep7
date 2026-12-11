#!/usr/bin/env python3
"""ae_bkt: AE bracketing from the Bracketing menu in P / A / S / M.

  python3 -I patches/ae_bkt/build.py BASE.json --out NEW.json

The exposure code brackets in any mode when the bracket type (setting 1494, key 0x85f1) is 1: frames from setting 5
(0x8281), step from setting 1472 (0x80ea), the frame index stepped after every shot. Nothing on this body sets
them; the menu's Bracketing switch (605) and its AE BKT choice (frames in setting 476, step in 477) are stored
and not used outside AP.
  - the exposure code's 15 reads of those three keys call bk_get (bk.s.in) in place of prop_get: with Bracketing On
    and AE BKT frames chosen they get type 1 and the menu's frames and step. The settings themselves stay 0, so
    the application's own bracket sequence (which resets this body in sequential drive) is not entered;
  - the exposure code's store of the next frame's index calls bk_set in place of prop_set: after the bracket's last
    frame in a sequential drive it sets the take sequencer's abort bit, as letting the release go does, so the burst
    ends with the bracket;
  - the exposure code's two reads of the EV step and the take parameters' one call bk_evs: while the menu's bracket is on, the exposure is
    snapped to a step the bracket's step fits (1/3 EV for 0.3 and 0.7, 1/2 EV for 0.5) whatever EV Step is set to;
  - AE BKT and Focus BKT are exclusive: while Focus BKT (860) is On, bk_on reports no AE bracket, so the exposure code,
    the EV-step snap and the burst end all run as without AE BKT (Focus BKT wins when both are On on the page);
  - use: in a sequential drive, hold the shutter button down until the bracket's last frame (stock behaviour: letting
    it go ends the burst); in single drive, one press per frame;
  - Custom Menu C2 lists Bracketing (605; On opens the stock Bracketing page, screen (14, 31)): the C pages' records
    of row 271 (a row the pages carry and this body does not list; both menu trees) become the row of 605 with the
    literal label "Bracketing" (.bkl) in every language, the stock help and Off / On lists, the inline entry of row 271 in the pages' list A and in the viewer's
    value-column types become those of 605, and the pages' transition of row 5111 becomes 605's to the page;
  - the Bracketing page lists AE BKT (476) and Focus BKT (860), which the application reads itself; its WB, FL, ISO
    and ART BKT rows, whose settings nothing on this body reads, are not listed;
  - .bka (section 5, dead `sdk api` handlers): bk_get, bk_set, bk_evs and the row list;
  - .bkl (section 1, the tail of the r2 piece .bkg starts): the label;
  - .bkg (section 1, r2 bytes that grain_g2 lists as unused): the sites call bk_gg, bk_gs and bk_ge, which go on to
    bk_get, bk_set and bk_evs once all sections are loaded and to the stock target before. The exposure code
    (section 2) runs while the sections still load when the lens has no contacts, and then works as stock.
Needs extras_pages (its cut makes the `sdk api` handlers dead code). A layer that adds rows to page C2 builds before it.
"""
import argparse, copy, importlib.util, json, struct
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
SRC = 'patches/ae_bkt'


def _load(name, path):
    s = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(s)
    s.loader.exec_module(m)
    return m


PL = _load('ep7_pl_build_bk', ROOT / 'patches/plugin_loader/build.py')
ST, np = PL.ST, PL.np
STOCK, BASE = PL.STOCK, PL.BASE

PROP_GET = 0x6005e971                              # d0 key, d1, a0 the key's handle or 0 -> d0; call ..,[d2,d3],12
CALL = 'dd{}c00c'                                  # call rel32,[d2,d3],12
PROP_SET = 0x6005ea22                              # d0 key, d1, a0, a1 the value; call ..,[d2,d3,a2,a3],40
SETSITE = 0x604274c6                               # the exposure code's store of the bracket's frame index (key 0x8291) after a shot
SETCALL = 'dd{}f028'                               # call rel32,[d2,d3,a2,a3],40
EVSITES = (0x60426992, 0x60427b0d, 0x602a92d0)     # reads of the EV step (key 0x8bea, d1 0): the exposure code's record and its copy; the take parameters
CMODE = 0x6223dabc                                 # take sequencer: continue mode (0 single)
ABORTW = 0x6223e33c                                # take sequencer: abort word (bit 0: the release let go)
SITES = ((0x60421dd3, 'type'), (0x60426585, 'type'), (0x60426a0e, 'type'), (0x6042743c, 'type'), (0x60427a05, 'type'),
         (0x60428899, 'type'), (0x60429e16, 'type'),
         (0x604265a4, 'frames'), (0x60426a33, 'frames'), (0x6042739f, 'frames'), (0x6042745d, 'frames'), (0x60427a2e, 'frames'),
         (0x60427b59, 'frames'), (0x60426a6e, 'step'), (0x60427b90, 'step'))
KEYS = dict(type=0x85f1, frames=0x8281, step=0x80ea)   # each site's `mov key,d0` is 13 or 6 bytes before its call
SID = 605
DATA_DELTA = 0x61fc27d0 - 0x6025aa90               # .data RAM address - its init image in the flash
ROWS = 0x61150b74                                  # page C2's row record {u16 0, u16 count, u32 list of u16 ids}
RECS = (0x6117dc80 + 7 * 36, 0x61160184 + 7 * 36)  # row 271's record in the two menu trees
REC_OLD = 271
LISTS = (0x6117dc80 + 14 * 36, 0x61160184 + 14 * 36)   # row 310's stock record: its Off / On lists (+24, +32)
STRTAB = (0x611799dc, 0x6115d8b8)
STR = (76, 400)                                    # the strings "Bracketing" and its help
LIST_A = 0x6114ae24                                # 2CNL kinds 73 / 74, list A: the entry {0, 271, 0}
COLTYPE = 0x6116121c                               # the Custom Menu viewer's value-column types: {271, 1}
OPEN = 0x611485d4                                  # the C pages' transition {1, 5111, 0, 14, 51, 0}
OPEN_OLD, OPEN_NEW = struct.pack('<6I', 1, 5111, 0, 14, 51, 0), struct.pack('<6I', 2, SID | 1 << 16, 0, 14, 31, 0)
PAGE = 0x611504fc                                  # the Bracketing page's row record {u32 mode 27, u32 list of u16 ids, u16 count}
PAGE_OLD, PAGE_NEW = (476, 608, 614, 606, 616, 860), (476, 860)
BKA = (0x607d6d08, 0x607d6df8)                     # code and data; the claim keeps 8 stock bytes at each end
CLAIM = (0x607d6d00, 0x607d6e00)
STEP_LO, STEP_HI = 0x601e3b40, 0x601e3d6c          # the dead EVF step-table words
SECT = 0xa272e420                                  # sections loaded: bit n - 1 for section n; section 9 loads last
GATE = (0x601e0620, 0x601e0660)                    # .bkg, the head of grain_g2's unused r2 piece 0x601e0620..0x601e06c2
GATE_HOLE = ['0x601e0620', '0x601e06c2']
LABEL = b'Bracketing\0'                             # the row's label, the same in every language
LBL = 0x601e06b4                                   # .bkl, word-aligned, in the tail of that r2 piece (to 0x601e06bf)
GATE_PIN = (0x601e05f5, 'dc1bcd5f00')              # look_hw's `jmp` (dis-checked): its bytes from +2 read as a call d16 into the claim
DEAD = (0x607b6420, 0x607e87c5)                    # the `sdk api` handlers
APITAB = (0x60aa2b30, 0x60aa2b30 + 1138 * 8)


def refs_into(im, lo, hi):
    """Sources outside the dead handlers and their table of call / jmp encodings and of address words into [lo, hi)."""
    d = np.frombuffer(im, np.uint8).astype(np.int64)
    pc = np.arange(len(d) - 8, dtype=np.int64) + BASE
    out = []
    for op, n in ((0xdd, 4), (0xdc, 4), (0xcd, 2), (0xcc, 2)):
        disp = d[1:-7] | (d[2:-6] << 8) if n == 2 else d[1:-7] | (d[2:-6] << 8) | (d[3:-5] << 16) | (d[4:-4] << 24)
        disp = np.where(disp >= (1 << (8 * n - 1)), disp - (1 << (8 * n)), disp)
        out += [int(x) + BASE for x in np.nonzero((d[:-8] == op) & (pc + disp >= lo) & (pc + disp < hi))[0]]
    w = d[:-3] | (d[1:-2] << 8) | (d[2:-1] << 16) | (d[3:] << 24)
    out += [int(i) + BASE for off in (0, 0x40000000) for i in np.nonzero((w >= lo + off) & (w < hi + off))[0]]
    return sorted(r for r in out if not DEAD[0] <= r < DEAD[1] and not APITAB[0] <= r < APITAB[1])


def call(site, target):
    return bytes.fromhex(CALL.format(struct.pack('<i', target - site).hex()))


def setcall(target):
    return bytes.fromhex(SETCALL.format(struct.pack('<i', target - SETSITE).hex()))


def rows_of(im):
    z, n, lst = struct.unpack_from('<HHI', im, ROWS - BASE)
    at = lst - DATA_DELTA if lst >= 0x61fc0000 else lst
    if z or not 3 <= n <= 6 or not BASE <= at < BASE + len(im):
        raise SystemExit('page C2 rows: not as studied')
    ids = list(struct.unpack_from(f'<{n}H', im, at - BASE))
    if SID in ids or REC_OLD in ids:
        raise SystemExit(f'page C2 rows {ids}')
    return ids


def build_code(ids):
    """.bka: bk_get, then the row list -> (bytes, symbols, the row list's address)."""
    src = (HERE / 'bk.s.in').read_text().replace('{cmode}', hex(CMODE)).replace('{abortw}', hex(ABORTW)).replace('{sect9}', hex(SECT + 1))
    out, sy, _ = ST.assemble(src, dict(ep7_prop_get=PROP_GET, ep7_prop_set=PROP_SET, ep7_cmode=CMODE, ep7_abortw=ABORTW), {'.bka': BKA, '.bkg': GATE})
    code = out['.bka']
    code += b'\0' * (-len(code) % 4)
    rows = BKA[0] + len(code)
    new = ids + [SID]
    code += struct.pack(f'<{len(new)}H', *new)
    code += b'\0' * (-len(code) % 4)
    if len(code) > BKA[1] - BKA[0]:
        raise SystemExit('.bka is full')
    return code, sy, rows, new, out['.bkg']


def check_base(spec, stock, im):
    if 'extras_pages' not in spec:
        raise SystemExit('needs extras_pages (its cut makes the sdk api handlers dead code)')
    if 'ae_bkt' in spec:
        raise SystemExit('ae_bkt is in the spec already')
    for b in (stock, im):
        for a, k in SITES:
            key = b'\xfc\xcc' + struct.pack('<I', KEYS[k])
            if b[a - BASE:a - BASE + 7] != call(a, PROP_GET) or key not in b[a - BASE - 13:a - BASE]:
                raise SystemExit(f'{a:#x}: not as studied')
        if b[SETSITE - BASE:SETSITE - BASE + 7] != setcall(PROP_SET) or b'\xfc\xcc' + struct.pack('<I', 0x8291) not in b[SETSITE - BASE - 16:SETSITE - BASE]:
            raise SystemExit(f'{SETSITE:#x}: not as studied')
        for a in EVSITES:
            if b[a - BASE:a - BASE + 7] != call(a, PROP_GET) or b'\xfc\xcc' + struct.pack('<I', 0x8bea) not in b[a - BASE - 13:a - BASE]:
                raise SystemExit(f'{a:#x}: not as studied')
        for t, r in enumerate(RECS):
            if struct.unpack_from('<4H', b, r - BASE) != (REC_OLD, 2, 2, 0):
                raise SystemExit(f'row record {r:#x}: not as studied')
        if b[LIST_A - BASE:LIST_A - BASE + 12] != struct.pack('<3I', 0, REC_OLD, 0) or b[COLTYPE - BASE:COLTYPE - BASE + 4] != struct.pack('<HH', REC_OLD, 1) \
                or b[OPEN - BASE:OPEN - BASE + 24] != OPEN_OLD:
            raise SystemExit('the entries the row takes: not as studied')
        mode, lst, n = struct.unpack_from('<IIH', b, PAGE - BASE)
        if (mode, n) != (27, len(PAGE_OLD)) or struct.unpack_from(f'<{n}H', b, lst - BASE) != PAGE_OLD:
            raise SystemExit('the Bracketing page rows: not as studied')
    for r in LISTS:
        if struct.unpack_from('<4H', stock, r - BASE) != (310, 2, 2, 0):
            raise SystemExit(f'row record {r:#x}: not as studied')
    if not DEAD[0] <= CLAIM[0] < CLAIM[1] <= DEAD[1] or im[CLAIM[0] - BASE:CLAIM[1] - BASE] != stock[CLAIM[0] - BASE:CLAIM[1] - BASE]:
        raise SystemExit('the claim is not stock dead code')
    bad = refs_into(im, *CLAIM)
    if bad:
        raise SystemExit(f'references into the claim: {[hex(r) for r in bad[:8]]}')
    dead = [(int(a, 16), int(b, 16)) for a, b in spec['grain_g2']['unused_r2']]
    if GATE_HOLE not in spec['grain_g2']['unused_r2']:
        raise SystemExit('the r2 piece of the gates is not free')
    pin = im[GATE_PIN[0] - BASE:GATE_PIN[0] - BASE + 5].hex() == GATE_PIN[1]
    bad = [r for r in refs_into(im, *GATE) if not any(a <= r < b for a, b in dead) and not STEP_LO <= r < STEP_HI and not (pin and r == GATE_PIN[0] + 2)]
    if bad:
        raise SystemExit(f'references into the gates\' claim: {[hex(r) for r in bad[:8]]}')
    return rows_of(im)


def put(spec, stock, at, nw, why):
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
                x['why'] += f' [ae_bkt: {why}]'
    i = at
    while i < at + len(nw):
        if i in own:
            i += 1
            continue
        j = i
        while j < at + len(nw) and j not in own:
            j += 1
        spec['edits'].append(dict(kind='0x100', addr=hex(i), expect=stock[i - BASE:j - BASE].hex(), new=nw[i - at:j - at].hex(), source=SRC,
                                  why=f'ae_bkt: {why}'))
        i = j


def apply(spec):
    stock = STOCK.read_bytes()
    spec = copy.deepcopy(spec)
    im = ST.img_of(spec, stock)
    ids = check_base(spec, stock, im)
    code, sy, rows, new, gate = build_code(ids)
    put(spec, stock, GATE[0], gate, f'.bkg ({len(gate)} B, section 1, r2 bytes unused since grain_g2): bk_gg, bk_gs, bk_ge (all sections loaded -> bk_get / bk_set / bk_evs, else the stock target)')
    spec['grain_g2']['unused_r2'] = [[hex(GATE[1]), hex(LBL)] if r == GATE_HOLE else r for r in spec['grain_g2']['unused_r2']]
    put(spec, stock, LBL, LABEL, f'.bkl ({len(LABEL)} B, section 1, r2 bytes unused since grain_g2): the C2 row\'s label "Bracketing"')
    put(spec, stock, BKA[0], code, f'.bka ({len(code)} B, section 5 dead sdk api handlers): bk_get, bk_set, bk_evs, page C2\'s row list')
    for a, k in SITES:
        put(spec, stock, a, call(a, sy['bk_gg']), f'exposure code {a:#x}, the read of the bracket {k} (key {KEYS[k]:#x}): prop_get -> bk_gg (bk_get)')
    put(spec, stock, SETSITE, setcall(sy['bk_gs']), f'exposure code {SETSITE:#x}, the store of the bracket\'s frame index: prop_set -> bk_gs (bk_set)')
    for a in EVSITES:
        put(spec, stock, a, call(a, sy['bk_ge']), f'{a:#x}, a read of the EV step (key 0x8bea): prop_get -> bk_ge (bk_evs)')
    for t, r in enumerate(RECS):
        vl, _, vl2 = struct.unpack_from('<3I', stock, LISTS[t] + 24 - BASE)
        rec = struct.pack('<4H', SID, 2, 2, 0) + struct.pack('<HHI', 5, STR[0], LBL) + struct.pack('<HHI', 4, STR[1], STRTAB[t]) + struct.pack('<3I', vl, 0, vl2)
        put(spec, stock, r, rec, f'Custom Menu C row record {r:#x}: row {REC_OLD} -> {SID}, the literal label "Bracketing", the stock help and Off / On lists')
    put(spec, stock, LIST_A, struct.pack('<3I', 0, SID, 0), f'Custom Menu C list A: inline row {REC_OLD} -> {SID}')
    put(spec, stock, COLTYPE, struct.pack('<HH', SID, 1), f'Custom Menu value-column type 1 (list): row {REC_OLD} -> {SID}')
    put(spec, stock, OPEN, OPEN_NEW, f'Custom Menu C transition of row 5111 -> row {SID} value 1 opens the Bracketing page (14, 31)')
    put(spec, stock, ROWS, struct.pack('<HHI', 0, len(new), rows), f'page C2 row record: {ids} -> {new}')
    lst = struct.unpack_from('<I', stock, PAGE + 4 - BASE)[0]
    put(spec, stock, lst + 2, struct.pack('<H', PAGE_NEW[1]), f'the Bracketing page\'s row list: {list(PAGE_OLD)} -> {list(PAGE_NEW)}')
    put(spec, stock, PAGE + 8, struct.pack('<H', len(PAGE_NEW)), f'the Bracketing page\'s row count: {len(PAGE_OLD)} -> {len(PAGE_NEW)}')
    spec['ae_bkt'] = dict(built_by=SRC, rows=new, regions={'.bka': [hex(BKA[0]), hex(BKA[1]), len(code)], '.bkg': [hex(GATE[0]), hex(GATE[1]), len(gate)], '.bkl': [hex(LBL), len(LABEL)]}, claim=[hex(CLAIM[0]), hex(CLAIM[1])],
                          sites=[hex(a) for a, _ in SITES] + [hex(SETSITE)] + [hex(a) for a in EVSITES], symbols={k: hex(v) for k, v in sy.items() if k.startswith('bk_')}, row_list=hex(rows))
    return spec


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('spec', type=Path)
    ap.add_argument('--out', type=Path, required=True)
    a = ap.parse_args()
    spec = apply(json.loads(a.spec.read_text()))
    a.out.parent.mkdir(parents=True, exist_ok=True)
    a.out.write_text(json.dumps(spec, indent=1))
    print(json.dumps(spec['ae_bkt']))
