# Starry Sky AF

Research only, for issue #36 (https://github.com/cakelesscoder/caduceus-ep7/issues/36); nothing in a release build.
E-P7 1.1, M.Zuiko 8-25mm F4 PRO. **[V]** = bytes, disassembly or a camera
log; **[I]** = inference.

**Result: the E-P7 has the frame of Starry Sky AF (mode flag, start sequence, infinity pre-drive, state reporting)
and its AF engine returns at once without a search. The mode cannot be unlocked; a star search would be new code.**

## What the firmware has [V]

- **Mode parameters.** The focus module loads `star_af` and `star_af_type` into its state (+295, +296; 0x606d491c,
  0x606d494f) from the indexed parameter getter 0x606d7132, indices 5 and 6. Jump table 0x60728abc: the entries of
  5 and 6 (0x606d71b4, 0x606d71b6) return 0; no property is behind them. Index 7 (0x606d71b8) returns 1.
- **Start.** The AF start handler's branch at 0x606bd969 needs state +5 = 1 and +295 = 1. From sequence state 1
  (0x606bd987) or 4 (0x606bda96) it runs the infinity pre-drive (0x6065f9b0), starts the AF calculation with mode
  0x1b00 (0x6065e139) and sets the astro state (0x606d6982, state +297; "take_focus_set_astro_af_state").
- **Infinity pre-drive.** 0x6065f9b0 `fcs_astro_infinite_focus_drive_exec`, with cancel 0x6065fa74, wait and post;
  done flag 0x622beae8, which the AF start's astro path requires (0x6065e194).
- **Engine hand-over.** The focus task sends the job and waits for the reply (0x6065d021); for the commands 0x1b01
  and 0x1b04 it then sets the astro state to 0 (0x6065d03c).
- **Other parts.** Command names FCS_COM_ASTRO_START / END / STILL_END (0x1a01, 0x1a02, 0x1a05) in the command
  statistics; `star_af_flag`, `star_af_cv`, `star_af_mode` in the exposure module's print (0x604299a9); Wi-Fi
  status names `starafmoving`, `starafmode3focused`, `starafmode3notfocused` (0x60ef8ea2); console debug flags
  `fcs set 15 1` and `fcs seq set2 10 1` (ASTRO_AF), `fcs set 1 1` (the engine's output dump).
- **Missing.** The string `fcs_judge_astro_af_scene` (0x607164ee) has no reference. In the AF engine
  (0x60660000-0x606bb000) the astro command codes appear at two sites, 0x6066a197 and 0x606a4b8c, which set a mode
  field; no scan or star detection was found there [I: the engine was searched for the codes, not read whole].
- The E-M5 III 1.1 image has none of the astro strings.

## Camera test [V]

Test build: jump table entry 5 -> 0x606d71b8, so `star_af` reads 1 always.

| Observation | Log |
|---|---|
| The lens goes to infinity at power-on | `fcs_astro_infinite_focus_drive_exec = 1` |
| Half-press in S-AF does nothing | the other AF branches skip with +295 = 1 |
| AEL/AFL (mode 3) in S-AF starts the sequence | pre-drive, `astro_af_state 1`, `IF 0F803002 4 00001B00 4 0 1` |
| It ends at once | `astro_af_state 0` about 50 ms later, `(W) IF 0F802005` (0x60684671: the engine state 0x622c1650 is not 0, 3 or 4) |
| AEL/AFL in MF is refused | `(W) IF 0F802200`, `0F802006 00002700`, `0F88D000`; no astro start |
| The camera does not switch off | not explained; the last messages are `fcs_astro_infinite_focus_drive_cancel` |

The same cycle in daylight, with the lens cap on, and in a dark room on a star field shown on a screen at about
3 m (21 presses). The engine's output dump is the same every time: status 0x2707, object distance 0 before and
after, an in-focus area map of zeros. With the dump on, the state stays 1 for about 0.6 s, the time the dump takes
to print.

## What would be needed

A star search of our own: steps of the lens around infinity, a sharpness measure of point sources from live view
at high gain, the peak as the result. The infinity pre-drive works as it is and could be used on its own.
