#!/usr/bin/env python3
"""raw_hist: the shooting screen's histogram can be drawn from a card blob. docs/RAW_HIST.md.

  python3 -I patches/raw_hist/build.py BASE.json --out NEW.json

On a spec with ap_custom (the card table P; the file calls as plugin_loader pins them) and extras_pages (its cut makes the `sdk api`
handlers dead code):
  - .rha (section 5, dead `sdk api` handlers): rh_hg, rh_do (the drawing task), rh_ap, rh_ld (the loader) and the blob's path;
  - guiDrawHistogram::draw_shooting's data fetch -> `jmp rh_hg`;
  - ap_post's once-per-power-on call (HLS_EVENT, the first half-press; `call ap_load`, or with high_res `call hr_ap`)
    -> `jmp rh_ap`: that call as it was, then rh_ld (RAWHIST.BIN), then ap_post's tail. So the order is AP.BIN,
    HIGHRES.BIN, RAWHIST.BIN, and the layer builds with or without high_res (after it when it is in the chain).
Heap P+880: 0 until the loader ran, 1 (no usable blob this power-on) or the blob's block. The blob: blob.py, blob.s;
rh_ld takes the file only with its header's magic, build ID, size and CRC-32 (as high_res takes HIGHRES.BIN). The
drawing task makes no file call, no malloc / free and no CRC: it calls the block P+880 holds, or draws the stock bars.
"""
import argparse, copy, hashlib, importlib.util, json, struct
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
SRC = 'patches/raw_hist'


def _load(name, path):
    s = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(s)
    s.loader.exec_module(m)
    return m


PL = _load('ep7_pl_build_rh', ROOT / 'patches/plugin_loader/build.py')
ST, SB3, np = PL.ST, PL.SB3, PL.np
STOCK, BASE = PL.STOCK, PL.BASE

HGSITE = 0x60e9edca                                # guiDrawHistogram::draw_shooting (0x60e9ed8e): the data's fetch
HGSITE_BYTES = bytes.fromhex('f008f82a14f0f2')       # mov (a0),a2; mov (20,a2),a2; calls (a2)
HG_BEFORE = bytes.fromhex('4718')                    # mov a1,(24,sp): the buffer in the frame
HG_AFTER = bytes.fromhex('a000')                     # cmp 0,d0
RHA = (0x607e4570, 0x607e4850)                     # code; the claim 0x607e4560..0x607e4860 keeps 16 stock bytes at each end
CLAIM = (0x607e4560, 0x607e4860)
DEAD = (0x607b6420, 0x607e87c5)                    # the `sdk api` handlers (docs/CODE_SPACE_SURVEY.md, section 2)
APITAB = (0x60aa2b30, 0x60aa2b30 + 1138 * 8)       # their table, read by the api dispatcher only
PS = 880                                           # heap P: the blob's state
LOADER_END = 816                                   # the looks loader writes P+0..815 (file, then the names' staging from +688)
BSIZE = 4096                                       # the block; the file is read up to this size
MAGIC = struct.unpack('<I', b'RWH1')[0]
HDR = 16                                           # the file's header: magic, build ID, size, CRC-32 of the bytes HDR..size-1
MINSZ = HDR + 4                                    # the smallest file taken (fm_crc needs a length > 0)
ENTRY = HDR - 0x40000000                           # the code after the header, through the block's cached alias


def build_id():
    """The build ID in the header and in rh_do: stock main's ID (as plugin_loader's FW_ID) and the loader's source, so a
    RAWHIST.BIN is taken only by the firmware layer blob.py built it for. blob.s is not in it: another blob with the
    contract can be built for the same loader."""
    h = hashlib.sha256(b'EP7 raw_hist\0' + PL.FW_ID + (HERE / 'rh.s.in').read_bytes())
    return struct.unpack('<I', h.digest()[:4])[0]


STORES = ['mov d0,(880,a2)', 'mov d2,(880,a2)']   # rh_ld's
AP_TAIL = bytes.fromhex('f8fe04cef0')              # ap_post after its call: add 4,sp; movm (sp),[d2,d3,a2,a3] (high_res: jmp hr_hp there)
OWNERS = (('high_res', 'hr_ap'), ('plugin_loader', 'pl_ap'))   # layers that own ap_post's call, the routine it calls then (each runs ap_load first)


def ap_site(spec, im):
    """ap_post's once-per-power-on call `call X,[d2,d3,a2,a3],24` (d16): -> (its address, X, X's name). X is ap_load, or
    the routine of the layer that took the call before (high_res's hr_ap), which runs ap_load itself."""
    sym = {k: int(v, 16) for k, v in spec['ap_custom']['symbols'].items()}
    app, apl = sym['ap_post'], sym['ap_load']
    prev, name = apl, 'ap_load'
    for layer, routine in OWNERS:
        if layer in spec:
            if name != 'ap_load':
                raise SystemExit(f'ap_post\'s call: both {name} and {layer}')
            prev, name = int(spec[layer]['symbols'][routine], 16), routine
    ins = SB3.disasm(im[app - BASE:apl - BASE], app, apl)
    sites = [a for a, op, args in ins if op == 'call' and int(args.split(',')[0], 16) == prev]
    if len(sites) != 1 or im[sites[0] - BASE:sites[0] - BASE + 5] != PL.call16_bytes(sites[0], prev, PL.AP_FRAME):
        raise SystemExit(f'ap_post: its call of {name} {prev:#x} not found once: {[hex(s) for s in sites]}')
    site = sites[0]
    if 'high_res' in spec and int(spec['high_res']['sites']['ap'], 16) != site:
        raise SystemExit('ap_post: the call is not where high_res has it')
    tail = im[site + 5 - BASE:site + 10 - BASE]
    if tail != AP_TAIL and tail[:1] != b'\xdc':
        raise SystemExit(f'ap_post: the tail after the call is not as studied: {tail.hex()}')
    into = [a for a, op, args in ins if op.startswith(('b', 'jmp', 'call', 'l')) and args and args.split(',')[0].startswith('0x')
            and site < int(args.split(',')[0], 16) < site + 5]
    if into or refs_into(im, site + 1, site + 5):
        raise SystemExit(f'ap_post: a branch into the call {site:#x}')
    return site, prev, name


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


def check_base(spec, stock, im):
    if 'ap_custom' not in spec or 'extras_pages' not in spec:
        raise SystemExit('needs ap_custom (the card table P) and extras_pages (its cut makes the sdk api handlers dead code)')
    if int(spec['ap_custom']['symbols']['ap_P'], 16) != ST.AP_P:
        raise SystemExit('ap_P is not where plugin_loader has it')
    if PS < LOADER_END:
        raise SystemExit(f'heap P+{PS} is inside the looks loader\'s P+0..{LOADER_END - 1}')
    for k in ('ep7_fopen', 'ep7_fread', 'ep7_fclose', 'ep7_malloc', 'ep7_free'):
        t = PL.SYMS[k] - BASE
        if im[t:t + 8] != stock[t:t + 8]:
            raise SystemExit(f'{k}: not the stock entry')
    if im[PL.SYMS['ep7_fm_mode'] - BASE:PL.SYMS['ep7_fm_mode'] - BASE + 2] != b'r\0':
        raise SystemExit('fm_mode is not "r"')
    for k, b in PL.ENTRY.items():                  # fm_crc (film_menu_v2's fm_core, section 9; called by rh_ld only: P valid <=> all sections loaded)
        if im[PL.SYMS[k] - BASE:PL.SYMS[k] - BASE + len(b) // 2].hex() != b:
            raise SystemExit(f'{k} entry bytes differ')
    if 'raw_hist' in spec:
        raise SystemExit('raw_hist is in the spec already')
    n = len(HGSITE_BYTES)
    for b in (stock, im):
        if b[HGSITE - BASE:HGSITE - BASE + n] != HGSITE_BYTES or b[HGSITE - 2 - BASE:HGSITE - BASE] != HG_BEFORE or \
                b[HGSITE + n - BASE:HGSITE + n + 2 - BASE] != HG_AFTER:
            raise SystemExit(f'{HGSITE:#x}: not as studied')
    if not DEAD[0] <= CLAIM[0] < CLAIM[1] <= DEAD[1] or im[CLAIM[0] - BASE:CLAIM[1] - BASE] != stock[CLAIM[0] - BASE:CLAIM[1] - BASE]:
        raise SystemExit('the claim is not stock dead code')
    bad = refs_into(im, *CLAIM) + refs_into(im, HGSITE + 1, HGSITE + n)
    if bad:
        raise SystemExit(f'references into the claim or the site: {[hex(r) for r in bad[:8]]}')
    for k, v in spec.items():
        if isinstance(v, dict) and isinstance(v.get('heap'), dict):
            for name, off in v['heap'].items():
                if isinstance(off, int) and PS - 4 < off < PS + 4:
                    raise SystemExit(f'heap P+{off} ({k}.{name}) overlaps raw_hist\'s P+{PS}')
    for f in sorted((ROOT / 'patches').glob('*/*.s.in')):
        if f.parent.name != 'raw_hist' and any(f'({off},' in f.read_text() for off in range(PS, PS + 4)):
            raise SystemExit(f'{f.relative_to(ROOT)} uses heap P+{PS}..')
    return ap_site(spec, im)


def build_code(apsite, prev, prev_s='ap_load'):
    """apsite: ap_post's call, prev: what it calls (ap_site())."""
    syms = dict(PL.SYMS, ep7_hgback=HGSITE + len(HGSITE_BYTES), ep7_prev=prev, ep7_apback=apsite + 5)
    src = SB3.subst((HERE / 'rh.s.in').read_text(), dict(hgsite=hex(HGSITE), hgback=hex(HGSITE + len(HGSITE_BYTES)), ps=PS, bsize=BSIZE,
                                                         magic=MAGIC, magic_s="'RWH1'", entry=ENTRY, buildid=hex(build_id()), minsz=MINSZ,
                                                         apsite=hex(apsite), apback=hex(apsite + 5), prev_s=prev_s))
    out, sy, lst = ST.assemble(src, syms, {'.rha': RHA})
    code = out['.rha']
    if sy['rh_hg'] != RHA[0] or sy['rh_end'] != RHA[0] + len(code):
        raise SystemExit('layout')
    ins = SB3.disasm(code, RHA[0], sy['rh_path'])
    inside = lambda t: RHA[0] <= t < sy['rh_path']
    tails = [int(args, 16) for _, op, args in ins if op == 'jmp' and not inside(int(args, 16))]
    far = sorted(int(args.split(',')[0], 16) for _, op, args in ins if op == 'call' and not inside(int(args.split(',')[0], 16)))
    want = sorted(syms[k] for k in ('ep7_ap_p', 'ep7_prev', 'ep7_fopen', 'ep7_malloc', 'ep7_fread', 'ep7_fclose', 'ep7_fm_crc', 'ep7_free'))
    if tails != [HGSITE + len(HGSITE_BYTES), apsite + 5] or far != want:
        raise SystemExit(f'tail jumps {tails}, far calls {far}')
    st = [(a, t) for a, t, kind, _ in SB3.store_audit(ins) if kind != 'sp']
    if sorted(t for _, t in st) != sorted(STORES) or any(a < sy['rh_ld'] for a, _ in st):
        raise SystemExit(f'stores {st}')
    bad = drawing_calls(ins, sy, syms)
    if bad:
        raise SystemExit(f'the drawing task\'s code: {bad}')
    return code, sy, lst


def drawing_calls(ins, sy, syms):
    """Problems of rh_hg / rh_do, the code the histogram's task runs: its only direct calls are rh_do and ap_P, its
    only register calls the stock fetch and the blob, its only jump out the way back; the loader lies after it."""
    if not sy['rh_hg'] < sy['rh_do'] < sy['rh_ap'] < sy['rh_ld'] < sy['rh_path']:
        return ['layout']
    draw = [(a, op, args) for a, op, args in ins if a < sy['rh_ap']]
    calls = [int(args.split(',')[0], 16) for _, op, args in draw if op == 'call']
    reg = [args for _, op, args in draw if op == 'calls']
    out = [int(args.split(',')[0], 16) for a, op, args in draw if op != 'call' and op.startswith(('b', 'jmp')) and op != 'btst' and args.startswith('0x')
           and not sy['rh_hg'] <= int(args.split(',')[0], 16) < sy['rh_ap']]
    bad = []
    if calls != [sy['rh_do'], syms['ep7_ap_p']]:
        bad.append(f'calls {[hex(c) for c in calls]}')
    if reg != ['(a2)', '(a1)']:
        bad.append(f'register calls {reg}')
    if out != [syms['ep7_hgback']]:
        bad.append(f'jumps out {[hex(c) for c in out]}')
    return bad


def put(spec, stock, addr, old, new, why):
    """new over old at addr: inside the edit of the spec that covers the place (ap_custom's code), else as an own edit."""
    im = ST.img_of(spec, stock)
    if im[addr - BASE:addr - BASE + len(old)] != old or len(old) != len(new):
        raise SystemExit(f'{addr:#x}: {im[addr - BASE:addr - BASE + len(old)].hex()} != {old.hex()} ({why})')
    for e in spec['edits']:
        if e['kind'] == '0x100' and not e['addr'].startswith('off:'):
            a, n = int(e['addr'], 16), len(e['new']) // 2
            if a <= addr and addr + len(new) <= a + n:
                b = bytearray.fromhex(e['new']); b[addr - a:addr - a + len(new)] = new; e['new'] = b.hex()
                e['why'] += f' [raw_hist: {why}]'
                return
            if a < addr + len(new) and addr < a + n:
                raise SystemExit(f'{addr:#x}: straddles edit {e["addr"]}')
    spec['edits'].append(dict(kind='0x100', addr=hex(addr), expect=stock[addr - BASE:addr - BASE + len(new)].hex(), new=new.hex(), source=SRC,
                              why=f'raw_hist: {why}'))


def apply(spec):
    stock = STOCK.read_bytes()
    spec = copy.deepcopy(spec)
    im = ST.img_of(spec, stock)
    apsite, prev, prev_s = check_base(spec, stock, im)
    code, sy, _ = build_code(apsite, prev, prev_s)
    lo = RHA[0]
    spec['edits'].append(dict(kind='0x100', addr=hex(lo), expect=stock[lo - BASE:lo - BASE + len(code)].hex(), new=code.hex(), source=SRC,
                              why=f'raw_hist .rha ({len(code)} B, section 5 dead sdk api handlers): rh_hg, rh_do (drawing), rh_ap, rh_ld (loader), the blob\'s path'))
    put(spec, stock, apsite, PL.call16_bytes(apsite, prev, PL.AP_FRAME), bytes([0xdc]) + struct.pack('<i', sy['rh_ap'] - apsite),
        f'ap_post call {prev_s} {apsite:#x} -> jmp rh_ap (that call, then RAWHIST.BIN; once per power-on, HLS_EVENT)')
    new = bytes([0xdc]) + struct.pack('<i', sy['rh_hg'] - HGSITE) + b'\xcb\xcb'
    spec['edits'].append(dict(kind='0x100', addr=hex(HGSITE), expect=HGSITE_BYTES.hex(), new=new.hex(), source=SRC,
                              why=f'raw_hist: shooting histogram {HGSITE:#x}, the data fetch -> jmp rh_hg (the fetch, then a card blob can replace the bars)'))
    spec['raw_hist'] = dict(built_by=SRC, card='EP7MOD/RAWHIST.BIN (read at the first half-press of a power-on, in HLS_EVENT, after AP.BIN and HIGHRES.BIN)',
                            regions={'.rha': [hex(RHA[0]), hex(RHA[1]), len(code)]}, claim=[hex(CLAIM[0]), hex(CLAIM[1])],
                            heap=dict(state=PS), sites=dict(hgsite=hex(HGSITE), apsite=hex(apsite)), targets={'prev': hex(prev), 'prev_name': prev_s},
                            header=dict(size=HDR, build_id=hex(build_id()), min_size=MINSZ, max_size=BSIZE - 1),
                            symbols={k: hex(v) for k, v in sy.items() if k.startswith(('rh_', 'r_'))})
    return spec


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('spec', type=Path)
    ap.add_argument('--out', type=Path, required=True)
    ap.add_argument('--listing', type=Path)
    a = ap.parse_args()
    spec = apply(json.loads(a.spec.read_text()))
    a.out.parent.mkdir(parents=True, exist_ok=True)
    a.out.write_text(json.dumps(spec, indent=1))
    if a.listing:
        t = spec['raw_hist']
        a.listing.write_text(build_code(int(t['sites']['apsite'], 16), int(t['targets']['prev'], 16), t['targets']['prev_name'])[2])
    print(json.dumps({k: v for k, v in spec['raw_hist'].items() if k != 'symbols'}))
