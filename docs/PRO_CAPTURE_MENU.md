# pc_menu: the Pro Capture settings pages

Status: on one E-P7 the two rows are on page A2 with their help texts and open their pages; Pre-shutter Frames,
the Max fps lists and the Frame Count Limiter's number editor work (below). Static checks in
`patches/pc_menu/verify.py`.

Layer `patches/pc_menu`, data only (260 bytes of the main program, no code space), after `menu_a2`. Page A2 gets
two rows, **Pro Capture Low** and **Pro Capture High**, each opening that mode's settings page:

| Setting | Pro Capture L | Pro Capture H | Stock list | The layer's list |
|---|---|---|---|---|
| Max fps | 1159 | 1160 | 10 / 15 / 18; 15 / 20 / 30 / 60 | 1 / 5 / 10; 1 / 5 / 10 / 15 |
| Pre-shutter Frames | 1165 | 1166 | 0 .. 14 | stock |
| Frame Count Limiter | 1161 (number 1162) | 1163 (number 1164) | Off / On, number | stock, with another editor |

## What the firmware has

- Screens (14, 39) and (14, 40) with 2CNL kinds 39 / 40 (column modes 112 / 113, item records of keys 26 / 27).
  The same family has the pages of the sequential modes' frame rates, (14, 35) .. (14, 38). No list of this body
  has a transition to any of the six.
- Max fps is stored in tenths of a frame per second. A setting's validator record (0x604cc98c + 20 x 1065 / 1066)
  names the values it takes; the menu draws a list entry of another value empty.
- The limiter's number opens in screens (8, 444) / (8, 445): actuator 13, viewer kinds 0x56 / 0x57 (one class,
  0x60e9cacf, layout 219). The sequential modes' limiters have screens (8, 48) .. (8, 51) with viewer kind 0x61
  (0x60e9c1ca, layout 89).
- The help strings of the two Pro Capture modes (0xd33, 0xd34) are empty in every language table but English and
  Japanese. The frame rate rows' help (0x578, 0x57b) names its mode with a symbol that this body draws as an art
  filter's.

## What the layer does

- Two of page A's row records that no page of this body lists, 5083 and 1413 (both without a value column), become
  rows 5090 and 5091 in both menu trees: label "Pro Capture Low" / "Pro Capture High" (strings 0xc46 / 0xc45, in
  every language table), a help text of the layer's (label kind 5, English), and in page A's lists B and C a
  transition to screen (14, 39) / (14, 40). The texts lie in the list B that 2CNL kind 85 had before `menu_a2`.
- Page A2's row list gets the two rows at its end.
- The Max fps lists (value and popup list of both trees) and the two validator lists hold 1 / 5 / 10 and
  1 / 5 / 10 / 15 fps; the entries with their labels are those of row 768's list.
- Screens (8, 444) / (8, 445) get the viewer of screens (8, 48) / (8, 49).

## Camera (one E-P7, M.Zuiko 8-25mm F4 PRO, 1/250 s)

| Test | Result |
|---|---|
| L, 10 frames before the press, Max fps 10 | the first frame is 1 s before the full press |
| L at the stock values 10, 15, 18 | 9 to 10 frames in a clock second at each |
| H at the stock values 15, 20, 30, 60 | 5, 7 or 8 hundredths of a second between frames at each (a stopwatch in the frame): about 15 fps |
| Burst length, RAW and JPEG | 9 to 10 (L) or about 15 (H) fps for the first 18 to 20 frames, then 2 to 3 fps; the burst ends at 25 frames with the stored limiter (on, 25) |
| Stock limiter editor (viewer 0x56) | the title and no number; up / down change the number by 10 |
| Limiter editor with viewer 0x61 | shows and edits the number |
| Max fps lists of the layer without the validator lists | only 15 fps (in both lists) is drawn; with them all entries show and hold |
| Help strings 0x578 / 0x57b on the rows | the mode's symbol shows as ART 1 / ART 5 |

Stored values of an unpatched camera: Max fps 5 (L) and 11 (H) fps, 6 frames before the press, limiter on at 25.
Not tested: the rate at 1 and 5 fps, the limiter's count ending a burst.
