# New atlas entries from the High Res layer (patches/high_res, docs/HIGH_RES.md). E-P7 1.1. Stock code and data only.
# Same structure as atlas_data.py: E(addr, name, kind, subsystem, conf, sig, notes, source). Merged by gen.py.
# Not repeated: prop_lookup 0x6005d924, prop_overlay_registry 0xa2707a88, gpiDrawOsdRectangle / gpiDrawOsdBlockCopy,
# osd_drawOsdStart / osd_drawOsdEnd, gpi_vram_tab 0x6246aaa8, orientation_get, dly_tsk, cpu_id 0x8050, FILECLBK
# 0x6062fc44, fwrite, ref_mbx_count, malloc, sid_set, the settings facade (facade_get, facade_vtable, facade_SetValue,
# facade_GetValue, facade_Count, facade_ValByIdx, settings_mgr_set).
SRC = 'docs/HIGH_RES.md'
c, pp, r, st, fi, la, ui = 'capture', 'pipeline', 'rtos', 'settings', 'fileio', 'lens_ae', 'ui'

# ---- capture: the High Res (pixel shift) sequence ----
E(0x6093531d, 'judgeseqatt_highres_read', 'site', c, 'C', '`mov 758,d0; call sid_get,[],4; cmp 1,d0; bne`', 'In JudgeSeqAtt: the read of the High Res flag (sid 758) that sets ATT_PIXSHIFT 0x4000. Reached in the Sequential drive (gated by sid 1487). Nothing in the stock E-P7 sets sid 758; answered with 1, the stock 8-frame sensor-shift sequence runs', SRC)
E(0x6223dabc, 'continue_mode', 'data', c, 'C', 'u8', '1 sequential, 3 silent high-speed, 4 High Res', SRC)
E(0x6042d678, 'seq_state_table', 'table', c, 'V', 'records of 20 B: name, entry function, two tables, id', 'The take sequencer\'s states. HsContTake\'s entry word is at 0x6042d76c; replacing a state\'s entry word is a data-only hook for "this state begins"', SRC)
E(0x602a0d95, 'HsContTake_entry', 'func', c, 'C', 'state entry (seq_state_table)', 'Entered once per frame of a continuous burst (8 times in a High Res burst, continue mode 4)', SRC)
E(0x6029cf0b, 'StlRdy2_entry', 'func', c, 'V', 'state entry (seq_state_table)', 'The state before the first exposure; waits the start delay of the take parameters (+2000) with the stabiliser running free', SRC)
E(0x6029d8e5, 'StlRdy2_done', 'func', c, 'C', 'callback', 'Runs once all of StlRdy2\'s conditions are met and picks the next state by continue_mode (0x6029d900 `movbu (continue_mode),d0`; 25 = HsContTake for mode 4)', SRC)
E(0x602a485a, 'take_start_delay_read', 'site', c, 'C', '`call getter,[d2,d3],12`', 'Where the take parameters get their start delay; key 0xF0D2 is the High Res Shot delay (setting 759, ms)', SRC)
E(0x602a344d, 'take_release_event_site', 'site', c, 'C', '`cmp 17,d0; bne; movhu (abort word),d0`', 'Take sequencer\'s handler of events 7 / 17 (release let go, half / full): sets bit 0 of its abort word, which ends a burst after the frame in hand', SRC)
E(0x602a4fca, 'take_kept_request_site', 'site', c, 'C', '`mov (held request),a0`', 'Continue mode 4: the take sequencer keeps a take request until the burst ends (the first one after frame 0\'s exposure)', SRC)
E(0x60298f32, 'take_proxy_request_limit', 'site', c, 'C', '`cmp 4,d0`', 'The take proxy accepts 4 requests at a time; a High Res burst needs 8. Its request queue is set up at 0x602984e3 (stock 4 entries), a second queue at 0x6029850f; the request\'s frame limit is its u16 at +18', SRC)
E(0x6029b5e6, 'framemgr_highres_alloc_test', 'site', c, 'C', '`cmp 1,d0; bne; mov 0,a2`', 'Frame manager\'s allocation: d0 = property 0xF0C1 (High Res), d2 the frame ID. The E-M5 III takes the frames of High Res from the 8-frame group 0x4f00 here (its kind 7); the same test is in the group query at 0x6029ba72', SRC)
E(0x609166e4, 'combined_shot_release', 'func', c, 'C', 'a0 = the sequence object', 'Releases a combined shot\'s buffers through the controller at the object\'s +716. Called from the "recording done" handler at 0x6094257d for sequences with the High Res or a composite attribute; that pointer is 0 on this body after a High Res burst: address error at 0x609167c7 (read of 0xb8)', SRC)
E(0x60916885, 'combined_shot_ctl_flags', 'func', c, 'C', 'a0 = the controller; ret [d2,d3,a2,a3],24', 'Stores a word at the controller\'s +188 and ORs flags into its +228. One caller: 0x60932f85 in the sequence object\'s method +4964 (run from 0x60930b1e for attributes with 0x4200), which passes the object\'s +716; that pointer is 0 on this body: EXT_NMI, PC 0x60916896 (read of 0xe4). hr_seq_guard\'s hg_add returns without a controller', SRC)
E(0x601a9c3c, 'sr_position_table', 'table', la, 'V', '8 x (X1, X2, Y)', 'The stabiliser\'s 8 sensor positions of a High Res burst (super-resolution drive). In half pixels from frame 1 (rows, columns): (0,0), (1,-3), (-2,-4), (-3,-1), (-2,2), (-4,2), (-5,-1), (-5,-3) [measured on frames]', SRC)

# ---- pipeline: record layer, raw frames, compressor, DMA ----
E(0x603ebd24, 'rec_setup', 'func', pp, 'V', '(8,sp) cap, (16,sp) ctx at 0x603ec127', 'Record set-up; after the AF / AE areas are scaled (0x603ec127) the E-M5 III sets the High Res output size and per-frame tables', SRC)
E(0x603e14ef, 'rec_job_setup_site', 'site', pp, 'C', '`clr d0; mov d0,(136,a2)`; a2 = ctx, a3 = cap', 'Record layer\'s job set-up, before the job\'s fields are derived. ctx: +28 pExifParam, +56 Handle[0..8], +136 the file buffer, +194 Mode, +236 MultiNum', SRC)
E(0x603e6827, 'rec_imgpro_sr_flag_site', 'site', pp, 'C', '`mov d3,a0; clr d0; movbu d0,(5535,a0)`; d3 = the IMGPRO parameters', 'Where the record layer clears the image processor\'s super-resolution flag of a frame (the E-M5 III sets ucPixShiftSR, +5533, here)', SRC)
E(0xb0000000, 'raw_frame_buffers', 'data', pp, 'C', 'frame k of a burst at + k x 0x1efa000', 'Raw frames of a burst: 5200 x 3904, 12 bit packed, 10 pixels in 16 B (4 little-endian words, 8 bits unused), rows of 8320 B. The stock in-place pixel correction of a frame runs before its save job is queued', SRC)
E(0x60bb33f8, 'rawcomp_start', 'func', pp, 'C', 'a0 = description: u32 source, destination, size; u16 width, height, bits', 'Starts the lossless raw compressor (the ORF strip\'s stream). Source and destination are bus addresses. Accepts 10400 x 7792', SRC)
E(0x60bb34df, 'rawcomp_wait', 'func', pp, 'C', 'a0 = description, d0 = ticks at most', 'Waits for rawcomp_start\'s end; the compressed length is then in the description\'s +8', SRC)
E(0x6035175e, 'dma_copy_request', 'func', pp, 'C', 'd0 size, a0 destination, a1 source', 'Queues a DMA copy and returns at once (the source must stay as it is until the copy ran). Hardware masters see RAM at bus 0xc0000000..; the CPUs cannot address all of it', SRC)
E(0x603ecb42, 'pool_alloc', 'func', pp, 'C', 'd0 size, d1 0, a0 tag (the record layer passes 0x6053db1c), a1 pool, (4,sp) 1, (8,sp) a line number -> d0', 'Buffer from an image pool; pool 3 gave 5292032 B during a burst\'s save. 0 when there is none', SRC)
E(0x603ecbe1, 'pool_free', 'func', pp, 'C', 'd0 buffer, d1 0, a0 tag, a1 pool, (4,sp) 1, (8,sp) a line number', 'Gives a pool_alloc buffer back', SRC)

# ---- rtos ----
E(0x60056716, 'cpu_call_request', 'func', r, 'C', 'd0 CPU 0..2, a0 function, a1 argument', 'Has the function run in a task of that CPU and returns at once; for the caller\'s own CPU the function is called directly. The body has three CPUs, each with a data cache of about 4 KB; 7.3 ns an instruction, mulu about 13 instructions', SRC)

# ---- settings ----
E(0xa26ffa84, 'prop_overlay_flag', 'data', st, 'C', 'u16', 'Non-zero: prop_lookup consults prop_overlay_registry first (entry = key >> 4: u16 key, u16 count, pointer to the value). An entry written at run time works as a CSV line does', SRC)
E(0x6005dabf, 'prop_overlay_clear', 'func', st, 'V', 'a0 table, d0 entries', 'Clears the overlay registry\'s entries (the stock loader calls it with 0xa2707a88, 4096)', SRC)
E(0x6005d92f, 'prop_lookup_overlay_test', 'site', st, 'C', '`cmp 0,d1; beq registry; mov d2,d1; exthu d1`', 'In prop_lookup: d0 key, d2 key >> 4, d1 the overlay flag; the branch between overlay and registry', SRC)

# ---- file I/O ----
E(0x6062fc77, 'fileclbk_request_site', 'site', fi, 'C', '`mov (12,sp),d0; and -65536,d0`', 'FILECLBK after a request is received: (12,sp) its code, (16,sp) its parameters. Class 0 codes 0x30..0x3a go through the table 0x6070a364; 0x32 is "new file" (the parameters\' +24 is the new file\'s node by the next request), 0x33 ends a file\'s saving', SRC)
E(0x60615edf, 'dcf_node_path', 'func', fi, 'C', 'a0 node, a1 buffer', 'Writes the path of a DCF file node (in the drive states at 0xa2787078, its directory at +8) to the buffer', SRC)

# ---- capture: the application's sequence ----
E(0x61facd64, 'seq_attributes', 'data', c, 'C', 'u32', 'The application\'s attributes of the sequence in hand; JudgeSeqAtt sets them (ATT_PIXSHIFT 0x4000; 0x200 a composite). About 60 places test 0x4000. With it set the end of a sequence waits for a combine this body does not have: MENU / OK stay shut unless a review runs. Taken off before the end is reported, the sequence ends as a normal burst', SRC)
E(0x6093474c, 'seq_attr_test', 'func', c, 'V', 'd0 mask -> d0 = seq_attributes & mask; retf [],0', '762 call sites', SRC)
E(0x60942536, 'rcvRecordingDoneIn_active', 'func', c, 'C', 'a0 = the sequence object', 'The application\'s "recording done" handler (name from its trace string). Attributes with 0x4200: combined_shot_release through the object\'s +716 (0x60942579), then its own ending; else from 0x609425e4 the ending of a normal sequence, which reads sid 19 (Rec View) and hands the UI back with or without a review', SRC)
E(0x6076aad2, 'app_mode_get', 'func', c, 'I', '-> d0 = word 0x61fa748c; retf [],0', 'The application\'s mode as the recording-done handler tests it (12 while a take\'s recording is open)', SRC)
E(0x60298f11, 'take_proxy_is_full', 'func', c, 'C', '-> d0 1 when queued + in flight >= 4', 'Holds take_proxy_request_limit. The frame limit test follows at 0x60298f6d: frames >= the request\'s +18 posts event 0x0408003D (the burst ends by its limit; a released shutter ends it with 0x04080035)', SRC)
E(0x60b89a04, 'app_event_table', 'table', c, 'V', '76 x {u32 event, handler}', 'Application events of a take: 0x0408003B a frame taken, 0x0408003D frame limit reached, 0x04080035 burst ended by the release, 0x04080033 sequence end; 0x040800F0 (a record job finished or cancelled, from the record layer) and 0x040A0081 (a review starts) are handled elsewhere', SRC)
E(0x604d33db, 'app_shell_help', 'data', r, 'C', 'strings of the shell command `app`', '`app dbglvl ffffffff` prints the application\'s events and procedure starts (appevent::Wait_Event, api_exec_start funcno) on the shell; `app show exec` lists the procedures of api_exec with the source line of each', SRC)

# ---- settings / UI: the quality in the High Res drive ----
E(0x60de9c4f, 'quality_item_setup', 'func', ui, 'C', 'a0 = the item', 'Builds the quality item\'s list: the setting by the drive\'s UI value (facade_GetValue 3281: 36, High Res -> 867, else 10; `mov 867,d2` at 0x60de9c71), facade_Count -> item +88, facade_ValByIdx for each index -> the array at +100, the current value\'s index -> +90. The same choice of setting is made at 0x60dea889 (867 / 10), 0x60de2e84, 0x60e77393 and 0x60ce4df0 (867 / 866)', SRC)
E(0x60dea84d, 'quality_item_commit', 'func', ui, 'V', 'a0 = the item, d0 = the key event (36876 / 38699)', 'facade_SetValue(setting at +86, kind 0, value = array +100 [index +90])', SRC)
E(0x60769db9, 'facade_set_busy', 'func', ui, 'V', 'd0 -> word 0x61fa71e8; retf [],0', 'facade_SetValue sets it around settings_mgr_set (a0 the facade\'s +4 object, d0 setting, d1 value) once its state tests pass; a write made while a list is built is refused by those tests, the bracketed settings_mgr_set is not', SRC)
E(0x60b0a93e, 'picture_size_table', 'table', pp, 'V', '34 x {u16 width, height, size id, landscape}', 'Size ids of the still qualities: 0 = 5184 x 3888 .. 17 = 4032 x 3024, and the High Res sizes 20 = 8160 x 6120, 21 = 5760 x 4320 (a second copy at 0x60b7833e). sid 867 (values 8 / 9) is the High Res quality that selects them; this body cannot record them', SRC)
E(0x6088bc94, 'quality_icon_pick', 'func', ui, 'V', 'd0, d1, a1', 'Quality icon by size class (key 0x8161) and compression (key 0x8151) of the quality; with sid 758 = 1 it takes the High Res quality (sid 867: 8 / 9, sizes 20 / 21)', SRC)

# ---- file I/O ----
E(0x6070a364, 'fileclbk_class30_table', 'table', fi, 'V', '11 x handler (codes 0x30..0x3a)', 'Used by FILECLBK\'s class-0 handler 0x6062fe7c: most set a sub-code (0x2000 | n) in the parameters and call the DCF request 0x60618907', SRC)
