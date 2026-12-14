# grid_page: Grid Settings on Custom Menu C1

Status: on one E-P7 the page opens from C1 and Display Color changes the grid's colour; the colour holds over a
restart; a basic reset leaves it, a full reset clears it. Static checks in `patches/grid_page/verify.py`.

Layer `patches/grid_page`, data only (19 bytes in 12 edits, no code space). On page C1 the row **Displayed Grid**
becomes **Grid Settings**, which opens a page with Display Color and Displayed Grid.

## What the firmware has

- Screen (14, 56), 2CNL kind 127 (0x6114bf40), column mode 120 (0x6115067c): Display Color 1118 (two presets, each
  with an editor, screens (8, 432) / (8, 433)), Displayed Grid 155, Apply Settings to EVF 1120 ((8, 104)). No list
  of this body has a transition to it.
- Page C's 19 row records hold rows no page of this body lists; Multi Function Settings (5034) is one, without a
  value column and without a row in the grey-out table. Its transitions in page C's lists B and C open (8, 236).
- C1's row list (column mode 91): 3452, 3390, 36, 460, 155, 566.

## What the layer does

- The record of row 5034 in both menu trees becomes row 5092: label "Grid Settings" (string 0xca0, in every
  language table), the help of row 155.
- Its two transitions get the row id and the screen (14, 56).
- C1's row list has row 5092 in row 155's place.
- Column mode 120 lists its first two rows; the third is the EVF's.

Not tested: both colour presets and their editors, movie / AUTO / scene modes.
