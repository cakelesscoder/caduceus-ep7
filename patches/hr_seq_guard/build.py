#!/usr/bin/env python3
"""hr_seq_guard: no call into a combined-shot controller this body does not have. docs/HIGH_RES.md.

  python3 -I patches/hr_seq_guard/build.py BASE.json --out NEW.json
  python3 -I patches/hr_seq_guard/build.py BASE.json --check NEW.json

After high_res and ae_bkt (its dead-code helpers). A sequence with the High Res attribute calls, from 0x60930b1e,
its method +4964, which hands the controller of the sequence object's +716 to 0x60916885. On this body +716 is 0
and 0x60916885 reads address 228: EXT_NMI in HIGHLEVEL_MAIN, PC 0x60916896. The layer points that call at hg_add
(hg.s.in), which returns when there is no controller.
"""
import argparse, copy, importlib.util, json, struct, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
SRC = 'patches/hr_seq_guard'


def _load(name, path):
    s = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(s); sys.modules[name] = m; s.loader.exec_module(m)
    return m


PL = _load('ep7_pl_build_hg', ROOT / 'patches/plugin_loader/build.py')
BK = _load('ep7_bk_build_hg', ROOT / 'patches/ae_bkt/build.py')
ST, STOCK, BASE = PL.ST, PL.STOCK, PL.BASE

ADD = 0x60916885                                   # a0 = the controller; reads its +228 first; ret [d2,d3,a2,a3],24
SITE = 0x60932f85                                  # call ADD,[d2,d3,a2,a3],24; a0 = (716,a3) loaded at 0x60932f12 / 2c / 5d / 6b
SITE_BYTES = bytes.fromhex('dd0039fefff018')
FROM = 0x60930b1e                                  # `calls (a1)`, a1 = the method +4964, after seq_attr_test(0x4200) != 0
FROM_BYTES = bytes.fromhex('2c0042cd3e3c0000a000c80e9cf004fa256413f0f1')   # from 0x60930b0b
HG = (0x607d7808, 0x607d7838)                      # .hg; the claim keeps 8 stock bytes at each end
CLAIM = (0x607d7800, 0x607d7840)
API = ((0x60aa2b30, 0x60aa6088), (0x60ac7c98, 0x60ac9f10))  # the api table and the handlers' switch tables (CODE_SPACE_SURVEY §2)


def build_code():
    src = (HERE / 'hg.s.in').read_text()
    for k, v in dict(site=SITE, add=ADD).items():
        src = src.replace('{%s}' % k, hex(v))
    src = src.replace('{from}', hex(FROM))
    out, sy, _ = ST.assemble(src, dict(ep7_add=ADD), {'.hg': HG})
    return out['.hg'], sy


def callers(im, target):
    """Addresses of `call target,[regs],n` (0xdd, rel32) in the image."""
    return [o + BASE for o in range(len(im) - 7) if im[o] == 0xdd and o + BASE + struct.unpack_from('<i', im, o + 1)[0] == target]


def apply(spec):
    stock = STOCK.read_bytes()
    spec = copy.deepcopy(spec)
    im = ST.img_of(spec, stock)
    if 'hr_seq_guard' in spec or 'high_res' not in spec or 'ae_bkt' not in spec:
        raise SystemExit('needs high_res and ae_bkt, once')
    for b in (stock, im):
        if b[SITE - BASE:SITE - BASE + 7] != SITE_BYTES or b[FROM - 19 - BASE:FROM + 2 - BASE] != FROM_BYTES:
            raise SystemExit('the controller call: not as studied')
    if callers(im, ADD) != [SITE]:
        raise SystemExit(f'{ADD:#x} has another caller')
    if not BK.DEAD[0] <= CLAIM[0] < CLAIM[1] <= BK.DEAD[1] or im[CLAIM[0] - BASE:CLAIM[1] - BASE] != stock[CLAIM[0] - BASE:CLAIM[1] - BASE]:
        raise SystemExit('the claim is not stock dead code')
    bad = [r for r in BK.refs_into(im, *CLAIM) if not any(a <= r < c for a, c in API)]
    if bad:
        raise SystemExit(f'references into the claim: {[hex(r) for r in bad[:8]]}')
    code, sy = build_code()
    call = b'\xdd' + struct.pack('<i', sy['hg_add'] - SITE) + SITE_BYTES[5:]
    for a, new, why in ((HG[0], code, f'.hg: hg_add ({len(code)} B)'),
                        (SITE, call, f'the controller call: call hg_add in place of call {ADD:#x}')):
        spec['edits'].append(dict(kind='0x100', addr=hex(a), expect=stock[a - BASE:a - BASE + len(new)].hex(), new=new.hex(),
                                  source=SRC, why='hr_seq_guard: ' + why))
    spec['hr_seq_guard'] = dict(built_by=SRC, hg_add=hex(sy['hg_add']), claim=[hex(CLAIM[0]), hex(CLAIM[1])], size=len(code))
    return spec


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('spec', type=Path)
    ap.add_argument('--out', type=Path)
    ap.add_argument('--check', type=Path)
    a = ap.parse_args()
    base = json.loads(a.spec.read_text())
    spec = apply(base)
    if a.check:
        stock = STOCK.read_bytes()
        bi, ni = ST.img_of(base, stock), ST.img_of(json.loads(a.check.read_text()), stock)
        code, sy = build_code()
        diff = [i + BASE for i in range(len(bi)) if bi[i] != ni[i]]
        o = sy['hg_add'] - BASE
        ok = json.loads(a.check.read_text()) == spec and diff \
            and all(HG[0] <= d < HG[0] + len(code) or SITE + 1 <= d < SITE + 5 for d in diff) \
            and SITE + struct.unpack_from('<i', ni, SITE + 1 - BASE)[0] == sy['hg_add'] \
            and ni[o:o + 2] == b'\xb0\x00' and ni[o + len(code) - 3:o + len(code)] == b'\xdf\xf0\x18'
        print('ALL PASS' if ok else 'FAILED')
        sys.exit(0 if ok else 1)
    a.out.parent.mkdir(parents=True, exist_ok=True)
    a.out.write_text(json.dumps(spec, indent=1))
    print(json.dumps(spec['hr_seq_guard']))
