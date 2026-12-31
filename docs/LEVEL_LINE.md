# level_line: a level line in place of the level gauge

`patches/level_line`, after grid_page. State: `verify.py`. On one E-P7 (menu in German) the row sets the style and the line
stays level in landscape and in portrait, redrawn every 200 ms; upside down it leaned the wrong way with the
sign of landscape, and the build with that form's angle negated is not run on a camera.

Ported from `feature_level_line` of Caduceus for the E-M10 Mark IV (hessius/Caduceus-EM10IV, pull request 215,
Apache-2.0), where it ran in an emulator only. The landscape line's routines are that module's with the E-P7's
addresses. The setting, the menu row and the line in portrait are this layer's.

## Use

Menu > Custom Menu C1 > Grid Settings > **Level Gauge**: Style 1 is the stock gauge, Style 2 the line. Then INFO
until the display with the level gauge shows:

- a line through the middle of the screen stays level while the camera rolls; fixed marks at both ends show the
  camera's own horizontal. Landscape and upside down: across the screen, 2 x 240 px each side. Portrait: up the
  screen, 2 x 200 px each side;
- white, green within 0.3 degree; steps of 0.2 degree; it stops at 20 degrees;
- while the reading is not settled the last line stays.

The stock gauge's second bar (pitch) is not shown with the line.

The setting is the firmware's Apply Settings to EVF (1120), which this body has no use for: stock code reads it
only while the display is the viewfinder (0x60e3251e, 0x60e32a76). It is stored and reset as any menu setting.

## How it works

- A widget's picture is a pointer to a pointer to a header. The gauge's bar widget gets `ll_ptrs[step]`, in
  portrait `ll_ptrs_v[step]`: twice 201 pointers to an empty header (format 10, no pixels) of 520 x 180 and of
  180 x 460. The icon draw routine hands that pointer on;
  `ll_draw` turns it into the step and the kind and draws with the firmware's clipped fill (`fill_rect`); for the
  upright line each box is turned a quarter about the middle (`ll_fill`).
- The gauge builder (0x60e3b06b, every pass of the live-view model loop on that display) has the roll in 0.1
  degree at (18,sp) and the other angle at (16,sp); in the portrait forms it has swapped the two, so the roll is
  at (16,sp) there. With the setting at 1 and a form 2..9 (2 landscape, 3 and 4 portrait, 5 upside down, 6..9 the
  same while not settled) `ll_model` writes form 2, 3, a mark (0x4c level, 0x4d upright), the step and 0 into
  bytes 0 and 5..8 of the gauge's 11 bytes, so the stock compare (topic 77, 11 B at panel + 1020) sends them when they change.
- The gauge panel (0x60db768f) switches over the form. `ll_panel` takes form 2 with the mark: it hides the stock
  gauge's widgets (0x60db88dd) and gives the bar widget (panel + 908) the box, palette 6 and the picture. Any other
  form gives the widget back (no picture, palette 15, hidden) before the stock switch.
- No RAM: the state is the model's bytes and the widget's picture pointer.
- Menu, data only: the Grid Settings column mode (120) lists its third row again; the string numbers of that
  row's label, values and pop-up in both menu trees become Level Gauge (0x362), Style 1 / Style 2 (0x62f / 0x630)
  and Line up the image (0x4f8).

## Facts it rests on

Each address is the E-M10 Mark IV module's, carried to the E-P7 1.1 image by matching code (the same bytes around
the place but for addresses) and then compared instruction by instruction:

| What | E-P7 | Compared |
|---|---|---|
| Gauge builder; hook `mov 5,a1; add a2,a1; mov 3,d0` | 0x60e3b06b; 0x60e3b0f7 | the whole routine, 134 instructions |
| Gauge panel; hook `movbu (1020,a2),d0; cmp 0,d0`; its `ret [a2],8` | 0x60db768f; 0x60db7690; 0x60db76ed | the routine and the 2,291 instructions after its start |
| Hide the gauge's widgets | 0x60db88dd | the whole routine, 46 instructions |
| Icon draw; hook `mov (20,sp),a1; exth d3; mov (16,a1),d1` | 0x60d09f84 | 43 instructions from 0x60d09f82 |
| Widget: picture, palette, visible, icon, box | 0x60d48dbf, 0x60e847ae, 0x60e84549, 0x60e8456d, 0x60e8465e | the place, and the register list and frame of every stock call |
| Clipped fill: offset, intersect, fill | 0x60d10d06, 0x60d10c63, 0x60d0ca9a | the same |
| Pointer to the stock bar's box | 0x61fbefd4 | the operand at the matching instruction 0x60db7706 |
| Palettes 6 and 15 (table 0x61122904): index maps | 0x6111f944, 0x61120244 | all 256 bytes each |
| Settings getter (d0 = key, d1 = index, a0 = 0) | 0x6005e971 | the place; `[d2,d3],12` in all 2,307 stock calls |

Setting 1120: key 0x5281 (table 0x604d6c14), two values (0x604d1be4); item-info records 0x611bfdd8 and 0x611cd544
with value lists of their own; pop-up (8, 104) with title 0x611dab00, values 0x611dab08, helps 0x611dab20.

The six bytes at each hook are the same on both bodies.

## Not known before a camera run

1. Upside down with the angle negated (`NEG` in `build.py`, one bit per form).
2. Whether the setting holds over a restart and a reset.
3. The colours: palette 6's entries 0x53 (white), 0x07 (green), 0x2b (dark) are index maps equal to the other
   body's; the colours behind them are not read.
4. Movie mode and HDMI.

The line is redrawn at the gauge builder's rate, every 200 ms.

## Space

In the resident image's unused 0xff run 0x600c8010–0x600d0000, 16 B of 0xff kept on both sides of each: `.ll`
1,176 B at 0x600ce50c (code, `ll_tan`, `ll_geo`), `.llp` 828 B at 0x600cc314 (`ll_ptrs`, `ll_hdr`), `.llq` 828 B at
0x600cfa4c (`ll_ptrs_v`, `ll_hdr_v`). Hooks: 6 B each at 0x60e3b0f7, 0x60db7690, 0x60d09f84 (section 6). Menu: 15
string numbers and one row count.
