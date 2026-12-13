# menu_a2: Custom Menu pages A1 and A2

Status: on one E-P7 the page is on the tab with its title, its "A2" icon and its five rows, and every row opens
its value column or picker. C-AF Lock's column shows the scale with its two arrows, the marker follows its ticks,
and the value holds over a restart. Page A's title "A1. AF/MF", the "A1" icon, the two icons under the cursor and
the settings' effect are not camera-tested (without the cursor's icons the page under the cursor shows "A" on
green for both pages). Static checks in `patches/menu_a2/verify.py`.

Layer `patches/menu_a2`, data only (86 bytes in 29 edits of the main program, five bitmaps of the OSD component,
no code space). Page A is titled **A1. AF/MF**. The Custom Menu tab gets an eleventh page,
**A2. AF/MF**, after A, with five rows of page A's records that page A's row list leaves out:

| Row | Setting | Opens |
|---|---|---|
| AF Scanner | 1101 | picker (8, 44) |
| C-AF Lock | 598 | value column |
| MF Clutch | 1039 | value column |
| Bulb/Time Focusing | 169 | value column |
| AF Area Pointer | 570 | picker (8, 43) |

## What the firmware has

A Custom Menu page is a page id on the tab (column mode 84, list 0x61150a64) with an entry in each of these tables,
all searched by page id:

| Table | Entry | Gives |
|---|---|---|
| 0x61147a98, 0x61147bb8 (12 x 24 B) | `{page, 0x60ddc3c1, 15, 1, 0, 1}` | the tab's transitions (lists B and C of 2CNL kind 66): open the page |
| 0x6114d128 (16 x 8 B) | `{page - 3323, target}` | the cases of 0x60ddc3c1: the page's column mode; the page opens when one of the mode's rows is available |
| 0x61158180 (15 x 12 B) | `{page, 2CNL kind, fn}` | the page's 2CNL record |
| 0x6117eb7a (11 x 4 B) | `{page, column mode}` | the rows the viewer draws |
| 0x6117b278 (12 x 12 B) | `{page, 0, label}` | the title |
| 0x611610d8 (14 x 8 B), 0x6117eba6 (11 x 6 B) | `{page, icon, icon, ..}` | the page's icons in the strip: 1 .. 11 for the open page, 15 .. 25 for the others |
| 0x6117e994, 0x61160f34 (24 x 20 B) | `{page, n, title, .., row records, ..}` | the two menu trees: each row's label, help and value lists |

The ten pages of this body have all of them. Two more pages are in the firmware:

- **5076 "H. EVF"** has every entry (2CNL kind 85, column mode 102 with the rows 591 and 3565) and is not on the
  tab's list.
- **5072 "A2. AF/MF"** has a node in both trees, with page A's 20 row records, and nothing else.

The icon strip has 8 places, each with a list of 11 bitmaps for the open page (from 0x60fd9dc8, 200 B a place) and
one for the others (from 0x60fda408); a second layout has the same lists (0x6100ec8c, 0x6100e64c). Icon numbers
1 .. 10 (15 .. 24 for the pages that are not open) are A, B, C1, C2, D1, D2, E, F, G, H; the eleventh entries name
the placeholder bitmaps 4791 and 4770. On the camera a page with the numbers 2 / 16 shows "B", and one with 11 / 25
shows "A" whatever bitmaps the eleventh entries name. The strip shows the tab's pages eight at a time (0x60df5cb6),
so a place holds one page of each eight. The OSD has the lineage's letters A1 .. J2 in the open pages' set
(4773 .. 4793), which no list names.

C-AF Lock (598) and Battery Warning Level (277, on no page of this body) are the two rows with value-column type 2
(table 0x61161198): a scale of five steps between two labels. Its layout has two copies with the same data items
(0x12a0 the scale, 0x12a1 .. the marker's five places, bitmap 4804): the copy at 0x610fe8a4 names the scale bitmap
631 ("+2 .. -2", 64 x 290), the copy at 0x610dc1f4 the placeholder 1712. With the placeholder the camera draws the
end labels, the value and the marker; with 631 also the scale. 631 has a "Hi" badge above and a "Lo" badge below
the ticks (rows 1 .. 26 and 263 .. 288), which the camera draws next to C-AF Lock's labels.

The tab's column takes the key-0 record of its mode (0x60de2628 compares the key with 0); the list of the key-11
record that follows (20 page ids from 0x61150a78) is not read.

## What the layer does

- 5076's entries become 5072's: both transitions, the case of 0x60ddc3c1, the 2CNL kind, the column mode, the title
  (string 0xb70) and the icon numbers (page A's, 1 / 15).
- Pages A and 5072 are the tab's first two pages, so the strip shows them at its first two places. In those places'
  lists (four a place, two a layout) number 1 names bitmap 4773 ("A1") / 4774 ("A2") for the open page and 4793 /
  4775 for the others; the tab's ninth and tenth pages, the places' other pages, have the numbers 8 and 9 (23 and
  24). Page A's title in the title table and both tree nodes is string 0xb6f ("A1. AF/MF", in every language
  table). A third list of each place holds the icon of the page under the cursor (dark on green: 7231 "A",
  4734 .. 4738, 7232, 4744, 6753, 7233, placeholder 4749); there number 1 names 4745 / 4746, two bitmaps of that set
  no list names, redrawn in place: the pixels the set's ten icons share, the set's most frequent index elsewhere,
  and the "A1" / "A2" glyph in index 16. 4793 ("J2") and 4775 ("A3") are each
  redrawn in place as "A1" / "A2" of the other set: 4773's / 4774's glyph, moved as the two sets' "B" differ, each row filled with
  the index that row of the other set's "A" (7234) uses most.
- The 2CNL record of kind 85 (0x6114c330) gets page A's lists A, B and C, so the rows open what they open on page A.
- The scale's entry at 0x610dc1f4 names bitmap 631, and 631 is redrawn in place with an up and a down arrow for the two
  badges: the end arrows of the scale bitmap 2992, filled in 631's index, from column 14 (the other row of this column type,
  Battery Warning Level, is on no page of this body).
- Column mode 102's row list (RAM 0x61fc2514, .data image 0x6025a7d4) holds the five rows; its record 0x61150ba4
  counts 5. The 36 slots after the stock list's two hold copies of other bodies' lists that nothing points at.
- The tab's list is 3324, 5072, 3325, .. (11 ids, count at 0x61150ad6); its last id lies in the first slot of the
  key-11 list.

Rows 1101, 598 and 1039 have no row in the grey-out table 0x60adf518; 169 and 570 have one.
