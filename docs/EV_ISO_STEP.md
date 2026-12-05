# ev_iso_step: EV Step and ISO Step on Custom Menu D

Status: camera-tested on one E-P7 (both rows show, the new steps can be chosen and are used); static checks in
`patches/ev_iso_step/verify.py`.

Custom Menu D (Exp/ISO/BULB) gets two stock rows the E-P7 does not list:

| Row | Setting | Values | Read by |
|---|---|---|---|
| EV Step | 64 (key 0x8bea) | 1/3, 1/2, 1 EV | settings code that rebuilds the exposure, compensation and bracket value lists (11 key loads) |
| ISO Step | 141 (key 0x96f2) | 1/3, 1 EV | 1 key load |

Data only. The page already holds the rows' records: label, help and value list in both menu trees (0x6117df2c,
0x61160430), the inline entries in list A of the page kind (0x6114ae6c) and the entries in the Custom Menu viewer's
table of value-column types (0x61161198; a row without one gets a bare value box in place of the drop-down list).
Only the row list of the page (record 0x61150b7c, column mode 93) leaves them out. The layer reads the list as it
finds it (min_ss adds Lowest S/S there), puts EV Step after Exposure Shift and ISO Step at the end, and points the
record at a read-only copy in `.evs`. The page then has seven rows, the most a page draws.
