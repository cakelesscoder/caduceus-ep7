# New atlas entries: stabiliser adjustment, the lens record, focus bracket / stacking, file numbers. E-P7 1.1.
# Stock code and data only. Same structure as atlas_data.py: E(addr, name, kind, subsystem, conf, sig, notes, source).
# Merged by gen.py. Not repeated: fcs_calc_focus_bracket_info 0x6065ff16, fcs_bracket_state 0x622beafe,
# fcs_bracket_split 0x6071688b, lens_id_bytes 0x601f4316, sid_get 0x602cbc0a.
cp, ln, af, f = 'capture', 'lens', 'af', 'fileio'
SRC = 'static read of 1.1; console where marked (camera)'

# ---- stabiliser (IS controller) adjustment ----
E(0x60c3d524, 'is_adj_cmd_build', 'func', cp, 'V', 'd0 command id (u16), a0, a1, d1', 'Factory adjustment code (0x60bf....-0x60c2....): clears a 22 B command and fills it for the IS controller, a separate MCU [I]; 8 or more callers (0x60bee9af, 0x60beead6, 0x60beeb81, 0x60beebd9, ...)', SRC)
E(0x60c3e491, 'is_adj_cmd_xfer', 'func', cp, 'I', 'a0 command, d0, d1, a1', 'Sends an is_adj_cmd_build command and takes the reply (three words; the Hall AD readout of the adjustment goes through it) [I]; error 36907 without a reply buffer. Callers 0x60c117d6, 0x60c1184d, 0x60c3b3de, 0x60c3b639, ... Not run on a camera. Hall is the servo\'s own feedback: a reading shows the target, not a calibration error or body motion', SRC)
E(0x60f0c699, 'is_adj_vcm_gain_log', 'data', cp, 'V', 'strings', '"HallAD %s %s, 1, 2, 3, 4", "Default_VCMshiftGain, MEGain_200Hz, COR_VCMshiftGain, Ratio_VCMs...", "(Take_Pos_Mec)": the VCM shift-gain adjustment reads the Hall AD at four positions and corrects the shift gain [I from the strings]', SRC)
E(0x60f1272e, 'adj_prm_name_table', 'table', cp, 'V', 'CSV text to 0x60f143bd: name,id,,,,size,store', '162 adjustment parameters, 130 FLASH and 32 STAB_FLASH (the IS controller\'s own store). For High Res: PRM_BC_CENTER_HIRES 0x277A (3), PRM_BC_FINAL_OUT_GAIN_HIRES 0x2782 (3), PRM_BC_HALL_AMP_PARAM_HIRES 0x2792 (6), PRM_BC_HALL_PARAM_HIRES 0x27AA (6), PRM_BC_ISCENT_CENTER_HIRES 0x325A (3); beside PRM_BC_HALL_PARAM 0x7F4A (12), PRM_BC_HALL_AMP_PARAM 0xD332 (6) and their _STILL forms 0xD39A / 0xD3C2', SRC)

# ---- lens record ----
E(0xa271ca70, 'lens_record_ptr', 'data', ln, 'C', 'pointer', 'The mounted lens\'s record (0xa2682d00 on one body, console). STATE: +4 status, +8 zoom encoder, +9 focus encoder, +12 u32 object distance in mm (L_OBJdst), +16 aperture; +1088 the CHARACTER block (L_VERSION at +0x480); +0x8b10 an Olympus lens\'s focus ring count, +0x8b12 a Panasonic lens\'s status. Set at 0x601f260a, 144 readers. With a Panasonic 20 mm the ring fields stayed 0 over several turns each way (console): the body does not see that lens\'s ring', SRC)
E(0x621d008e, 'lens_ring_total', 'data', ln, 'C', '', 'Focus ring total; 0 with a Panasonic lens (console). 3 references', SRC)
E(0x600ef5fc, 'lens_state_print_objdst', 'site', ln, 'V', '', 'In the lens state print (strings 0x6019ed88 "L_OBJdst(mm)", 0x601a06de "L_OBJdst          : ", 0x6019ef78 "L_VERSION"): prints the state copy\'s +8 through 0x60022694', SRC)

# ---- focus bracket / stacking ----
E(0x60660090, 'fcs_bracket_count_check', 'site', af, 'V', '', 'In fcs_calc_focus_bracket_info: a frame count of 3 .. 15 goes on at 0x606600e3, any other count takes the split of 15 (0x60660098). The other 15s of the planner: 0x606600dd `mov 15,d1`, and 0x606603c1 / 0x60660412 `cmp 15,d2` in a loop that only logs the tables. fcs_bracket_state holds 15 positions (+0x12, u16) before its step at +0x30: more frames need the tables moved', SRC)
E(0x602f084b, 'focus_bkt_count_read', 'site', cp, 'V', '', 'sid_get(1542), the planner\'s frame count, in the capture code; a second read at 0x602f0c21. 0x6065fbfa is the guard before the first bracket move (fcs_bracket_state +0x34 = 0x8000: not planned)', SRC)
E(0x60716991, 'fcs_stacking_lens_list', 'table', af, 'V', 'u32 lens models, -1 ends', '0x1012, 0x1019, 0x1020, 0x1023, 0x1024, 0x1025, 0x1026, 0x1027, 0x1034: the lenses of "fcs_check_focus_stacking_enable stacking" (string 0x607169b9) [I]. The focus side of stacking is in the firmware ("stacking_clip", setting 1333); the recording pipeline has no stage that combines the frames (its composite families: rec_raw_pixshiftsr / iseq_pixshift_sr, iseq_nd, iseq_swpa)', SRC)
E(0x606d7132, 'fcs_index_table_get', 'func', af, 'I', 'd0 index 0 .. 15, d1; `call ..,[d2],8` -> d0', 'Jump table 0x60728abc by d0 (out of range: 0x606d71e6); entries 5 and 6 (0x606d71b4, 0x606d71b6) give 0, entry 7 (0x606d71b8) 1. Callers 0x6065c622, 0x6065c62f, 0x6065e18c, 0x6065eded. Looked at for Starry Sky AF; its meaning is not settled', SRC)
E(0x60728abc, 'fcs_index_table', 'table', af, 'C', '16 x code address', 'fcs_index_table_get\'s jump table. In the main image: a console write to it raises EXT_NMI and resets the body (camera)', SRC)
E(0xa2788cb0, 'fcs_state', 'data', af, 'I', '', 'Focus state block; the pointer at 0xa2788cac holds its address (console). +295 (0xa2788dd7) a flag looked at for Starry Sky AF [I]', SRC)

# ---- file numbers ----
E(0x6061d7b8, 'dcfnum_exec', 'func', f, 'I', 'd0, d1, a0, a1 (u16 each) and stack; `call ..,[d2,d3,a2,a3],40`', 'How many file numbers a capture takes [I]: the test command at 0x606385a2 calls it and logs "dcfnum_exec 0x%08x" after "media(%d) type(%d), q_mode ... file_type ... aspect_ratio ... artbkt_cnt ... folder_num ... option" and "num", "num 2", "num prim", "num virtual". Capture callers 0x602ce94f, 0x602d0881, 0x602ecebb', SRC)
