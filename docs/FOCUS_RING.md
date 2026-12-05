# focus_ring: Focus Ring on Custom Menu A

Status: built and checked statically (`patches/focus_ring/verify.py`); on one E-P7 the row shows and takes both
values. With a Panasonic lens the ring's direction did not change; an Olympus lens was not tried.

Custom Menu A (AF/MF) gets the stock row **Focus Ring** (setting 38, key 0x8481: the direction of the focus ring),
which the E-P7 does not list. Data only.

The lens module keeps a copy of the setting in its state (0x606d4880, next to other lens parameters) and compares
the two to see a change (0x606bca98); no place was found where the body turns the ring's pulses round itself. The
direction therefore looks like a parameter the body hands to the lens, which would explain a lens of another maker
ignoring it [inference].

The page already holds the row's records: label, help and value list in both menu trees (0x6117d824, 0x6115fd28),
the inline entry in list A of the page kind (0x6114ad58) and the entry in the Custom Menu viewer's table of
value-column types (0x61161198). Only the row list of the page (record 0x61150b5c, column mode 87) leaves it out.
The layer reads the list as it finds it, adds the row at the end and points the record at a read-only copy in `.fra`.

Other rows the page carries and does not list: AF Scanner (1101), Bulb/Time Focusing (169), AF Area Pointer (570),
C-AF Lock (598), AF Limiter (1149), Preset MF distance (1303), AF Targeting Pad (1427), MF Clutch (1039), AF Focus
Adj. (578; listed on a camera it was greyed out).
