#!/usr/bin/env python3
"""raw_hist: the shooting screen's histogram can be drawn from a card blob. docs/RAW_HIST.md.

  python3 -I patches/raw_hist/build.py BASE.json --out NEW.json

On a spec with ap_custom (the card table P; the file calls as plugin_loader pins them) and extras_pages (its cut makes the `sdk api`
handlers dead code):
  - .rha (section 5, dead `sdk api` handlers): rh_hg, rh_do and the blob's path;
  - guiDrawHistogram::draw_shooting's data fetch -> `jmp rh_hg`.
Heap P+792: 0, 1 (no usable blob this power-on) or the blob's block. The blob: blob.py, blob.s; rh_do takes the file
only with its header's magic, build ID, size and CRC-32 (as high_res takes HIGHRES.BIN).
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
PS = 792                                           # heap P: the blob's state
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


STORES = ['mov d0,(792,a2)', 'mov d2,(792,a2)']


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
    for k in ('ep7_fopen', 'ep7_fread', 'ep7_fclose', 'ep7_malloc', 'ep7_free'):
        t = PL.SYMS[k] - BASE
        if im[t:t + 8] != stock[t:t + 8]:
            raise SystemExit(f'{k}: not the stock entry')
    if im[PL.SYMS['ep7_fm_mode'] - BASE:PL.SYMS['ep7_fm_mode'] - BASE + 2] != b'r\0':
        raise SystemExit('fm_mode is not "r"')
    for k, b in PL.ENTRY.items():                  # fm_crc (film_menu_v2's fm_core, section 9; P valid <=> all sections loaded)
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


def build_code():
    syms = dict(PL.SYMS, ep7_hgback=HGSITE + len(HGSITE_BYTES))
    src = SB3.subst((HERE / 'rh.s.in').read_text(), dict(hgsite=hex(HGSITE), hgback=hex(HGSITE + len(HGSITE_BYTES)), ps=PS, bsize=BSIZE,
                                                         magic=MAGIC, magic_s="'RWH1'", entry=ENTRY, buildid=hex(build_id()), minsz=MINSZ))
    out, sy, lst = ST.assemble(src, syms, {'.rha': RHA})
    code = out['.rha']
    if sy['rh_hg'] != RHA[0] or sy['rh_end'] != RHA[0] + len(code):
        raise SystemExit('layout')
    ins = SB3.disasm(code, RHA[0], sy['rh_path'])
    inside = lambda t: RHA[0] <= t < sy['rh_path']
    tails = [int(args, 16) for _, op, args in ins if op == 'jmp' and not inside(int(args, 16))]
    far = sorted(int(args.split(',')[0], 16) for _, op, args in ins if op == 'call' and not inside(int(args.split(',')[0], 16)))
    want = sorted(syms[k] for k in ('ep7_ap_p', 'ep7_fopen', 'ep7_malloc', 'ep7_fread', 'ep7_fclose', 'ep7_fm_crc', 'ep7_free'))
    if tails != [HGSITE + len(HGSITE_BYTES)] or far != want:
        raise SystemExit(f'tail jumps {tails}, far calls {far}')
    st = [t for _, t, kind, _ in SB3.store_audit(ins) if kind != 'sp']
    if sorted(st) != sorted(STORES):
        raise SystemExit(f'stores {st}')
    return code, sy, lst


def apply(spec):
    stock = STOCK.read_bytes()
    spec = copy.deepcopy(spec)
    im = ST.img_of(spec, stock)
    check_base(spec, stock, im)
    code, sy, _ = build_code()
    lo = RHA[0]
    spec['edits'].append(dict(kind='0x100', addr=hex(lo), expect=stock[lo - BASE:lo - BASE + len(code)].hex(), new=code.hex(), source=SRC,
                              why=f'raw_hist .rha ({len(code)} B, section 5 dead sdk api handlers): rh_hg, rh_do, the blob\'s path'))
    new = bytes([0xdc]) + struct.pack('<i', sy['rh_hg'] - HGSITE) + b'\xcb\xcb'
    spec['edits'].append(dict(kind='0x100', addr=hex(HGSITE), expect=HGSITE_BYTES.hex(), new=new.hex(), source=SRC,
                              why=f'raw_hist: shooting histogram {HGSITE:#x}, the data fetch -> jmp rh_hg (the fetch, then a card blob can replace the bars)'))
    spec['raw_hist'] = dict(built_by=SRC, card='EP7MOD/RAWHIST.BIN (read at the first histogram of a power-on)',
                            regions={'.rha': [hex(RHA[0]), hex(RHA[1]), len(code)]}, claim=[hex(CLAIM[0]), hex(CLAIM[1])],
                            heap=dict(state=PS), sites=dict(hgsite=hex(HGSITE)), header=dict(size=HDR, build_id=hex(build_id()), min_size=MINSZ, max_size=BSIZE - 1),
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
        a.listing.write_text(build_code()[2])
    print(json.dumps({k: v for k, v in spec['raw_hist'].items() if k != 'symbols'}))
