# peaking_page: the stock peaking page behind Peaking Color

Status: camera-tested on one E-P7 (the page opens from Peaking Color and its settings work); static checks in
`patches/peaking_page/verify.py`.

The firmware has a peaking settings page, screen (14, 84) (2CNL kind 114, record 0x6114c594), that nothing on the
E-P7 opens:

| Row | Setting | Values | Opens |
|---|---|---|---|
| Peaking Color | 566 | White, Black, Red, Yellow | (8, 189) |
| Highlight Intensity | 756 | Low, Normal, High | (8, 322) |
| Image Brightness Adj. | 757 | Off, On | (8, 323) |

Custom Menu C's row Peaking Color opens the colour picker (8, 189) directly. The layer changes the group and key of
that row's two transitions (0x61148664 in list B, 0x611487fc in list C of 2CNL kinds 73 / 74) to (14, 84), so OK on
the row opens the page; the colour picker is then one step further, behind the page's own Peaking Color row. Data
only, 16 bytes, no code space.
