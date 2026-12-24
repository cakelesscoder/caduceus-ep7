# High Res Shot on the E-P7

An 80 MP raw file (10400 x 7792) from one press: the body runs its stock 8-frame pixel-shift burst and merges the
frames in the camera. A second mode, ND, averages a burst of 2, 4 or 8 unshifted frames into one 20 MP raw file
(see ND). E-P7 firmware 1.1. Code: `patches/high_res/` (`hr.s.in` the firmware layer, `blob.s` the
merge; `blob.py`, `build.py`, `verify.py` build and check them).

**[V]** = seen on the camera or read in the image, **[I]** = inference. Addresses are CPU addresses.

Contents: Findings · Use · Limits · Times · Architecture · Loading and the blob contract · A shot, step by step ·
The merge · Display · Memory the layer uses, and what is free · Rules for code on this body · Build, check, change ·
ND · What does not work · Sites · Firmware facts.

## Findings

1. **The E-P7 has the capture half of High Res and lacks the record half.** Present, as on the E-M5 III: the High
   Res flag (sid 758), `ATT_PIXSHIFT` with all its attribute tests, the 8-frame sequence, the stabiliser's
   super-resolution drive with the same 8-position table, and the image processor's job flag. Missing: the record
   layer that recognises an 8-frame capture, the 80 MP raw size, and the code that has the image processor combine
   the frames. Nothing in the E-P7 ever sets the flag.
2. **Switching the capture half on takes little.** The flag read answered with 1, the High Res property and its
   frame group, a take queue of 8 instead of 4, and the release kept until the eighth frame: the stock code then
   shifts the sensor and takes the eight frames by itself.
3. **The combine is done on the CPUs, with our own code.** Porting the E-M5 III's record layer was sized at 10 to
   12 KB of code with unknown structure layouts, and its image-processor program is not in the E-P7; the layer ships
   neither. The merge instead places every sample where it was taken on a doubled grid.
4. **The sensor's eight positions make an exact 2 x mosaic.** Four frames sit on whole pixels, four half a pixel off
   in both directions; each set has all four Bayer colours at every place. Green needs no interpolation at all; red
   and blue need the mean of four neighbours. The 80 MP file is sharp and has the single frames' colours.
5. **The body has three CPUs and they can be used.** A stock call request runs a function in a task of another CPU.
   Sharing the merge's strips between the three brought it from 16.4 s to 6.4 s; the CPUs slow each other down on
   memory, so a finer split gains nothing more. Each CPU's data cache is about 4 KB, a multiply costs about 13
   instructions: tables beat multiplies, and work buffers have to be private to a CPU.
6. **The application cannot end a High Res sequence on this body.** Its "recording done" handler calls a release
   through a null controller (a crash), and its end-of-sequence logic waits for a combine that does not exist, so
   the menus stay shut unless a review runs. The layer takes the High Res attribute off the sequence when the 8th
   frame begins; the application then ends it as a normal burst.
7. **Pixel shift needs constant light, and no simple correction replaces it.** A gain a frame evens out light that
   changes as a whole. A correction by brightness level made edges worse, because the frames differ by place, not
   by level. The frames of one burst beside a monitor showed why (see Limits).
8. **The camera's display can be drawn on from the layer** with the stock rectangle and block-copy calls; redrawing
   a text is invisible only when every pixel is written once in its final colour.

## Use

1. Build with the high_res layer, flash, and copy `HIGHRES.BIN` to `EP7MOD/` on the card. A release that includes
   the layer carries the built file as `releases/<version>/card/EP7MOD/HIGHRES.BIN` (with its hash in the release's
   `SHA256SUMS`); `caduceus.py` then writes it to `EP7MOD/` of its output and copies it to the card.
2. Shooting Menu 1 → High Res Shot → On; optional start delay (Charge Time row).
   Right after flashing the drive list may not offer the High Res row yet: it appears once this menu item has
   been opened, and stays [V].
3. Drive: the High Res row. Quality is RAW: the quality item offers nothing else in this drive, and a quality chosen
   in another drive is changed to RAW when the drive becomes High Res and comes back when the drive becomes another
   (not across a power-off in the High Res drive).
4. One press. The display shows the start delay's seconds, then "BUSY n/8" during the exposures, then
   "MERGING IMAGES" with a progress bar. The 80 MP file is written beside the burst's 20 MP ORF, with `H` for the
   name's first character and the next file number (`HC040089.ORF` beside `PC040088.ORF`).
5. With the hr_mode layer (built after spot_af): Custom Menu C2 → Computational Mode chooses High Res, ND2 / ND4 /
   ND8 or their 14-bit forms (see ND); the row is greyed while High Res Shot is Off. Without that layer the mode is
   High Res.

Without `EP7MOD/HIGHRES.BIN` every hook runs stock code.

## Limits

- **Tripod and a static subject.** The eight exposures are taken one after the other; anything that moves between
  them shows as jagged edges.
- **Constant light.** The merge puts the frames' samples side by side, so a difference in brightness between frames
  shows as fine lines or a grid. A light that changes as a whole (a lamp warming up) is evened out by a gain a
  frame. Light that changes by place or in colour between the exposures (screens, mixed or moving artificial light,
  lamps that flicker at short shutter times) is not: measured on one burst beside a monitor, red changed by 39 % and
  green by 5 .. 30 % depending on the place. Indoors under artificial light the mode is of limited use; daylight and
  a steady lamp are fine.
- Quality RAW only. The merged file has the 20 MP file's header with the main image's size fields changed and,
  for High Res, the maker note's crop (ImageProcessing tags 0x612 .. 0x615, from file offset 0x1416) set to
  16, 16, 10368 x 7776: the 20 MP crop 8, 8, 5184 x 3888 at twice the scale, as the output's row and column 0 are
  the frame's. Readers that follow that crop (DxO PhotoLab) show a quarter of the picture otherwise. The ND files
  keep the frame's crop.
- **File number** [V]: the merged file takes the number after the burst's 20 MP file, when that is the card's next
  file number (drive states + 6, 0xa278707e), and raises the next number by one, so the next shot takes the one after. Playback and All Erase know a
  file from the card's file list, which is built when the card is mounted: they see the merged file after the next
  power-on, then show it (frame 1's embedded preview, the 20 MP dimensions in the info display) and erase it. With the
  same number as the 20 MP file (when another file took the next number, or at 9999), playback shows one picture
  that number and All Erase leaves both files. Rec View shows the 20 MP frame between the burst and the merge.
- **Wait between shots [camera, 2026-12-25].** A second High Res or ND burst started while the first one's merged
  file is still being saved (the write lamp on, and a few seconds after) restarts the camera: CRASH.BIN EXT_NMI, the
  second burst's first frame is not grouped (Mode 0x1001 where the first burst's showed 0x100c) and is saved as a
  plain frame inside a High Res sequence. v0.37's blob answers the same way. A guard tried on 2026-12-25 (the
  blob's busy word or a frame-table entry holding a handle 0x4f02..0x4f08, taken at the half-press) did not stop it
  on the camera; not in the release.
  A CRASH.BIN of this kind (a user's, v0.37): EXT_NMI in HIGHLEVEL_MAIN, PC 0x60916896, a0 = 0, a1 = 0xe4, the
  capture history ending at REC_IMAGE begin with kind 0x1001. 0x60916885 reads its controller's +228; its only
  call, 0x60932f85 in the sequence object's method +4964, passes the object's +716, which is 0 on this body. The
  method runs from 0x60930b1e for a sequence with the attributes 0x4200. `patches/hr_seq_guard` points that call
  at `hg_add`, which returns when a0 is 0 (static checks only; not tried on a camera, not in the release).
- **Super Control Panel open [camera].** A press in the High Res drive with the SCP open restarted the camera
  twice; no crash record was kept, cause not found. The layer parts involved are unchanged since v0.37.
- No hand-held mode, no JPEG, no motion handling.
  A motion blend (HR Motion, PR #89) was tried and left out of v0.38: on the camera a moving subject came out with
  heavy magenta and green ghosts (the blend replaced green alone in a moved place) and the merge took about 30 s.

## Times [V]

After the last exposure, for a burst of short exposures: about 0.5 s until the frames are ready, 0.8 s hot-pixel
pass, 6.4 s merge (about 8 s when the brightness gain is applied), 2.3 s compression and file. The merge took 16.4 s
on one CPU.

## Architecture

Two parts, because the firmware image has little free space and the card has plenty:

| Part | Where it lives | Size | What it does |
|---|---|---|---|
| Firmware layer `hr.s.in` | dead table space in the image (6 regions) | 1260 B | switches the stock burst on, loads the blob, passes events to it |
| Blob `blob.s` → `EP7MOD/HIGHRES.BIN` | on the card; at run time in a 16-KB heap block | 10.2 KB | merge, brightness gain, hot pixels, display, file |

The layer contains no merge logic and the blob patches no firmware code. Without the file the layer's hooks run the
replaced stock instructions and nothing else: the menu item and drive row exist but take a normal sequence.

The layer is gated twice: `P+896 = 'EP7X'` (the file was found on the first half-press after power-on) and, for the
blob's calls, a non-zero hook word at the end of the block (written by the blob's own start-up).

## Bracketing and the High Res drive

A burst in the High Res drive is a High Res / ND sequence only with the blob loaded, Bracketing (605) Off and the
quality RAW alone: `hr_sid` sets ATT_PIXSHIFT, `hr_lk2` gives the High Res override (Bracketing Off) and `hr_hd` lets
the blob see a job or record set-up (`hr_j`, `hr_r`) only then. `hr_raw` reads the quality through the settings
facade (the value against its first, RAW). Otherwise the drive's frames are plain shots and frame 0 takes the stock
save path. The quality can reach RAW+JPEG in the drive (for example set before the first half-press, when the layer
is not armed and the quality list is not restricted); before v0.36.2 test7 such a burst ran as an 8-frame High Res
sequence with no merge and broke frame 0's ORF header. With Bracketing On, the High Res drive takes the bracket's frames
as plain shots: no merge and no H or N file. Before this gate, a bracket burst in the High Res drive (Focus BKT on,
then ND chosen) had its first save job grouped by the blob as if it were the merge's frame 0, and that ORF's header
came out corrupt (v0.36.2 test3/test4: PC113919, PC113927, PC113970, PC113978).

**Quality in the High Res drive.** On every half-press (`hr_hp`, at ap_post's tail, after HIGHRES.BIN is loaded on
the first) `hr_sync` runs: in the armed High Res drive (High Res Shot On, Bracketing Off) a quality other than RAW
alone is kept at P+944 and set to RAW; outside that state a kept quality is set back. So the drive is RAW alone for
the shot whatever route set the quality (power-on in the drive, a change in the drive, the first half-press), and
the previous quality returns when the drive, High Res Shot or Bracketing is changed (at the next half-press, or at
once for a drive change made in the menus). The kept quality is in RAM: after a power-off in the High Res drive the
quality stays RAW. A shutter release with no half-press first (remote) skips the sync; the shot-time gate then gives
plain frames, as in test7.

## Loading and the blob contract

- **When.** `hr_ap` replaces ap_post's call of ap_load (the first half-press after power-on, when the card table P
  exists). It opens `C:\EP7MOD\HIGHRES.BIN`; with a handle, `hr_apx` allocates the block B (16384 B, malloc class 2,
  pointer at P+940), reads the file to B+1004 (a read that fills the 15376 B of room is refused) and closes it.
- **Checks (`hr_chk`, as plugin_loader's `pl_chk`).** Before the jump: the header magic `EP7H`, the build ID, the
  size field == the bytes read (at least 28), the CRC-32 of bytes 16..size-1 (fm_core's routine) == the header's,
  and the blob's magic `PSX1` at file byte 20. Any check failing: the block is freed, P+940 = 0, the layer is not armed
  and every hook runs stock code. The build ID is the first 4 bytes of SHA-256('EP7 high_res\0' + stock main's ID
  (plugin_loader's FW_ID) + `hr.s.in` + `blob.s`): a HIGHRES.BIN is taken only by the firmware layer built from the same
  sources. `build.py` writes it into `hr_chk` (`build_id` in the spec), `blob.py` into the header.
- **File format.** Bytes 0..15: the header (+0 `EP7H`, +4 build ID, +8 the file's size, +12 CRC-32 of bytes
  16..size-1). Byte 16: a mode character (unused by the layer, `0`). Bytes 20..: the blob, which starts with the
  magic `PSX1` and its `init` at +4. `blob.py` assembles a source, checks it and writes this file.
- **Start-up.** The loader enters `init` with `calls` through B's uncached alias, d0 = B. `init` applies the blob's
  relocation table (firmware calls and absolute references to itself), then enters `body` through the cached alias
  (B − 0x40000000), so no cached line of the blob is fetched before it is patched. `body` sets up the High Res
  property's PARAMDT override, clears its state and writes the hook's address to the block's last word (B+16380).
- **Hook.** `hr_blob` calls that word with `calls`: d0 = B, a0 = the hooked function's sp, d1 = what happened. The
  hook keeps d2, d3, a2, a3 and sp and returns with `rets`.

| d1 | From | Meaning |
|---|---|---|
| 0 | `hr_j` (record layer's job set-up) | a save job is set up: group the burst's first job, or start the merge at the next |
| 1 | `hr_r` (record set-up) | the grouped job reached its record function |
| `'FOPN'` | `hr_fo` (FILECLBK's dispatcher) | a file request: used to learn the burst file's path and the end of its saving |
| 0x54524000 + n | `hr_tk` | start delay, n seconds left (0 = over) |
| 0x54525000 | `hr_hct` | a frame of the burst begins |
| 0x54526000 | `hr_tk` | a burst begins |
| 0x54527000 | `hr_cl` | the application's "recording done" for the burst: the blob takes ATT_PIXSHIFT off the sequence attributes |
| other ≥ 5 | `hr_h` | the IMGPRO parameters of a frame (d1 is their address) |

Another blob with the same contract can be loaded in place of this one; `blob.py --plain` builds a minimal one.

## A shot, step by step

1. **Arming** (once per power-on): the file is loaded as above.
2. **Half-press, release.** JudgeSeqAtt reads the High Res flag (sid 758); `hr_sid` answers 1 when armed with
   setting 775 (the menu item) at 1 and the drive on the High Res row, so that sequence alone gets `ATT_PIXSHIFT`.
   The layer's parameter lookup lets property 0xF0C1 be 1 under the same condition.
3. **Start delay.** The stock delay is set to 0; `hr_tk` waits the menu's delay itself in steps of a second and
   calls the blob before each (the countdown), then restarts the stabiliser (events 22 and 21) so the sensor is in
   place, and waits 50 ms.
4. **Burst.** The frame manager takes the frames from the 8-frame group 0x4f00; the take proxy accepts 8 requests
   instead of 4; `hr_c` sets its frame limit to 8; `hr_e17` keeps a let-go release for the end. The stock sequence
   (continue mode 4) shifts the sensor and exposes 8 frames; `hr_hct` reports each ("BUSY n/8").
5. **Jobs.** The stock code queues one save job a frame. The blob turns the first into an 8-frame job (so the frames'
   buffers stay) and lets it run its stock pass: that writes frame 1 as the normal 20 MP ORF. At the next job set-up
   the blob copies that ORF's header, waits until the other frames' jobs are queued (each frame has then had the
   stock in-place pixel correction) and cancels them the way the stock cancel does.
6. **Merge**: hot pixels, brightness measure, merge on three CPUs into the output buffer (below).
7. **File.** The stock raw compressor packs the output; the blob writes header and stream to the stock file's name
   with `H` for its first character and the next number (above), opened with mode `"wd"` (whole sectors straight from the caller's buffer; with
   `"w"` the file system copies 16 KB at a time). Without that path it writes `EP7MOD/HRnnnnnn.ORF`, the first
   number not on the card.
8. **End.** The "recording done" handler would call a release through a null controller; `hr_cl` has it go on as
   for a sequence without the High Res attribute.

## The merge

- **Frames.** 8 raw frames of 5200 x 3904, 12 bit packed (16 B per 10 pixels, rows of 8320 B), frame k (from 0) at
  0xb0000000 + k x 0x1efa000.
- **Geometry.** In half pixels from frame 1 (rows, columns) the frames sit at (0,0), (1,−3), (−2,−4), (−3,−1),
  (−2,2), (−4,2), (−5,−1), (−5,−3). A sample (y, x) of a frame at (ey, ex) goes to cell (2y − ey, 2x − ex + 1) of the
  doubled grid. Frames 1, 3, 5, 6 lie on whole pixels and frames 2, 4, 7, 8 half a pixel off in both directions;
  each set gives all four Bayer colours at one half of the cells, and those cells are the green sites of the output
  mosaic.
- **Values.** A green output pixel is the one frame's green sample taken at that place. A red or blue pixel is the
  rounded mean of that colour's four nearest samples, or 4095 when one of them is clipped. Which frame serves which
  cell depends only on the row (Y & 3) and the cell's parity: 8 kinds of cell (`g_map` in the blob).
- **Hot pixels.** A pixel over twice its four neighbours of its colour in two frames is listed (at most 40 a CPU)
  and replaced in all 8 frames before the merge.
- **Brightness.** Each frame's mean of unclipped samples is measured on a sparse grid. When the frames differ by
  0.1 % or more (and by no more than a factor 1.5), each frame's levels above black are raised in proportion towards
  the brightest frame, through one byte table a frame; else no sample is changed.
- **Three CPUs.** The output's 7792 rows are merged in passes of 64 rows, each pass cut in 26 strips: 10 for CPU 1,
  10 for CPU 2, 6 for CPU 0, which also draws the progress bar. Work is handed over with the stock call request
  (0x60056716) and a 40-B packet a CPU; a CPU that does not answer gets no share (two-way split 15 / 11). Each CPU
  has its own 8-KB strip buffer, read through the cached alias; shared buffers would thrash the 4-KB caches.
- **Output path.** A pass is assembled in a pool-3 buffer and sent with the DMA copy to bus 0xc8000000, which the
  CPUs cannot address; three pass buffers rotate because the copy is asynchronous. The raw compressor then reads
  7792 rows of 16640 B from there and writes the ORF stream to 0xb1efa000.

## Display

- Everything is drawn on GUI layer 2 with the stock rectangle call, into both of the layer's buffers (pointers at
  0x6246aaa8 + 8 x layer), between the stock draw-start and draw-end calls. Colours: 1 black, 2 white, 6 translucent
  dark. The panel shows about 750 x 500 of the 800 x 600 buffer.
- Text is a 5 x 7 font drawn as runs of lit and unlit pixels, each pixel written once in its final colour, so a
  redraw is invisible. Coordinates are turned for a body held on its side (orientation call 0x6006d157).
- The stock display repaints the layer at times during the merge; bar and notice are therefore redrawn before every
  second pass, as one draw batch (hundreds of small batches cost about 1.5 s of merge time).
- The stock log line `cw_drawOsdStart() gets called twice` appears when a stock draw meets ours; it is harmless.

## Memory the layer uses, and what is free

**Code space in the image.** All of it is space that stock code or an earlier layer no longer reads; `build.py`
checks each region for references before using it.

| Region | Range | Used / claim | Free | Condition |
|---|---|---|---|---|
| `.pla` | 0x601e1c68–0x601e1d3c | 173 / 212 B | 39 B | dead EVF gamma table; plugin_loader uses the same range, so never both |
| `.plb` | 0x601e1a8c–0x601e1b3c | 145 / 176 B | 31 B | as `.pla`; hr_r and the loader's checks `hr_chk` (114 B) |
| `.plc` | 0x601de960–0x601dea2a | 132 / 202 B | 70 B | halation h2's `.hlb` tail; needs halation h6 |
| `.pld` | 0x601e08d0–0x601e0b30 | 278 / 608 B | 330 B | halation h2's `.text`; needs halation h6 |
| `.ple` | 0x601e0850–0x601e08c2 | 89 / 114 B | 25 B | below crash_log's pin at 0x601e08c2 |
| `.plh` | 0x604af3bc–0x604af6fc | 786 / 832 B | 46 B | section 2: code here runs only once section 2 is loaded (bit 1 of the sections-loaded word) |
| — | 0x601e3ae4–0x601e3b33 | — | — | halation h2's `.hlc`, unused since h6: pro_capture's `.pcv` |
| — | 0x607c751f–0x607c7583 | — | **none** | looks free (no reference found) but the camera does not boot when it is overwritten [V] |

A region that scans clean is not proven free: the last row passed every static check. New space should be tried
with a build that changes nothing else.

**Heap (card table P).** P+896 `'EP7X'` (armed, written last), P+940 the block's pointer, P+944 the quality kept while the drive is
High Res (+ 1; 0 none); P+896..959 is reserved
for this layer. The block B: +1004 the file's header, +1020 its mode byte, +1024..13759 the blob (10.2 KB used, about 2.3 KB free), +13760..16379
the blob's lists, packets and state, +16380 the hook word. B+0..1003 is not used.

**RAM during the merge.** Safe only inside the merge, from the cancel of the frames' jobs to the file's end:

| Memory | Size | Use | Why it is free then |
|---|---|---|---|
| 0xb0000000 + k x 0x1efa000, k = 0..7 | 32.5 MB each | the 8 raw frames (read; hot pixels and gain written in place) | held by the 8-frame job until it ends |
| bus 0xc8000000 | 129.7 MB | merge output (through the DMA copy only) | [V] over repeated bursts; no stock user seen during the job |
| 0xb1efa000 onwards | compressed size, about 100 MB | ORF stream (frames 2..5's buffers) | the frames are no longer needed once the merge is done |
| pool-3 buffer (palloc 0x603ecb42, given back with 0x603ecbe1) | 5292032 B | 3 pass buffers of 1064960 B, the header copy at +3194880, 3 strip buffers of 8 KB at the end | allocated from the stock pool |

**Firmware variables written.** The PARAMDT override of key 0xF0C1 (flag 0xa26ffa84, entry 0xa270f2e8, record
0x624b63f0); the take proxy's request frame limit (+18) and its queues (8 entries at 0x6223cf48, second queue 17
entries); the cancel words of the frames' jobs; GUI layer 2's buffers. One setting is written: the quality (UI setting 10) is set to RAW with the UI settings model's setter when the
drive becomes High Res, and set back when the drive becomes another. sid 758 keeps its stock value, the menu item is
the stock setting 775.

## Rules for code on this body

- **Speed.** 7.3 ns an instruction, 106 ns an uncached store, 28 ns a cache miss; `mulu` costs about 13
  instructions. Inner loops use tables and shifts.
- **Caches.** About 4 KB of data cache a CPU. Code and work buffers are used through the cached alias (address −
  0x40000000); data shared between CPUs or with hardware through the uncached one. A work buffer belongs to one CPU.
- **`mul` / `div`.** They change MDR, which leaf functions return through (`retf`). `blob.py` rejects them unless
  the source opts in (`/* mul div */`); a function that uses them must be entered with `call` and leave with `ret`.
- **Calls.** `call f,[regs],N` with N = 4 + 4 x registers + locals; locals from (4,sp). A function entered with
  `calls` saves with `movm` and returns with `rets`. Firmware calls from the blob must be the relocatable d32 form.
- **Delays.** The task delay 0x600313ef is coarse: `delay(1)` lasts 1.5 ms or more.
- **Other CPUs.** The call request 0x60056716 (d0 CPU 0..2, a0 function, a1 argument) runs the function in a task
  of that CPU and returns at once; on the caller's own CPU the function is called directly. The answer has to be
  polled; a request that arrives late must find its packet harmless.
- **DMA.** The copy 0x6035175e is queued and returns at once; its source must stay unchanged until it is done.
- **Stores in the layer.** `build.py` holds the list of every store instruction the firmware layer may contain and
  refuses any other; none is to an absolute address.

## Build, check, change

```
python3 -I patches/high_res/build.py releases/v0.36.1/edits.json --out generated/high_res/edits.json
python3 -I patches/high_res/verify.py releases/v0.36.1/edits.json generated/high_res/edits.json
python3 -I patches/high_res/blob.py HIGHRES.BIN 0 patches/high_res/blob.s
```

- `build.py` applies the layer last, on a finished spec. It checks every hooked site against the expected stock
  bytes, every region for references from outside, the count of near calls, and the stores.
- `verify.py`: **R** the spec is reproducible, **D** only the declared bytes differ from the base (1407 B), **X** the
  hooks decode as intended, **T** the stock functions the layer jumps on to (sid_get, ap_load, HsContTake's entry,
  malloc) are as pinned.
- A blob change needs no flash: build the file and copy it to the card. A layer change needs a build and a flash.
- For another firmware version: the sites are found from the High Res flag read in JudgeSeqAtt (`mov 758,d0`), the
  sequencer's state name strings, the take proxy's `cmp 4,d0`, and the override flag beside the parameter lookup.

## ND: the burst's frames averaged

Status: camera-tested on one E-P7 and measured on one burst (tripod, static scene), the `N` file against the
burst's first frame: same mean level in every colour plane (within 0.2 of 4095), no offset between the two (phase
correlation peak at 0, 0) and no loss of edge contrast (0.985), noise 2.4 to 2.65 times lower in flat areas. The
average of 8 frames would give 2.83; the rest is the 12-bit rounding, which adds 0.29 to a noise of about 0.8 in
the darkest areas. That file was measured with the stabiliser's command still sent between the frames; the blob with both modes, the
menu row and the bursts of 2 and 4 frames run on the camera, and the sharpness without that command has not been
measured. The worker's two routines pass a model check (`nd_check.py`).

The blob has a second mode that turns the 8-frame burst into one 20 MP raw file with the frames averaged: the
motion of 8 exposures in one picture, as an ND8 filter of the same total time would give, and less noise than one
frame. The mode is setting 1077 (bank byte 0x6250f941): 0 High Res; 1, 2, 3 ND with a
burst of 2, 4 or 8 frames (ND2, ND4, ND8); 5, 6, 7 the same with a 14-bit ORF (bit 2). The hr_mode layer gives it a menu row;
without that layer the setting stays 0. Menu item and drive are used as for High Res.

- **Burst length.** The take sequencer ends a High Res burst when its frames taken (0x6223da98) are 8
  (0x602a117d). `hr_fc` compares with 2 or 4 there in the mode 1 or 2, and `hr_e17` counts to that; the blob ends the sequence at that frame, waits for and cancels only those frames' jobs, and its hot-pixel
  pass leaves the other buffers alone (`nfr`, `fend`). The grouped job has the burst's frames (`grp`); the frame group stays that of 8.
  Camera-tested: ND2 and ND4 take 2 and 4 frames and merge.
- **Frame rate.** After a High Res frame the take sequencer sends the stabiliser its command 58 and goes on at the
  answer; in the mode ND `hr_is` takes the other continue modes' path, which goes on at once. Measured on one E-P7
  (a stopwatch in the merged file, 1/250 s): a frame every 67 ms, as in silent sequential shooting, against 100 ms
  with the command. About 60 ms of that is not exposure at any shutter speed (silent sequential: 67 ms a frame at
  1/250 s, 125 ms at 1/15 s).
- **No sensor shift.** The stabiliser's getter of a frame's position (0x6011589c: d0 the frame, the row of the
  table 0x601a9c3c) is hooked at 0x601158cb (`hr_sr`): with a file loaded and the mode ND it returns the first row
  for every frame.
- **Merge, 12 bit** (modes 1, 2, 3). The image processor averages the frames (`ndh`): its two-input Bayer request
  0x603523db, the one Multiple Exposure uses (output = A x gain + B x gain, 2048 = 1, on 12-bit buffers of
  5200 x 3904, the frames' layout), run in pairs with half each: frames k and k + s into frame k, s = 1, 2, 4, so
  1, 3 or 7 requests leave the average in frame 1's buffer, and the stock compressor reads it from there. No CPU
  merge and no DMA copy runs. What the request needs:
  - an input description {address, 0, format 263 (12 bit), row 5200, 5200 x 3904, used area, centre, flags 3} with,
    at +64, 4 x the white balance (1024 = none), at +72 4 x 128, at +80 a level (65535), at +82 the gain, and an
    output description {address, 0, 263, 5200, 5200 x 3904, 0, 0, flags 3}. With the white balance 1024 and the
    128s the request only copies the input (0x60353408); with others it first applies them, which is how Multiple
    Exposure's files get their white balance baked in (tags 256 / 256);
  - the centre's y = 1952 (half the height; the request sets the centre's x to half the row itself). With 1944 every
    request moved the picture 8 rows down;
  - a callback {function, argument}, called with d0 = an event and a0 = its data (0x6034442b; none: every event
    answers 1). Event 19 asks for a buffer of the data's +72 bytes (a whole frame, 32.5 MB) at its +64 for the copy
    of an input, twice a request; `ncb` gives bus 0xc8000000 and 0xca000000, the High Res output's area. Without a
    buffer the request ends with 40643.
  Camera-tested on one E-P7 (ND2, ND4, ND8 against the burst's first frame): same picture, no shift, slope 1.0000
  in the three colours; noise 0.72, 0.52, 0.39 of the frame's in flat areas near black (ideal 0.71, 0.50, 0.35); the
  black level 0.24, 0.45, 0.69 of a step lower (the request truncates: a quarter step a request on average). From the
  last frame to the last screen update of an ND8: about 1.2 s (console time stamps).
  A request that fails ends the merge without an N file.
- **Merge, 14 bit** (modes 5, 6, 7). The worker `mch` enters `nch`: for a strip of 18 groups of an output row it
  adds the frames' samples (`nad`, u16 sums in the CPU's buffer; the sums of 2 or 4 frames are then made eighths)
  and packs their halves (`npf`), about 70 instructions a pixel for 8 frames. The three CPUs share the strips as in
  the High Res merge.
- **Output.** A frame's size (3904 rows of 8320 B; `hgt`, `wdt`, `rwb` give the mode's sizes), so the stock
  compressor packs it as it packs a frame and the file keeps the 20 MP ORF's header. No brightness gain between the
  frames; the hot-pixel pass stays.
- **14-bit ORF** (modes 5, 6, 7). The sums are kept at 14 bits instead of 12, so the rounding no longer adds to the
  averaged noise. Camera-tested on one E-P7, the modes chosen in the menu:
  - ND8 14-bit: the file opens in LibRaw 0.22 as 14 bit (black 1020, white 16383); no pattern in the 9-pixel groups
    (the difference to a pixel's same-colour neighbour is even across a group); in flat dark areas the noise is
    2.79 times lower than the burst's first frame (2.83 for 8 frames).
  - Dark frames (lens cap), the 12-bit and the 14-bit mode, green, in 14-bit units: noise 1.82 against 1.13 (1.6
    times lower). Near black the 12-bit file has two values, 0 and 4 (one 12-bit step, 68 % / 32 %); the 14-bit
    file spreads over more than 20. After 8 frames the noise left (about 1.1, 0.28 of a 12-bit step) is smaller
    than the 12-bit rounding, so the deepest shadows gain; above about 50–100 the two files are alike.
  - File size: 16.84 against 16.78 MB on the dark frames, 6 to 15 % more on bright scenes.
  - The stock compressor takes 14-bit input (0x60bb3546: description +16 = 14, 18 pixels a 32-B unit): 16-B groups
    of 9 pixels of 14 bit from bit 0 up, 2 bits left at the top (`npf`). Its coding parameters (maker note tags
    0x640..0x653) stay; an OM-1 Mark II 14-bit High Res ORF has the same ones.
  - A compressor row is whole units of 18 pixels: the output is 5220 pixels wide (3904 rows of 9280 B). The merge
    takes 29 strips of 18 groups; in the last, the pixels 5200..5219 repeat the pixel two to their left, so the
    colour pattern holds. They lie outside the image area (maker note 0x612..0x615).
  - The maker note's ValidBits (tag 0x611, at file offset 0x140a in this body's ORFs; the blob checks the tag and
    its value 12 first) is set to 14. LibRaw 0.22 takes the white level and the black levels' scale from it.
  - Readers: LibRaw 0.22 or later (LibRaw-based programs; darktable with LibRaw chosen for the file). Readers that
    take an E-P7 ORF as 12 bit read it wrongly.
- **File.** Beside the burst's first frame (`P...ORF`), with `N` for the name's first character and the next number
  (as High Res).
- **Limits.** The exposures are separate, with the burst's gaps between them, so fast motion can show steps where
  a real filter gives a smooth blur. No live preview. At most eight frames, 3 stops.

## What does not work

- **Writing the merged file over the burst's 20 MP file**: card error [V]. The camera still tracks the file it has
  just saved.
- **The image processor's own combine**: its program is not in this body.
- **A correction by brightness level, or by row or column**: the frames differ by place and colour, not by level.
- **The stock High Res JPEG qualities** (sid 867, 8160 x 6120 and 5760 x 4320): this body has no developer for them.
  The stock quality list of the High Res drive offers them, without icons. The layer has the quality item use the
  normal setting and list RAW alone.
- **Leaving ATT_PIXSHIFT set to the end of the sequence**: with Rec View off MENU and OK then open nothing until
  the camera is switched off and on [V]. The application ends a High Res sequence through a combine this body does
  not have; only a review hands the UI back. The blob takes the attribute off when the 8th frame begins, and the
  application ends the sequence as a normal one. Taking it off at the first "recording done" is too late [V].
- **ATT_PIXSHIFT for every silent sequential burst**: the same lock after any such burst [V]. `hr_sid` answers the
  High Res flag only in the High Res drive.
- **A merge on one CPU**: 16.4 s. A finer split than 10 / 10 / 6 strips gains nothing, the CPUs share the memory bus.
- **Per-frame step hook (vtable slot 0x1340)**: never called in the stock High Res sequence; the state table word of
  HsContTake is.

## Sites

1260 B of code in the regions above and these sites:

| Site | Purpose |
|---|---|
| ap_post's `call ap_load` | loads `EP7MOD/HIGHRES.BIN` once per power-on |
| JudgeSeqAtt's read of sid 758 | High Res attribute when armed |
| stabiliser 0x601158cb, a burst frame's sensor position | the table's row, or the first row with a file loaded and the mode ND |
| take sequencer 0x602a1177, the frame count that ends a High Res burst | 8, or 2 / 4 in the modes ND2 / ND4 |
| parameter lookup 0x6005d92f | property 0xF0C1 only in the High Res drive with the menu item on |
| frame manager 0x6029b5e6, 0x6029ba72 | frames from group 0x4f00 |
| take proxy 0x60298f32, 0x602984e3, 0x6029850f | 8 take requests |
| take sequencer 0x602a4fca, 0x602a344d, 0x602a485a, 0x6029d900 | 8 frames, release kept to the end, start delay |
| state table word 0x6042d76c (HsContTake) | "a frame begins", for the display |
| record layer 0x603e6827, 0x603e14ef, 0x603ec127 | the merge's hooks |
| FILECLBK 0x6062fc77 | the burst file's path |
| "recording done" 0x60942579 | without a combined-shot controller (this body) the handler goes on as for a normal sequence; stock calls a release through the null controller and crashes |
| quality UI 0x60de9c71, 0x60dea8a6, 0x60de2e94, 0x60e773a3, 0x60ce4e03 | in the High Res drive the quality setting of the other drives, not the stock High Res JPEG sizes |
| UI settings model, vtable word 0x60acb0f4 (count of a setting's values) | in the High Res drive the quality setting has one value, RAW; chained to the routine the word held |
| UI settings model, vtable word 0x60acb0dc (value write) | after a write of the drive: quality to RAW in High Res, back to what it was in another drive |
| Shooting Menu 1, drive rows, two icons, one string symbol | the menu item and the drive row |

## Firmware facts found on the way [V]

| What | Where | Notes |
|---|---|---|
| High Res flag | sid 758; ATT_PIXSHIFT 0x4000 in JudgeSeqAtt 0x6093531d | present and complete on the E-P7 |
| High Res property | key 0xF0C1; frame group 0x4f00 | as the E-M5 III's kind 7 |
| PARAMDT override table | flag 0xa26ffa84, 4096 entries of 8 B at 0xa2707a88, lookup 0x6005d924 | what a CSV line `key,count,value` fills |
| Continue mode | byte 0x6223dabc | 1 sequential, 3 silent high-speed, 4 High Res |
| Sequence attributes | word 0x61facd64; test 0x6093474c (d0 mask) | the application tests ATT_PIXSHIFT 0x4000 in about 60 places; with it set, the end of a sequence waits for a combine this body does not have |
| High Res quality | sid 867: 8 (the default table's value, 8160 x 6120) or 9 (5760 x 4320); picture sizes 20 = 8160 x 6120, 21 = 5760 x 4320 in the size tables 0x60b0a93e / 0x60b7833e | the UI uses it in place of the quality setting (10 / 866) when the drive's UI value (3281) is 36 |
| Sequencer state table | records of 20 B near 0x6042d678: name, entry function, two tables, id | StlRdy2 0x6029cf0b, HsContTake 0x602a0d95 |
| Sensor-shift table | 0x601a9c3c, 8 x (X1, X2, Y) | the 8 High Res positions; read by the getter 0x6011589c (d0 the frame, a0 the result), whose `add table,a1` at 0x601158cb is `hr_sr`'s site |
| Task-level call on another CPU | 0x60056716 (d0 CPU 0..2, a0 function, a1 argument) | the function runs in a task of that CPU |
| CPU number | word 0x8050 | |
| DMA copy | 0x6035175e (d0 size, a0 destination, a1 source) | queued, returns at once; bus 0xc0000000.. = RAM |
| Raw compressor | 0x60bb33f8 start, 0x60bb34df wait; description: source, destination, size, width, height, bits | lossless ORF stream |
| GUI rectangle / block copy | 0x60d129d0 / 0x60d12adf, between 0x6079bad5 and 0x6079bb4a | layer buffers from the table 0x6246aaa8 |
| GUI layer 2 palette | 1 black, 2 white, 6 translucent dark | panel shows about 750 x 500 of 800 x 600 |
| Orientation | 0x6006d157 | EXIF value (1, 6, 8, 3) |
| Task delay / priority | 0x600313ef (ms) / 0x60030846 | |
| Timing | 7.3 ns an instruction, 106 ns an uncached store, 28 ns a cache miss, `mulu` about 13 instructions | data cache about 4 KB a CPU |
| Combined-shot release | 0x609166e4 called with the object's +716 = 0 | address error at 0x609167c7 after a High Res burst |
