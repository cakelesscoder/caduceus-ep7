#!/usr/bin/env python3
"""btn_labels: the button functions' four label tables with spare entries. docs/BUTTONS.md, "Label tables".

A helper of the layers that add a function code to the button lists; it has no build step of its own. A code needs
an entry in each of
  - the Button Function picker's labels (0x611d78cc, 43) and helps (0x611d7b9c, 43): pointers at +12 / +20 and u16
    counts at +2 / +6 of the 21 picker records (0x611d7dd0, 28 B each; read by 0x60e965e0);
  - the rows' value labels, one table a menu tree (0x611baf8c, 0x611c86f8; 44 each): pointer and u32 count in the
    item records of the button settings.
Every entry is 12 B {u32 code, u16 kind, u16 string, u32 text}, looked up by code (label_by_value 0x60df250b); every
stock entry belongs to a code some setting's list has. ensure() copies the four tables as the image has them into
dead `sdk api` handlers, each followed by SPARE entries of the code 0xffffffff, and points every record at the copy
with the larger count. slot() gives a table's first spare entry.
"""
import importlib.util, struct, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SRC = 'patches/btn_labels'


def _load(name, path):
    s = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(s); sys.modules[name] = m; s.loader.exec_module(m)
    return m


BK = _load('ep7_bk_build_labels', ROOT / 'patches/ae_bkt/build.py')
BASE = BK.BASE
SPARE, FREE = 8, 0xffffffff
PICKER, HELPS = (0x611d78cc, 43), (0x611d7b9c, 43)
VALUES = ((0x611baf8c, 44), (0x611c86f8, 44))
RECORDS = (0x611d7dd0, 21)                         # picker records {u16 row, u16 labels, u16 icons, u16 helps, title, labels, icons, helps, ..}
CLAIM = (0x607d1400, 0x607d1e00)
API = ((0x60aa2b30, 0x60aa6088), (0x60ac7c98, 0x60ac9f10))  # the api table and the handlers' switch tables (CODE_SPACE_SURVEY §2)
TABLES = (PICKER, HELPS) + VALUES


def u(fmt, b, a):
    return struct.unpack_from(fmt, b, a - BASE)


def layout():
    """{old table: new address}: the copies one after the other from the claim's start + 8."""
    out, a = {}, CLAIM[0] + 8
    for t, n in TABLES:
        out[t] = a
        a += 12 * (n + SPARE)
    assert a <= CLAIM[1] - 8
    return out


def value_refs(b, tab):
    """Addresses of the item records' pointers to a value-label table (the count is the next word)."""
    p, refs, j = struct.pack('<I', tab[0]), [], 0
    while (j := b.find(p, j)) >= 0:
        refs.append(j + BASE)
        j += 4
    if not refs or any(a % 4 or u('<I', b, a + 4)[0] != tab[1] for a in refs):
        raise SystemExit(f'table {tab[0]:#x}: its item records are not as studied')
    return refs


def check_base(stock, im):
    for b in (stock, im):
        for j in range(RECORDS[1]):
            _, nl, _, nh, _, lab, _, hlp = u('<4H4I', b, RECORDS[0] + 28 * j)
            if (lab, nl, hlp, nh) != PICKER + HELPS:
                raise SystemExit('the picker records: not as studied')
        for t in (PICKER, HELPS):
            p, j, n = struct.pack('<I', t[0]), 0, 0
            while (j := b.find(p, j)) >= 0:
                n, j = n + 1, j + 4
            if n != RECORDS[1]:
                raise SystemExit(f'table {t[0]:#x}: {n} references')
        for t in VALUES:
            value_refs(b, t)
    if not BK.DEAD[0] <= CLAIM[0] < CLAIM[1] <= BK.DEAD[1] or im[CLAIM[0] - BASE:CLAIM[1] - BASE] != stock[CLAIM[0] - BASE:CLAIM[1] - BASE]:
        raise SystemExit('btn_labels: the claim is not stock dead code')
    bad = [r for r in BK.refs_into(im, *CLAIM) if not any(a <= r < c for a, c in API)]
    if bad:
        raise SystemExit(f'btn_labels: references into the claim: {[hex(r) for r in bad[:8]]}')


def ensure(spec, stock, im, put):
    """Moves the tables when the spec has not moved them. put(address, bytes, why) writes into the spec."""
    if 'btn_labels' in spec:
        return
    check_base(stock, im)
    new = layout()
    for t, n in TABLES:
        put(new[t], im[t - BASE:t - BASE + 12 * n] + struct.pack('<IHHI', FREE, 0, 0, 0) * SPARE,
            f'btn_labels: table {t:#x} ({n} entries) and {SPARE} spare ones')
    rec = bytearray(im[RECORDS[0] - BASE:RECORDS[0] - BASE + 28 * RECORDS[1]])
    for j in range(RECORDS[1]):
        struct.pack_into('<H', rec, 28 * j + 2, PICKER[1] + SPARE)
        struct.pack_into('<H', rec, 28 * j + 6, HELPS[1] + SPARE)
        struct.pack_into('<I', rec, 28 * j + 12, new[PICKER[0]])
        struct.pack_into('<I', rec, 28 * j + 20, new[HELPS[0]])
    put(RECORDS[0], bytes(rec), 'btn_labels: the picker records: labels and helps, their counts')
    for t in VALUES:
        for a in value_refs(im, t):
            put(a, struct.pack('<II', new[t[0]], t[1] + SPARE), 'btn_labels: item record: value labels and count')
    spec['btn_labels'] = dict(built_by=SRC, claim=[hex(CLAIM[0]), hex(CLAIM[1])], spare=SPARE,
                              tables={hex(t): hex(a) for t, a in new.items()})


def tables():
    """The moved tables as (address, entries): picker labels, helps, the two value-label tables."""
    new = layout()
    return tuple((new[t], n + SPARE) for t, n in TABLES)


def codes(im, tab):
    return [u('<I', im, tab[0] + 12 * j)[0] for j in range(tab[1])]


def slot(im, tab, code):
    """The first spare entry of a moved table; the code must not have an entry."""
    c = codes(im, tab)
    if code in c or FREE not in c:
        raise SystemExit(f'table {tab[0]:#x}: code {code} has an entry, or no spare entry is left')
    return tab[0] + 12 * c.index(FREE)


def used_codes(im, valid):
    """Every value of every setting that has a value list: valid = (validator records' address, count)."""
    out = set()
    for j in range(valid[1]):
        _, _, lst, _, nb, kind = u('<HHIIHH', im, valid[0] + 20 * j)
        if kind == 2 and BASE <= lst < BASE + len(im) - nb:
            out.update(u(f'<{nb // 2}H', im, lst))
    return out


def verify(base, new):
    """Problems of the moved tables in the image `new`, given the image `base` they were moved in (or after)."""
    bad, lay = [], layout()
    for (t, n), (a, m) in zip(TABLES, tables()):
        if new[t - BASE:t - BASE + 12 * n] != base[t - BASE:t - BASE + 12 * n]:
            bad.append(f'table {t:#x} changed in place')
        if struct.pack('<I', t) in new:
            bad.append(f'table {t:#x} is still referenced')
        c = codes(new, (a, m))
        k = c.index(FREE) if FREE in c else m
        if k < n or any(x != FREE for x in c[k:]) or len(set(c[:k])) != k:
            bad.append(f'table {a:#x}: entries not as built')
        if any(u('<HHI', new, a + 12 * j + 4) != (0, 0, 0) for j in range(k, m)):
            bad.append(f'table {a:#x}: a spare entry is not empty')
    for j in range(RECORDS[1]):
        _, nl, _, nh, _, lab, _, hlp = u('<4H4I', new, RECORDS[0] + 28 * j)
        if (lab, nl, hlp, nh) != (lay[PICKER[0]], PICKER[1] + SPARE, lay[HELPS[0]], HELPS[1] + SPARE):
            bad.append(f'picker record {j}')
    for t in VALUES:
        for a in value_refs(base, t) if struct.pack('<I', t[0]) in base else []:
            if u('<II', new, a) != (lay[t[0]], t[1] + SPARE):
                bad.append(f'item record {a:#x}')
    return bad
