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
