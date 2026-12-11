# spot_af: Spot Metering at the AF target

Status: camera-tested on one E-P7 (row, values, help text, the spot following the AF target); static checks in
`patches/spot_af/verify.py`.

The stock exposure code (0x60428b38) puts the spot of the three spot metering modes on the AF target when a
setting says so: 1075 (key 0x9681) for Spot, 1076 (0xf931) for Spot Highlight, 1077 (0xf941) for Spot Shadow. They
are stored, saved and reset like any setting (default 0), and no menu of this body lists them.

## What the layer does

- Shooting Menu 1 gets the row **Spot Metering** below Metering, with the values **Center** (0) and **AF Target** (1).
  It edits setting 1075.
- The reads of 1076 and 1077 in 0x60428b38 read 1075, so the row covers Spot, Spot Highlight and Spot Shadow.
- No code is added: three 12-byte operand changes, ten table entries, 144 B of data.

The row takes the page's records of row 685, an inline row the page carries and this body does not list (list A
entry, label, help, two value-list entries, value-column type). The help is an own text. The row list moves to `.spa` with 1075
after 1; the layer reads the list it finds, so it goes after high_res when both are built.

## Limits

- The spot follows the AF target under the stock code's own conditions (0x60428b38): a spot metering mode is set
  and setting 1598 is 0. With several AF targets or the touch frame the behaviour is the stock code's, not studied.
- The row greys out by setting 1075's stock rule (condition table 0x60adf518, conditions 0, 12, 13, 14, 16, 21, 57, 59).
- A full reset puts the row back to Center.
