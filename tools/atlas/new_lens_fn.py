# New atlas entries: a lens's L-Fn button, from the lens status word to the button setting. E-P7 1.1.
# Stock code and data only. Same structure as atlas_data.py: E(addr, name, kind, subsystem, conf, sig, notes, source).
# Merged by gen.py. Not repeated: btn_key_table 0x60f389a8, btn_func_table 0x60f38af8, btnfn_rows 0x61150568,
# lens_btn_lists 0x604cda94 (the three validator records), btn_dispatch 0x60cc872f.
ln, u = 'lens', 'ui'
SRC = 'docs/LENS_BUTTONS.md'

E(0x600f81d5, 'lens_fn_key_post', 'code', ln, 'C', 'mov 0x02001516,d0', 'In the lens status handler: bit 29 of the status word (4,a2) set and lens_fn_pressed 0 -> posts 0x02001516; cleared and lens_fn_pressed 1 -> posts 0x02011516 (0x600f81ee). Camera (8-25mm PRO, app dbglvl ffffffff): each press logs 02001516 then application key 02002202, each release 02011516 / 02012202', SRC)
E(0xa2726b64, 'lens_fn_pressed', 'data', ln, 'V', 'u16', '1 while the lens reports L-Fn pressed; makes lens_fn_key_post send one event per edge', SRC)
E(0x60f7791c, 'send_key_name_table', 'table', u, 'V', '251 x {u32 name, u32 id}, to 0x60f780f4', 'SEND_KEY names by id. SEND_KEY_LENS_FN2_ON 0x37, _OFF 0x39, _LONG_ON 0x38: the ids of events 0x01000058 / 59 / 5a in the event table 0x60f3928c, keycode 0x1e = sid 56. Keycodes 0x1c (ids 0x31-0x33) and 0x1d (0x34-0x36) are sids 54 and 55', SRC)
E(0x604caf64, 'lens_btn_codes_54', 'table', u, 'V', 'u16 x 28', 'Function codes of sid 54 (validator record 0x604cda94); 0x604caf9c holds the same 28 for sid 55 (record 0x604cdaa8)', SRC)
E(0x604cafd4, 'lens_btn_codes_56', 'table', u, 'V', 'u16 x 29, 58 B', 'Function codes of sid 56, the L-Fn key (validator record 0x604cdabc; its fourth field\'s low u16 is the list size in bytes): 3209 AF Stop, then the 28 of sids 54 / 55, among them 1149 AF Limiter, 605 BKT, 3200 Off. The picker shows this list', SRC)
E(0x611bf908, 'lens_btn_item_56', 'struct', u, 'V', '{u32 56, u16 kind 4, u16 string 1418, u32 labels}', 'Item record of sid 56 in menu tree 1; tree 2: 0x611cd074. Sids 54 / 55: 0x611bf830 / 0x611bf854 (strings 1465 / 1466), tree 2 0x611ccf9c / 0x611ccfc0. Kind 4 = string id, kind 5 = text pointer in the last field\'s place [C, patches/btn_arrows]', SRC)
E(0x611baf8c, 'btn_value_labels', 'table', u, 'V', '44 x {u32 code, u16 kind, u16 string, u32}', 'Function code -> label, shared by every button sid\'s item record (tree 1; tree 2 has its own copy)', 'docs/BUTTONS.md')
