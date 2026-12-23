# Focus BKT above 15 frames

Firmware 1.1. Addresses are for the decoded main, base `0x60020020` (sha256 5dd9af16…). Camera tests: r-hg.

## The 15-frame limit

The focus planner (`0x6065ff16`) stores bracket positions in a 15-slot table. It checks the count against 15 at four
places:
- the table tail;
- its cached count;
- a validity bound;
- the motor guard.

## Edits (AP Focus Bracketing)

These edits sit on top of a layer that sets every reader of the bracket count to the same value. That layer covers:
- the count getters `0x602f084b` and `0x602f0c21`;
- the stored-selection rule `0x6045e15a` / `0x6045e15e`;
- a guard before the first move, at `0x6065fbfa`;
- the capture maximum at `0x6095061a`.

| ID | Address | Width | Change | Purpose |
|---|---|---|---|---|
| B1 | `0x60660395` | 5 | call → stub | count helper calls the stub |
| B7 | `0x60210d20` | 35 | new code | returns N for AP (mode 216), 15 for SCN (mode 207) |
| B2 | `0x606602b1` | 1 | 15 → N | planner tail bound |
| B3 | `0x606602b5` | 1 | 15 → N | planner cached count |
| B4 | `0x606602c7` | 1 | 15 → N | planner validity bound |
| B5 | `0x60660341` | 1 | 15 → N | motor guard |
| B6 | `0x60660098` | 3 | `jmp 0x6066029f` | counts above 15 skip the 15-slot table builder |

For N = 60, the value is `0x3c` at B2–B5 and in the stub's AP return value at `0x60210d36`.

## Behaviour

- The first frame is at the focus point. Each later frame steps towards infinity.
- The burst ends at N frames, or earlier if the lens reaches infinity.
- SCN Multi Focus Shot stays at 15 frames, centred on the focus point.

## Camera results (AP Focus Bracketing)

| Count | Date |
|---|---|
| 15 | 1 Nov 2026 |
| 30 | 14 Nov 2026 |
| 60 | 14 Nov 2026 |

## Corrections and how Caduceus uses this

From the discussion on the pull request (r-hg, 2026-12-12):

- **B1–B5 are not stock addresses.** They sit inside a 383-byte block at `0x6066029f`–`0x6066041d` that r-hg's
  15-shot layer rewrites (its edit R5: a guarded output tail, the reader wrappers and a helper). They line up only
  after that layer. On stock the range holds the planner's output tail and its debug dump. B6 and the readers below
  are stock addresses.
- **B1 is not a call.** It swaps the helper's `mov 15,d0; ret` at `0x60660395` for `jmp 0x60210d20`.
- **The capture maximum** is the 8-byte edit at `0x60950619`; `0x6095061a` was an older 1-byte version.
- **The reader layer is ten edits:** the count getters `0x602f084b` and `0x602f0c21`, the stored-selection rule
  `0x6045e15a` / `0x6045e15e`, the motor guard `0x6065fbfa`, the focus restore `0x6065fe58`, the planner's count read
  `0x6065ff72`, the planner's count width `0x6066008f`, the block at `0x6066029f` and the capture maximum.
- **The stub's address `0x60210d20` is taken on a Caduceus release** (`wl_hook` at `0x60210ce0` and the code after
  it). A Caduceus-based build has to place it elsewhere.
- **Why counts above 15 don't write past the tables:** the tables are 16 label bytes at `0x622beb00` and 15 u16
  targets at `0x622beb10`. Only the builder (`0x606600e3`–`0x60660280`) and the stock invalid-count path at
  `0x60660098` write them; B6 sends every count outside 3..15 past both. The motor tests `label[0]` at `0x6065fc10`
  and, when it is 0, steps from the lens position and never reads the targets.
- **Count width:** two readers narrow the maximum (`0x61facce8`) to a byte, so the count stays below 256.

Caduceus's own layer is `patches/focus_bkt`. It takes B6 and the finding that the stock drive steps from the lens
position from this write-up, and sets the frame count in its own code (`fb_cal`) in place of the reader layer.
