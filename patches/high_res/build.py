#!/usr/bin/env python3
"""High Res Shot (E-P7 1.1): with EP7MOD/HIGHRES.BIN on the card the body runs the stock 8-frame pixel-shift burst
in its own drive row (menu: High Res Shot) and the blob in that file merges the frames to an 80 MP ORF in the camera.
docs/HIGH_RES.md; hr.s.in has the contract. Offline.

  .venv/bin/python -I patches/high_res/build.py releases/v0.36.1/edits.json --out generated/high_res/edits.json

apply(spec, version) -> spec. Layer last, on a finished spec (fw_version applied). Not together with plugin_loader: it
takes the same two dead EVF regions. Edits:
  - .pla / .plb (section 1, dead EVF gamma tables; plugin_loader's placements): hr_ap, hr_sid, the path | hr_r;
  - ap_post's `call ap_load,[d2,d3,a2,a3],24` (inside ap_custom's edit) -> hr_ap;
  - JudgeSeqAtt's `call sid_get,[],4` after `mov 758,d0` (0x60935320, 7 B) -> hr_sid;
  - .plc (section 1, halation h2's dead `.hlb` tail inside halation's edit): hr_h, hr_j, hr_blob;
  - .pld (section 1, halation h2's `.text` 0x601e08d0..0x601e0b30, dead since h6; inside halation's edit): hr_gb,
    hr_e17, hr_lk, the menu page's rows; .ple (h2 `.text` 0x601e0850..0x601e08c2, below crash_log's pin): hr_apx, hr_ga;
  - .plh (section 2, the drive setting's second row table): hr_lk2, hr_fo, hr_c, hr_dl, hr_tk, hr_hct, hr_cl, hr_qc, hr_sv, hr_sync;
  - the record layer's three sites -> `jmp hr_h` / `jmp hr_j` / `jmp hr_r` (the blob's hook);
  - the frame manager's two High Res tests (0x6029b5e6, 6 B; 0x6029ba72, 10 B) -> `jmp hr_ga` / `jmp hr_gb` (with
    property 0xF0C1 = 1 the frames come from group 0x4f00, as on the E-M5 III);
  - the take proxy: request limit (0x60298f32) `cmp 4,d0` -> `cmp 8,d0`; its request queue (init 0x602984e3) 8 entries at
    0x6223cf48; the second queue (init 0x6029850f) 17 entries. All bursts;
  - the take sequencer: a kept take request in continue mode 4 -> `jmp hr_c` (the take proxy's frame limit becomes 8);
    events 7 / 17 -> `jmp hr_e17`; the start delay's read -> `jmp hr_dl`; StlRdy2's completion -> `jmp hr_tk`; the state
    table word of HsContTake's entry -> hr_hct;
  - the parameter lookup -> `jmp hr_lk`; FILECLBK's dispatcher -> `jmp hr_fo`; the "recording done" call -> hr_cl;
  - the UI's five choices of the quality setting (0x60de9c71, 0x60dea8a6, 0x60de2e94, 0x60e773a3, 0x60ce4e03): in the
    High Res drive the setting of the other drives, not 867 (the stock High Res JPEG sizes, which this body cannot
    record); the UI settings model's vtable word for the count of a setting's values (0x60acb0f4,
    chained: hr_qc goes on to the routine the word held) -> hr_qc (the quality setting in the High Res drive: 1,
    the first value, RAW) and for its value write (0x60acb0dc) -> hr_sv: the quality is set to RAW when
    the drive becomes High Res and to what it was when the drive becomes another (hr_sync);
  - Shooting Menu 1's High Res Shot row and page, the drive row, its icons, the Charge Time row's symbol.
Heap P+896 'EP7X' (armed), P+940 the block pointer (HIGHRES.BIN at its +1020, the blob's hook word at its end).
"""
import argparse, copy, importlib.util, json, struct, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
SRC = 'patches/high_res'


def _load(name, path):
    s = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(s)
    s.loader.exec_module(m)
    return m


PL = _load('ep7_pl_build_pp', ROOT / 'patches/plugin_loader/build.py')
ST, SB3, np = PL.ST, PL.SB3, PL.np
STOCK, BASE = PL.STOCK, PL.BASE
REGIONS = PL.REGIONS                               # '.pla' 0x601e1c68..0x601e1d3c, '.plb' 0x601e1a8c..0x601e1b3c

SID = 758                                          # High Res flag (FEATURE_GAPS: sid 758 is the High Res flag)
SID_GET = 0x602cbc0a                               # exthu d0; call ..,[d2,d3,a2],20; ret [],4
SID_SITE = 0x60935320                              # JudgeSeqAtt: mov 758,d0 (0x6093531d); call sid_get,[],4
SID_CTX = 0x6093531d
SID_AFTER = bytes.fromhex('a001c91c')              # cmp 1,d0; bne +0x1c (the ATT_PIXSHIFT branch)
SID_SET = 0x60935341                               # or 0x4000,d2
PF = 896                                           # heap P: the armed mark
P_USED = (896, 960)                                # heap P: the layer's range
PQ = 944                                           # heap P: the quality kept while the drive is High Res (+ 1; 0 none)
PLG = 940                                          # heap P: the block's pointer
BSIZE = 16384                                      # the block (class-2 malloc): HIGHRES.BIN at +FOFS
HDR = 16                                           # file header: '{HMAGIC}', build ID, size, CRC-32 of bytes 16..size-1
HMAGIC = b'EP7H'
FOFS = 1004                                        # the header at +1004, file byte 16 (the mode) at +1020, the blob at +1024
HK = BSIZE - 4                                     # the record hook word (cached code address), last word of the block
FMAX = HK - FOFS                                   # a read that fills this is refused (the file is larger than the room)
BOFS = FOFS + HDR + 4                              # 1024, as before the header
MINSZ = HDR + 4 + 8                                # header, mode word, the blob's magic and at least one init word


def build_id():
    """The build ID in the header and in hr_chk: stock main's ID (as plugin_loader's FW_ID) and this layer's and the
    blob's sources, so a HIGHRES.BIN is taken only by the firmware layer it was built with."""
    import hashlib
    h = hashlib.sha256(b'EP7 high_res\0' + PL.FW_ID + (HERE / 'hr.s.in').read_bytes() + (HERE / 'blob.s').read_bytes())
    return struct.unpack('<I', h.digest()[:4])[0]
BMAGIC = b'PSX1'                                   # a blob starts with this; its init follows (cached alias)
MALLOC = 0x60022782                                # malloc: d0 size -> a0 (class 1 for 129..2048 B); [],4
MALLOC_PIN = 'fac88000c505'                        # cmp 128,d0 (class 0 bound), as crash_log pins it
HSITE = 0x603e6827                                 # record layer: mov d3,a0; clr d0; movbu d0,(5535,a0) (E-M5 III sets +5533 here)
HSITE_BYTES = bytes.fromhex('f1ec00fa509f15')
HSITE_CTX = (0x603e6823, 'fa504814')              # movbu d0,(5192,a0) just before it
JSITE = 0x603e14ef                                 # record layer, job set-up (0x603e14ca): clr d0; mov d0,(136,a2) after its log call
JSITE_BYTES = bytes.fromhex('00fa128800')
KSITE = 0x603ec127                                 # record set-up 0x603ebd24: mov (8,sp),a3; add 24053,a3 (after the AF / AE area scaling)
KSITE_BYTES = bytes.fromhex('5f08fad3f55d')
CSITE = 0x602a4fca                                 # take sequencer, continue mode 4: mov (HELDQ),a0 before a take request is kept in that queue
CSITE_BYTES = bytes.fromhex('fca0a0e02362')
HELDQ = 0x6223e0a0                                 # pointer to the queue of take requests kept until the burst ends (8 entries)
GASITE = 0x6029b5e6                                # frame manager allocation: cmp 1,d0; bne; mov 0,a2 (d0 = property 0xF0C1)
GASITE_BYTES = bytes.fromhex('a001c9049a00')
UIVT = 0x60acb0dc                                  # the UI settings model's vtable (its +0 0x607fa129): +8 a UI setting's value
UISET = 0x60827440                                 # the setter the model's +0 calls: a0 the model's +4 object, d0 the setting,
UISET_HEAD = bytes.fromhex('879282faca9c11c9')     # d1 the value; [d2,d3,a2],16
UIBUSY = 0x60769db9                                # that function's flag (0x61fa71e8) := d0; [],0
UIBUSY_HEAD = bytes.fromhex('fc81e871fa61de00')
HPSITE, HPOLD = 0x601df735, bytes.fromhex('f8fe04cef0')   # ap_post's tail: add 4,sp; movm (sp),[d2,d3,a2,a3] (every half-press)
HPBACK = HPSITE + 5
FGET = 0x607f9062                                  # the settings facade's singleton getter: call ..,[],4 -> a0
UISV = 0x607fa129                                  # the model's +0, the value write: movm [d2,d3,a2,a3],(sp); add -44,sp
UISV_HEAD = bytes.fromhex('cff0f8fed4')
UICNTW = UIVT + 24                                 # (a0 the model, d0 the setting, a1 the result), +24 the count of a setting's
                                                   # values (a0, d0; stock 0x607f95dc). Both entered by `calls`; other layers
                                                   # chain these words (CODE_SPACE_MAP), so hr_qc goes on to the word's routine
GACALL = 0x6029b645                                # call 0x6029be82,[d2,d3,a2],20 (d0 ID, d1 group, a0 0x100)
GACALL_HEAD = 'cd3d08e014'
SRSITE = 0x601158cb                                # stabiliser, a High Res frame's sensor position: add SRTAB,a1 (a1 = 6 x the frame)
SRSITE_BYTES = bytes.fromhex('fcd13c9c1a60')
SRTAB = 0x601a9c3c                                 # 8 x (X1, X2, Y), s16
FCSITE = 0x602a1177                                # take sequencer, continue mode 4, after a frame: movhu (FCNT),d0; cmp 8,d0; beq (the burst's end)
FCSITE_BYTES = bytes.fromhex('fcac98da2362a008c80e')
FCNT = 0x6223da98                                  # the burst's frames taken
ISSITE = 0x602a10d0                                # take sequencer, a frame's take is through: movbu (CMODE),d0; cmp 4,d0; bne ISNOW; the stabiliser's
ISSITE_BYTES = bytes.fromhex('fca8bcda2362a004c90a')   # command 58 (its answer sets the sequencer's event 0x400000)
ISNOW = 0x602a10e2                                 # the other continue modes: that event set at once
GBSITE = 0x6029ba72                                # frame manager group query: bne; clr d0; call GRP,[d2,d3],36
GBSITE_BYTES = bytes.fromhex('c91a00dda2021400c024')
GBELSE = 0x6029ba8c
DLSITE = 0x602a485a                                # take parameters: call GETTER,[d2,d3],12 for the start delay (+2000) of
DLSITE_BYTES = bytes.fromhex('dd17a1dbffc00c')      # key 0xF0D2 (High Res), 0xF132 or 0x8C42
ISRS = 0x6028e411                                  # the release's IS stop and start (events 22, 21 to the IS task); frame [d2,a2],28
TKSITE = 0x6029d900                                # StlRdy2's completion callback 0x6029d8e5: movbu (CMODE),d0, then the
TKSITE_BYTES = bytes.fromhex('fca8bcda2362')        # next state by it (25 for 3 / 4)
CLSITE = 0x60942579                                # rcvRecordingDoneIn_active (0x60942536), sequence attributes with 0x4200:
CLSITE_BYTES = bytes.fromhex('fa23cc02dd6741fdfff024')   # mov (716,a3),a0; call CMBREL,[d2,d3,a2,a3],36
CLSKIP = 0x609425e4                                # that handler past its part for those attributes
HCTW = 0x6042d76c                                  # the sequencer's state table: HsContTake's entry function (its record's +4)
HCT = 0x602a0d95                                   # that function: a burst's frame begins; movm [d2,a2],(sp); add -8,sp
HCT_HEAD = bytes.fromhex('cfa0f8fef8')
CMBREL = 0x609166e4                                # releases a combined shot's buffers; a0 = its controller; frame [d2,d3,a2,a3],36
DLY = 0x600313ef                                   # task delay: d0 ms; frame [d2,a2,a3],16
GETTER = 0x6005e971                                # parameter getter: d0 key, d1 index, a0 handle or 0; frame [d2,d3],12
LK = 0x6005d924                                    # parameter lookup (d0 key -> a0 its entry): the PARAMDT override table
LKSITE = 0x6005d92f                                # first, when the override word is set, then the registry: cmp 0,d1;
LKSITE_BYTES = bytes.fromhex('a500c816891d')        # beq LKREG; mov d2,d1; exthu d1 (d1 the override word, d2 key >> 4)
LKREG = 0x6005d947                                 # the lookup in the registry
E17SITE = 0x602a344d                               # take sequencer, events 7 / 17: cmp 17,d0; bne E7; movhu (ABORTW),d0; or 1,d0
E17SITE_BYTES = bytes.fromhex('a011c914fcac3ce32362')
FOSITE = 0x6062fc77                                # FILECLBK's dispatcher (0x6062fc44) after a request is received:
FOSITE_BYTES = bytes.fromhex('580cfce00000ffff')    # mov (12,sp),d0 (its code); and -65536,d0 (the class)
FO_FP = ((0x60633f79, 0x60633f78, 'fccc00bd7060'),   # scan hits into FOSITE / DLSITE that are the operands of
         (0x602a60ec, 0x602a60eb, 'fccc71e70000'))   # `mov 0x6070bd00,d0` / `mov 59249,d0`
E7 = 0x602a3463                                    # cmp 7,d0; bne (other events); movhu (ABORTW),d0; mov (PEND7),a1; or 1,d0; ...
E7KEEP = 0x602a347c                                # event 7 after the abort word is written: cmp 0,a1 (the release kept for the end)
E17SKIP = 0x602a34f1                               # that handler's common end
ABORTW = 0x6223e33c                                # the sequencer's abort word (bit 0: the release let go)
PEND7 = 0x6223e340                                 # the kept release message
NREQ = 0x6223cf78                                  # take proxy: take commands sent for the request so far
GRP = 0x603dbd17
LSITE = 0x60298f32                                 # take proxy: requests queued + in flight `cmp 4,d0` (after add d1,d0)
LSITE_CTX = (0x60298f31, 'e4a004c4048a01')          # add d1,d0; cmp 4,d0; bcs; mov 1,d2
QSITE = 0x602984e3                                 # take proxy init: its request queue (object 0x6223cec8), 4 x 4 B at 0x6223cedc
QSITE_OLD = '2cbb004204fcdddcce2362800481'           # mov 187,d0; mov d0,(4,sp); mov 0x6223cedc,a1; mov 4,d0; mov d0,d1
QSITE_NEW = '807b4204fcdd48cf236285048008'           # mov 123,d0; mov d0,(4,sp); mov 0x6223cf48,a1; mov 4,d1; mov 8,d0
RSITE = 0x6029850f                                 # take proxy init: the second queue (object 0x6223ceec), 25 x 4 B at 0x6223cf04
QUAL_SITES = ((0x60de9c71, '2e6303', '2e0a00'),     # the UI's choice of the quality setting by the drive's UI value (3281):
              (0x60dea8a6, '2c6303', '2c0a00'),     # 36 (High Res) -> `mov 867,dn`, the High Res quality (50M / 25M JPEG
              (0x60de2e94, '2c6303', '2c6203'),     # sizes), else 10 or 866. With the immediates changed High Res uses the
              (0x60e773a3, '2c6303', '2c6203'),     # setting of the other drives (10 / 866)
              (0x60ce4e03, '2e6303', '2e6203'))
RSITE_OLD, RSITE_NEW = '8019', '8011'               # mov 25,d0 -> mov 17,d0: its last 32 B (0x6223cf48..0x6223cf67) hold the request queue
PREQ = 0x6223cf84                                  # take proxy: pointer to its request (+18 u16 frame limit)
CMODE = 0x6223dabc                                 # continue mode (1 sequential, 3 silent high-speed, 4 High Res)
MAGIC = b'EP7X'
BAD = PL.BAD
PLC = (0x601de960, 0x601dea2a)                     # halation h2 `.hlb` tail, dead since h6 (hl_run -> jmp h6_run)
PLC_LIVE = 0x601de880                              # hl_lvl / hl_grain / halo_amber: live code below PLC
PLC_FP = (0x601e1b34,)                             # `cc` byte in the .plb table tail (data, not code)
PLD = (0x601e08d0, 0x601e0b30)                     # halation h2 `.text` (hl_pb .. hl_seg), dead since h6; inside halation's edit
PLD_PIN = (0x601e08c2, '42048680')                 # crash_log's pinned scan hit in hl_box, below PLD: stays as it is
PLE = (0x601e0850, 0x601e08c2)                     # halation h2 `.text` head, below the pin, above grain r2
SECT = 0xa272e420                                  # sections-loaded word: bit n - 1 set once section n is in RAM
PLH = (0x604af3bc, 0x604af6fc)                     # the drive setting's second row table from its fourth row on, which
                                                   # drive_edits leaves without a reader (main program data, 832 B);
                                                   # its second and third rows stay free for two more drive rows
H2_DEAD = ((0x601de954, 0x601dea3a), (0x601e0850, 0x601e0b34), (0x601e3ae4, 0x601e3b33))   # h2 code no longer run
PLD_FP = (0x601e3b54, 0x601e3b58, 0x6005d0c1, 0x603db3cf, 0x608ebdcf)   # dead EVF step-table words; grain_cpu's pinned call bytes; .ple's below
PLE_FP_PIN = (0x608ebdce, 'fab4081ea0')            # `mov (7688,sp),d0`: its d16 and the next byte read as 0xa01e08b4
REGIONS_ALL = dict(REGIONS, **{'.plc': PLC, '.pld': PLD, '.ple': PLE, '.plh': PLH})
HL_REGIONS = ('.pld', '.ple')               # inside halation's edits, h2 code no longer run
STORES = ['mov a0,(8,sp)', 'mov a0,(12,sp)', 'mov a1,(16,sp)', 'mov a0,(940,a2)', 'mov d0,(944,a0)', 'mov d0,(944,a2)', 'mov d0,(136,a2)', 'mov d0,(16380,a0)', 'mov d0,(940,a2)', 'mov d0,(4,sp)', 'mov d0,(8,sp)',
          'mov d0,(896,a2)', 'mov d1,(8,sp)', 'movbu d0,(5535,a0)', 'movhu d0,(18,a0)', 'movm [d2,d3,a2,a3],(sp)']


def u32(b, a):
    return struct.unpack_from('<I', b, a - BASE)[0]


def sub_table():
    return dict(hpsite=hex(HPSITE), hpback=hex(HPBACK), hmagic=hex(struct.unpack('<I', HMAGIC)[0]), hmagic_s=HMAGIC.decode(), buildid=hex(build_id()), minsz=MINSZ,
                pf=PF, sid=SID, plg=PLG, bsize=BSIZE, hk=HK, fofs=FOFS, fmax=FMAX, bofs=BOFS, bmagic=hex(struct.unpack('<I',
                BMAGIC)[0]), bmagic_s=BMAGIC.decode(), binit=hex(BOFS + 4), hsite=hex(HSITE), hback=hex(HSITE + 7),
                jsite=hex(JSITE), jback=hex(JSITE + 5), ksite=hex(KSITE), kback=hex(KSITE + 6), csite=hex(CSITE),
                cmode=hex(CMODE), preq=hex(PREQ), heldq=hex(HELDQ), cback=hex(CSITE + 9), gasite=hex(GASITE), uicntw=hex(UICNTW), uiset=hex(UISET), uibusy=hex(UIBUSY), uisvw=hex(UIVT), uisv=hex(UISV), pq=PQ,
                gacall=hex(GACALL), gaback=hex(GASITE + 6), dlsite=hex(DLSITE), dlback=hex(DLSITE + 7), tksite=hex(TKSITE),
                hct=hex(HCT), clsite=hex(CLSITE), clskip=hex(CLSKIP), clback=hex(CLSITE + 11), cmbrel=hex(CMBREL), tkback=hex(TKSITE + 6), isrs=hex(ISRS), lk=hex(LK),
                lksite=hex(LKSITE), lkreg=hex(LKREG), sect=hex(SECT), fosite=hex(FOSITE), foback=hex(FOSITE + 8),
                e17site=hex(E17SITE), e17skip=hex(E17SKIP), e17back=hex(E17SITE + 10), abortw=hex(ABORTW), e7=hex(E7),
                e7keep=hex(E7KEEP), pend7=hex(PEND7), nreq=hex(NREQ), gbsite=hex(GBSITE), gbback=hex(GBSITE + 10),
                gbelse=hex(GBELSE), grp=hex(GRP), srsite=hex(SRSITE), srback=hex(SRSITE + 6), srtab=hex(SRTAB), fcsite=hex(FCSITE), fcnt=hex(FCNT), fcback=hex(FCSITE + 8), issite=hex(ISSITE), isback=hex(ISSITE + 6), isnow=hex(ISNOW), magic=hex(struct.unpack('<I', MAGIC)[0]), mname=MAGIC.decode())


def rel_refs(im, lo, hi):
    """Sources of d16/d32 call/jmp encodings (any byte offset) whose target is in [lo, hi)."""
    d = np.frombuffer(im, np.uint8).astype(np.int64)
    pc = np.arange(len(d) - 8, dtype=np.int64) + BASE
    out = []
    for op, n in ((0xdd, 4), (0xdc, 4), (0xcd, 2), (0xcc, 2)):
        m = d[:-8] == op
        disp = d[1:-7] | (d[2:-6] << 8) if n == 2 else d[1:-7] | (d[2:-6] << 8) | (d[3:-5] << 16) | (d[4:-4] << 24)
        disp = np.where(disp >= (1 << (8 * n - 1)), disp - (1 << (8 * n)), disp)
        out += [int(x) + BASE for x in np.nonzero(m & (pc + disp >= lo) & (pc + disp < hi))[0]]
    return sorted(out)


def abs_refs(im, lo, hi):
    d = np.frombuffer(im, np.uint8).astype(np.int64)
    w = d[:-3] | (d[1:-2] << 8) | (d[2:-1] << 16) | (d[3:] << 24)
    return sorted(int(i) + BASE for off in (0, 0x40000000) for i in np.nonzero((w >= lo + off) & (w < hi + off))[0])


def check_plc(spec, im):
    """.plc: inside halation's edit, no reference into it from outside it (the .plb data false positive aside), and no
    branch into it from the live halation code below it."""
    lo, hi = PLC
    own = [e for e in spec['edits'] if e['kind'] == '0x100' and not e['addr'].startswith('off:')
           and int(e['addr'], 16) <= lo and hi <= int(e['addr'], 16) + len(e['new']) // 2]
    if len(own) != 1 or own[0].get('source') != 'patches/halation':
        raise SystemExit('.plc: not inside the halation .hlb edit')
    if 'halation_h6' not in spec:
        raise SystemExit('.plc: needs halation h6 (h2 hl_run dead)')
    outside = [r for r in rel_refs(im, lo, hi) if not lo <= r < hi and r not in PLC_FP]
    if outside or abs_refs(im, lo, hi):
        raise SystemExit(f'.plc: referenced from {[hex(r) for r in outside]} / {[hex(r) for r in abs_refs(im, lo, hi)]}')
    for a, op, args in SB3.disasm(im[PLC_LIVE - BASE:lo - BASE], PLC_LIVE, lo):
        if op.startswith(('b', 'jmp', 'call')) and args[:2] == '0x' and lo <= int(args.split(',')[0], 16) < hi:
            raise SystemExit(f'.plc: branch into it from {a:#x}')


def check_base(spec, stock, im):
    """The plugin_loader preconditions (fw_version, ap_custom, ap_post's single call to ap_load, fm_mode, ap_P, the
    Firmware sites), plus the sequencer site and the per-frame step as studied."""
    if 'high_res' in spec:
        raise SystemExit('high_res already applied')
    if 'plugin_loader' in spec:
        raise SystemExit('plugin_loader applied: it takes the same regions and Firmware sites')
    fva, _, apsite, apl = PL.check_base(spec, stock, im)
    if stock[SID_CTX - BASE:SID_CTX - BASE + 3] != bytes.fromhex('2cf602') or \
            im[SID_CTX - BASE:SID_CTX - BASE + 3] != stock[SID_CTX - BASE:SID_CTX - BASE + 3]:
        raise SystemExit('JudgeSeqAtt: no `mov 758,d0` at 0x6093531d')
    if im[SID_SITE - BASE:SID_SITE - BASE + 7] != PL.call_bytes(SID_SITE, SID_GET, 4)[:5] + b'\x00\x04' or \
            im[SID_SITE - BASE:SID_SITE - BASE + 7] != stock[SID_SITE - BASE:SID_SITE - BASE + 7]:
        raise SystemExit('JudgeSeqAtt: 0x60935320 is not a stock `call sid_get,[],4`')
    if im[SID_SITE + 7 - BASE:SID_SITE + 11 - BASE] != SID_AFTER or im[SID_SET - BASE:SID_SET + 4 - BASE] != bytes.fromhex('fae60040'):
        raise SystemExit('JudgeSeqAtt: the ATT_PIXSHIFT branch is not as studied')
    if stock[SID_GET - BASE:SID_GET + 9 - BASE] != bytes.fromhex('1ccd0800e014df0004'):
        raise SystemExit('sid_get is not `exthu d0; call ..; ret [],4`')
    raw = np.frombuffer(im, np.uint8).astype(np.int64)
    pc = np.arange(len(raw) - 8, dtype=np.int64) + BASE
    for op, n in ((0xdd, 4), (0xdc, 4), (0xcd, 2), (0xcc, 2)):
        m = raw[:-8] == op
        disp = raw[1:-7] | (raw[2:-6] << 8) if n == 2 else raw[1:-7] | (raw[2:-6] << 8) | (raw[3:-5] << 16) | (raw[4:-4] << 24)
        disp = np.where(disp >= (1 << (8 * n - 1)), disp - (1 << (8 * n)), disp)
        if len(np.nonzero(m & (pc + disp > SID_SITE) & (pc + disp < SID_SITE + 7))[0]):
            raise SystemExit('a branch into the sid_get call site')
    for e in spec['edits']:
        if e['kind'] == '0x100' and not e['addr'].startswith('off:'):
            a, n = int(e['addr'], 16), len(e['new']) // 2
            for x, k in [(SID_SITE, 7), (HCTW, 4)]:
                if a < x + k and x < a + n:
                    raise SystemExit(f'{x:#x}: already edited by {e.get("source")}')
    check_heap(spec)
    check_plc(spec, im)
    check_pld(spec, stock, im)
    a, b = HSITE_CTX
    if stock[HSITE - BASE:HSITE + 7 - BASE] != HSITE_BYTES or im[HSITE - BASE:HSITE + 7 - BASE] != HSITE_BYTES or \
            im[a - BASE:a + 4 - BASE].hex() != b:
        raise SystemExit(f'{HSITE:#x}: not as studied')
    if rel_refs(im, HSITE + 1, HSITE + 7) or abs_refs(im, HSITE + 1, HSITE + 7):
        raise SystemExit(f'{HSITE:#x}: a branch or reference into the site')
    if stock[JSITE - BASE:JSITE + 5 - BASE] != JSITE_BYTES or im[JSITE - BASE:JSITE + 5 - BASE] != JSITE_BYTES:
        raise SystemExit(f'{JSITE:#x}: not as studied')
    if rel_refs(im, JSITE + 1, JSITE + 5) or abs_refs(im, JSITE + 1, JSITE + 5):
        raise SystemExit(f'{JSITE:#x}: a branch or reference into the site')
    if stock[KSITE - BASE:KSITE + 6 - BASE] != KSITE_BYTES or im[KSITE - BASE:KSITE + 6 - BASE] != KSITE_BYTES:
        raise SystemExit(f'{KSITE:#x}: not as studied')
    if rel_refs(im, KSITE + 1, KSITE + 6) or abs_refs(im, KSITE + 1, KSITE + 6):
        raise SystemExit(f'{KSITE:#x}: a branch or reference into the site')
    if stock[CSITE - BASE:CSITE + 6 - BASE] != CSITE_BYTES or im[CSITE - BASE:CSITE + 6 - BASE] != CSITE_BYTES:
        raise SystemExit(f'{CSITE:#x}: not as studied')
    if rel_refs(im, CSITE + 1, CSITE + 6) or abs_refs(im, CSITE + 1, CSITE + 6):
        raise SystemExit(f'{CSITE:#x}: a branch or reference into the site')
    a, b = LSITE_CTX
    if stock[a - BASE:a - BASE + 7].hex() != b or im[a - BASE:a - BASE + 7].hex() != b:
        raise SystemExit(f'{LSITE:#x}: not as studied')
    for a, b in ((QSITE, QSITE_OLD), (RSITE, RSITE_OLD)) + tuple((a, b) for a, b, _ in QUAL_SITES):
        n = len(b) // 2
        if stock[a - BASE:a - BASE + n].hex() != b or im[a - BASE:a - BASE + n].hex() != b:
            raise SystemExit(f'{a:#x}: not as studied')
    for fp, at, b in FO_FP:
        if im[at - BASE:at - BASE + len(b) // 2].hex() != b:
            raise SystemExit(f'{at:#x}: not the pinned `mov imm,d1`')
    if stock[HCT - BASE:HCT - BASE + 5] != HCT_HEAD or im[HCT - BASE:HCT - BASE + 5] != HCT_HEAD:
        raise SystemExit(f'{HCT:#x}: not as studied')
    for a, b in ((UISET, UISET_HEAD), (UIBUSY, UIBUSY_HEAD), (UISV, UISV_HEAD)):
        if stock[a - BASE:a - BASE + len(b)] != b or im[a - BASE:a - BASE + len(b)] != b:
            raise SystemExit(f'{a:#x}: not as studied')
    cnt = struct.unpack_from('<I', im, UICNTW - BASE)[0]
    if struct.unpack_from('<I', im, UIVT - BASE)[0] != UISV or struct.unpack_from('<I', stock, UICNTW - BASE)[0] != 0x607f95dc or \
            not BASE <= cnt < BASE + len(im) or any(lo <= cnt < hi for lo, hi in REGIONS_ALL.values()):
        raise SystemExit(f'{UICNTW:#x}: the UI model\'s vtable is not as studied')
    for site, bts in ((GASITE, GASITE_BYTES), (GBSITE, GBSITE_BYTES), (SRSITE, SRSITE_BYTES), (FCSITE, FCSITE_BYTES), (ISSITE, ISSITE_BYTES),
                      (LKSITE, LKSITE_BYTES), (DLSITE, DLSITE_BYTES), (TKSITE, TKSITE_BYTES), (E17SITE, E17SITE_BYTES), (FOSITE, FOSITE_BYTES), (CLSITE, CLSITE_BYTES)):
        n = len(bts)
        if stock[site - BASE:site + n - BASE] != bts or im[site - BASE:site + n - BASE] != bts:
            raise SystemExit(f'{site:#x}: not as studied')
        if [r for r in rel_refs(im, site + 1, site + n) if r not in [f for f, _, _ in FO_FP]] or abs_refs(im, site + 1, site + n):
            raise SystemExit(f'{site:#x}: a branch or reference into the site')
    if struct.unpack('<I', E17SITE_BYTES[6:])[0] != ABORTW or E17SITE + 2 + E17SITE_BYTES[3] != E7 or \
            im[E7 - BASE:E7KEEP - BASE].hex() != 'a007c96c' + 'fcac3ce32362' + 'fca140e32362' + 'f8e401' + 'fc833ce32362':
        raise SystemExit('take sequencer event handler: not as studied')
    if LKSITE + 2 + LKSITE_BYTES[3] != LKREG:
        raise SystemExit('parameter getter: not as studied')
    if im[GACALL - BASE:GACALL - BASE + 5].hex() != GACALL_HEAD or GBSITE + GBSITE_BYTES[1] != GBELSE or \
            GBSITE + 3 + struct.unpack('<i', GBSITE_BYTES[4:8])[0] != GRP:
        raise SystemExit('frame manager sites: not as studied')
    return fva, apsite, apl, cnt


def check_heap(spec):
    """P+896..923 is in no other layer's record."""
    lo, hi = P_USED
    for k, v in spec.items():
        if isinstance(v, dict) and isinstance(v.get('heap'), dict):
            for name, off in v['heap'].items():
                if isinstance(off, int) and lo - 4 < off < hi:
                    raise SystemExit(f'heap P+{off} ({k}.{name}) overlaps high_res\'s P+{lo}..{hi - 1}')
    for f in sorted((ROOT / 'patches').glob('*/*.s.in')):
        if f.parent.name == 'high_res':
            continue
        t = f.read_text()
        for off in range(lo, hi):
            if f'({off},' in t:
                raise SystemExit(f'{f.relative_to(ROOT)} uses ({off},..): heap P+{off} may be taken')


def check_pld(spec, stock, im):
    """.pld / .ple / .plf: each inside one halation edit, halation h6 applied (h2's hl_run bypassed), crash_log's pin
    intact between .ple and .pld, and no reference into them except from h2 code that no longer runs, the dead
    step-table words and pinned call bytes."""
    for k in HL_REGIONS:
        lo, hi = REGIONS_ALL[k]
        own = [e for e in spec['edits'] if e['kind'] == '0x100' and not e['addr'].startswith('off:')
               and int(e['addr'], 16) <= lo and hi <= int(e['addr'], 16) + len(e['new']) // 2]
        if len(own) != 1 or own[0].get('source') != 'patches/halation':
            raise SystemExit(f'{k}: not inside a halation edit')
        if not any(p <= lo and hi <= q for p, q in H2_DEAD):
            raise SystemExit(f'{k}: not in h2 code that no longer runs')
    if 'halation_h6' not in spec:
        raise SystemExit('.pld: needs halation h6 (h2 hl_run bypassed)')
    a, b = PLD_PIN
    if im[a - BASE:a - BASE + 4].hex() != b:
        raise SystemExit('.pld: crash_log pin 0x601e08c2 not as pinned')
    a, b = PLE_FP_PIN
    if im[a - BASE:a - BASE + len(b) // 2].hex() != b:
        raise SystemExit(f'{a:#x}: not the pinned `mov (7688,sp),d0`')
    if im[MALLOC - BASE:MALLOC - BASE + len(MALLOC_PIN) // 2].hex() != MALLOC_PIN:
        raise SystemExit('malloc 0x60022782 not as pinned')
    dead = lambda x: any(p <= x < q for p, q in H2_DEAD) or x in PLD_FP
    for k in HL_REGIONS:
        lo, hi = REGIONS_ALL[k]
        bad = [r for r in rel_refs(im, lo, hi) + abs_refs(im, lo, hi) if not dead(r)]
        if bad:
            raise SystemExit(f'{k}: referenced from {[hex(r) for r in bad[:8]]}')


def build_code(apl, cnt):
    syms = dict(PL.SYMS, ep7_ap_load=apl, ep7_sid_get=SID_GET, ep7_fget=FGET, ep7_hpback=HPBACK, ep7_uiset=UISET, ep7_uibusy=UIBUSY, ep7_uisv=UISV, ep7_malloc=MALLOC, ep7_getter=GETTER, ep7_dly=DLY,
                ep7_isrs=ISRS, ep7_tkback=TKSITE + 6, ep7_cmbrel=CMBREL, ep7_clskip=CLSKIP, ep7_clback=CLSITE + 11, ep7_hct=HCT, ep7_dlback=DLSITE + 7,
                ep7_hback=HSITE + 7, ep7_jback=JSITE + 5, ep7_kback=KSITE + 6, ep7_cmode=CMODE, ep7_preq=PREQ,
                ep7_cback=CSITE + 6, ep7_heldq=HELDQ, ep7_gaback=GASITE + 6, ep7_uicnt=cnt, ep7_gacall=GACALL, ep7_gbelse=GBELSE,
                ep7_gbback=GBSITE + 10, ep7_grp=GRP, ep7_lkback=LKSITE + 6, ep7_lkreg=LKREG, ep7_sect=SECT,
                ep7_foback=FOSITE + 8, ep7_e17skip=E17SKIP, ep7_e17back=E17SITE + 10, ep7_abortw=ABORTW, ep7_e7=E7,
                ep7_e7keep=E7KEEP, ep7_pend7=PEND7, ep7_nreq=NREQ, ep7_srtab=SRTAB, ep7_srback=SRSITE + 6, ep7_fcnt=FCNT, ep7_fcback=FCSITE + 8, ep7_isback=ISSITE + 6, ep7_isnow=ISNOW)
    src = SB3.subst((HERE / 'hr.s.in').read_text(), sub_table())
    out, sy, lst = ST.assemble(src, syms, REGIONS_ALL)
    for k, (lo, hi) in REGIONS_ALL.items():
        if lo + len(out[k]) > hi:
            raise SystemExit(f'{k}: {len(out[k])} B does not fit {hi - lo}')
    if sy['hr_ap'] != REGIONS['.pla'][0] or sy['hr_r'] != REGIONS['.plb'][0] or sy['hr_h'] != PLC[0] or \
            sy['hr_gb'] != PLD[0] or sy['hr_apx'] != PLE[0] or sy['hr_lk2'] != PLH[0]:
        raise SystemExit('layout')
    if not PLD[0] <= sy['hr_lk'] < PLD[1]:                 # the lookup is resident: its hook's head has to be in section 1
        raise SystemExit('hr_lk outside .pld')
    ends = {'.pla': sy['hr_path'], '.plb': sy['hr_end'], '.plc': sy['pc_end'], '.pld': sy['pd_end'], '.ple': sy['pe_end'],
            '.plh': sy['pg_end']}
    ins = [x for k, (lo, _) in REGIONS_ALL.items() for x in SB3.disasm(out[k], lo, ends[k])]
    if any(op in BAD for _, op, _ in ins) or any(op.startswith('.') or op == '(bad)' for _, op, _ in ins):
        raise SystemExit('forbidden or undecodable instruction')
    for k in REGIONS_ALL:
        lo = REGIONS_ALL[k][0]
        stop = ends[k]
        if any(out[k][a - lo] == 0xfb for a, _, _ in ins if lo <= a < stop):
            raise SystemExit('fb-prefixed form')
    st = SB3.store_audit(ins)
    absl = [(a, txt) for a, txt, kd, _ in st if kd == 'abs']
    if absl:
        raise SystemExit(f'absolute stores: {absl}')
    ind = sorted({t for _, t, kd, _ in st})
    if ind != sorted(STORES):
        raise SystemExit(f'unexpected stores: {ind}')
    if out['.pla'][sy['hr_path'] - REGIONS['.pla'][0]:][:22] != b'C:\\EP7MOD\\HIGHRES.BIN\0':
        raise SystemExit('path')
    near = {'ep7_ap_load': (0xf0, 24), 'ep7_ap_p': (0x80, 8)}
    seen, far_ap = [], []
    for a, op, args in ins:
        if op == 'call':
            t = int(args.split(',')[0], 16)
            for k, (rg, imm) in near.items():
                if t == syms[k]:
                    rk = next(r for r, (lo, hi) in REGIONS_ALL.items() if lo <= a < hi)
                    reg, lo = out[rk], REGIONS_ALL[rk][0]
                    if rk == '.pld':
                        if k != 'ep7_ap_p' or reg[a - lo:a - lo + 7] != bytes([0xdd]) + struct.pack('<i', t - a) + bytes([rg, imm]):
                            raise SystemExit(f'.pld call {k} at {a:#x}')
                        far_ap.append(a)
                        continue
                    if reg[a - lo:a - lo + 5] != bytes([0xcd]) + struct.pack('<h', t - a) + bytes([rg, imm]):
                        raise SystemExit(f'CALL16 {k} at {a:#x}')
                    seen.append(k)
    if sorted(seen) != ['ep7_ap_load'] + ['ep7_ap_p'] * 3 or far_ap:
        raise SystemExit(f'near calls {seen}, .pld ap_P calls {far_ap}')
    inside = lambda t: any(lo <= t < hi for lo, hi in REGIONS_ALL.values())
    tails = [(a, args) for a, op, args in ins if op == 'jmp' and not inside(int(args, 16))]
    if sorted(int(t, 16) for _, t in tails) != sorted([SID_GET, DLSITE + 7, DLSITE + 7, TKSITE + 6, HSITE + 7, JSITE + 5, KSITE + 6, CSITE + 6, GASITE + 6, cnt, cnt, UISV, GACALL, GBELSE, GBSITE + 10,
                                                       LKSITE + 6, LKREG, LKREG, LKREG,
                                                       E17SKIP, E17SITE + 10, E7, E7KEEP, FOSITE + 8, CLSKIP, CLSITE + 11, HCT, SRSITE + 6, FCSITE + 8, FCSITE + 8, FCSITE + 8, ISSITE + 6, ISNOW, HPBACK]):
        raise SystemExit(f'tail jumps {tails}')
    far = sorted(int(args.split(',')[0], 16) for _, op, args in ins if op == 'call' and not inside(int(args.split(',')[0], 16))
                 and int(args.split(',')[0], 16) not in (apl, ST.AP_P))
    if far.count(MALLOC) != 1:
        raise SystemExit(f'far calls {[hex(x) for x in far]}')
    return out, sy, lst, ins


def jmp_nop(at, target):
    return bytes([0xdc]) + struct.pack('<i', target - at) + b'\xcb'


def put(spec, stock, addr, old, new, why):
    """Into the edit that covers addr, else a new edit (as patches/plugin_loader put())."""
    im = ST.img_of(spec, stock)
    if im[addr - BASE:addr - BASE + len(old)] != old:
        raise SystemExit(f'{addr:#x}: {im[addr - BASE:addr - BASE + len(old)].hex()} != {old.hex()} ({why})')
    for e in spec['edits']:
        if e['kind'] == '0x100' and not e['addr'].startswith('off:'):
            a, n = int(e['addr'], 16), len(e['new']) // 2
            if a <= addr and addr + len(new) <= a + n:
                b = bytearray.fromhex(e['new']); b[addr - a:addr - a + len(new)] = new; e['new'] = b.hex()
                e['why'] += f' [high_res: {why}]'
                return
            if a < addr + len(new) and addr < a + n:
                raise SystemExit(f'{addr:#x}: straddles edit {e["addr"]}')
    spec['edits'].append(dict(kind='0x100', addr=hex(addr), expect=stock[addr - BASE:addr - BASE + len(new)].hex(),
                              new=new.hex(), why=f'high_res: {why}', source=SRC))


DRV = ((0x604cc98c, 1, 0x604aeebc, 0x604ad224, 17), (0x604cc9a0, 0, 0x604af2fc, 0x604ad268, 16))   # the drive setting
                                                   # (id 3281): descriptor {u16 id, u16 variant, rows, values, u16 bytes,
                                                   # u16 row bytes, ..}, variant, its rows (64 B each), values (u32), n
DRV_ROW = (1, 2, 1, 0, 12, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0)  # the High Res row: value 31's (silent sequential H) with 87 = 12
DRV_RULES, DRV_NRULES = 0x604400e4, 57             # the drive's rules (rule record 72): {conditions, n, map, 19} each
DRV_LISTS = ((0x611671b4, 2069, 5527), (0x61175b80, 2069, 5527), (0x611672b0, 2016, 5534), (0x61175c7c, 2016, 5534))
                                                   # the Super Control Panel's drive lists of {value, bitmap << 16 | 3,
                                                   # condition} (12 B; white, then green = selected): the empty bitmap
                                                   # they give value 36, and the bitmap it shows instead: a T / W
                                                   # zoom icon of the set 5527-5553 (zoom, +/-, FNo, SS, ISO, arrows),
                                                   # which nothing in the main program refers to
DRV_ICONS = ((5527, (50, 38), (9, 6, 32, 26, 3, 6, 4, 2), None),   # those bitmaps: id, size, the icon's frame x, y, w, h,
             (5534, (64, 48), (10, 7, 43, 34, 4, 9, 6, 2), 2015))  # line width, cell w, h, gap; the bitmap whose rows
                                                   # give the green fill (None: white, index 4)


def drive_icon(size, geo, fill):
    """The High Res list icon as palette indices (h x w): a frame around 3 x 3 cells, filled with `fill` (an index, or
    one index per row), every filled pixel's 8 neighbours black (16), the rest transparent (0)."""
    (w, h), (fx, fy, fw, fh, t, cw, ch, g) = size, geo
    m = np.zeros((h, w), bool)
    m[fy:fy + fh, fx:fx + fw] = True
    m[fy + t:fy + fh - t, fx + t:fx + fw - t] = False
    for r in range(3):
        for c in range(3):
            y, x = fy + t + g + r * (ch + g), fx + t + g + c * (cw + g)
            m[y:y + ch, x:x + cw] = True
    if m[0].any() or m[-1].any() or m[:, 0].any() or m[:, -1].any():
        raise SystemExit('drive icon: no room for the outline')
    near = np.zeros_like(m)
    for dy in (-1, 0, 1):
        for dx in (-1, 0, 1):
            near |= np.roll(np.roll(m, dy, 0), dx, 1)
    a = np.zeros((h, w), np.uint8)
    a[near] = 16
    for y in range(h):
        a[y, m[y]] = fill if np.isscalar(fill) else fill[y]
    return a


def drive_icon_edits(spec, stock):
    """The two bitmaps of DRV_ICONS (T / W zoom icons, which the main program has no reference to)
    redrawn in place as the High Res icon: the new stream over the stock one (zero-padded to its length), the
    descriptor's encoded size, and its last word 0 as the stock drive icons have it. The green one's fill is, row by
    row, the most frequent fill index of a stock selected icon's row. Returns kind-0x101 edits."""
    sys.path.insert(0, str(ROOT / 'tools'))
    sys.path.insert(0, str(ROOT / 'patches/aspect'))
    import osd_extract as X, osd_icons as OI
    o = X.OSD(X.COMPONENT, X.MAIN)
    out = []
    for i, size, geo, like in DRV_ICONS:
        pat, hits, k = struct.pack('<I', i << 16 | 3), [], -1
        while (k := stock.find(pat, k + 1)) >= 0:
            hits.append(BASE + k)
        if hits:
            raise SystemExit(f'bitmap {i}: used at {[hex(x) for x in hits]}')
        r = o.descriptor(i)
        if r['kind'] != 'rle' or r['fmt'] != 14 or r['field6'] != 8 or (r['width'], r['height']) != size:
            raise SystemExit(f'bitmap {i}: {r}')
        fill = 4
        if like is not None:
            rows = []
            for row in OI.bitmap(o, like):
                v = row[~np.isin(row, (0, 16, 17, 18))]
                rows.append(int(np.bincount(v).argmax()) if len(v) else 0)
            nz = [y for y, v in enumerate(rows) if v]
            fill = [rows[min(max(y, nz[0]), nz[-1])] for y in range(len(rows))]
        a = drive_icon(size, geo, fill)
        st = OI.encode(a.tobytes(), size[0], size[1])
        if X.decode_rle(st, size[0], size[1])[0] != a.tobytes() or len(st) > r['encoded_bytes']:
            raise SystemExit(f'bitmap {i}: stream of {len(st)} B')
        cap, po, dp = r['encoded_bytes'], r['payload_offset'], r['descriptor_offset']
        new = [(po, o.data[po:po + cap], st + bytes(cap - len(st)),
                f'bitmap {i} ({size[0]}x{size[1]}, a T / W zoom icon) -> the High Res icon, in place, {len(st)}/{cap} B'),
               (dp + 12, o.data[dp + 12:dp + 16], struct.pack('<I', len(st)), f'bitmap {i} descriptor encoded size {cap} -> {len(st)}')]
        if r['extra']:
            new.append((dp + 20, o.data[dp + 20:dp + 24], bytes(4), f'bitmap {i} descriptor last word {r["extra"]} -> 0 (as the stock drive icons)'))
        for at, old, nb, why in new:
            for e in spec['edits']:
                if e['kind'] == '0x101' and int(e['addr'][4:], 16) < at + len(nb) and at < int(e['addr'][4:], 16) + len(e['new']) // 2:
                    raise SystemExit(f'bitmap {i}: edit {e["addr"]} is in the way')
            out.append(dict(kind='0x101', addr=f'off:{at:#x}', expect=old.hex(), new=nb.hex(), source=SRC, why=f'high_res: {why}'))
    return out


def charge_symbol_edits():
    """String 2441 (the High Res page's Charge Time row) in the 34 language tables starts with the symbol @A011@,
    the playback button's on this body; its digits become those of @A00B@, the flash. Returns kind-0x101 edits."""
    sys.path.insert(0, str(ROOT / 'tools'))
    import osd_extract as X
    o = X.OSD(X.COMPONENT, X.MAIN)
    old, new, out = '11'.encode('utf-16le'), '0B'.encode('utf-16le'), []
    for res in o.string_resources():
        base, blob, p0, _ = o._solve_string_base(res)
        q = struct.unpack_from('<I', blob, p0 - base + 4 * 2441)[0] - base
        if blob[q:q + 12] != '@A011@'.encode('utf-16le'):
            raise SystemExit(f'string 2441, language {res}: not as studied')
        at = o.resources[res]['offset'] + q + 6
        out.append(dict(kind='0x101', addr=f'off:{at:#x}', expect=old.hex(), new=new.hex(), source=SRC,
                        why=f'high_res: string 2441 (Charge Time), language {res}: symbol @A011@ -> @A00B@ (the flash)'))
    if len(out) != 34:
        raise SystemExit(f'string 2441: {len(out)} language tables')
    return out


def drive_edits(stock):
    """Drive value 36 (High Res) added to the drive setting. Rows: the second table (variant 0) is the first without
    its first row, so its descriptor reads the first table from row 1 on and the first table grows into the second's
    place: DRV_ROW, value 36, follows the row of value 35 as the last row (the drive list shows the rows in table
    order; a search compares every row but the last and returns the last when none matches, which finds DRV_ROW,
    the only row with that sub-setting 87); both descriptors count one row more. DRV_ROW is the row of value 31 (silent sequential H,
    the drive the High Res burst runs in) with sub-setting 87 (the self-timer's seconds, unused with the timer off)
    at 12, which no other row has; the stored High Res property (758) stays 0 (with 1 the stock record layer runs
    its own High Res pass). Rules: in each of the drive rules' maps the entry of value 38, which has no row,
    becomes value 36's: 36 where 25 maps to itself (rules 55 / 56, stills), else what 31 maps to. Lists: value 36's
    entry in the Super Control Panel's four drive lists shows a zoom icon's bitmap (drive_icon_edits redraws it).
    Returns [(address, old, new, why)]."""
    def u32(a):
        return struct.unpack_from('<I', stock, a - BASE)[0]
    (d1, _, r1, v1, n1), (d0, _, r0, v0, n0) = DRV
    row = struct.pack('<16I', *DRV_ROW)
    if n0 != n1 - 1 or r0 != r1 + 64 * n1 or v0 != v1 + 4 * n1 or stock[r1 + 64 - BASE:r0 - BASE] != stock[r0 - BASE:r0 + 64 * n0 - BASE] or \
            stock[v1 + 4 - BASE:v0 - BASE] != stock[v0 - BASE:v0 + 4 * n0 - BASE] or u32(v1 + 4 * (n1 - 1)) != 35 or \
            any(stock[r1 + 64 * i - BASE:r1 + 64 * i - BASE + 64] == row for i in range(n1)) or PLH != (r0 + 192, r0 + 64 * n0):
        raise SystemExit('drive tables: not as studied')
    for d, var, r, v, n in DRV:
        if stock[d - BASE:d - BASE + 16] != struct.pack('<HHIIHH', 3281, var, r, v, 64 * n, 64):
            raise SystemExit(f'drive descriptor {d:#x}: not as studied')
    out = [(r0, stock[r0 - BASE:r0 - BASE + 64], row, f'drive rows {r0:#x}: the High Res row (value 31\'s with sub-setting 87 = 12), last'),
           (v0, struct.pack('<I', u32(v0)), struct.pack('<I', 36), f'drive values {v0:#x}: 36'),
           (d1 + 12, struct.pack('<H', 64 * n1), struct.pack('<H', 64 * (n1 + 1)), f'drive descriptor {d1:#x} (variant 1): {n1} rows -> {n1 + 1}'),
           (d0 + 4, struct.pack('<IIH', r0, v0, 64 * n0), struct.pack('<IIH', r1 + 64, v1 + 4, 64 * (n0 + 1)),
            f'drive descriptor {d0:#x} (variant 0): the first table from its row 1 on, {n0} rows -> {n0 + 1}')]
    maps = {}
    for i in range(DRV_NRULES):
        m, nm = u32(DRV_RULES + 16 * i + 8), u32(DRV_RULES + 16 * i + 12)
        if nm != 19:
            raise SystemExit(f'drive rule {i}: map of {nm} entries')
        maps.setdefault(m, []).append(i)
    for m, rules in sorted(maps.items()):
        ent = {struct.unpack_from('<H', stock, m + 4 * k - BASE)[0]: (k, struct.unpack_from('<h', stock, m + 4 * k + 2 - BASE)[0]) for k in range(19)}
        if len(ent) != 19 or not {25, 31, 38} <= set(ent) or 36 in ent:
            raise SystemExit(f'drive rule map {m:#x}: values {sorted(ent)}')
        a, rn = m + 4 * ent[38][0], 36 if ent[25][1] == 25 else ent[31][1]
        out.append((a, struct.pack('<Hh', 38, ent[38][1]), struct.pack('<Hh', 36, rn),
                    f'drive rule map {m:#x} (rules {", ".join(map(str, rules))}): the entry of 38 becomes 36 -> {rn}'))
    for lst, old, new in DRV_LISTS:
        ks = [k for k in range(21) if u32(lst + 12 * k) == 36]
        if len(ks) != 1 or u32(lst + 12 * ks[0] + 4) != old << 16 | 3 or u32(lst) != 38:
            raise SystemExit(f'drive list {lst:#x}: not as studied')
        a = lst + 12 * ks[0] + 4
        out.append((a, stock[a - BASE:a - BASE + 4], struct.pack('<I', new << 16 | 3),
                    f'drive list {lst:#x}: value 36 shows bitmap {new} (was the empty bitmap {old})'))
    return out


ROWS = 0x61150ab4                                  # Shooting Menu 1's row record {u16 key 0, u16 count, list}: 5 ids at ROWS_LIST
ROWS_LIST = 0x61150a30                             # (a tab page draws 7 rows; Shooting Menu 2 has 7)
ROWS_STOCK = (10003, 111, 34, 1, 1038)
ROW_HR = 775                                       # High Res Shot: label, value list and its page (2CNL 115) are stock
ROW_LINKS = (0x6114768c + 5 * 24, 0x6114771c + 5 * 24)   # Shooting Menu 1's (2CNL 62) Right / OK transitions, 24 B each
ROW_LINK_OLD = (1, 5010, 0, 14, 78, 0)             # {1, row id, 0, screen group, key, 0} of a row this body does not list
ROW_LINK = (1, ROW_HR, 0, 14, 85, 0)               # Shooting Menu 2's (2CNL 63) transition of 775: its page
ROW_TEXTS = ((0x6117a0cc + 7 * 12, 2619, 2438), (0x6117a360 + 7 * 12, 2562, 2439))   # Shooting Menu 1's page:
                                                   # the label and the help of row 5010 ({id, string << 16 | 4, list}),
                                                   # their strings, and High Res Shot's


def menu_edits(stock, rows):
    """Shooting Menu 1 gets the row of setting 775 (High Res Shot: Off or a start delay; 775 = 0 / 1, the delay in
    759): the row record's count 5 -> 6 and its list -> `rows` (pd_rows: the stock ids and 775), and in both of the
    menu's transition lists the entry of row 5010, which the E-P7 does not list, becomes the transition of 775 to
    its page, as Shooting Menu 2's lists have it; the page's label and help entries of row 5010 become those of 775
    with High Res Shot's strings. The item-info record and that page are in the stock image. Returns [(address,
    old, new, why)]."""
    old = struct.pack('<HHI', 0, len(ROWS_STOCK), ROWS_LIST)
    if stock[ROWS - BASE:ROWS - BASE + 8] != old or \
            struct.unpack_from('<5H', stock, ROWS_LIST - BASE) != ROWS_STOCK:
        raise SystemExit('Shooting Menu 1 rows: not as studied')
    out = [(ROWS, old, struct.pack('<HHI', 0, len(ROWS_STOCK) + 1, rows),
            f'Shooting Menu 1 row record {ROWS:#x}: 5 rows -> 6, list -> pd_rows {rows:#x} (the stock rows and 775, High Res Shot)')]
    for a in ROW_LINKS:
        o = struct.pack('<6I', *ROW_LINK_OLD)
        if stock[a - BASE:a - BASE + 24] != o:
            raise SystemExit(f'Shooting Menu 1 transition {a:#x}: not as studied')
        out.append((a, o, struct.pack('<6I', *ROW_LINK),
                    f'Shooting Menu 1 transition {a:#x}: row 5010 -> (14, 78) becomes row 775 -> (14, 85), the High Res Shot page'))
    for a, old_s, new_s in ROW_TEXTS:
        o = struct.pack('<II', ROW_LINK_OLD[1], old_s << 16 | 4)
        if stock[a - BASE:a - BASE + 8] != o:
            raise SystemExit(f'Shooting Menu 1 text {a:#x}: not as studied')
        out.append((a, o, struct.pack('<II', ROW_HR, new_s << 16 | 4),
                    f'Shooting Menu 1 page text {a:#x}: row 5010 string {old_s} becomes row 775 string {new_s}'))
    return out


def apply(spec, version='0.36.1-hr'):
    stock = STOCK.read_bytes()
    spec = copy.deepcopy(spec)
    im = ST.img_of(spec, stock)
    fva, apsite, apl, cnt = check_base(spec, stock, im)
    PL.check_free(spec, stock, im)
    out, sy, lst, ins = build_code(apl, cnt)
    for k, (lo, hi) in REGIONS.items():
        spec['edits'].append(dict(kind='0x100', addr=hex(lo), expect=stock[lo - BASE:lo - BASE + len(out[k])].hex(),
                                  new=out[k].hex(), source=SRC,
                                  why=f'high_res {version} {k} ({len(out[k])} B, section 1 dead EVF gamma table)'))
    if apsite + 5 != HPSITE:
        raise SystemExit(f'ap_post: the tail {HPSITE:#x} is not right after the ap_load call {apsite:#x}')
    for a, op, args in SB3.disasm(im[0x601df03c - BASE:0x601dfc2c - BASE], 0x601df03c, 0x601dfc2c):
        t = args.split(',')[0] if args else ''
        if t.startswith('0x') and HPSITE < int(t, 16) < HPBACK:
            raise SystemExit(f'{a:#x} branches into the half-press site ({op} {args})')
    put(spec, stock, HPSITE, HPOLD, b'\xdc' + struct.pack('<i', sy['hr_hp'] - HPSITE),
        f'ap_post tail {HPSITE:#x} (every half-press) -> jmp hr_hp (hr_sync: RAW alone in the armed High Res drive, the kept quality back outside it)')
    put(spec, stock, apsite, PL.call16_bytes(apsite, apl, PL.AP_FRAME), PL.call16_bytes(apsite, sy['hr_ap'], PL.AP_FRAME),
        f'ap_post call ap_load {apsite:#x} -> hr_ap (ap_load, then the HIGHRES.BIN check; once per power-on)')
    put(spec, stock, SID_SITE, PL.call_bytes(SID_SITE, SID_GET, 4)[:5] + b'\x00\x04',
        PL.call_bytes(SID_SITE, sy['hr_sid'], 4)[:5] + b'\x00\x04',
        f'JudgeSeqAtt sid {SID} read {SID_SITE:#x} sid_get -> hr_sid (1 when armed, else sid_get)')
    put(spec, stock, HCTW, struct.pack('<I', HCT), struct.pack('<I', sy['hr_hct']),
        f'sequencer state table word {HCTW:#x}: HsContTake entry {HCT:#x} -> hr_hct (the blob hook in the High Res drive, then the entry)')
    lo = PLC[0]
    put(spec, stock, lo, im[lo - BASE:lo - BASE + len(out['.plc'])], out['.plc'],
        f'.plc {lo:#x} ({len(out[".plc"])} B, dead halation h2 hl_run tail): hr_h, hr_j, hr_blob')
    for k, what in (('.pld', 'h2 .text, unused since h6): hr_gb, hr_e17, hr_lk, the menu rows'),
                    ('.ple', 'h2 .text head, unused since h6): hr_apx, hr_ga')):
        lo = REGIONS_ALL[k][0]
        put(spec, stock, lo, im[lo - BASE:lo - BASE + len(out[k])], out[k], f'{k} {lo:#x} ({len(out[k])} B, halation {what}')
    put(spec, stock, HSITE, HSITE_BYTES, jmp_nop(HSITE, sy['hr_h']) + b'\xcb',
        f'record layer {HSITE:#x} `mov d3,a0; clr d0; movbu d0,(5535,a0)` -> jmp hr_h (the blob hook with the IMGPRO parameters)')
    put(spec, stock, JSITE, JSITE_BYTES, jmp_nop(JSITE, sy['hr_j'])[:5],
        f'record layer job set-up {JSITE:#x} `clr d0; mov d0,(136,a2)` -> jmp hr_j (the blob hook with d1 = 0)')
    put(spec, stock, KSITE, KSITE_BYTES, jmp_nop(KSITE, sy['hr_r']),
        f'record set-up {KSITE:#x} `mov (8,sp),a3; add 24053,a3` -> jmp hr_r (the blob hook with d1 = 1)')
    put(spec, stock, CSITE, CSITE_BYTES, jmp_nop(CSITE, sy['hr_c']),
        f'take sequencer {CSITE:#x} (continue mode 4, a take request is kept) -> jmp hr_c (the take proxy stops after 8 frames)')
    put(spec, stock, UIVT, struct.pack('<I', UISV), struct.pack('<I', sy['hr_sv']),
        f'UI settings model vtable word {UIVT:#x}: value write {UISV:#x} -> hr_sv (after a write of the drive: hr_sync)')
    put(spec, stock, UICNTW, struct.pack('<I', cnt), struct.pack('<I', sy['hr_qc']),
        f'UI settings model vtable word {UICNTW:#x}: count of values {cnt:#x} -> hr_qc (quality in the High Res drive: 1, RAW alone; else {cnt:#x})')
    put(spec, stock, GASITE, GASITE_BYTES, jmp_nop(GASITE, sy['hr_ga']),
        f'frame manager {GASITE:#x} High Res test -> jmp hr_ga (property 0xF0C1: allocation from group 0x4f00)')
    put(spec, stock, DLSITE, DLSITE_BYTES, jmp_nop(DLSITE, sy['hr_dl']) + b'\xcb',
        f'take parameters {DLSITE:#x}: the start delay\'s read -> jmp hr_dl (0 for the High Res Shot delay, which hr_tk waits out)')
    put(spec, stock, TKSITE, TKSITE_BYTES, jmp_nop(TKSITE, sy['hr_tk']),
        f'StlRdy2 completion {TKSITE:#x} -> jmp hr_tk (a High Res burst: the High Res Shot delay, then the IS stop and start, before the first take)')
    put(spec, stock, CLSITE, CLSITE_BYTES, jmp_nop(CLSITE, sy['hr_cl']) + b'\xcb' * 5,
        f'recording done {CLSITE:#x}: the controller\'s load and call {CMBREL:#x} -> jmp hr_cl (without a controller the handler goes on as for a sequence without those attributes)')
    put(spec, stock, LKSITE, LKSITE_BYTES, jmp_nop(LKSITE, sy['hr_lk']),
        f'parameter lookup {LKSITE:#x} -> jmp hr_lk (the PARAMDT override of key 0xF0C1 only while High Res Shot is on and the drive is the High Res row)')
    put(spec, stock, FOSITE, FOSITE_BYTES, jmp_nop(FOSITE, sy['hr_fo']) + b'\xcb' * 2,
        f'FILECLBK {FOSITE:#x} -> jmp hr_fo (the blob\'s hook, call \'FOPN\', then the two instructions)')
    put(spec, stock, E17SITE, E17SITE_BYTES, jmp_nop(E17SITE, sy['hr_e17']) + b'\xcb' * 4,
        f'take sequencer {E17SITE:#x} events 7 / 17 -> jmp hr_e17 (no abort bit in continue mode 4 once 8 take commands are out)')
    put(spec, stock, SRSITE, SRSITE_BYTES, jmp_nop(SRSITE, sy['hr_sr']),
        f'stabiliser {SRSITE:#x} High Res frame position -> jmp hr_sr (the table\'s row, or no shift in the mode ND)')
    put(spec, stock, FCSITE, FCSITE_BYTES[:6], jmp_nop(FCSITE, sy['hr_fc']),
        f'take sequencer {FCSITE:#x}, the frame count that ends a High Res burst -> jmp hr_fc (8, or the mode\'s 2 / 4)')
    put(spec, stock, ISSITE, ISSITE_BYTES[:6], jmp_nop(ISSITE, sy['hr_is']),
        f'take sequencer {ISSITE:#x}, the stabiliser command after a High Res frame -> jmp hr_is (left out in the mode ND)')
    put(spec, stock, GBSITE, GBSITE_BYTES, jmp_nop(GBSITE, sy['hr_gb']) + b'\xcb' * 4,
        f'frame manager {GBSITE:#x} High Res group query -> jmp hr_gb (property 0xF0C1: group 0x4f00)')
    put(spec, stock, LSITE, bytes.fromhex('a004'), bytes.fromhex('a008'),
        f'take proxy {LSITE:#x} `cmp 4,d0` -> `cmp 8,d0` (up to 8 take requests queued or in flight)')
    put(spec, stock, QSITE, bytes.fromhex(QSITE_OLD), bytes.fromhex(QSITE_NEW),
        f'take proxy init {QSITE:#x}: request queue 8 x 4 B at 0x6223cf48 (was 4 x 4 B at 0x6223cedc)')
    put(spec, stock, RSITE, bytes.fromhex(RSITE_OLD), bytes.fromhex(RSITE_NEW),
        f'take proxy init {RSITE:#x}: second queue 17 entries (was 25); its tail holds the request queue')
    for a, old, new in QUAL_SITES:
        put(spec, stock, a, bytes.fromhex(old), bytes.fromhex(new),
            f'quality UI {a:#x}: in the High Res drive the quality setting of the other drives (not 867, the High Res sizes)')
    lo = REGIONS_ALL['.pld'][0]
    if out['.pld'][sy['pd_rows'] - lo:sy['pd_rend'] - lo] != struct.pack('<6H', *ROWS_STOCK, ROW_HR):
        raise SystemExit('pd_rows')
    for addr, o, n, why in menu_edits(stock, sy['pd_rows']) + drive_edits(stock):
        put(spec, stock, addr, o, n, why)
    lo = PLH[0]
    put(spec, stock, lo, im[lo - BASE:lo - BASE + len(out['.plh'])], out['.plh'],
        f'.plh {lo:#x} ({len(out[".plh"])} B, the drive setting\'s second row table, read by nothing once its descriptor points '
        f'into the first; section 2): hr_lk2, hr_fo, hr_c, hr_dl, hr_tk, hr_hct, hr_cl')
    spec['edits'] += drive_icon_edits(spec, stock)
    spec['edits'] += charge_symbol_edits()
    spec['high_res'] = dict(
        built_by=SRC, version=version, card='EP7MOD/HIGHRES.BIN (hr_chk: magic, build ID, size, CRC-32; the blob from file byte 20)', build_id=hex(build_id()), sid=SID,
        regions={k: [hex(lo), hex(hi), len(out[k])] for k, (lo, hi) in REGIONS_ALL.items()},
        heap=dict(armed=PF, block=PLG, quality=PQ),
        sites=dict(ap=hex(apsite), sid=hex(SID_SITE), hctw=hex(HCTW),
                   hsite=hex(HSITE), jsite=hex(JSITE), ksite=hex(KSITE), csite=hex(CSITE), srsite=hex(SRSITE), fcsite=hex(FCSITE), issite=hex(ISSITE), lksite=hex(LKSITE), fosite=hex(FOSITE), e17site=hex(E17SITE), gasite=hex(GASITE), uicntw=hex(UICNTW), gbsite=hex(GBSITE), lsite=hex(LSITE), qsite=hex(QSITE), rsite=hex(RSITE)),
        targets=dict(ap_load=hex(apl), sid_get=hex(SID_GET), hct=hex(HCT), uicnt=hex(cnt)),
        symbols={k: hex(v) for k, v in sy.items() if k.startswith(('hr_', 'pc_', 'pd_', 'a_', 's_', 't_', 'f_', 'm_', 'r_', 'e_', 'q_', 'd_', 'l_', 'pe_', 'pf_'))})
    return spec


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('spec', type=Path)
    ap.add_argument('--out', type=Path, required=True)
    ap.add_argument('--version', default='0.36.1-hr')
    ap.add_argument('--listing', type=Path)
    a = ap.parse_args()
    spec = apply(json.loads(a.spec.read_text()), a.version)
    a.out.parent.mkdir(parents=True, exist_ok=True)
    a.out.write_text(json.dumps(spec, indent=1))
    if a.listing:
        stock = STOCK.read_bytes()
        s = spec['high_res']
        a.listing.write_text(build_code(int(s['targets']['ap_load'], 16), int(s['targets']['uicnt'], 16))[2])
    print(json.dumps({k: v for k, v in spec['high_res'].items() if k != 'symbols'}))
