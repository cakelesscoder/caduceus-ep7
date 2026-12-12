# New atlas entries: Keystone Compensation on a button, and the menu conditions that lock rows with it. E-P7 1.1.
# Stock code only. Same structure as atlas_data.py: E(addr, name, kind, subsystem, conf, sig, notes, source).
# Merged by gen.py. Not repeated: btn_dispatch 0x60cc872f, btn_func_table 0x60f38af8.
u = 'ui'
SRC = 'docs/BUTTONS.md §4e'

E(0x60cc8f0c, 'keystone_btn_toggle', 'func', u, 'C', '', 'Button action 32 (function code 686), short press: in the adjustment view leaves it (0x60cc91c7), else enters (keystone_enter). Keystone (sid 685) stays 1. Called at 0x60ce1277', SRC)
E(0x60cc91fd, 'keystone_enter', 'func', u, 'V', '', 'If sid 685 is 0: sets 685 and 686 to 1 (0x60cc8e76, 0x60cc8e69). Then keeps the view setting (28 or 452) at 0x6233b7b4 / 0x6233b7b8 and sets it to 18, the adjustment view', SRC)
E(0x60cc8edb, 'keystone_btn_off', 'func', u, 'C', 'a0, a1', 'Button action 32, long press: with sid 685 = 1 leaves the adjustment view if shown and clears 685 and 686 (0x60cc8e8f, 0x60cc8e83). Called at 0x60ce1374 from the second key handler\'s action switch (0x60ce12e2) [I: that handler is the long press\'s]', SRC)
E(0x60829680, 'menu_pred_keystone', 'func', u, 'V', '-> d0 0 / 1', 'Menu grey-out predicate 27: sid 685 == 1. In the condition lists of rows 267 Multiple Exposure, 478 interval, 5011 anti-shock', SRC)
E(0x6082969b, 'menu_pred_drive_high_res', 'func', u, 'V', '-> d0 0 / 1', 'Menu grey-out predicate 60: the drive (3281, through 0x602afa81) is 36, High Res. In the condition list of row 157 Image Stabiliser', SRC)
