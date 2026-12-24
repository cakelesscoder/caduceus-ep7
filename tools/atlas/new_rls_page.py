# New atlas entries: release priority and the menu tables behind a row's list. E-P7 1.1. Stock code and data only.
# Same structure as atlas_data.py: E(addr, name, kind, subsystem, conf, sig, notes, source). Merged by gen.py.
ui = 'ui'
SRC = 'docs/RLS_PRIORITY.md'

E(0x6018fabd, 'saf_ae_timing_by_rls_priority', 'func', 'af', 'C', '', 'Picks the S-AF AE timing (texts SAF_AE0 .. SAF_AE2): in AF mode 0 / 3 (S-AF, S-AF+MF) by key 0x8df1 (setting 79, Rls Priority S), in 1 / 4 (C-AF, C-AF+TR) by 0x8e01 (setting 80, Rls Priority C) [camera: 79 On releases without focus in S-AF; 80 Off holds the release in C-AF]', SRC)
E(0x606d35e1, 'release_reads_rls_priority', 'func', 'shoot', 'C', '', 'The release sequence reads keys 0x8df1 and 0x8e01 into a pair of bytes; under a condition before it (0x606d35cf) both become 1', SRC)
E(0x6114efd0, 'menu_row_actuators', 'table', ui, 'C', '110 x {u32 cursor mode, u32 init}', 'Init of the cursor object by mode (read at 0x60dde6dc, default 0x60dde754). Modes are screens\' column modes and the numbers of rows with a list. 79 -> 0x60ddef14 and 80 -> 0x60ddef3c (the Elec. Zoom Speed page and the Shooting Menu 1 tab); 169 -> 0x60de10f8 (31 Off / On rows) [camera: a Custom Menu row 79 or 80 opens no list]', SRC)
E(0x61151474, 'menu_cursor_inits', 'table', ui, 'C', '314 x {u16 mode, u16, u32 init}', 'Cursor set-up by mode; default 0x60de3670 (count, value and entries through the settings facade). 1427 (AF Targeting Pad) -> 0x60dec00b: the default and a key method whose own case is row 1427', SRC)
E(0x6115b7f0, 'menu_row_ok_handlers', 'table', ui, 'C', '64 x {u32 row - 5, u32 handler}', 'OK on a row by its number (0x60df0ce1, rows 6 .. 5138); 80 -> 0x60df1ce8, 1427 and 8 others -> 0x60df0d1d; rows without an entry set the value through the facade (0x60df0d61)', SRC)
