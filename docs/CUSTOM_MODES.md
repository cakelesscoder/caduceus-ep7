# custom_modes: Custom Modes C1 - C3

Status: on one E-P7 the page is behind Shooting Menu 1's Reset row; assigning the current settings to C1,
recalling C2 and then recalling C1 brings C1's settings back; the reset dialog works from the page, and a reset
clears the custom modes. "Custom Mode C1" - "C3" are in the Button Function picker with their help, can be assigned,
and a press of the button recalled the mode in one of two tries (below). Static checks in
`patches/custom_modes/verify.py`.

Layer `patches/custom_modes`, data only (no code space).

## What the firmware has

| Screen | 2CNL kind | Rows | Opens |
|---|---|---|---|
| (14, 2) | 128 (mode 121) | Reset 10003, Assign to Custom Mode 5093, Recall from Custom Mode 5094 | (8, 7) / (8, 12); (14, 3); (14, 4) |
| (14, 3) | 2 (mode 0) | Custom Mode C1 - C3: 3000 - 3002 | the confirm screens (8, 8) - (8, 10) |
| (14, 4) | 3 (mode 1) | 3000 - 3002 | the confirm screens (8, 14) - (8, 16) |

No list of this body has a transition to (14, 2). The Reset row of Shooting Menu 1 (2CNL kind 62, lists B and C)
opens the reset dialog (8, 133).

The main program names a back end for stored sets: `MYSET_1` .. `MYSET_4` in the button function names,
`LOAD_CMD_MYSET` / `LOAD_CMD_MYSET_SHORTCUT` / `LOAD_CMD_RESTORE`, `REGIST_MYSET_CMP`, `loadCustom:MyMode`, and a
console usage text with `save` / `clear` / `load` / `get bank no`. It was not traced; the camera test above is what
shows that assign and recall work.

## What the layer does

- Shooting Menu 1's Reset row opens screen (14, 2).
- The Reset row of (14, 2) opens (8, 133), the dialog this body's menu opens, in both lists.

## Button functions

- The function table 0x60f38af8 has the codes 3470 - 3473 with the actions 3 - 6 (`MYSET_1` .. `MYSET_4`). The
  handler 0x60ce3739 takes the slot from the action; the first press asks the slot's validity (and returns when it
  has none), then changes to mode 16 + slot and notes the slot in 0x61fb0be8; a press of the same function with a
  slot noted ends it (0x60ce3885).
- No button's list of codes has them, and the Button Function screen's tables have no entry for them: the picker's
  labels 0x611d78cc and helps 0x611d7b9c (43 each) and the rows' value labels 0x611baf8c / 0x611c86f8 (44 each).

The layer offers 3470 - 3472 as "Custom Mode C1" - "C3" (strings 0xade - 0xae0, help 0xc4e "Recall from Custom
Mode", all in every language table):

- before Off in the list of settings 47 / 48 / 49 (the `buttons` layer's shared list, 26 of 36 codes) and, with
  `lens_fn`, in setting 56's (28 of 29);
- with the entries of three codes that no list of this body's buttons has, 453 View Selection, 770 S-OVF and 285
  Backlit LCD, in the four tables: each entry gets the code and a string label. The value labels are label kind 5
  (own text) with "C1" / "C2" / "C3", the ends of texts the image has at 0x60716ddd / 0x60716de1 / 0x60716de5: the
  value column is narrower than "Anwendermodus C2".

Camera: with the picker label and help only, the entries are in the picker and can be assigned, the row then shows
no value, and a press did not recall the mode; in a second try (after assigning the mode again) it did. With the
strings as value labels the row shows the German name cut at its left end; with the short texts it shows "C1" etc.

Not tested: a custom mode after a restart, which of the two resets clears the modes, movie / AUTO / scene modes
(rows 5093, 5094 and 3000 - 3002 have rows in the grey-out table 0x60adf518), what a press does while the mode
is active.
