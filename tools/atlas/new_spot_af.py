# New atlas entries from the spot_af layer (patches/spot_af, docs/SPOT_AF.md). E-P7 1.1. Stock code and data only.
# Same structure as atlas_data.py: E(addr, name, kind, subsystem, conf, sig, notes, source). Merged by gen.py.
# Not repeated: prop_get 0x6005e971, item_cond_table 0x60adf518, validator_table 0x604cc98c, Menu_Viewer_ctor,
# cursor_2cnl_kind_table, the settings facade.
SRC = 'docs/SPOT_AF.md'
la, ui = 'lens_ae', 'ui'

# ---- exposure: the spot of the spot metering modes ----
E(0x60428b38, 'ae_spot_position', 'func', la, 'C', 'a0 = exposure context, d0 / d1 = bytes +14 / +10 of the take-exposure input 0x622a084c, a1', 'Decides where the spot of Spot / Spot Highlight / Spot Shadow sits (called at 0x60428056 in 0x60427f2e). With property 0x6761[0] (setting 1598) == 0, a spot metering mode set (byte 0x622a0790 -> context +138) and d0 == 1 it reads one setting per mode: Spot key 0x9681 (setting 1075, read at 0x60428be5), Spot Highlight 0xf931 (1076, 0x60428c05), Spot Shadow 0xf941 (1077, 0x60428c22 and 0x60428c45). Value 1 puts the spot on the AF target, live while framing, no half-press needed; 0 leaves it in the center. The three settings are stored, saved and reset as any setting (default 0) and no menu of this body lists them', SRC)
E(0x622a0954, 'ae_spot_on_af_target', 'data', la, 'V', 'u8', 'Set by ae_spot_position when the spot follows the AF target; the spot position (640 x 480 units) is in the u16 pair 0x622a095c / 0x622a095e', SRC)
E(0x60428b28, 'ae_spot_on_af_target_get', 'func', la, 'V', '-> d0 = ae_spot_on_af_target != 0; retf [],0', 'Behind the shooting interface\'s getAfPointSpotMetering (vtable 0x60acb270 +712 -> 0x607ff461 -> 0x60795520 -> 0x602efdce -> 0x602af3f1)', SRC)

# ---- UI: inline value rows of the main menu ----
E(0x60e1086c, 'menu_viewer_open_value_column', 'func', ui, 'C', 'movm [d2,d3,a2,a3]; add -56; ret [d2,d3,a2,a3],72', 'Menu_Viewer: builds the value column of an inline row (Right on a list-A row). Looks the row id up in the page record\'s second value-list table (+24: 8-B entries {u16 id, u16 n, u32 list}; no entry: no column), then its type in menu_viewer_value_column_types (loop at 0x60e109ba)', SRC)
E(0x6117ed0e, 'menu_viewer_value_column_types', 'table', ui, 'C', '19 x {u16 row id, u16 type}', 'Type of an inline row\'s value column: 1 = the plain value list (34, 3281, 180, 605, 478, 89, 685, 162, 102, 1, 650, 1038, 291, 651), 0 (19, 1165, 1166), 4 (652), 7 (17). A row without an entry opens an empty column. Row 685 (Keystone Comp.) has an entry and full page records in Shooting Menu 1 although this body does not list the row', SRC)
E(0x61150ab4, 'shooting_menu_1_rows', 'data', ui, 'C', '{u16 0, u16 count, u32 list of u16 row ids}', 'The rows Shooting Menu 1 shows (stock list 0x61150a30: 10003, 111, 34, 1, 1038). The page\'s labels, helps and value lists are found by row id in its Menu_Viewer page record 0x6117b1b4; its inline rows are list A of 2CNL kind 62 (0x6114acb0, 4 x {u32 0, u32 row id, u32 0}: 34, 685, 1, 1038). Label, help and value entries {u32 id, u16 kind, u16 string, u32 pointer} take kind 5 (literal text at the pointer; "\\r\\n" breaks a help text\'s lines)', SRC)
