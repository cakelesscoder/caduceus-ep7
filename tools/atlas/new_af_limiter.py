# New atlas entries: AF Limiter settings, the focus module's parameter read, menu and button. E-P7 1.1.
# Stock code and data only. Same structure as atlas_data.py: E(addr, name, kind, subsystem, conf, sig, notes, source).
# Merged by gen.py. Not repeated: sid_key_table 0x604d6c14, prop_get 0x6005e971, btn_func_table 0x60f38af8.
af, u, s = 'af', 'ui', 'settings'
SRC = 'docs/AF_LIMITER.md'

E(0x604d1c84, 'af_limiter_validator', 'struct', s, 'V', '{0x80047d, list, 0, 0x10002, 0x100}', 'Sid 1149 AF Limiter, values 0 Off, 1 On (key 0x5391). Next record 0x604d1c98: sid 1150, the distance set in use, values 0-2 (key 0x53a1). Near distances sids 1151 / 1153 / 1155 (key 0x53b2 index 0-2), far 1152 / 1154 / 1156 (key 0x53c2), unit sid 1274 (key 0x5651): no validator record for the distances', SRC)
E(0x606bc8a5, 'fcs_param_print_focus_limit', 'code', af, 'V', 'prop_get(0x5391) and the module\'s copy -> print', 'In the focus module\'s parameter print: focus_limit 0x5391, then select_mode 0x53a1 (0x606bc8c8), unit 0x5651 (0x606bc8f7), far_distance 0x53c2 (0x606bc92a), near_distance 0x53b2 (0x606bc960); names in the list at 0x607279b4. The module\'s copies are reached through pointers at 0xa2788e98 .. 0xa2788ea8', SRC)
E(0x606912fa, 'fcs_limit_enable', 'func', af, 'I', '-> d0 0 / 1', 'Result printed as "focus_limit_enable" (0x6069135a): 1 when the lens record exists and the range checks on its (22..36) u16 fields pass [I for the meaning of the fields]', SRC)
E(0x60ce3260, 'btn_action_af_limiter', 'code', u, 'V', 'action 38', 'Button action 38 (function code 1149): reads sid 1149 (0x60ccf9f3) and writes the other value (0x60ccf98c)', SRC)
E(0x61150a28, 'af_limiter_mode_rows', 'struct', u, 'V', '{180, 0x6114fc7e, 2} = [1150, 1157]', 'Cursor_Move mode 180: rows of the AF Limiter distance screen. Initialize_focus_limiter 0x60e200f2 (Plural_Cursor_Move_Set_Mode_Actuator), panel GCPanel_FOCUS_LIMITER OnCreate 0x60d6b94f', SRC)
E(0x6117d9f8, 'af_limiter_row_record', 'struct', u, 'V', '36 B {u16 1149, u16 2 values, ..}', 'Custom Menu A row record of sid 1149, tree 1 (tree 2: 0x6115fefc); values Off / On at 0x6117b808. List A entry and value-column type 1 exist; the page\'s row list leaves the row out', SRC)
