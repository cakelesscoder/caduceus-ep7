# Pro Capture

Layer `patches/pro_capture` (after high_res). Drive rows **Pro Capture H** and **Pro Capture L**: from the half-press
the camera takes frames and keeps the last ones; the full press saves them and goes on.

## Use

- Olympus lens, P / A / S / M, Bracketing Off. Drive: Pro Cap H or Pro Cap L (after the silent custom self-timer).
- Half-press: buffering (L with a focus step between frames). Full press: the pre-shutter frames are saved, then the
  burst runs to the frame limit.
- Settings (stock values of this body; no menu row yet, `prm setval <key> <value>` on the console):

| Setting | Sid | Key | Value |
|---|---|---|---|
| Pre-shutter frames L / H | 1165 / 1166 | 0x5462 / 0x5472 | 6 / 6 (0-14) |
| Frame limiter L: on, count | 1161, 1162 | 0x5421, 0x5432 | 1, 25 |
| Frame limiter H: on, count | 1163, 1164 | 0x5441, 0x5452 | 1, 25 |
| Max fps L / H (x 0.1) | 1159 / 1160 | 0x5402 / 0x5412 | 50 / 110 |

## What the firmware has [V]

- **Sequence.** `JudgeSeqAtt` (0x609353c2): sid 1158 == 1 and sid 764 == 1 with speed 1493 in {0, 2} sets the
  attribute 0x20000, "Zero Lag". `CmpSqp_SequencePartsZeroLag` is whole: startZeroLagBuffering 0x60974737,
  execZeroLagBuffering, the timer, getZeroLagBuffrLimit 0x6097498b, executeTakePictureForZeroLag 0x60971a51. The
  E-M5 III's `rcvExec...` names are `exec...` here.
- **Take module.** Mode byte 0x6223e014 (request flags 0x4000 / 0x8000), buffering queue 0x6223ceec, limit and hold
  state 0x6223e018 / 0x6223e020. The full press is take command 20 (0x602f2aad): its handlers 0x602a33cb /
  0x602a33df set the mode to 2. Frame rate from 0x5402 (0x602a623d), pre-shutter frames from 0x5462.
- **Drive setting.** Column 9 of a drive row is sid 1158 (0x60430426). On the E-M5 III the rows of 38 and 39 are
  those of 31 and 32 (silent sequential H / L) with column 9 = 1. The E-P7's rules map 38 and 39 (to themselves in
  the stills rules 55 / 56, to 0 with condition sid 1592 = 1, to single or silent elsewhere) and the control
  panel's lists have their entries and bitmaps (6374 / 6375, 6528 / 6529). The row tables leave both out.
- **Drive list.** A value is shown when the sids of its entry in 0x61153648 read non-zero; 38 and 39 have the
  flags 1195 / 1199 (property 0x5531 index 4 / 8), stored 0.

## Edits

| Where | What |
|---|---|
| high_res `.plh` | starts 128 B later (0x604af3bc), behind the place of two rows |
| 0x604af2fc (192 B) | rows of 38, 39, then the High Res row (last: a state no row matches reads as the last row) |
| 0x604ad268 (12 B) | values 38, 39, 36 |
| 0x604cc998, 0x604cc9a4 | both descriptors: two rows more |
| 20 rule maps (4 B each) | value 38 back: high_res gave its entry to 36. The last entry that maps a value to itself and is not the only one with that target becomes `38 -> stock target`. A value without an entry maps to itself (0x602b2d60); a value can be chosen while an entry has it as its target (0x602b2d29); a map locks the setting only when all its targets are the same (0x602b2da2). All three stay as in stock for the other values |
| 0x61153648, 0x60242ed8 | entries of 38 and 39: no third sid |
| 0x60289a4d (8 B) | the take task's command search, its end test -> `jmp pc_ev` |
| 0x601e3ae4 (55 B) | `.pcv` pc_ev, in halation h2's `.hlc` (no longer run since h6) |
| high_res icon | drawn into bitmaps 5527 / 5534 (a T / W zoom icon pair nothing in the main program refers to), so 6374 / 6528 keep the stock Pro Capture H icon |

## Pro Capture H: the full press in the HsCont states

- The take state table (0x6042d570 + 20 x state: -, name, entry, command table, event table) has the handlers of
  command 20 in command tables of the Stl and Cont states only: the eight words that hold 0x602a33cb / 0x602a33df
  lie at 0x6042bf80-0x6042cb78, and the tables of HsContTake, HsContWait, HsContRdy and HsContEnd are
  0x6042cd0c-0x6042d02c and on. No code of those states (0x602a0d95-0x602a1cc0) reads the mode byte [V].
- Measured with a row of 38 and no other change: frames from the half-press at 11 fps in HsContTake / Wait / Rdy,
  the full press arrives (event 0x02000101), the burst ends through HsContEnd after 34 frames, and no file is
  written. After it: continue mode 0x6223dabc = 3, mode byte 0x6223e014 = 1. The same with `EP7MOD/HIGHRES.BIN`
  absent (the High Res layer's hooks act in continue mode 4 only).
- `pc_ev`: the command search (0x60289a3b-0x60289a67: the state's table at +12, the command at (80,sp)) ends
  without a handler; for command 20 with mode byte 1 and continue mode 3 it calls the Stl / Cont handler
  0x602a33ce (mode byte := 2, message 20 to the buffering task through 0x6029f42f). Every other case is the
  stock search.

## Measured (E-P7, M.Zuiko 8-25mm F4 PRO, RAW)

- Pro Capture L: frames from 0.2 s after the half-press, one every 0.2 s (StlTake, ContAf, ContAfStop, ContWait);
  full press at 10.0 s on a stopwatch, first saved frame at about 8.5 s; the sequence ends through ContEnd to Idle;
  the files are written.
- Pro Capture H with pc_ev: the burst's files are written.
- With sid 1199 stored 0 the row is not listed; property 0x5531 index 8 set to 1 lists it.

## Open

- No menu row for the settings; the row records exist (1159-1167).
- Not tried: other lenses (sid 1592), JPEG, the higher frame rates of the validator list.
