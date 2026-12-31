# small_target: AF area Small

`patches/small_target`. State: `verify.py`, and on one E-P7: the AF target screen lists Small before Single with
its icon; with it chosen setting 1557 and the AF driver's flag 0xa2787ab7 read 1 (Single: 0), also after a touch;
the boxes on the AF target screen, in live view and after focus are the small ones; with Small, a touch at 14x
focuses and its frame is the smaller one.

Ported from `feature_small_target` of Caduceus for the E-M10 Mark IV (hessius/Caduceus-EM10IV, pull request 185 by
jbierling, Apache-2.0), reported there as working on an E-M10 Mark IV. This layer has that module's value, window sizes,
table rows, icon and boxes: its findings in the firmware and its routines, with the E-P7's addresses. Its grid of the
AF target screen is not ported. The touch frame at 14x (window and frame) is this layer's.

## Use

AF target screen (arrow pad), INFO, up / down: the list has one more entry, Single's brackets with an S. That is
Small: one focus point with about half of Single's focus area. All, Single and Group are as before.

## What the firmware has

- Setting 163 (AF area): 0 all, 1 single, 2 small, 3 group. Setting 1557 is the small-target flag (key 0x9a41);
  the record 0x60430d92 links the two. Rows of 64 B give {163, 1557} for a value: all (0, 0), single (1, 0),
  small (1, 1), group (2, 0).
- The validator record of setting 163 (0x604ccfb8) names three rows (0x604bec3c) and the values 0, 1, 3
  (0x604ae1fc). Four rows and the values 3, 0, 1, 2 are at 0x604ba03c and 0x604490ac.
- AF driver, 640 x 480 units: the small target's focus window is 34 x 34 (0x60662cce, 0x60662cd0), its
  evaluation window 34 x 34 (0x6068637a); Single's are 47 x 33 and 46 x 30. The AF routine draws the small box
  180 x 180 in a field of 230 x 160 (0x6087a592 ..).
- 43 tables {value, result} of the screens have a row for value 4 (five points), which no list of this body
  offers: six tables of the AF target screens, 35 of the frames (0x61162008, 32 B apart), one of three rows
  (0x6118d8dc) and the icon table 0x61162868.

Every address is the E-M10 Mark IV module's, found on the E-P7 1.1 image by matching code or data; the bytes at
each are the same on both bodies.

## What the layer does

- The validator record names the four rows and four values.
- The three window sizes become 26 (focus 44%, evaluation 49% of Single's area), the drawn box 130 x 130.
  `WINDOW` in `build.py`; 34 is the size the driver was written for.
- In each of the 43 tables the row of value 4 becomes the row of Small with the result of Single; in the icon
  table with result 3, whose two picture slots (0x6105dd60, 0x6105f270; the empty picture 0x14ab in stock) get the
  icon's number.
- Pictures: the lookup 0x60d10ba1 (d0 = a number -> the place of its header's pointer) answers the numbers
  0x7e10 .. 0x7e13, above the 0x1d98 stock ones (`st_bitmap`): the icon (44 x 32), a yellow box, corners and a
  frame (29 x 29: 26 units on the AF points' grid of 51 x 37 pixels), in the run format and the colours of the
  stock pictures 0x435, 0x14e8, 0x15dc, 0x15e0.
- Boxes: where a target's box gets its picture and rect (0x60dc4c1d the AF target screen and the touch / focus
  state, 0x60dc5e42 live view, 0x60dc614f a third viewer) a `jmp` goes to `st_box_a/b/c`. For a stock picture of
  one target (0x14e8-ef, 0x15dc-df, 0x15e0-e3, 0x1850-54, 0x1aca-ce) with setting 1557 = 1, `st_shrink` gives
  ours and makes the rect 29 x 29 around its middle.
- Touch AF: after a touch the focus window is the touch frame's, by its slider's magnification: 213 x 160 (3x),
  128 x 96, 91 x 69, 64 x 48, 46 x 34 (14x), in two ladders of the AF driver (0x60663b61, 0x60664494). The 14x
  entries (0x60663b90, 0x606644cc: `mov 46,..; mov 34,..; bra`) go to `st_touch_a/b`: with the driver's
  small-target flag (0xa2787ab7) = 1 the window is 26 x 26, else the stock one. The other steps are stock.
- The touch frame on screen: 0x60e3e3b3 takes a rect (u16 x0, y0 at +0, +2; x1, y1 at +12, +14) into the
  live-view model's frame at model + 1580; its three callers (0x60e292bf, 0x60e33856, 0x60e3393a) get the rect
  from the imaging side, by the magnification (setting 1415) or as the frame in use. `st_frame`, a `jmp` over the
  routine's first 6 B, moves the rect's sides in by (46 - 26) / 2 of 46 and (34 - 26) / 2 of 34 while the flag is
  1, the AF driver's touch-frame state (0xa2787d86) is 1 and its magnification (0xa2787d84) is 1400.
- Code and pictures: `.st` 948 B at 0x600cb90c and `.stp` 584 B at 0x600cede0 in the resident image's unused 0xff
  run (16 B of 0xff kept on both sides). No RAM, no store into the loaded image.

## Measured (one E-P7, console, read only)

| State | 0xa2787d86 (touch frame) | 0xa2787d84 (magnification x 100) | Focus window 0xa2787cbc x 0xa2787cbe |
|---|---|---|---|
| Small, half-press | 0 | 100 | 26 x 26 |
| Small, after a touch, slider 14x (without st_touch_a/b) | 1 | 1400 | 46 x 34 |
| Small, after a touch, slider 3x | 1 | 300 | 213 x 160 |

The flag 0xa2787ab7 and setting 1557 read 1 in all three; the AF record's first byte (0x622bd2a4) 0.

## Open

1. Whether the smaller window changes what is focused, and whether focus is found as reliably as with Single:
   good and low light, S-AF, C-AF, touch AF, movie. By hand, Small and Single focused alike on one E-P7.
2. The focus window after a touch with Small at 14x, read back (`sys mem_get2 a2787cbc`, `.. a2787cbe`).
3. Whether the choice is kept over a restart, and the dial on the AF target screen.
4. Movie mode, the other picture shapes (3:2, 16:9, 1:1, 3:4).

The AF target screen's grid is the stock one of lines; its fields are Single's size.

The evaluation window applies to lenses that report their data; other lenses get 72 x 72 whatever the area is.
Going back to a firmware without this layer while Small is chosen: choose another area before or after.
