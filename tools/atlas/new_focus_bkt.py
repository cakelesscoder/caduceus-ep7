# New atlas entries from the layer focus_bkt (patches/focus_bkt). E-P7 1.1. Stock code and data only.
# Same structure as atlas_data.py: E(addr, name, kind, subsystem, conf, sig, notes, source). Merged by gen.py.
# Not repeated: sid_get 0x602cbc0a, prop_get 0x6005e971.
af, ui, ln = 'af', 'ui', 'lens'
SRC = 'patches/focus_bkt/build.py'

# ---- the focus planner ----
E(0x6065ff16, 'fcs_calc_focus_bracket_info', 'func', af, 'C', 'a0, a1 two outs; called from 0x606a495f', 'Plans a bracket\'s focus positions: runs when key 0x9331 (setting 1333, focus stacking) is 1 or key 0x96e2 (setting 1542) is non-zero; frames before / after the focus point from 0x6071688b; the step from the lens\'s focus table (lens record +9433, rows of 64 B, indexed by bytes +8 / +9), its value at +1764, the aperture block 0xa271c5d0 and the focus differential (key 0x9731, setting 865); positions to 0x622beb10, order to 0x622beb00, step to 0x622beb2e. Camera: with 1542 at 8 and a Panasonic lens, step 475 at differential 5, 8 positions one step apart, the lens moved', SRC)
E(0x6065fefa, 'fcs_focus_bracket_reset', 'func', af, 'V', '`call ..,[],4`', 'Clears the planner\'s 56 B from 0x622beafe and sets 0x622beb32 = 0x8000; called from the focus state code 0x606ca209..0x606cb9b6', SRC)
E(0x622beafe, 'fcs_bracket_state', 'data', af, 'C', '56 B', '+0 u16 frames planned since the reset, +2 order (u8 per frame), +0x12 positions (u16), +0x30 u16 step, +0x32 u8 done flag, +0x34 u16 base position. All zero apart from +0x34 = 0x8000 while the planner has not run (camera)', SRC)
E(0x6071688b, 'fcs_bracket_split', 'table', af, 'V', 'u8 pairs at +2n-2, n 3..15', 'Frames before and after the focus point per frame count (stock 2 / 5 for 8, 5 / 9 for 15); the n = 15 pair is also the value for counts outside 3..15', SRC)
E(0x602af697, 'seq_focus_plan_mode', 'func', 'seq', 'V', 'a0 a record -> d0', '0 when key 0x96e2 is 0 or the record\'s +0 is 2, else 2 for shooting modes 207 / 216 (byte +8), else 1', SRC)

# ---- the lens's identity ----
E(0x601f4316, 'lens_id_bytes', 'func', ln, 'V', '-> a0 = lens record + 1092', 'The mounted lens\'s ID bytes: +0, +1 the maker (0, 0 Olympus; 2 or 3, 0 Panasonic / Leica), +2, +3 the model (0x1019 = 12-40 PRO as on other bodies)', SRC)
E(0x601f4694, 'lens_is_olympus', 'func', ln, 'V', '`call ..,[],4` -> d0', '1 when the lens maker bytes are 0, 0. 23 callers, three in the focus code (0x606d2e9d, 0x606d4920, 0x606d681e) each followed by model lists', SRC)
E(0x601f46dc, 'lens_is_panasonic', 'func', ln, 'V', '`call ..,[],4` -> d0', '1 when the maker byte is 2 or 3 and the next 0. 10 callers', SRC)
E(0x601f46c4, 'lens_is_maker1', 'func', ln, 'V', '`call ..,[],4` -> d0', '1 when the maker bytes are 1, 0. One caller 0x60200447', SRC)
E(0x6019c9fc, 'lens_focus_tables', 'table', ln, 'V', '13 x {u32 id, u32 table}', 'Built-in focus tables for the lenses 0x1001..0x1017; 0x601f53c6 copies the mounted lens\'s into lens record +9433, 0x601f5375 the lens\'s own data', SRC)

# ---- UI ----
E(0x6114c6d8, 'focus_bkt_page_2cnl', 'data', ui, 'V', '2CNL {124, 3, mode 139, A 0x6114b154 (4), B 0x61146d8c (3), C 0, 0}', 'The Focus BKT page: rows 1332, 862, 865, 1086. ▶ on 862 / 1086 opens the pickers (8, 366) / (8, 424); 865 (focus differential) has only its inline list A entry, whose list holds the current value alone (camera, Panasonic lens)', SRC)
E(0x60ccf98c, 'ui_setting_set', 'func', ui, 'V', 'd0 setting, d1 value; `call ..,[d2,a2],20`', 'The menus\' setter, as the MF-clutch bracket code uses it for setting 859', SRC)
