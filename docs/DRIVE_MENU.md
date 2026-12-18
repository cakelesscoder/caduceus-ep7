# drive_menu: the sequential and Pro Capture modes' settings

Status: on one E-P7 the row is on page A2 and opens the page; the 14 rows show their values, the limiters'
number editors open, Pre-shutter Frames and the Max fps lists of Pro Capture work (below). Static checks in
`patches/drive_menu/verify.py`.

Layer `patches/drive_menu`, after `menu_a2`: data and 15 bytes of code changed in place (no code space). Page A2
gets the row **Drive Mode Customization**, which opens one page with the settings of six drive modes:

| Mode | Max fps | Pre-shutter Frames | Frame Count Limiter | Stock Max fps list | Stored value |
|---|---|---|---|---|---|
| Sequential L | 429 | | 1171 (number 1172) | 1 .. 10 | 5 |
| Sequential H | 430 | | 1173 (number 1174) | 10 .. 15; the layer: 4 .. 8, 8.7 | 8.7 |
| Silent L | 768 | | 1167 (number 1168) | 1 .. 10, 15, 18; the layer: 1 .. 6, 6.3, 7 .. 10, 15 | 6.3 |
| Silent H | 769 | | 1169 (number 1170) | 15 / 20 / 30 / 60 | 15 |
| Pro Capture L | 1159 | 1165 | 1161 (number 1162) | 10 / 15 / 18; the layer: 1 / 5 / 10 | 5 |
| Pro Capture H | 1160 | 1166 | 1163 (number 1164) | 15 / 20 / 30 / 60; the layer: 1 / 5 / 10 / 15 | 11 |

## What the firmware has

- Screens (14, 35) .. (14, 40), one a mode, with 2CNL kinds 35 .. 40 (column modes 108 .. 113, item records of
  keys 22 .. 27). No list of this body has a transition to any of the six.
- The six pages' row lists (0x61150302), list A entries (0x6114b238) and item records (0x611bd6bc, 0x611cae28)
  lie one after another, 14 rows in all.
- Item keys 26 / 27 have a value drawer (0x60e8a975, table 0x611c3ec4): for each row it draws it first writes
  the numbers of Pre-shutter Frames and of the limiter, L's with key 26 and H's with key 27; a row that is none
  of the six Pro Capture rows gets no value. Keys 22 .. 25 have no drawer.
- Max fps is stored in tenths of a frame per second. A setting's validator record (0x604cc98c + 20 x 1065 / 1066)
  names the values it takes; the menu draws a list entry of another value empty.
- The Pro Capture limiter's number opens in screens (8, 444) / (8, 445): actuator 13, viewer kinds 0x56 / 0x57
  (one class, 0x60e9cacf, layout 219). The sequential modes' limiters have screens (8, 48) .. (8, 51) with viewer
  kind 0x61 (0x60e9c1ca, layout 89).
- The strings "L fps" / "H fps" of the modes (0x4a1, 0x57a, 0xa33, 0xa34) name the mode with a symbol that this
  body draws as another one; so do the frame rate rows' help strings (0x578, 0x57b).

## What the layer does

- Screen (14, 35) takes all 14 rows: the counts of column mode 108 and of its list A, a list B with the six
  limiters' transitions (in the list B that 2CNL kind 85 had before `menu_a2`), and item key 26, whose entry in
  both menu trees gets the 14 records and the title of key 22. The other five pages get no list B.
- The value drawer picks L's or H's numbers by the row it draws (bit 1 of the row id) and draws the plain value
  of a row that is none of the six: two code edits in place, 12 and 3 bytes. Row 1166's entry in the table of
  the keys' rows gets key 26.
- The six Max fps rows get their drive mode's name as the label (strings 0x439, 0x435, 0xa05, 0xa04, 0xc46,
  0xc45, in every language table).
- One of page A's row records that no page of this body lists, 5083 (no value column), becomes row 5090 in both
  menu trees: label and help are texts of the layer's (label kind 5, English), in the two list Bs the six pages
  had; in page A's lists B and C a transition to screen (14, 35). Page A2's row list gets the row at its end.
- The Max fps lists of Pro Capture (value and popup list of both trees) and the two validator lists hold
  1 / 5 / 10 and 1 / 5 / 10 / 15 fps; the entries with their labels are those of row 768's list.
- The Max fps lists and validator lists of Sequential H and silent L hold 4 / 5 / 6 / 7 / 8 / 8.7 and
  1 .. 6 / 6.3 / 7 .. 10 / 15 fps, so the stored values have an entry. 8.7 and 6.3 get label texts of the
  layer's, after the row's label.
- Screens (8, 444) / (8, 445) get the viewer of screens (8, 48) / (8, 49).

## Camera (one E-P7, M.Zuiko 8-25mm F4 PRO, 1/250 s)

| Test | Result |
|---|---|
| The page with 14 rows | scrolls; every row shows its value; the limiters' editors and the lists open |
| The page with item key 22 (no drawer) | Pre-shutter Frames and the Frame Count Limiter of Pro Capture L and H show no value; the other rows do |
| Max fps labels 0x4a1 / 0x57a / 0xa33 / 0xa34 | the mode's symbol shows as another one |
| Sequential H, Silent L with the stored values 8.7 and 6.3 and the stock lists | the value is empty (no list entry) |
| The same with the layer's lists | the rows show their value |
| Sequential L at Max fps 1 | the burst runs at that rate |
| Pro Capture L, 10 frames before the press, Max fps 10 | the first frame is 1 s before the full press |
| Pro Capture L at the stock values 10, 15, 18 | 9 to 10 frames in a clock second at each |
| Pro Capture H at the stock values 15, 20, 30, 60 | 5, 7 or 8 hundredths of a second between frames at each (a stopwatch in the frame): about 15 fps |
| Pro Capture burst length, RAW and JPEG | 9 to 10 (L) or about 15 (H) fps for the first 18 to 20 frames, then 2 to 3 fps; the burst ends at 25 frames with the stored limiter (on, 25) |
| Stock limiter editor of Pro Capture (viewer 0x56) | the title and no number; up / down change the number by 10 |
| Limiter editor with viewer 0x61 | shows and edits the number |
| Max fps lists of the layer without the validator lists | only 15 fps (in both lists) is drawn; with them all entries show and hold |

Not tested: the rate of Sequential H and the silent modes at another Max fps value, the rate of Pro Capture at
1 and 5 fps, a limiter's count ending a burst of the sequential modes.
