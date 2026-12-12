# New atlas entries from the High Res file-number fix (#85). E-P7 1.1. Stock code and data only.
# Same structure as atlas_data.py: E(addr, name, kind, subsystem, conf, sig, notes, source). Merged by gen.py.
# Not repeated: prop_get 0x6005e971, prop_set 0x6005ea22, dcf_node_path 0x60615edf, fileclbk_request_site 0x6062fc77.
f, c = 'fileio', 'console'
SRC = 'docs/HIGH_RES.md'

# ---- the next file number ----
E(0xa2787078, 'dcf_drive_states', 'data', f, 'V', '1496 B a card', '+4 u16 the current folder number (100 for 100OLYMP), +6 u16 the next file number the camera gives a file: a normal shot raises it by one (console: 0x333 -> 0x334 -> 0x335 over three shots); 1 for an empty folder (set at 0x60618777, 0x6061970f). The blob\'s merged High Res / ND file takes it and raises it by one', SRC)
E(0x6061b540, 'dcf_next_file_number', 'func', f, 'C', 'd0 card, d1, a0 / a1 outs (folder, file)', 'Called from dcf_new_file: the larger of the current folder\'s highest number + 1 (the card\'s file list, 0x6061ab89) and, in one mode, PRM_DCFNUM_FILE + 1; checks the folder\'s maximum 0x60618748', SRC)
E(0x6061975f, 'dcf_new_file', 'func', f, 'C', 'a0 the request\'s parameters, d0 1, a1 0', 'DCF request sub-code 1 (FILECLBK code 0x32 "new file"): the next folder / file number (dcf_next_file_number), a folder above 999 refused (2562), the new node to the parameters\' +24 with the folder / number at its +36 / +38', SRC)
E(0x60618907, 'dcf_request', 'func', f, 'V', 'a0 parameters (u16 +0 = 0x2000 | sub-code); `call ..,[d2,d3,a2,a3],36`', 'Dispatches the sub-code (0..10) through dcf_request_table; FILECLBK\'s class-0 handler 0x6062fe7c maps codes 0x30..0x3a to sub-codes (0x32 -> 1, 0x33 -> 2, 0x34 -> 3, 0x35 -> 5, 0x36 -> 6, 0x37 -> 7, 0x38..0x3a -> 8..10)', SRC)
E(0x607084cc, 'dcf_request_table', 'table', f, 'V', '11 x handler', 'dcf_request\'s sub-codes 0..10; 1 -> 0x606189d1 (dcf_new_file)', SRC)

# ---- the stored folder / file numbers ----
E(0x6061a9de, 'prm_dcfnum_folder_get', 'func', f, 'V', '`call ..,[],4` -> d0', 'Property 0xA142 (PRM_DCFNUM_FOLDER) through 0x6061a9b0 (the largest of n indices of a key)', SRC)
E(0x6061a9ef, 'prm_dcfnum_file_get', 'func', f, 'V', '`call ..,[],4` -> d0', 'Property 0xA152 (PRM_DCFNUM_FILE). Console: 100 / 1 across shots while the files counted on (not the numbering source there)', SRC)
E(0x6061aa00, 'prm_dcfnum_folder_set', 'func', f, 'V', 'd0 index, d1 value; `call ..,[d2],8`', 'prop_set of 0xA142', SRC)
E(0x6061aa17, 'prm_dcfnum_file_set', 'func', f, 'V', 'd0 index, d1 value; `call ..,[d2],8`', 'prop_set of 0xA152; 0x6061a852 resets both to 100 / 1', SRC)

# ---- console ----
E(0x6063046d, 'con_file', 'func', c, 'V', 'd0 argc, a0 argv', 'Console command `file`: mount, umount, format, pwd, cd, ls, rm, rmdir, mkdir, chmod, cat, ..., formatex, filetest, ...; unknown sub-commands go to fileif_test_main. Destructive sub-commands among them', SRC)
E(0x60633979, 'con_file_filetest', 'func', c, 'V', '', '`file filetest`: creates C:\\TESTFILE.BIN (16384 B), reads it, sets its attribute, deletes it (camera)', SRC)
E(0x606367b4, 'fileif_test_main', 'func', c, 'V', 'd0 argc, a0 argv', '`file if <sub>`: status, mount, umount, format, size, attr, read, write, path, del, mkdir, cp, ..., remain, dump, ... `file if remain 0` prints PRM_DCFNUM_FOLDER / PRM_DCFNUM_FILE (read-only, camera)', SRC)
