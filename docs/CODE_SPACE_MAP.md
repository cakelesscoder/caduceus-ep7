# Code-space allocation map (E-P7 1.1 main)

Single source of truth for which patch owns which bytes. Every new patch must claim a range here first.
Verified loaded FF tails (docs/HSL_PORT.md; section 2 range re-verified via loader 0x60027068/0x60045786).

| Range (end exclusive) | Section | Owner | Status |
|---|---|---|---|
| 0x6055e5c0–0x6055e680 | 2 | HSL hook routine v0.1 (v0.2 does NOT use it; free when v0.1 is retired) — **retired by test 9: now inside the bloom + clarity claim below** | v0.1 built (never with test 9) |
| 0x6055e680–0x6055e700 | 2 | colour grain (patches/grain) — v0.3 placement; **v0.4 moved to sec 1; retired by test 9 (bloom + clarity claim below)** | superseded in v0.4 |
| 0x6055e5c0–0x6055e6f0 | 2 | **bloom + clarity** (`patches/bloom --sd-v3 --clarity`, docs/CLARITY.md): bloom_flag, bloom_w, w_lut/c11_lut/c12_lut (270 B used, 0x6055e5c0–0x6055e6ce; test13 `--halation`: + effect_id 2 and h_lut, 298 B; test13b: effects 1/2 jump to bw_tint in sec 1, h_lut gone, 270 B, to 0x6055e6ce). Guards 0x6055e5b0–0x6055e5c0 (stock data ends 0x6055e5af) and 0x6055e6f0–0x6055e700 (before WB) stay FF. Replaces the sec-1 bloom block 0x60210e10 in clarity builds (that block is then stock FF) | built + emulator-verified (test 9) |
| 0x6055e700–0x6055e7a6 | 2 | per-profile WB stub `wb_get` (patches/wb; 164 B used, 0x6055e700–0x6055e7a4; 0x6055e7a4–0x6055e7b0 stays FF) | built + emulator-verified (docs/WB_PATCH.md) |
| 0x6055e7b0–0x6055e7f0 | 2 | colour bloom (patches/bloom) — v0.3 placement; **v0.4 moved to sec 1 (row below); range kept reserved for bloom** | superseded in v0.4 |
| 0x60210900–0x60210b00 | 1 | 8-slot bundle table (v0.2), fixed ABI: patches/bundles/layout.json. Read by v0.2 H/L (hue/light) and by patches/wb (wb_flags/wb_ab/wb_gm, all 8 slots) | built + verified |
| 0x60210b00–0x60210c70 | 1 | v0.2 LUTs, converter stubs, H/L routine (docs/V02_BUNDLES.md) | built + verified |
| 0x602108ec–0x60210900, 0x60210c70–0x60210c80 | 1 | guard (keep FF) | – |
| 0x60210c90–0x60210cd0 | 1 | video log vlog_hook (patches/video_log; 42 B, 53 B with Flat; 0x60210c80–0x60210c90 guard) | built + emulator verified |
| 0x60210ce0–0x60210e00 | 1 | v0.4 per-profile colour grain: wl_hook (job-type gate + bundle slot), sel_hook, grain_mod (patches/grain; 0x60210cd0–0x60210ce0 guard) | claimed (v0.4) |
| 0x60210e10–0x60210ef0 | 1 | v0.4 per-profile colour bloom: bloom_flag, bloom_w (+strength LUT) (patches/bloom; 0x60210e00–0x60210e10 and 0x60210ef0–0x60210f00 guards) | claimed (v0.4) |
| 0x60210e10–0x60210e40 | 1 | **v0.16 COLOR grain boost** gb_a / gb_b / gb_c + gb_tab (v0.21: 5 levels 220/600/1200/1500/1800, 96 B, 0x60210e10–0x60210e70; v0.16–v0.20: 46 B, 3 levels). Inside the v0.4 sec-1 bloom block, FF in clarity builds (the current line); guards 0x60210e00–e10 and 0x60210e70–e90 FF | built + emulator-verified (v0.16) |
| 0x60210f00–0x60210f80 | 1 | aspect case blocks S1–S5 (patches/aspect; 110 B used, 0x60210f00–0x60210f6e); v4: setting-270 validator list 7 B at 0x60210f70–0x60210f77 (0x60210f6e–f70 and f77–f80 FF) | built + emulator-verified |
| 0x60210e80–0x60210ef0 | 1 | **aspect v2 boot clamp** (patches/aspect, docs/ASPECT.md §3(c); 56 B at 0x60210e90–0x60210ec8 incl. the u16 id list at 0x60210ec6). FF guards 0x60210e80–e90 and 0x60210ec8–0x60210ef0. Inside the v0.4 sec-1 bloom block, which clarity builds (the current line) leave stock FF: **never combine with sec-1 (non-clarity) bloom** | built + emulator-verified (2026-11-02, merged with test12c) |
| 0x61242a00–0x61242d00 | 6 | SD-card bundle loader sd_hook/sd_load/sd_check/sd_crc + path, header, range tables, `sd_state` byte (patches/sd_bundles; 564 B used, 0x61242a00–0x61242c34, sd_state at 0x61242c33 is written at run time). Guards 0x612429b0–0x61242a00 and 0x61242d00–0x61242f00 stay FF; stock data ends 0x612429af | **superseded by v2** (dead hook, REVIEW_v04 H1-new); never combine with v2 |
| 0x605b7400–0x605b7780 | 3 | SD look loader **v2** sd_hook/sd_gate/sd_load/sd_check/sd_crc + path/header/range tables + `sd_state` (0x605b7692, written at run time) (patches/sd_bundles_v2; 659 B used, 0x605b7400–0x605b7693). Guards 0x605b73f0–0x605b7400 and 0x605b7780–0x605b7800 stay FF. 0x605b7190–0x605b73f0 left clear for the provisional ORF/wifi placements (HSL_PORT.md). Stock data ends 0x605b717f; sec 3 load end 0x605b7800 | built + emulator-verified (docs/SD_BUNDLES_V2.md) |
| 0x605b7400–0x605b7780 | 3 | SD look loader **v3 --names** (test 8, patches/sd_bundles_v3 `--names`): same placement as v2/v3, 865 B used (0x605b7400–0x605b7761); accepts the 680-B BUNDLES.BIN with slot names (docs/FILM_LIBRARY.md 8.7). Default v3 build (688 B) unchanged | built + emulator-verified (test8-filmmenu) |
| 0x61242d00–0x61242f00 | 6 | film menu phase 2a (patches/film_menu, docs/FILM_LIBRARY.md 8.7): hookA 0x61242d10–0x61242daf (159 B), 8 NUL marker cells 0x61242e00–0x61242e08, hookB 0x61242e10–0x61242eaf (159 B). FF guards 0x61242d00–d10, 0x61242daf–e00, e08–e10, 0x61242eaf–f00. Takes the dead v1 loader's guard range: v1 (0x61242a00 row) must stay retired. Aspect list 0x61242f00 untouched | built + emulator-verified (test8-filmmenu) |
| 0x61242f00–0x61242f60 | 6 | aspect: relocated Image Aspect option list, 8 × 12 B data (patches/aspect) | built + list parse verified |
| 0x61242f60–0x61242fb4 | 6 | aspect v3: SCP/Live Control setting-270 list B (green icons), 7 × 12 B data (patches/aspect, docs/ASPECT.md §1b). 0x61242fb4–0x61243000 (sec-6 load end) stays FF | built + resolver emulated (198/198) |
| 0x61242fc0–0x61242fe0 | 6 | **fw_version v0.16b label** ASCII "Caduceus" (12 B at 0x61242fc0) for the kind-5 Body row descriptor 0x6115d5e8 (patches/fw_version); rest FF | built + emulator-verified (v0.16) |
| 0x61242fe8–0x61242ffa | 6 | **btn_arrows** (b5) Button Function row list [47, 48, 53, 51] (u16 × 4 at 0x61242fe8) + right-row title ASCII "Right Fn" (0x61242ff0, 9 B). FF 0x61242fe0–fe8 and 0x61242ffa–0x61243000 (section end) | built b5, package-checked |
| 0x601e1c40–0x601e1c64 (v0.16b on; v0.15 used to 0x601e1c89) | 1 | **fw_version** (patches/fw_version `--mod-version`): `fw_val` + wide L"X.YY" (36 B for 0.32: code 0x601e1c40–0x601e1c5a, string to 0x601e1c64; v0.15's " Caduceus vX.YY" ASCII suffix was 73 B). 0x601e1c64–0x601e1c68 stays stock; 0x601e1c68 on is plugin_loader `.pla` (v0.32 table). Entered from the Firmware view's two Body value setter calls 0x60d7f271 / 0x60d7f2cd (7 B each, target + frame 88); v0.16b: replaces a non-empty Body value with L"vX.YY" (no "1.1"), 38 B, and calls the setter 0x60d4c9df. Dead EVF gamma step-10 B table 0x601e1c3c–0x601e1d3c (only ref: step-table word 0x601e3d28; build-checked); rest of the table stays stock | built + emulator-verified (v0.15a) |
| 0x61378c80–0x61378f7c | 7 | MONO-colour LUTs + sel/chroma/fg stubs (patches/mono_colour; 764 B). Guards 0x61378c68–0x61378c80 and 0x61378f7c–0x61378f8c stay FF; 0x61378f8c–0x61379000 (116 B) free. Sec-7 end 0x61379000 re-verified via loader 0x60027068 entry 6 + end getter 0x60045786 → 0x600457c4 | built + emulator-verified (docs/MONO_COLOUR.md) |
| 0x60210f80–0x60210ff2 | 1 | aperture ring `.lens` (disp_hook + parse_hook, 114 B; patches/aperture_ring, docs/APERTURE_RING.md). 0x60210ff2–0x60210ffe stays FF | built + emulator-verified |
| 0x60210ffe–0x60211000 | 1 | aperture ring published ring halfword (initial 0x8000, written at run time via 0xa0210ffe) | built + emulator-verified |
| 0x61378f9c–0x61379000 | 7 | aperture ring `.ae` ae_hook (100 B, to section end; 0x61378f8c–0x61378f9c guard) — takes the sec-7 free tail | built + emulator-verified |
| 0x601e383c–0x601e3a3c | 1 | **[removed in v0.14: suspected to un-log recordings; tables stock again]** Log View Assist (patches/view_assist): VA LUT 256 B at 0x601e383c (dead EVF step-0 R table) + va_hook (74 B probe / 105 B full) at 0x601e393c (dead EVF step-0 G table; rest of G stays stock). EVF tables are dead on the E-P7 (no EVF; COLORTEMP→EVF only when the current device is EVF, 0x60174d19) [I strong] | built + emulator-verified (docs/LOG_VIEW_ASSIST.md) |
| 0x601e0e3c–0x601e103c | 1 | **live-view bundle H/L** `lv` (patches/lv_bundles, docs/LV_BUNDLES.md; 284 B used, rest stock). Dead EVF step-14 R/G gamma LUTs; only refs = step-table pointers 0x601e3c80/84. Same dead-EVF argument as View Assist | built + emulator-verified (not integrated) |
| 0x60b9dd00–0x60b9e000 | 5 | **PROPOSED (look picker design, docs/LOOK_PICKER.md; not built)**: film-menu label hooks v2 hookA/hookB (relocated from 0x61242d10/0x61242e10; adds the picker list/title routes) + 3 constant strings. Code 0x60b9dd10–0x60b9dff0, FF guards 0x60b9dd00–dd10 and 0x60b9dff0–e000. Sec-5 FF suffix inside the load (HSL_PORT.md section table: no real refs). Sec 5 loads before sec 6 | proposed 2026-11-01, not built; **not needed by picker v2** (LOOK_PICKER §10.3): release unless v1 returns |
| 0x6143a400–0x6143a800 | 9 | **film menu v2** fm_core: fm_load / fm_check / fm_crc + LOOKS.BIN path, header template, range tables (patches/film_menu_v2/fm_core.s.in, 845 B at 0x6143a410; test13: + fm_mod, 971 B). FF guards 0x6143a400–a410 and the FF tail to 0x6143a800 (0x6143a350–0x6143a400 left free: the `cmp 0x6143a350,a0` bound at 0x613feff6). Called only from the editor ed_trig with a valid P (the loader gate already required all 9 sections). Replaces the unbuilt look-picker v1 proposal | built + emulator-verified (test12e) |
| 0x605b7190–0x605b73f0 | 3 | **look editor** ed_core: ed_get / ed_default / ed_set / ed_trig (patches/look_editor, docs/LOOK_EDITOR.md; 529 B used, 543 B in 12c). Guard 0x605b7180–0x605b7190 (stock data ends 0x605b717f); 0x605b73f0–0x605b7400 is the loader's guard | built + emulator-verified (test12) |
| 0x60b9dd10–0x60b9dff0 | 5 | **look editor 12d** ed_view: ed_guide (current state in the guide label) / ed_info (INFO cycle) / ed_probe (key-probe text, also called by look_extras ex_guide) + strings (patches/look_editor/ed_view.s.in; 713 B used, 612 B with `--no-probe`). FF guards 0x60b9dd00–dd10 (stock data ends 0x60b9dcff) and 0x60b9dff0–e000 (sec 5 load end). Grew from 12c (0x60b9dd10–de70): takes the whole released look-picker v1 claim, including the 0x60b9de80–e000 tail FILM_MENU_V2 §4 listed as an overflow option for fm_load | built + emulator-verified (test12d) |
| 0x612429c0–0x61242cf0 | 6 | **look editor** ed_ui: ed_init / ed_poke / ed_rprobe / ed_oprobe (12d key probe) / ed_save / ed_wfile / ed_crc + paths (800 B used in 12d; ed_event removed). Guards 0x612429b0–0x612429c0 (stock data ends 0x612429af) and 0x61242cf0–0x61242d00. Reuses the dead v1-loader range (v1 must stay retired) | built + emulator-verified (test12d) |
| 0x601e323c–0x601e383c | 1 | **look extras** ex_core / ex_ui (patches/look_extras, docs/LOOK_EXTRAS.md; 1112 of 1536 B used). Dead EVF gamma step-2 and step-1 R/G/B tables (only refs: step-table words 0x601e3c90–98, 0x601e3ca0–a8); adjoins View Assist's step-0 tables at 0x601e383c. Replaces non-FF (EVF LUT) bytes | built + emulator-verified (layer over test12c) |
| 0x601e2f3c–0x601e323c | 1 | **look editor 12e** ed_keys: ed_page (record +36: MENU 0x900e / PLAYBACK 0x9010 page key) / ed_info (record +44) / layer words ed_cfg_fv, ed_cfg_fl, ed_cfg_x (patches/look_editor/ed_keys.s.in). **test13:** + ed_poly (wheel polygon follows the page), 552 B used (0x601e2f3c–0x601e3164) Dead EVF gamma step-3 R/G/B tables (only refs: step-table words 0x601e3cb0/b4/b8; build-checked). Replaces non-FF EVF LUT bytes; rest of the range stays stock. **0.29p1 page_order:** + po_init 0x601e3168–0x601e31fb (147 B, record +4 open hook) | built + emulator-verified (test12e) |
| 0x601e2c3c–0x601e2f3c | 1 | **film menu v2** fm_ui: fm_valid / fm_up / fm_down / copy helpers (patches/film_menu_v2/fm_ui.s.in, 660 B). Dead EVF gamma step-4 R/G/B tables (only refs: step-table words 0x601e3cc0/c4/c8; build-checked) | built + emulator-verified (test12e) |
| 0x601e283c–0x601e2c3c | 1 | **mono presets** (patches/mono_presets, docs/MONO_PRESETS.md): mp_info_f / mp_info_s / mp_set / mp_resume + (test13c) mp_lbl1/2 preset guide label + key/id tables + 6 presets, 1020 B (test13c; hook calls at 0x60e27209 / 0x60e275c1; test13b: 764 B, grew by the redraw poke; starts in the dead EVF step-6 B table, then the whole step-5 R/G/B tables). Only refs: step-table words 0x601e3ce8, 0x601e3cd0/d4/d8; one mid-instruction false positive at 0x60d37d59, dis-checked; build-checked | built + emulator-verified (test13b) |
| 0x601e173c–0x601e1b3c | 1 | **mono picker part B** (v0.15, patches/mono_presets mp_b: label + keys/ids/presets, 800 B). Dead EVF gamma step-11 R/G/B + step-10 R tables (only refs: step-table words 0x601e3d30/34/38, 0x601e3d20; build-checked) | built + emulator-verified (v0.15) |
| 0x601e263c–0x601e283c | 1 | **(test13 red probe: 510 B, grows through the dead step-6 G table, ref 0x601e3ce4 also build-checked; + probe_bank / probe_set / p_find, hook 0x6035caad)** **bloom colour** bw_tint + halo stub + t_w (25 weights) / t_k (patches/bloom `--halation`, docs/HALATION_RED.md §8; 252 B). Dead EVF gamma step-6 R table (only ref: step-table word 0x601e3ce0, build-checked). Step-6 G 0x601e273c–0x601e283c stays stock. test13b: replaces the 0x60210e10 red-bloom stub (that block is FF again) | built + emulator-verified (test13b) |
| 0x601e123c–0x601e12b8 | 1 | **v0.17 extended H/L LUTs** hue[31] + light[31] (patches/bundles `--hl-ext` / patches/hl_ext, docs/V02_BUNDLES.md "Extended H/L"; 124 B). Dead EVF gamma step-13 G table 0x601e123c–0x601e133c (only ref: step-table word 0x601e3d54; abs32 scan build-checked); rest of the table stays stock | built + emulator-verified (v0.17) |
| 0x601e113c–0x601e123c | 1 | **live-view look preview** `lv_art` (patches/lv_art, docs/LV_ART_PREVIEW.md; 177 B default / 181 B with grain, rest stock). Dead EVF step-13 R gamma LUT; only ref = step-table word 0x601e3d50. Same dead-EVF argument as View Assist / lv_bundles | built + emulator-verified (not integrated) |
| 0x601e143c–0x601e173c | 1 | **aspect v6/v7** (patches/aspect): v6 LV case blocks S7–S10 at 0x601e1440–0x601e14a4 (docs/ASPECT.md §1e); v7 pixel-size readout table 0x601e14b0–0x601e15ea + icon lists A/B 0x601e15f0–0x601e1660 (§1f); v8 size-text label stubs + "XPAN %dx%d"/"UW %dx%d" 0x601e1660–0x601e16f6 (§1g, claim to 0x601e1730); rest stock. Dead EVF gamma step-12 R/G/B tables (only refs: step-table words 0x601e3d40/44/48; whole-image u32 scan build-checked) | built + emulator-verified (v6 test13; v7 157/157) |
| 0x601e203c–0x601e263c | 1 | **[removed in v0.14; range re-claimed by v0.15 mc below]** **video log fix + probe** (patches/video_log/build_probe.py): vlog_hook (trigger = movie picture mode A+354) + heap-P probe ring/label + vlog_txt, 627 B at 0x601e203c (dead EVF step-8 R/G/B; refs only step-table words 0x601e3d00/04/08); vlog_dump (LOGDBG.TXT, entered from loader sd_back 0x605b7420, ends jmp ed_trig), 369 B at 0x601e233c (dead EVF step-7 R/G/B; refs only 0x601e3cf0/f4/f8). look_extras 0x601e3551 → calls vlog_txt. 0x60210c90 stub retired (FF) | built + emulator-verified (v0.14) |
| 0x601e1e3c–0x601e283c | 1 | **v0.15 MONO-colour UI** `mc` (patches/mono_colour/mc_ui.s.in + build_v15.py, docs/MONO_COLOUR.md §v0.15): MONO-slot colour editor routing, virtual S/H/L for colour MONO slots, Film page across slot types. Dead EVF gamma step-9 G/B, step-8 R/G/B, step-7 R/G/B, step-6 R/G tables (only refs: step-table words 0x601e3d14/18, 0x601e3d00/04/08, 0x601e3cf0/f4/f8, 0x601e3ce0/e4; three mid-instruction false positives 0x6002084b / 0x603e8ae2 / 0x606d9029 (call rel32 bytes), dis-checked). Step-9 R (art stub 0x601e1d3c) and step-6 B (mono presets 0x601e283c) untouched. The v0.14-removed video-log probe / bloom-colour stubs held parts of this range. Heap P+928..959 (session +928, Film positions +932..935, 'EP7C' +956) | built v0.15 |
| 0x601e383c–0x601e38a0 | 1 | **v0.21 grain labels** (patches/v021): 6-pointer table at 0x601e3840 (Off = the old ex_ui string) + "1 Grain 1".."1 Grain 5" (74 B). Dead EVF step-0 R table (only ref: step-table word 0x601e3c80); rest stock. Inside the old v0.15 mc data claim (not in v0.16+ releases) | built + emulator-verified (v0.21) |
| 0x601e3890–0x601e38f9 | 1 | **v0.22 noise filter** ng_set / ng_get (patches/v022, 105 B; Noise Filter 1334); ng_pick / ng_put + maps at 0x601e1b90–0x601e1bec (92 B, dead EVF step-10 R after ex_rs; only ref 0x601e3d24 → 0x601e1b3c). Dead EVF step-0 R table after the grain labels; only ref: step-table word 0x601e3c80. (The dropped grain C probe used the same range.) | built + emulator-verified (v0.22) |
| 0x601e393c–0x601e3ae4 | 1 | **v0.25** sc_get / nr_get / sc_slot + Extras sector 8 sg / ss / su + sl_pick (patches/v025, 424 B; dead EVF step-0 G, B: only refs 0x601e3c84, 0x601e3c88). Free to 0x601e3b3c |
| 0x601e25ec–0x601e279b (claim to 0x601e283c) | 1 | **v0.26 movie colour** mv_key / mv_msg / mv_s / mv_wb / mv_prof / mv_cons (patches/v026_movie, 431 B; dead EVF step-7 B, step-6 R/G: only refs 0x601e3cf8, 0x601e3ce0, 0x601e3ce4; build-checked). 0x601e24ec–0x601e25ec is rotation's |
| 0x601e1e3c–0x601e2320 (claim to 0x601e233c) | 1 | **v0.26 Movie slot + wheel** mv_sw / mv_lc / mv_exit / mv_get / mv_def / mv_set / mv_poly / mv_sv / mv_tbl / mv_gsave + data (about 1230 B, `wheel=True` only; dead EVF step-9 G/B, step-8: same refs as v0.15 mc). 0x601e1d78–0x601e1e3c stays unused: word 0x611a5fc4 reads as 0xa01e1e01 (byte table, not a pointer) |
| 0x60316bfb (7), 0x60315900 (8); 0x6030bd5d, 0x6030bb5b, 0x6030bb6e, 0x601e0ed5, 0x601e10fd, 0x60353c6f (rel32 at +1) | hooks | v0.26 movie colour: jmp mv_key, jmp mv_msg; getter or stub targets -> mv_s, mv_wb, mv_prof, mv_cons |
| 0x60acb0e4, 0x60acb174, 0x611a3b6c (data); 0x60e5951c (6), 0x609330bf, 0x609330f9, 0x607fa355, 0x605b73a1, 0x605b7420, 0x601e0ee2, 0x601e110a (5 each) | hooks | v0.26 Movie slot: facade get/default, state 7 exit, Live Control INFO, polygon reads, GUI setter, `ed_trig` save call, sd_back jmp, lv/tone slot reads. mc can't be combined without chaining |
| 0x601e0f5c–0x601e102b (claim to 0x601e103c) | 1 | v0.26 Movie slot label `mv_la` / `mv_lc2` / `mv_lb` + text (mvh.s.in, 207 B; dead EVF step-14 R/G tail after lv). Hooks: jmp rel32 at 0x60df255f, 0x60df25dc now target it, falling through to the film-menu hooks |
| 0x601e0b3c–0x601e0e3c | 1 | v0.26 Movie slot `mv_trig`, `mv_load` (patches/v026_movie/mvl.s.in, about 650 B). Dead EVF step-15 R/G/B; only refs 0x601e3b40/44/48, others dis-checked false positives |
| 0x601e2a98–0x601e2c3c | 1 | v0.26 Movie slot `mv_save` + paths (mvs.s.in, 298 B). Dead EVF step-5 tail; only ref 0x601e3cd8, others dis-checked false positives |
| 0x60303093, 0x602ab488, 0x60299b75, 0x6029fe64, 0x605554bc; 0x602a8095, 0x6028d08a | 4 each | v0.25: getter rel32 of the Shading Comp. (key 0x8c21) reads -> sc_get; stills Noise Filter (key 0x9719) reads -> nr_get |
| 0x601e383c–0x601e3a3c | 1 | **v0.15 mc data** (407 B: GetValue(111) return addresses, keys, MONO preset ids/values/names, label texts). Dead EVF gamma step-0 R/G tables (only refs: step-table words 0x601e3c80/84; false positive 0x608ec4b7 dis-checked). Step-0 B stays stock | built v0.15 |
| 0x601e103c–0x601e113c | 1 | **v0.19 Blacks/Whites** `tone` piece A, gate (patches/tone_ends, docs/TONE_ENDS.md §6; 212 B used, 0x601e103c–0x601e1110, rest stock). Dead EVF gamma step-14 B table; only ref: step-table word 0x601e3d68 (brute-force abs32 false positives 0x606209a4 / 0x6064475d are instruction bytes, pinned + dis-checked in build.py). Step-14 R/G = lv, step-13 R = lv_art | built + emulator-verified (stage 1, not released) |
| 0x601e123c–0x601e133b | 1 | **v0.19 Extras sectors 6/7** `tone_x` (patches/v019/tone_x.s.in, docs/TONE_ENDS.md §7; 255 B). Dead EVF gamma step-13 G table (the reverted v0.17 hl_ext LUTs are not in v0.18/v0.19); only ref: step-table word 0x601e3d54 (build-checked by brute scan) | built + emulator-verified (v0.19) |
| 0x601e133c–0x601e143c | 1 | **v0.19 Blacks/Whites** `tone` piece B, remap (235 B used, 0x601e133c–0x601e1427, rest stock). Dead EVF gamma step-13 B table; only ref: step-table word 0x601e3d58. Step-13 G (0x601e123c, v0.17 hl_ext claim) and step-12 (aspect, from 0x601e1440) untouched | built + emulator-verified (stage 1, not released) |
| 0x601e24ec–0x601e25ec | 1 | **v0.26 video rotation** rot_start / rot_free / rot_mat (patches/v026_rot, docs/VIDEO_ROTATION.md; 254 B). Dead EVF step-7 G/B tables; only refs: step-table words 0x601e3cf4 (G start, before the range) and 0x601e3cf8; build-checked | built + emulator-verified, not camera-tested |
| 0x6203c8bb (1 B) | .bss | **ap_custom** boot byte: 0 at power-on (boot clear 0x62038100–0x6203c934, as the rotation latch). Bit 0: P's stale marks cleared (0.30b10); bits 4-7: BUNDLES retries used (0.31a1, max 4). Indirect cached byte store only |
| 0x6203c8ba (1 B) | .bss | v0.26 video rotation latch, cached store. Padding between sensor statics 0x6203c8b8 (u16) and 0x6203c8bc (u32); 0x6203c8bb stays unused | built + emulator-verified, not camera-tested |
| 0x60210f80–0x60210fe5 (claim to 0x60210ff0); hook 0x60339d3d (4, rel32) | 1 | **grain_fast t1** `gf_dev` (patches/grain_fast, 101 B). Selector call in the request driver -> stub -> stock selector. Overlaps the unbuilt aperture ring `.lens` claim (FF in v0.26): never combine. 0x60210f77–f80 and 0x60210ff0– stay FF | built + emulator-verified, not camera-tested |
| 0x601e053c–0x601e0aac (claim to 0x601e0b3c); hooks 0x603579b8 (word), 0x603eabd8 (rel32), 0x6055e6b2 (3 B, `bw_default` 600 -> 1024) | 1 | **grain_cpu t1** gc_flag / gc_gs / gc_open / gc_grain / gc_tbl / gc_p1 / gc_p2 + tables, seed word (patches/grain_cpu, 1392 B). Dead EVF gamma tables; only refs step-table words 0x601e3b50/54/58/60/64/68, six false positives pinned in build.py. Replaces non-FF bytes. grain_fast t1 not layered | built + emulator-verified, not camera-tested |
| 0x601e023c–0x601e0ae8 (claim to 0x601e0b3c); hooks as grain_cpu t1 + 0x60d7f272, 0x60d7f2ce (rel32) | 1 | **grain_cpu d1** diagnostic (patches/grain_cpu/gd.s.in, 2220 B). Dead EVF gamma tables, extra refs 0x601e3b70/74/78, one false positive pinned. Heap P+1000 = pointer to its 64-B record. Replaces t1, never both | built + emulator-verified, not camera-tested |
| 0x601dff3c–0x601e089a (claim to 0x601e0b3c); hooks as grain_cpu t1 + 0x605b7421 (sd_back rel32) | 1 | **grain_cpu d2** diagnostic (patches/grain_cpu/gd2.s.in, 2398 B). Dead EVF gamma tables, extra refs 0x601e3b70..88, false positives pinned. Heap P+1000 = pointer to its 736-B block. Replaces t1 and d1, never together | built + emulator-verified, not camera-tested |
| 0x601dff3c–0x601e0990 (claim to 0x601e0b3c); hooks as grain_cpu d2 | 1 | **grain_cpu d3** (patches/grain_cpu/gd3.s.in, 2644 B). Same claim as d2; replaces it, never together | built + emulator-verified, not camera-tested |
| 0x601dfc3c–0x601e0918 (s3, 3292 B; claim to 0x601e0b3c); hooks 0x603579b8, 0x60357b1f (words), 0x603574a0, 0x603eabd8, 0x605b7421, 0x601e32c9, 0x601e33d8, 0x601e1264, 0x601e128c, 0x601e12eb, 0x601e2e36 (rel32), 0x601e356e (word), 0x601e2478 (5), 0x6055e6b2 (3), 0x605b7753 (1), 0x601e0d12/15 | 1 | **grain_cpu s1** (patches/grain_cpu/gs1.s.in, 3200 B). Dead EVF gamma tables, refs 0x601e3b50..3b98 only, false positives pinned. Slot +50 = Grain. Job+15491 = route marker. Heap P+1000 = its 736-B record, block +95 = level for the next work list (s3). Replaces t1, d1..d3 | built + emulator-verified, not camera-tested |
| 0x601dfc3c–0x601e09b4 (claim to 0x601e0b3c); hooks as grain_cpu s3 without sd_back, plus 0x601e3348 (6, ex_default tail) | 1 | **v0.27 grain** (patches/grain_cpu/gr1.s.in via patches/v027, 3448 B). Same claim as s1/s3; replaces them. Record in RAM only (heap P+1000, 128 B) | built + emulator-verified, not camera-tested |
| 0x601dfc3c–0x601e0850 (3092 B, claim to 0x601e0b3c); hooks as v0.27 r1 | 1 | **v0.27 grain r2** (patches/grain_cpu/gr2.s.in via patches/v027): s3's grain, r1's cleanup. Replaces r1 | built + emulator-verified; grain camera-tested as s3 |
| 0x601de13c–0x601de280 (324 B, claim to 0x601de33c) | 1 | **sharp_off t1** (patches/sharp_off/sh.s.in, docs/SHARPENING_OFF.md): sh_get / sh_msg / sh_sg / sh_ss / sh_su / sh_def + 3 strings (`.balign 4`, no word tables). The two lowest dead EVF gamma tables; only refs: step-table words 0x601e3c20/24 (false positive 0x606c81c5 = jmp bytes, dis-checked). Below grain's block (0x601dfc3c), which grows down: keep 0x601de33c–0x601dfc3c between them | built + emulator-verified, not camera-tested |
| 0x602a7edb (rel32), 0x60315901 (jmp rel32), 0x601e1264 / 0x601e128c / 0x601e12eb / 0x601e3349 (jmp rel32), 0x601e12aa (imm32), 0x605b7754 (1), 0x601e0d12 (2), 0x601e0d15 (1) | hooks | sharp_off t1: capture Sharpness read → sh_get; message hook jmp mv_msg → sh_msg (then mv_msg); tone_x sector ≥ 7 jumps gc_sg9/ss9/su9 → sh_sg/ss/su; ex_default tail gc_def → sh_def; "Extras: 1-9 only" → sh_x; SD loader span +51 = 1; mv_load zero check 868/12 (+52..63) | built + emulator-verified |
| 0x601de33c–0x601de520 (484 B, claim to 0x601de53c); hooks 0x60dd5ce5 (5), 0x6066389a (7), 0x60663906 (7), 0x605d529b (6), 0x605e278f (6), 0x605e6658 (6), 0x605d267a (7), 0x605d2830 (7), 0x60df798a (5), 0x60df7b55 (5), 0x60e32899 (5), 0x60e3bde8 (6); data 0x607175cc (8), 0x607175f8 (8) | 1 | **aspect_fix t1** (patches/aspect_fix/af.s.in, docs/ASPECT.md §1i, issue #23): af_sel / af_dim1/2 / pr_w1-3 / au_mask / au_thr / ag1/2 / mt / sv, ids 6/7 → 16:9 in AF/AE/overlay lookups. Dead EVF gamma tables 3/4 (refs: step-table words 0x601e3c28/0x601e3c10; byte matches at 0x606d9c34, 0x609dd8dd, 0x608ebd5f dis-checked). Also **removes the v2 boot clamp** (0x601929a4 and 0x60210e90 stock again) | built + emulator-verified (0.28a1), not camera-tested |
| 0x601e1d80–0x601e1e00 (128 B) | 1 | **aspect_scp t1** (patches/aspect_scp, docs/ASPECT.md §1j): 7-part list `{0xffff,7,7,bitmap}` for SCP aspect widget record 0x610a3c38 + 7 zero u16. Dead EVF step-9 R tail after the art stub (0x601e1d3c–0x601e1d78); only table ref step-table word 0x601e3d10; no u32 into the block (0xa01e1e01 at 0x611a5fc4 is outside). 0x601e1d78–0x601e1d80 and 0x601e1e00–0x601e1e3c stay stock | built + emulator-verified (0.28c1), not camera-tested |
| 0x610a0798–0x610a07d8 (64 B, sec 6 data); 0x610a3c6c (12, record +0x34..+0x3f); 0x60e00bdf, 0x60e071e4 (6 each) | 6 / hooks | **aspect_scp t1**: 8-entry SCP aspect cell `{value, index}` list over the record's old 5-part list (dead after the move, record was its only ref); record count 5→7 + pointers; both cell builders' list pointer + count 6→8 |
| OSD 0x101 bitmaps 5866 (payload + desc size), 5889 (payload + desc w/h 169→106 + size) | OSD | **aspect_scp t1**: in place, "XP" / "21:9" 106×31 SCP cell icons (17:9 cell icon; High Res Shot "50M F"). No directory/table edit |
| 0x601e233c–0x601e248c | 1 | **v0.19 look tone** `lt_post` / `lt_mod` (patches/v019/look_tone.s.in, docs/TONE_ENDS.md §9; 336 B). Dead EVF gamma step-7 R/G tables 0x601e233c–0x601e253c; only refs: step-table words 0x601e3cf0/f4 (build-checked) | built + emulator-verified |

| OSD 0x101 off 0x15115e0–0x1512768 | OSD res 69 tail | **aspect v8 icons** (patches/aspect/osd_icons.py): 4 payload+descriptor pairs (XPAN/21:9 white+green), runtime 0xa3e22600–0xa3e23788; resource-69 directory size (off 0x454) 0x811600 → 0x812800; bitmap table words ids 5687/5685/4859/4431 (off 0x465218/0x465220/0x463e80/0x464530) | built + decoder-verified (v0.15) |

## live_nd (0.31n2, patches/live_nd, docs/LIVE_ND.md "As built")

Layered on v0.29a and on v0.30's chain; in 0.31t2 via patches/v031 (v030 chain → recview/grain_kind → halation). Built +
emulator-verified, not camera-tested. ND3/ND4 = one frame per press, except AP ME + drive Custom Self-timer = one press.
0.31n1's +156 hook and n8's lnd_cont are gone. The readout (`--log`) is a diagnostic option only; its old A/B placements
now belong to halation (0x601de880–0x601dea3c) and are not reserved.

| Range or site | Section | Owner |
|---|---|---|
| 0x601de540–0x601de724 (484 B, claim to 0x601de740) | 1 | **live_nd 0.31n2**: lnd_kg / lnd_ap / lnd_ape / lnd_n / lnd_kn / lnd_a / lnd_nd / lnd_ns / lnd_st, "ND3"/"ND4", sid-267 validator list, three 4-entry Number of Frames lists. Dead EVF; only refs: step-table words. 0x601de780–0x601de800 is recview's |
| 0x602e7da1, 0x602f08ec, 0x609350be, 0x6094268a, 0x60945bcc, 0x6094a594, 0x6094de0c, 0x6096093e, 0x6095218d, 0x609521d0 (4 each, rel32) | hooks | live_nd: `call 0x602afa81,[],4` after `mov 469/470/471,d0` -> lnd_st (custom self-timer frames / interval / delay) |
| 0x6043fc3a (2) | data | live_nd: drive rule DB record 72 (sid 3281), rule 10 (sid 24 == 211) map entry 0x6043fc38 (24 -> 0) -> (24 -> 24): Custom Self-timer allowed in AP Multiple Exposure |
| 0x602a8379, 0x602a838c (4 each, rel32) | hooks | live_nd: capture population Auto Gain (key 0x1851) -> lnd_kg, frames (key 0x1841) -> lnd_kn. Not ap_custom's capture sites (0x602a8577+) |
| 0x608296d8, 0x60919ec8, 0x6091a848, 0x6091b068, 0x6096b2cb, 0x6096ca1d (4 each, rel32) | hooks | live_nd: sid-267 reads (ME on, ME controller, ME sequence parts) -> lnd_n |
| 0x60cdcd27, 0x60cddb18, 0x60cde34c, 0x60cea731 (4 each, rel32) | hooks | live_nd: app-layer sid-267 reads via 0x60ccf9f3 -> lnd_a |
| (withdrawn in n7) | – | n5/n6 continuous route: 0x602b9b8b, 0x602b9860, 0x609351be, 0x60935637, 0x6094b00d, 0x60965c38 (rel32), 0x604345b4, 0x6043ad10, 0x60b4ffac (data) are **stock again** (camera 0.30b7: hang) |
| 0x604cebc8 (10) | data | live_nd: validator record 438 (sid 267) list pointer + byte count 2 -> 4 |
| 0x611bf20c, 0x611cc978, 0x611bf21c, 0x611cc988 (8 each), 0x6117b156 (6) | data | live_nd: Number of Frames descriptors 0x611bf200 / 0x611cc96c, both lists (+12 row, +28 popup) pointer + count 2 -> 4; Shooting Menu row summary {267, count, list} at 0x6117b154 count 2 -> 4 + list |
| 0x60ade969 (1) | data | live_nd: menu grey-out table 0x60adf518, id 267 (record 0x60adfa1c, 39 condition bytes at 0x60ade957): condition 24 (`sid 24 == 211`, AP Multiple Exposure) -> 23 (`sid 24 == 210`, already in the list). Bytes not shared with any other id |
| 0x604760b0–0x604765a0 (1264 B), 0x6047a808 (2) | data | live_nd: AP Multiple Exposure forced-value block 0x60475e88 (index 0x6047a530, entry 0x6047a800): pair 267 = 2 removed (tail shifted down), count 227 -> 226. **Any layer editing AP-mode preset blocks must merge** |

## ap_custom (0.30a1, patches/ap_custom, docs/AP_CUSTOM.md; built + emulator-verified, not camera-tested)

| Range or site | Section | Owner |
|---|---|---|
| 0x601df03c–0x601dfc27 (3051 B in 0.31c1; ap_load's zero check pinned at 0x601df8e2 for patches/halation; claim 0x601df03c–0x601dfc2c, step word 0x601e3bd0 included, false positive 0x606c1305 pinned) | 1 | ap_P / ap_q / ap_swap / ap_unswap / ap_scr / ap_scr2 / ap_sc / ap_sinfo / ap_init / ap_mode / ap_on / ap_val / ap_get / ap_s / ap_tx / ap_key / ap_msg / ap_tb / ap_lc / ap_ccg / ap_la / ap_lb2 / ap_lbl / ap_pre / ap_post / ap_load / ap_save + AP.BIN paths. Dead EVF gamma tables whose only refs are step-table words 0x601e3ba0/a4/a8, 0x601e3bb0/b4/b8, 0x601e3bc0/c4/c8, 0x601e3bd4/d8 plus the tail of the 0x601df03c table (ref 0x601e3bd0 points at its start, outside) (build-checked on stock and v0.29a; the false positive 0xa01df0cc at 0x606c1305 is below the claim). 0x601dfc2c–0x601dfc3c stays stock before grain. **0x601dea3c–0x601df0e0 unclaimed** (live_nd took 0x601de540–0x601dea3c); grain's block can no longer grow down |
| 0x602a8577, 0x602a85b7, 0x602a85cd, 0x602a85e5 + 0x14·k (k 0..10) | hooks (rel32) | capture population getter calls (pm, COLOR profile, S 0..11) -> ap_get |
| 0x601e3a5c (inside v0.25), 0x6055e79b (inside wb) | hooks (rel32) | sc_prop / wb_prop getter calls -> ap_get |
| 0x6055e7e7 (5) | hook | tbl_x `add d3,a0; ret [d2,d3],8` -> jmp ap_tx |
| 0x60316bfb, 0x60315900, 0x60e5951c, 0x60df255f, 0x60df25dc, 0x605b7420, 0x601e0bdf (jmp rel32); 0x6030bd5d, 0x601e0ee2, 0x601e110a, 0x601e202d (call rel32) | hooks (chained) | re-pointed from mv_key / sh_msg / mv_lc / mv_la / mv_lc2 / mv_trig / ed_trig / mv_s / mv_tbl ×2 / mv_ccg to ap_key / ap_msg / ap_lc / ap_la / ap_lb2 / ap_pre / ap_post / ap_s / ap_tb ×2 / ap_ccg; every miss falls through to the previous target |
| 0x60e4cea8 (6), 0x60e4cf21 (7) jmp; 0x61185be0/c18/c50/c88 (data, were po_init) | hooks | 0.30b3: screen lookup entries -> ap_scr / ap_scr2 (SCP route; v0.15 mc's sites, mc is not in the line); COLOR1-4 records +4 -> ap_init -> po_init |
| heap P +984 'EP7A', +988 P3, +992 'EP7U'; P3 +808 pending, +809 armed, +896..959 sanitised AP row (0.31c1) | heap |
| 0x61378ca0–0x61378d38 (152 B, claim 0x61378ca0–0x61378d40) | 7 | **ap_custom 0.31c2** ap_gd + 4 texts (guide label for locked Extras sectors on P2/P3). Section-7 FF tail, 16 B FF guards checked; no reference into it (build-checked). Inside MONO-colour v0.3's old claim (0x61378c80–0x61378f7c), which no release since v0.15 builds: **don't revive MONO-colour v0.3 here without moving this**. Clear of the aperture ring `.ae` claim (0x61378f9c–) |
| 0x6025aa98 (data), 0x601e2046 / 0x601e210c (imm16 in the movie block) | hooks | 0.31c2: guide part word -> ap_gd (was ex_guide); mv_get / mv_set `1686` -> -1 (COLOR4 cursor is stock again on P2/P3) |
| 0x60acb0e4 (data), 0x607fa355 (+1 rel32) | hooks | 0.31c1: facade GetValue -> ap_xg, GUI setter -> ap_xs, in front of mv_get / mv_set (Extras on P2/P3) |
| 0x611a2c68 (data word) | hook | 0.30b7: SsMenuLv handler word 24 (state 3 = SCP, INFO release, 0x60e56f3f) -> ap_sinfo. 0x611a2d40 / 0x611a2eab (b6) and 0x611a2c3c (b5) are stock again | AP slot marks (free in v0.29a: movie +960..983, grain +1000, mono +1004.., film +1016..) |

## min_ss (0.30m4, patches/min_ss, docs/MIN_SHUTTER.md; built + emulator-verified, not camera-tested)

m1's two OK-table words (0x6114883c, 0x611488fc) are stock again in m2.

| Range or site | Section | Owner |
|---|---|---|
| 0x601dea50–0x601df014 (1476 B, claim 0x601dea3c–0x601df03c) | 1 | min_ss data: sid-1147 label list (40 × 12), the two Custom Menu OK tables + {1, 1147 -> (8, 0x1aa)} (9 + 8 × 24), page-0x13cc row-info arrays of both menu trees + Lowest S/S record (2 × 8 × 36), E1 row list [273, 112, 1147, 143, 35] (m3). Dead EVF gamma tables at 0x601dea3c..0x601def3c; only refs are step-table words; four instruction-byte false positives pinned in build.py. 0x601df03c–0x601df0e0 stays free (ap_custom from 0x601df0e0) |
| 0x6117ea54 (4), 0x6117ea5e (2), 0x61160fb8 (4), 0x61160fc2 (2) | 6 data | D1 page entries (both trees): rows pointer -> copy, count 7 -> 8 |
| 0x61150b7e (6) | 6 data | E1 (column mode 93) row-list record: count 4 -> 5, list -> our copy (was RAM .data 0x61fc1f3e) |
| 0x6114c290 (16), 0x6114c2b4 (16) | 6 data | 2CNL kinds 0x4b / 0x4c: both OK-table pointers + counts 8/7 -> 9/8 (items stock again in m4) |
| 0x611d8bdc (8) | 6 data | stock Lowest S/S picker label list 0x611d8b24: value 0 kind 5 "1''" -> kind 4 string 71 "Auto" |
| 0x604d1c74 (4), 0x604d1c7c (2) | 2 data | validator record 1061 (sid 1147): list -> stock list + 30, bytes 110 -> 80 |
| 0x604279c9–0x604279f5 (44) | 2 code | AE record builder, rewritten in place: +30 = (1147 == 0) ? 0x7eee : 1147 (calls 0x6005e971, same frame) |

## E-M10 IV 1.1 (separate image, generated/em10iv_vivid; not camera-tested)

Every row above is E-P7 only. **Do not reuse the E-P7 dead EVF gamma tables here: this body has an EVF.** Only FF tails. Full table: docs/PORT_EM10IV.md section 4.

| Range or site | Section | Owner |
|---|---|---|
| 0x60210100–0x60210680 | 1 | patches/em10iv_vivid host: pick, m_get, cap_over, conv1/2, hl, wb_get, sc_get, nr_get, tone (1408 B). Guards 0x60210078–0x60210100, then FF to 0x60210800 (520 B free) |
| 0x605b1900–0x605b1c05 | 3 | LOOKS.BIN loader (773 B). Guards 0x605b18c0–0x605b1900, then FF to 0x605b2000 |
| 0x622ca682 | .bss | Loader state, u16: 0, 0xFFFF, or (L - 0xa1dd8d40) / 16 + 1. Same object offset as the E-P7's 0x622cbcc2 |
| 0x602d70a1 (5), 0x602b77a8 (5), 0x603f351c (6), 0x603f6055 (6), 0x603bd332 (5), 0x603be45b (7) | hooks | sd_hook, cap_over, conv1, conv2, hl, tone |
| 0x602b7627; 10 WB; 5 shading; 2 NR (4 B each, rel32) | hooks | m_get; wb_get; sc_get; nr_get: addresses in patches/em10iv_vivid/build.py |
| 0x6036164c (3), 0x60361769 (2) | data | Job size 15484 → 15508; tail memset 16 → 40 |

## recview (0.31r1, patches/recview, docs/ISSUES_19_20.md "As built (recview r1)"; built + emulator-verified, not camera-tested)

| Range or site | Section | Owner |
|---|---|---|
| 0x601de780–0x601de7d5 (85 B, claim 0x601de780–0x601de800) | 1 | rv_gate / rv_sub. Dead EVF gamma table space after live_nd's claim; only refs are step-table words (build-checked). 0x601de800–0x601dea3c stays free |
| 0x6055e613 (5, jmp rel32, inside the bloom block) | hook (chained) | bloom_flag's tail `jmp 0x603eabdd` -> `jmp rv_gate`, which replays `movbu (24054,a3),d0; cmp 0,d0` and jumps to 0x603eabdd |

## grain_kind (gk1, patches/grain_kind, docs/GRAIN_PORT.md "Kind guard fix (gk1)"; in 0.31r2 via patches/recview; emulator-verified, not camera-tested)

| Range or site | Section | Owner |
|---|---|---|
| 0x601de800–0x601de876 (118 B, claim 0x601de800–0x601de880) | 1 | gk_rec / gk_kind / gk_sub. Dead EVF gamma table space; only refs are step-table words (build-checked). 0x601de880–0x601dea3c stays free |
| 0x601dfd30 (7), 0x601dfd87 (6), inside the grain_cpu r2 block | hooks (chained) | gc_flag `movhu (194,a3),d0; movhu d0,(58,a1)` -> jmp gk_rec; `movhu (194,a3),d0; mov 5,d1` -> jmp gk_kind |

## halation (0.31h1 camera-tested; 0.31h2 adds Extras sector 11; patches/halation, docs/HALATION_RED.md §15–16)

Layered on v0.30 (needs grain_cpu r2). Composes with recview in either order (checked).

| Range or site | Section | Owner |
|---|---|---|
| 0x601e0850–0x601e0b34 (740 B, claim 0x601e0850–0x601e0b3c) | 1 | `.text`: hl_pb (blur, map) / hl_box / hl_li / hl_gpb / hl_row / hl_seg (window lock, pass A and pass C loops) + tint and gmax tables. The unused tail of grain r2's claim (grain ends 0x601e084d); same dead EVF gamma tables and refs (step-table words 0x601e3b54/58, grain's pinned false positives) |
| 0x601de880–0x601dea3a (442 B, claim 0x601de880–0x601dea3c) | 1 | `.hlb`: hl_lvl / hl_grain / hl_run P1 (record checks, buffers). After recview's gk_* claim (to 0x601de880), before min_ss (0x601dea3c). Only ref: step-table word 0x601e3c08 |
| 0x601e3ae4–0x601e3b33 (79 B, claim 0x601e3ae4–0x601e3b3c) | 1 | `.hlc`: hl_pa (pass A) + hl_x98 (frees). The unused tail of the v0.25 claim (dead EVF step-0 B); no refs |
| 0x605b7780–0x605b77fb (123 B, claim 0x605b7780–0x605b7800) | 3 | **[with clean_boot: its `cb_zero`, see the section at the end; hl_pc is gone]** `.hlp`: hl_pc (coverage cap, pass C). Section 3 FF tail inside the load, after the SD loader v3 claim; no refs. Runs only when the grain record exists, i.e. after the card loader, so all sections are loaded |
| 0x601dfe2b, 0x601dfe9e (2 each, rel16 inside grain r2's gc_gs) | hooks | `call gc_lvl` -> hl_lvl, `call gc_grain` -> hl_grain (same frames) |
| grain record +96 (u16) | heap | halation word for the job (tint << 4 \| strength), written by hl_lvl, cleared by hl_grain |
| 0x601de280–0x601de331 (177 B, claim 0x601de280–0x601de33c) | 1 | h2 `.hlf`: hl_stg / hl_auto / hl_flag / hl_ua + "Extras: 1-11 only". The unused tail of sharp_off's claim (sh_* end 0x601de280); pinned false positive 0x606c81c5 as sharp_off |
| 0x601e1e04–0x601e1e38 (52 B, claim 0x601e1e04–0x601e1e3c) | 1 | h2 `.hll`: the four "11 Halo …" labels (13 B each). Dead EVF step-9 R tail between aspect_scp's block (to 0x601e1e00) and mv's claim (0x601e1e3c); starts at +4 so the byte-table word 0xa01e1e01 at 0x611a5fc4 stays outside |
| 0x6143a350–0x6143a3e3 (147 B, claim 0x6143a350–0x6143a3f0) | 9 | h2 `.hlx`: hl_sg / hl_ss / hl_su / hl_def (Extras sector 11, slot +52). Sec-9 FF tail before film menu v2's guard 0x6143a400; the `cmp 0x6143a350,a0` at 0x613feff6 is a wrapping hash-table bound (HSL_PORT.md), pinned. Only reached from the look editor (card loaded, so all sections are) |
| 0x601dfdce (4, rel32 inside grain r2's gc_flag) | hook | gc_flag tail `jmp bloom_flag` -> hl_flag (adds Soft Focus flag 0x80 when a COLOR still has a halation stage) |
| 0x601e2e36 (4, rel32) | hook | u_apply `jmp gc_ua` -> hl_ua (a Film pick / Own / Stock sets +52 = 0) |
| 0x601e1264, 0x601e128c, 0x601e12eb, 0x601e3349 (4 each, rel32) | hooks (chained) | tone_x sector ≥ 7 get / set / guide and ex_default tail: sh_* -> hl_sg / hl_ss / hl_su / hl_def (index 10, else sh_*) |
| 0x601e12aa (4) | data | tone_x label word: "Extras: 1-10 only" -> hl_xl "Extras: 1-11 only" |
| 0x605b7721 + 52 (1) | data | SD loader v3 span: slot +52 0..4 |
| 0x601e0d12/15, 0x601df8e4/e7 (1 each) | code | mv_load (MOVIE.BIN) and ap_load (AP.BIN) zero checks: from +53, 11 B |
| slot byte +52 | ABI | Halo: 0 = the look's, 1 Off, 2 Low, 3 Med, 4 High. Not in LOOKS.BIN (a pick resets it to 0); v0.31h1 and older reject a non-zero one |

| 0x61242c30–0x61242ce0 | 6 | **Released (0.31b4).** Held hl_unl (h3–b3 pauses), then hl_cap / hl_g6 in drafts; 0.31b4 uses none of it. Back to the look editor's unused tail |
| 0x601e04c8, 0x601e0510, 0x601e0537 (4 each, rel32 inside grain r2's gc_grain) | hooks | h3–b3 only: gc_grain's unlock calls -> hl_unl. **Stock again from 0.31b4** |
| 0x6005b23a, 0x6005bcff (2 each) | code | halation b4: `mov 10,d0` -> `mov 30,d0` before the watchdog timer set (0x6005b1f8 when SYS_WDT is switched on; 0x600219ab after the flash-op path). Hardware watchdog timeout 10 s -> 30 s |

## exif_name (0.31d, patches/exif_name, docs/FEATURE_GAPS.md "1. Look name in EXIF"; emulator-verified, not camera-tested)

Layered last in patches/v031 (after halation). Text layout shared with Caduceus for OM-3 (name only, no settings code).

| Range | Section | Owner |
|---|---|---|
| 0x61378d80–0x61378ead (301 B, claim 0x61378d80–0x61378f00) | 7 | ex_get / ex_fill / ex_cp / ex_st / ex_fl + "Caduceus ". '*' after the name when the editor's modified test (word ed_cfg_fm = lt_mod) says the slot differs from its look. Section-7 FF tail after ap_custom's ap_gd claim (to 0x61378d40); 16 B FF guards; before the aperture-ring claim 0x61378f8c. No reference into it (build-checked) |
| 0x6030288e (4, rel32) | hook | capture setup `call 0x6005e971,[d2,d3],12` (key 0x5ef1) -> ex_get; writes cap+1448 (ImageDescription, 32 B) and cap+1668 (UserComment text, 117 B) |

## v0.32 (patches/v032: scp_name -> split_tone -> lv_grid -> fw_version 0.32 -> plugin_loader -> keyhook -> overlay_probe; emulator-verified, not camera-tested)

Free space actually left in v0.31d was re-measured for this build (FF or stock-equal, no edit, no live reference), because
several "free" ranges listed elsewhere were stale: 0x601de880–0x601dea3c is halation `.hlb`, 0x601df03c–0x601df0e0 is
ap_custom, and 0x601e1d78–0x601e1e3c is mostly aspect_scp / halation `.hll`.

| Range | Section | Owner |
|---|---|---|
| 0x61242c40–0x61242cca (138 B, claim 0x61242c40–0x61242cd0) | 6 | **scp_name** sn_gd (#41: the Colour Profile page guide label through the guide part chain). Inside the 0.31b4-released ed_ui tail; 16 B FF guards |
| 0x60e2757d (12 B) | hook | scp_name: Profile view COLOR page guide-label write -> jmp sn_gd + 7 nop |
| 0x601e3900–0x601e3930 (48 B, claim to 0x601e393c) | 1 | **split_tone** `.sta` st: the gate (ap_P) + exit. Dead EVF step-0 R tail after v0.22 ng_set, before v0.25. Runs from the first LV frame, so sec 1 |
| 0x601e1bec–0x601e1c38 (76 B, claim to 0x601e1c3c) | 1 | split_tone `.stf` st_m / st_d (miss, C+108 dirty) + st_k (36 B, OM-3 v0.26 table). Dead EVF step-10 R tail after ng_pick, before fw_version |
| 0x60b9df10–0x60b9dfd4 (196 B, claim 0x60b9df10–0x60b9dff0) | 5 | split_tone `.stb` st_b (slots ours / one curve, tone's job guard). The unused tail of ed_view's claim; FF guards df00–df10, dff0–e000. Pinned false positives: data bytes at 0x60b99730 / 0x60b997f0 decode as call/jmp into it |
| 0x60747f30–0x60747fe2 (178 B, claim to 0x60748000) | 4 | split_tone `.ste` st_ch / st_kv (the bend). Sec-4 FF tail to the load end; 0x60747f1c is only the empty ctor-list label (0x6018e1b3, count 0); 0x80dc7f38 words at 0x60a610d2 / 0x60a62125 are sec-5 data (pinned) |
| 0x61378ec0–0x61379000 (285 B in three pieces: `.stg` 115 at ec0, `.stc` 99 at f40, `.std` 71 at fb0) | 7 | split_tone st_g (gates, slot fields) / st_c (S malloc, publish) / st_e + st_pub. Section-7 FF tail after exif_name (code ends 0x61378ead; its claim now ends 0x61378eb0) to the load end. **Takes the unbuilt aperture-ring `.ae` claim 0x61378f8c–0x61379000** (reserved for split tone by the coordinator); a future aperture-ring build needs new space |
| 0x603b1500 (4, rel32) | hook | tone_ends hook `call tone` -> `call st` (st ends `jmp tone`, registers / MDR / stack as found) |
| 0x605b771f, 0x605b7720 (lo) and 0x605b775f, 0x605b7760 (span) | data | SD loader v3 range: slot +62/+63 lo -128, span 255 (any byte; st checks the nibbles). Older firmware rejects such a BUNDLES.BIN |
| heap P+848 (u32) | heap | split_tone block S pointer (class-2 malloc 3120 B, 'EP7S', back-pointer P). Free in the real P [V: grep of every .s.in and build constant; loader staging ends +815, mono +928..955, movie +960.., AP +984..]. st reads it from ap_P's P, never from a swapped P2/P3 (P2 has its file buffer at +800..895) |
| 0x6118cc3c, 0x6118cc84, 0x6118cccc (row 5 aspect word) | 6 data | **lv_grid**: LV grid table row 5 aspect 10 -> 6 (17:9 is unreachable in the selector 0x60e32406) |
| 0x6118c8e4..c904, 0x6118c9d4..c9f4, 0x6118cb14..cb34 (5 bitmap words each) | 6 data | lv_grid: that row's lists -> the XPan thirds bitmap of the class (6105 / 6099 / 6031) |
| 0x6118c86c, 0x6118c95c, 0x6118ca9c | 6 data | lv_grid: 16:9 lists, value 8 (diagonal) -> 65:24 + 21:9 frame lines (6001 / 6087 / 6007) |
| OSD bitmaps 6001, 6007, 6031, 6087, 6099, 6105 (payload + descriptor w/h/size, in place) | OSD | lv_grid: the 17:9 grid bitmaps of the dead lists, rewritten in place (no table, directory or bank change) |
| 0x601e1c68–0x601e1d28 (192 B, claim to 0x601e1d3c) | 1 | **plugin_loader** `.pla` (docs/PLUGINS.md): pl_ap (ap_load, then malloc 16 KB / fopen / size / fread / fclose of `EP7MOD/PLUGIN.BIN`), API table v1 `pl_api` (aligned), path string. Dead EVF step-10 B table after fw_val (0x601e1c64); only ref: step-table word 0x601e3d28 (-> 0x601e1c3c, build-checked); pinned false positive 0x608ebe66 (`mov (7708,sp),d0` bytes) |
| 0x601e1a8c–0x601e1b35 (169 B, claim to 0x601e1b3c) | 1 | plugin_loader `.plb`: pl_chk (magic / ABI / firmware id / size / CRC-32, init, publish) + pl_fw (Firmware-screen text hook). Dead EVF tail of mono presets part B (mp_end 0x601e1a8c), before ex_rs 0x601e1b3c. **Takes the 176 B kept for #32 Sharpness** |
| 0x601df730 (5, d16) | hook | plugin_loader: ap_post's `call ap_load,[d2,d3,a2,a3],24` -> pl_ap (runs ap_load first; once per power-on behind P+992 'EP7U') |
| 0x60d7f271, 0x60d7f2cd (7 each, rel32) | hook | plugin_loader: the Firmware view's two Body value calls fw_val -> pl_fw (plugin text, else `jmp fw_val`) |
| heap P+852 (u32), P+856 (u32) | heap | plugin_loader: +852 'EP7K' = plugin ready (written last), +856 = block B (class-2, uncached; never freed once init ran). The real P only (ap_post's a2 / ap_P). Free in the real P: split_tone +848, mono +928.., movie +960.., AP +984.. |

| **0x607b6420–0x607b8420 (8 KB claim, sec 5)** | 5 | **resident hooks** (patches/keyhook, docs/PLUGINS.md §9). Dead `sdk api` debug-shell handlers (CODE_SPACE_SURVEY §2). 16 B stock guards at both ends; `.kh` 0x607b6430–0x607b64dc (172 B): kh_ret0, kh / kh_chk (plugin key hook), ka_sel, ka_get, API table v1.1 `kh_api` 0x607b64c0. Rest of the claim free for later resident stubs. Build reference scan: 14 dis-checked pinned hits + the 0x40e4ab40 double constant (21 sites); sources in the dead shell code/tables allowed only with the three words below. **0x607b8420–0x607c8420 belongs to the Extras overlay** |
| 0x60a9a918, 0x60a9a920, 0x60a9a928 (4 each, data) | 5 data | keyhook: `sdk` sub-command words api / starttimer / stoptimer -> kh_ret0 (`clr d0; rets`): no console input reaches the shell code (also neutralises the shell for the overlay claim below) |
| 0x60ce011a (7, jmp + 2 nop) | hook | keyhook: ca_key_generic `call 0x60cc9a05,[d2],4` -> jmp kh (miss: rebuilt registers, replayed call, jmp 0x60ce0121) |
| 0x601e1ad0 (4, inside `.plb`) | data | keyhook: pl_chk `mov pl_api,a0` immediate -> kh_api (old v1 table in `.pla` now unreferenced) |
| B+24 (plugin block) | heap | keyhook: key hook word (header reserved bytes 24..27), cached code address inside B |
| 0x6203bcb2 (1 B) | .bss | keyhook: Fn stage byte (docs/PLUGINS.md §12), written by kh_chk on each Fn press (CA task), read by the diag readout K. Boot-cleared pad after the movhu-only u16 0x6203bcb0, before the u32 0x6203bcb4; no abs32 word equals 0x6203bcb1..b3 (either alias); checked by keyhook build.py check_stage. Cached alias. 0x6203bcb3 stays free |
| **0x607b8420–0x607c8420 (64 KB claim, sec 5)** | 5 | **Extras text-overlay probe** (patches/overlay_probe, docs/EXTRAS_OVERLAY.md). Dead `sdk api` handlers, directly after keyhook's claim (keyhook already cut the shell). 16 B stock guards; `.ov` 0x607b8430–0x607b868c (604 B): ov_upd, ov_post, ROW macro, strings. Rest of the claim reserve for the real overlay (stage B). Reference check is a **delta scan**: the whole 0x607b6420–0x607e87c5 shell range is survey-cleared (CODE_SPACE_SURVEY §2.2), so the build proves only that it adds no new reference into the claim beyond the three words below and its own internal code (abs32 every alias + rel/call/jmp) |
| 0x61155e14 (4, data) | 6 data | overlay_probe: Colour Profile editor view vtable +0 (update, 0x60dec790) -> ov_upd (sets the .bss overlay flag when the editor paints; runs the stock body first, same frame/return) |
| 0x60f94820, 0x60fac3f0 (4 each, data) | data | overlay_probe: window vtable +164 (empty post-paint, 0x60cfe263 `retf [],0`, both window classes) -> ov_post. Off path (flag 0) is byte-for-byte the stock empty method |
| 0x622ab792 (1 B), 0x622ab793 (1 B) | .bss | overlay_probe: overlay flag + u8 ghosting counter (uncached alias 0xa22ab792/3). Boot-cleared pad between the u16 at 0x622ab790 and the u32 at 0x622ab794; no abs32 reference (docs/AUTOLOAD.md §Progress; freed when auto-load was shelved) |
| 0x607b8700–0x607b8bf0 (1264 B, inside the overlay claim) | 5 | **diag** `.dg` (patches/diag, docs/PLUGINS.md §10): dg_ap (the plugin loader with stage marks; P+852 cleared first), dg_fw (Firmware "L/OK" readout, K = keyhook stage 0x6203bcb2), dg_upd / dg_dtor (Colour Profile view alive flag), dg_paint / dg_draw (overlay probe rows from the GE paint site; §11: gc = *(painter+8), colour in style +0, default text style if the gc has no font; marks at 0x622ab792 bits 1 and 3), strings, path. Delta reference scan as the overlay's: new refs only from the hook sites below |
| 0x601e1c68 (5, inside `.pla`) | hook | diag: pl_ap's first instruction (CALL16 ap_load) -> `jmp dg_ap`; the rest of `.pla` / `.plb` (pl_ap, pl_chk, pl_fw) is now unreachable, kh_api stays the API table |
| 0x60d7f271, 0x60d7f2cd (7 each, rel32) | hook | diag: Firmware Body value calls pl_fw -> dg_fw (same frame 88; empty field -> fw_val) |
| 0x61155e14, 0x61155e18 (4 each, data) | 6 data | diag: Colour Profile view +0 -> dg_upd (was ov_upd), +4 (dtor 0x60dec697) -> dg_dtor |
| 0x60d005ef (6: jmp + nop) | hook | diag: GE paint routine 0x60d00506 `mov (164,a2),a2; calls (a2)` -> jmp dg_paint (replays it, keeps d0/d1, back to 0x60d005f5). The window +164 words 0x60f94820 / 0x60fac3f0 are **stock again** |
| 0x6203c8bb bits 1–3 | .bss | diag: loader stage L (0–7). Bits 0 and 4–7 stay ap_custom's (ap_boot only ORs bit 0 / adds to 4–7; same HLS task) |
| 0x622ab792 bits 4–6 (+ bit 0) | .bss | diag: overlay stage O bits + "view alive" bit 0; 0x622ab793 the row-D counter. **Cached alias now** (the line holds live stock statics) |
| **0x607d5500–0x607d5900 (1 KB claim, sec 5)** | 5 | **looks_split** (patches/looks_split, docs/PACKS.md "Split tone on the E-P7"; release build, after extras_pages, before i18n_zh). Dead `sdk api` handlers (CODE_SPACE_SURVEY §2; extras_pages cuts the sub-command words). 16 B stock guards; code 0x607d5510–0x607d56b6 (422 B): ls_chk / ls_sc (LOOKS.BIN split stash), ls_pick / ls_pk (Film pick -> slot +62/+63). Inside the hit-free run 0x607d54de–0x607d59cd of a full scan of 0x607c9c20–0x607e87c5 (all aliases + rel encodings, false positives included); i18n_zh's claim 0x607d4200–0x607d5000 is below. Build check: KH.scan over the claim |
| **0x607d3400–0x607d3800 (1 KB claim, sec 5)** | 5 | **extras_pages** (v0.36): `.xpd` label strings and pointer tables (xp_pre, xp_col, xp_hln, xp_num, strings), 496 B at 0x607d3410; `.xph` the Halo row helpers xp_hs / xp_hv, 117 B at 0x607d3700 (the code claim 0x607c9420–0x607c9c20 is full: 1972 B). Dead `sdk api` handlers; inside the run 0x607d33cd–0x607d39dd into which no reference from outside the dead code points (scan of 0x607c9c20–0x607e87c5 on the v0.36 image, four aliases + rel encodings, false positives included). 16 B stock guards; build check KH.scan over the claim. **Free inside: 0x607d3600–0x607d3700, 0x607d3775–0x607d37f0** |
| 0x6143a4ed (5, was call d16) | hook | looks_split: fm_load `call fm_check,[d2,d3,a2,a3],20` -> `jmp ls_chk` (ends with the same call, then `jmp 0x6143a4f2`) |
| 0x6143a43a (2, imm16) | data | looks_split: fm_load `mov 2560,d0` (L malloc) -> 2640 |
| 0x601e3a17 (4, rel32) | hook | looks_split: sl_pick's tail `jmp fm_post` -> `jmp ls_pick` (ends `jmp fm_post`) |
| heap L+2560..2631 | heap | looks_split: L+2560 'EP7W' (written last), +2564 P, +2568 split stash 32 × 2 B (record +61/+62). Past the 2560 B that the Movie / AP Film pages copy into L2 / L3, so those copies never carry it |

| 0x60210e90–0x60210ef0 (96 B, sec 1 FF; guards 0x60210e80–e90 / 0x60210ef0–f00 FF) | 1 | **split_tone v0.32a `.sth`** (patches/split_tone, docs/GRAIN_HANG.md): st_h, S placement in the LOOKS.BIN block (78 B) |
| 0x601de740–0x601de780 (64 B, sec 1 dead EVF) | 1 | **split_tone v0.32a `.sti`**: st_w, the no-LOOKS.BIN fallback (EP7X: capture malloc, live view waits 240 split passes; 59 B). Pinned false positive 0x60f09dd0 (double 0x4085e75d8bd9bd76, flash alias), dis-checked |
| heap L+2688..5807 | heap | **split_tone v0.32a**: block S (3120 B) in the unused tail of L's 16448-B class-2 block (fm_load requests 2640). `patches/v032/build.py` refuses an L request > 2688 |

**Left after v0.32a (sec 1):** nothing of the two pieces above (both went to split_tone v0.32a). The dead EVF 0x601e1a8c–0x601e1b3c (176 B) went to plugin_loader
`.plb`; #32 now needs a code-space round too, or can ship as a plugin. Outside sec 1 nothing usable is left except sec 4's 30 B after `.ste`. The Extras v2 table (~0.5 KB) needs a
code-space round first.

<!-- grain_g2: begin -->
## grain_g2 (patches/grain_g2; plugins=False builds). Revision g3: docs/GRAIN_PORT.md "g3", released in v0.33, camera-tested (owner, 2026-11-14). Revision g2 was released in v0.32b (camera-tested; "g2")

| Range or site | Section | Owner |
|---|---|---|
| **0x607b6420–0x607c6420 (64 KB claim)** | 5 | **grain_g2** data. Dead `sdk api` handlers (CODE_SPACE_SURVEY §2); needs extras_pages' sdk cut. **This is the shelved keyhook claim (0x607b6420–0x607b8420) and the first 56 KB of the shelved overlay / diag claim (0x607b8420–0x607c8420)**: those layers are not in plugins=False builds, and the build refuses a spec that has them. **g3 fills all of it, no guards:** `g3_ring` 0x607b6420–0x607ba420 (16384 B), `g3_T` 0x607ba420–0x607c6420 (Low, Med, High, 16384 B each). The byte before the claim is the end of a live stock function, the byte after it is halation_h6's guard. (g2, v0.32b: code 0x607b6430–0x607b6c36, `g2_tile` 0x607b7420, `g2_T` 0x607bb420–0x607c1420, the rest stock.) Reference check: KH.scan over the whole claim on the four aliases; its 394 naive hits are pinned in `patches/grain_g2/pins.txt`, each classed by disassembly (`build.py --pins SPEC`). 0x607c6420–0x607c8420 is halation_h6's |
| **0x607c8420–0x607c9420 (4 KB claim)** | 5 | **grain_g2** code, from g3 on. The same dead `sdk api` handlers, between halation_h6's claim and extras_pages' (0x607c9420); it was the tail of the shelved overlay / diag claim. 16 B stock guards at both ends. Code 0x607c8430–0x607c8ca0 (2160 B: g2_grain, g3_next, g3_row with the unrolled loop g2_blk). **Free inside it: 0x607c8ca0–0x607c9410 (1904 B)**, stock bytes, covered by the claim's reference check: 9 naive hits pinned in `patches/grain_g2/pins_g3.txt`, same method |
| 0x601e01e5 (6, inside the grain_cpu r2 block) | hook | gc_grain's first three instructions -> `jmp g2_grain; nop` (g2 and g3; the target moved with the code) |
| 0x601e01eb–0x601e0572 (903 B), 0x601e05c3–0x601e06c2 (255 B), 0x601e06ce–0x601e06d4 (6 B), 0x601e074d–0x601e084d (256 B) | 1 | **r2 bytes, unused by the pass from g2 on (1420 B)**: the rest of gc_grain (**crash_log has taken 0x601e01eb–0x601e0560 of it, section below**); gc_fill, gc_next, gc_p2, gc_cach, gc_tbl; gc_stab; gc_G. Nothing outside refers to them but the dead EVF step-table words (0x601e3b50, 60, 64, 70, 74, 78) and r2's pinned false positives. gc_open, gc_cls, gc_btab, gc_mtab, gc_blk, gc_mark, gc_cnt stay in use (the pass, halation). The spec lists what is still free as `grain_g2.unused_r2` |
| stack | REC_IMAGE | g3: nothing beyond gc_grain's 144-B frame. (g2: 176 B below it) |
<!-- grain_g2: end -->

<!-- crash_log: begin -->
## crash_log (patches/crash_log, docs/CRASH_LOG.md; layer after grain_g2; released in v0.33; normal shooting camera-tested, the crash / restart path itself not yet seen on a camera)

| Range or site | Section | Owner |
|---|---|---|
| 0x601e01eb–0x601e0560 (claim; code 0x601e01ec–0x601e0557, 875 B) | 1 | **crash_log**: cl_nmi (the fault record, 625 B), cl_first (the next power-on's writer, 228 B), the path "C:\EP7MOD\CRASH.BIN" and "w". **The first 885 B of r2's unused gc_grain body** from grain_g2's row above (0x601e01eb–0x601e0572), written into the grain_cpu edit; the layer shortens `grain_g2.unused_r2` in the spec. **Left of that hole: 0x601e0560–0x601e0572 (18 B); the other three r2 pieces (255 + 6 + 256 B) are untouched.** Section 1 because the NMI can come before later sections load. Build checks: the hole's r2 bytes by hash, gc_grain still `jmp g2_grain; nop`, no branch from gc_open or gc_cls into the hole, no reference into the claim (abs32 on four aliases; call / calls / jmp d16 and d32) except the dead step-table words and the unused r2 code. Pinned false positives: 0x6014f1b2 and 0x6107a5d6 (as grain_cpu r2 pins them), 0x601e543e (byte 2 of a handler pointer in the debug-shell command table 0x601e5410), 0x601e08c2 (halation hl_box's first bytes, read on the flash alias) |
| 0x60059aab (6) | base | crash_log hook C1: NMI handler 0x60059a9d, `mov 0x600774ec,a0` after its `wdt_hw_set(1)` -> `jmp cl_nmi; nop` (v0.33b: `jmp cl_gate; nop`); replayed, back to 0x60059ab1. The first jmp hook in the resident base image (its other edits are halation b4's two watchdog bytes). Build checks: the handler decodes linearly with the site as whole instructions, no branch or reference into 0x60059aac–0x60059ab0 |
| **0x600cb320–0x600cb340 (claim; code 27 B)** | base | **crash_log cl_gate (v0.33b)**: `btst 1,(0xa272e420)`; section 1 not loaded -> the stock handler path, else `jmp cl_nmi`. In the base FF hole 0x600c8010–0x600d0000 (RE_BOOT_MEMORY §8, "unused" [V static]), loaded by stage 0 with the handler. 16 B FF guards 0x600cb310 / 0x600cb350. Placed where a naive scan finds no abs32 / rel hit on any alias (0x6004xxxx in the other hole reads as `call …,[d2],4` bytes everywhere). Build check: hole FF in stock, no edit in it, crash_log refs() on both aliases and the flash alias |
| **0x601e05c3–0x601e05e0 (claim; code 0x601e05c4, 19 B)** | 1 | **v033b ex_gate**: the exif_name site's rel32 -> `btst 64,(0xa272e420)`; section 7 not loaded -> `jmp 0x6005e971` (stock getter), else `jmp ex_get`. The head of the r2 hole 0x601e05c3–0x601e06c2 (gc_fill..), written into the grain_cpu edit; `grain_g2.unused_r2` now starts that piece at 0x601e05e0. Pinned false positives: 0x6062097d (a `call malloc,[],4`, bytes read as 0xa01e05dd), 0x601e0df7 (inside v026_movie's `mov d0,(972,a3)`, read as jmp d16) |
| 0x605b748f (5, inside the SD loader v3 edit) | 3, hook | crash_log hook C2: sd_go's `call sd_load,[d2,d3,a2,a3],36` -> `jmp cl_first` (calls sd_load on the same frame, then the crash file, ends on the same `ret [d2,d3,a2,a3],36`). **A layer that edits sd_go must chain** |
| 0xa2ae8100–0xa2aea5b4 (9,396 B; cached 0x62ae8100) | RAM | crash_log record: 3 slots of 0xc3c B, one per CPU (format: tools/ep7_crash.py). Not .bss, not heap: the RAM after the NMI frames (0x62ae8000–0x62ae80c0) that only the ICTLOG debug-shell fill names (0x62ae80c0–0x62de0000, RE_CAPTURE §4.1). Stored to only inside an NMI; the slots' mark words (+0) are cleared at the first card load of the next power-on |
<!-- crash_log: end -->

<!-- halation_h6: begin -->
## halation h6 (patches/halation_h6, docs/HALATION_RED.md §23; plugins=False builds; released in v0.33, camera-tested (owner, 2026-11-14))

Layer after extras_pages: `patches/v032/build.py … --extra halation_h6=patches/halation_h6/build.py`. Composes with
grain_g2 in either order (checked: generated/halation_h6/with_g2).

| Range or site | Section | Owner |
|---|---|---|
| **0x607c6420–0x607c8420 (8 KB claim)** | 5 | **halation h6**. Dead `sdk api` handlers (CODE_SPACE_SURVEY §2); needs extras_pages' sdk cut. **The last 8 KB of the shelved overlay / diag claim (0x607b8420–0x607c8420)**, directly after grain_g2's claim: those layers are not in plugins=False builds. 16 B stock guards at both ends. Code and tables 0x607c6430–0x607c6fc0 (2960 B): h6_run, h6_pa, h6_pb, h6_pc, h6_box, h6_rows, h6_wk, h6_arow, h6_crow, `h6_tint` (4-aligned) / `h6_gm` / `h6_z`. **Free inside the claim: 0x607c6fc0–0x607c8410 (5200 B), except 0x607c751f–0x607c7583: DO NOT USE.** piratenpanda (PR #75, camera-tested) found the camera won't boot when those bytes are overwritten, although they pass `KH.scan`. So a clean reference scan does not prove this dead `sdk api` region free: treat every claim here as unproven until camera-tested. Build check: `KH.scan` over the claim finds 24 hits, none an address use: 12 inside one instruction, 4 running over an instruction's end, 8 in data tables. Each is pinned with its reason in build.py `PINS_TXT` and re-derived from the image by `pin_reasons()` (verify N) |
| 0x601de917 (5, inside halation's `.hlb`) | hook | hl_run's first three instructions -> `jmp h6_run` (same 96-B frame; h6_run ends `ret [d2,d3,a2,a3],96`). hl_grain's call is the only way in (build-checked: no other reference to those bytes) |
| 0x601de91c–0x601de954 (56 B) | 1 | **halo_amber** (v0.36.1) `hl_s2` / `hl_tn`: hl_stg with +52 & 15, and hl_lvl's tint with the +52 bit-4 amber flag; entered by jmp from hl_stg (0x601de280) and hl_lvl (0x601de8b0). Takes the start of h6's `.hlb` reclaim, which now starts at 0x601de960 |
| 0x601de91c–0x601dea3a (286 B), 0x601e0850–0x601e0b34 (740 B), 0x601e3ae4–0x601e3b33 (79 B), 0x605b7780–0x605b77fb (123 B) | 1, 1, 1, 3 | **h2 bytes, unused from h6 on (1228 B, reclaimable; the last piece, hl_pc at 0x605b7780, was taken by clean_boot: section at the end)**: the rest of hl_run; hl_pb, hl_box, hl_li, hl_gpb, hl_row, hl_seg, hl_tint, hl_gm; hl_pa, hl_x98; hl_pc. Left as they are (crash_log pins hl_box's bytes at 0x601e08c2 as a scan hit: re-check its pins before reusing that range). **Still in use:** hl_lvl and hl_grain (0x601de880–0x601de917), `.hlf`, `.hll`, `.hlx` |
| heap L+5824..16383 | heap | halation h6: the cell grid, only while one photo's passes run (docs/GRAIN_HANG.md "The LOOKS.BIN block's tail"). Without a valid LOOKS.BIN block: one malloc, freed |
| stack: hl_run's 96-B frame (locals 4..76); below it h6_rows 64, then h6_wk 84 or the stock calls (gc_open 32, mode restore 20) | REC_IMAGE | 148 B below hl_run's frame at the deepest, in our own code. Under the stock calls 64 B, where h2 had hl_row 32 + hl_seg 40 = 72 |
<!-- halation_h6: end -->

<!-- clean_boot: begin -->
## clean_boot (patches/clean_boot, docs/GRAIN_HANG.md "Clean restart"; layer after halation_h6; released in v0.33; normal shooting camera-tested, the crash / restart path itself not yet seen on a camera)

| Range or site | Section | Owner |
|---|---|---|
| 0x605b7780–0x605b77a1 (33 B; the claim runs on to 0x605b7800) | 3 | **clean_boot** `cb_zero`: clears the card table P (1024 B, byte stores) between its malloc and the file read. **Takes halation h2's `.hlp` (hl_pc, 0x605b7780–0x605b77fb), which h6 left unused**: of the "reclaimable" pieces in halation h6's row above this one is gone, and the layer takes it off `halation_h6.reclaim` in the spec. **The bytes after the code, 0x605b77a1–0x605b7800 (95 B), are stock FF again**: the free tail of this claim, for a later section-3 stub. Section 3 because the hook is in the card loader (same section, same copy at boot). Build checks: the piece holds h2's hl_pc (hash), hl_run is `jmp h6_run`, the claim is exactly halation's `.hlp` edit, FF from the loader's end (0x605b7761) to the claim and after hl_pc, and no reference into the claim (abs32 on four aliases; call / calls / jmp d16 and d32) except from the h2 code that h6 lists as unused. There is one: the `jmp hl_pc` that ends hl_pb, at 0x601e08bd, now pointing at cb_zero from dead code |
| 0x605b74a1 (5, inside the SD loader v3 edit) | 3, hook | sd_load's `mov a0,a2; cmp 0,a2; bne +5`, the three instructions after `mov 1024,d0; call ep7_malloc,[],4` -> `jmp cb_zero`. Replayed there; back to 0x605b74a9 (a block) or 0x605b74a6 (none: the loader's own `jmp sd_out`). **A layer that edits sd_load's first 37 B must chain.** Build checks: those bytes as mapped (the malloc call and its size, the site, `jmp sd_out`, `mov sd_path,a0; mov sd_mode,a1; call ep7_fopen`), the loader decodes linearly with the site as three whole instructions, no branch or reference into 0x605b74a2–0x605b74a5 |
| heap P +0..+1023 | heap | Zero when the loader starts to fill it, on every load attempt. Every word above the loader's +0..+815 (editor +680.., split tone +848, movie +960.., AP +984.., grain +1000, mono +1004.., LOOKS +1016 / +1020) is 0 until its own layer writes it in this session. `ap_boot`'s clear of +960 / +980 / +984 / +992 is redundant now and stays |
<!-- clean_boot: end -->

<!-- nv_store: begin -->
## lens_info (patches/lens_info; dev layer on v0.36.1, after focus_ring when it is built; camera-tested on one E-P7)

| Range | Sec | Use |
|---|---|---|
| 0x6025a08c (32 B; RAM 0x61fc1dcc) | .data image | page A's row list: the stock list's 16 slots (4 ids, then 12 of two lists nothing points at; build.py scans the image for words naming them) hold the list as found with 5053 (Lens Info Settings) at its end |
| 0x61150b5c (8) | 6 data | page A's row record -> that list |
| 0x6117da88, 0x6115ff8c (36 B each) | 6 data | the Custom Menu A pages' record of row 5082, both menu trees -> the tree's stock record of row 5053 |
| 0x611481cc, 0x611482d4 (24 B each) | 6 data | page A's two transitions of row 5082 -> row 5053's to Lens Info Settings (14, 92) |

## nv_store (patches/nv_store, docs/INTERNAL_STORAGE.md §8; development layer after clean_boot; emulator-verified, not camera-tested)

Steps S0 + S1 of "looks in the camera's own memory": a read-only probe of the camera's settings image and a 16-byte marker in its
unused tail. Build: the v0.33 chain command with `--extra nv_store=patches/nv_store/build.py` last.

| Range or site | Section | Owner |
|---|---|---|
| 0x600ce4fc–0x600ceac8 (claim; code 1,176 B at 0x600ce50c) | base | **level_line** `.ll`: ll_model, ll_panel, ll_which, ll_restore, ll_show, ll_draw, ll_paint, ll_run, ll_bar, ll_fill, fill_rect, ll_tan, ll_geo (docs/LEVEL_LINE.md; ported from hessius/Caduceus-EM10IV pull request 215). In the base FF hole; 16 B of 0xff kept on both sides; no abs32 / rel hit of a naive scan on the claim. Hooks (section 6, `jmp`; nop): the gauge builder 0x60e3b0f7, the gauge panel 0x60db7690, the icon draw routine 0x60d09f84. Reads setting 1120 (key 0x5281). Menu data: column mode 120's row count (grid_page's edit at 0x61150684) and 15 string numbers of setting 1120's row and pop-up. No RAM. |
| 0x600cc304–0x600cc7dc (claim; data 828 B at 0x600cc314) | base | **level_line** `.llp`: ll_ptrs (201 pointers to ll_hdr), ll_hdr (a picture header of 520 x 180 without pixels). In the base FF hole; 16 B of 0xff kept on both sides; no hit of a naive scan on the claim. The gauge's bar widget holds one of the pointers as its picture while the line shows. |
| 0x600cfa3c–0x600cfff0 (claim; data 828 B at 0x600cfa4c) | base | **level_line** `.llq`: ll_ptrs_v (201 pointers to ll_hdr_v), ll_hdr_v (a picture header of 180 x 460 without pixels), for the upright line of the portrait forms. In the base FF hole; 16 B of 0xff kept on both sides; no hit of a naive scan on the claim. |
| **0x607d7900–0x607d8000 (1792 B claim)** | 5 | **nv_store**. Dead `sdk api` handlers (CODE_SPACE_SURVEY §2); needs extras_pages' sdk cut. Inside the run 0x607d78ce–0x607d80dc, into which no reference from outside the dead code points (no pin needed). 16 B stock guards at both ends. Code 0x607d7910–0x607d7de7 (1239 B): `nv_load` and the paths `C:\EP7MOD\NVPROBE.BIN`, `C:\EP7MOD\FORGET.BIN`. **Free inside the claim: 0x607d7de7–0x607d7ff0** |
| 0x601e045e (4, inside crash_log's code in the grain_cpu edit) | 1, hook | The displacement of cl_first's first instruction, `call sd_load,[d2,d3,a2,a3],36` -> `nv_load` (which calls sd_load on the same contract). **A layer that wraps the card load chains here**; clean_boot's hook inside sd_load (0x605b74a1) is untouched |
| **0x62524400–0x62524410 and 0xa2524400–0xa2524410 (16 B, one place on two aliases)** | RAM: the camera's settings image | **The marker** (`EP7R`, counter, version, CRC-32): MODE image offset 0x3A000, the start of the 4 KB reserve 0x3A000–0x3B000 that docs/INTERNAL_STORAGE.md §3.1 sets aside. **The camera saves these bytes to its flash with its settings; the restore file does not remove them** (`EP7MOD/FORGET.BIN` does). Eight `mov d0,(abs)` inside cpu_lock, build-checked to be the layer's only stores outside its heap block and its frame. Nothing else of ours may store into 0x624ea400–0x6252a400 or 0xa24ea400–0xa252a400 |
| heap: one class-0 block (128 B asked) | heap | The `NVPROBE.BIN` image, from its malloc to its free inside one half-press. No word of P is used: the layer keeps no state |
<!-- nv_store: end -->

<!-- movie_bitrate: begin -->
## movie_bitrate (patches/movie_bitrate, docs/RE_MOVIE.md "Movie bitrate layer"; layer after v033b; emulator-verified, not camera-tested)

Data only: no code space, no hook. Build: the v0.33b chain command with `--extra movie_bitrate=patches/movie_bitrate/build.py` last.

| Range or site | Section | Owner |
|---|---|---|
| 0x60539bfc, 0x60539c0c, 0x60539c1c (4 B each) | 2, data | **movie_bitrate**: 4K UHD 30p / 25p / 24p in the bitrate table 0x60539b84, 100 M -> 150 M. **A layer that edits the bitrate table 0x60539b84–0x60539eb4 or the buffer table 0x60539ef4–0x6053a188 must chain with this one** (the build refuses if another layer has changed either table) |
| 0x603d19dd (4 B, imm32 of `mov 105000000,d0` at 0x603d19db) | 2, data in code | **movie_bitrate**: ulMaxBitrate 105 M -> 157.5 M. 0x603d19db is a branch target (from 0x603d19c2 / 0x603d19ca); only the immediate changes |
<!-- movie_bitrate: end -->

## ev_iso_step (patches/ev_iso_step, docs/EV_ISO_STEP.md; dev layer on v0.36.1; camera-tested)

| Range | Sec | Use |
|---|---|---|
| **0x607e4200–0x607e4240 (64 B claim)** | 5 | **ev_iso_step** `.evs`: Custom Menu D's row list, 14 B at 0x607e4210. Dead `sdk api` handlers (CODE_SPACE_SURVEY §2; needs extras_pages' sdk cut). Inside the run 0x607e41ee–0x607e42d2, into which nothing outside the dead handlers and their table refers (build.py scans the claim). 16 B stock guards at both ends |
| 0x61150b7c (8 B) | 6 data | Custom Menu D's row record -> the list in `.evs` (as found, with rows 64 and 141) |

## look_hw (v0.34a dev layer, patches/look_hw, docs/LOOK_FORMAT_V4.md; built + emulator-verified, not camera-tested)

<!-- look_hw: start -->
| Range or site | Section | Owner |
|---|---|---|
| **0x601e05e0–0x601e0610 (claim; code 45 B)** | 1 | **look_hw** `mx_e` (the mono_selector call, then the section-5 test; v0.34c, was `lh_e`) and `gm_e` (the gamma_select call, then the section-5 test). The head of grain_g2's unused r2 piece 0x601e05e0–0x601e06c2 (after v033b's ex_gate), written into the grain_cpu edit; the layer moves `grain_g2.unused_r2` on to 0x601e0610. Reference scan as v033b's: abs32 on four aliases + d16 / d32 encodings, only the dead EVF step words and r2's own unused bytes allowed |
| **0x607dd300–0x607ddb00 (2 KB claim, sec 5)** | 5 | **look_hw** `lh_a` (matrix N = L·M at the register image), `lk_get` (the job guard), `gm_b` / `gm_c` (base curve), `lh_pick` / `lh_pk` (Film pick: +53..+59), curve tables. Code 0x607dd310 on (about 1 KB). Dead `sdk api` handlers (CODE_SPACE_SURVEY §2, extras_pages' cut). Inside the run 0x607dd2f3–0x607ddcfc into which no reference from outside the dead ranges points (full scan of 0x607b6420–0x607e87c5 on the v0.33b image); 16 B stock guards at both ends; build check `CL.refs` over the claim with the dead ranges allowed |
| 0x603b149f (5) | 2, hook | look_hw A (v0.34c): dev_stage_list `call16 mono_selector,[d2,d3,a2,a3],84` -> `jmp mx_e` (d32, same length); back to 0x603b14a4. v0.34a/b hooked pipe_hw_write's callers 0x60334e1b / 0x60335199 / 0x60335204 instead (no visible effect on the camera); those three are stock again |
| 0x603ae82b (5) | 2, hook | look_hw B: gamma_stage `call16 gamma_select,[d2,d3,a2,a3],28` -> `jmp gm_e` (d32, same length); back to 0x603ae830 |
| 0x601e3a17 (rel32, inside looks_split's edit) | 1, hook | look_hw P: sl_pick's tail `jmp ls_pick` -> `jmp lh_pick` (which ends `jmp ls_pick`). **A layer that edits this jump must chain** |
| 0x605b7716–0x605b771c, 0x605b7756–0x605b775c (inside the SD loader v3 edit) | 3, data | look_hw R: SD loader range lo / span of slot +53 (0 / 7) and +54..+59 (-64 / 128) |
| slot +53..+59 (COLOR slots of P+32) | heap | look_hw: +53 base curve, +54..+59 matrix (docs/LOOK_FORMAT_V4.md). The unbuilt Extras v2 proposal's +57..+59 (EXTRAS_MENU_V2) must move |
<!-- look_hw: end -->

<!-- looks_v4: begin -->
## looks_v4 (patches/looks_v4, docs/LOOK_FORMAT_V4.md "LOOKS.BIN v4"; layer after look_hw_ui; emulator-verified, not camera-tested)

| Range / word | Section / kind | What |
|---|---|---|
| **0x607dba00–0x607dbf00 (1280 B claim, sec 5)** | 5 | **looks_v4** `lx_h1` / `lx_h2` / `lx_ext` / `lx_chk` / `lx_hdr` / `lx_pick` / `lx_pk`, 732 B at 0x607dba10. Dead `sdk api` handlers (CODE_SPACE_SURVEY §2); inside the run 0x607db9dc–0x607dbfdd into which no reference from outside the dead code points (build-checked) |
| 0x6143a49c (5) | 9, hook | looks_v4 H1: fm_load `mov d0,d3; mov d3,d1; and 63,d1` after ftell -> `jmp lx_h1`; back to 0x6143a4a1 (v3) or 0x6143a4b8 (v4: d3 = the v3 part) |
| 0x6143a4db (10) | 9, hook | looks_v4 H2: fm_load `mov d0,d2; mov (4,sp),a0; call fclose` after fread -> `jmp lx_h2` + 5 nop; back to 0x6143a4e5 |
| 0x6143a4ee (rel32) | 9, hook | looks_v4 C: fm_load `jmp ls_chk` -> `jmp lx_chk` (lx_chk calls ls_sc and fm_check, as ls_chk did) |
| 0x601e3a17 (rel32) | 1, hook | looks_v4 P: sl_pick's tail `jmp lh_pick` -> `jmp lx_pick` (lh_pk, lx_pk, jmp ls_pick) |
| heap P+872 (u32) | heap | looks_v4: the LOOKS.BIN v4 extension block (class-1 malloc 520 B, 'EP7H', back pointer P, 8 B per look). Real P only. Free [V: build check, no displacement 869..875 in any edit; loader writes +0..815; clean_boot zeroes P] |
| fm_load frame (12,sp) | stack | looks_v4: 0 v3 / 1 v4 header / the block, from lx_h1 to lx_chk (fm_load never uses it) |
<!-- looks_v4: end -->

<!-- shortcut_cycle_v2: begin -->
## focus_ring (patches/focus_ring, docs/FOCUS_RING.md; dev layer on v0.36.1; static checks, row seen on camera)

| Range | Sec | Use |
|---|---|---|
| **0x607e4240–0x607e4280 (64 B claim)** | 5 | **focus_ring** `.fra`: Custom Menu A's row list, 10 B at 0x607e4250. Dead `sdk api` handlers (CODE_SPACE_SURVEY §2; needs extras_pages' sdk cut). Inside the run 0x607e41ee–0x607e42d2, into which nothing outside the dead handlers and their table refers (build.py scans the claim). 16 B stock guards at both ends |
| 0x61150b5c (8 B) | 6 data | Custom Menu A's row record -> the list in `.fra` (as found, with row 38) |

## shortcut_cycle_v2 (patches/shortcut_cycle_v2, docs/SHORTCUT_CYCLE.md; development layer after v033b; emulator-verified, not camera-tested)

Build: the v0.33b chain command with `--extra shortcut_cycle=patches/shortcut_cycle_v2/build.py` last. Independent of look_hw and
movie_bitrate (no shared bytes). Refuses a spec with the shelved plugin layers (plugin_loader / keyhook / overlay_probe / diag).

| Range or site | Section | Owner |
|---|---|---|
| **0x607e0a00–0x607e1000 (1536 B claim; v0.34f, was 768 B)** | 5 | **shortcut_cycle_v2** `sc_a` … `sc_g`, `sc_p`, `sc_w` / `sc_wr` (SCLOG.BIN writer), 1263 B at 0x607e0a10–0x607e0eff. Dead `sdk api` handlers (CODE_SPACE_SURVEY §2); needs extras_pages' sdk cut. Inside the run 0x607e0918–0x607e1153 into which no reference from outside the dead code points (all four aliases, d16 / d32 call / jmp; build-checked, no pin). 16 B stock guards at both ends; **free inside the claim: 0x607e0eff–0x607e0ff0** |
| 0x60cc9962 (8) | 6, hook | A: the wrapped-key re-post tail `mov a1,a2; mov (a2),d0; cmp 0x0100006d,d0` -> `jmp sc_a` + 3 nop; replayed, back to 0x60cc996a (the beq that reads the cmp). Entered by fall-through from 0x60cc995d and `call16` from 0x60cc9866 / 0x60cc98b5 / 0x60cc98e2 / 0x60cc9f14; nothing branches into 0x60cc9963–0x60cc9969 (build-checked). **A layer that hooks the wrapped assignable-key family must chain here** |
| 0x60cc98ea (5) | 6, hook | D (v0.34b): the keycode-27 re-post `mov a1,a2; mov (a2),d0; mov 1,d2; mov d2,d1` -> `jmp sc_d`; replayed, back to 0x60cc98ef. Entered only by `call16` from 0x60cc985d / 0x60cc98be / 0x60cc98d9 (build-checked) |
| 0x60ce012d (4, rel32) | 6, hook | E (v0.34b): `call 0x60cc872f,[d2,d3],16` at 0x60ce012c in ca_key_generic -> sc_e (keyhook's 0x60ce011a site is separate) |
| 0x605b77b0–0x605b77c3 (19 B; guards to 0x605b77d0) | 3 | **shortcut_cycle_v2** `sc_hg` (v0.34e): `btst 16,(0xa272e420)` → `jmp sc_w`, else the previous sd_back target. In the FF tail after clean_boot's cb_zero (0x605b77a1–0x605b7800); **left free: 0x605b77d0–0x605b7800** |
| 0x605b7421 (4, rel32, inside the SD loader v3 edit) | 3, hook | sd_back `jmp` → `sc_hg` (v0.34e); chains to the previous target (0x601df67a in the v0.34 chain). **A layer that re-points sd_back must chain here** |
| 0x60ccaad3 (5) | 6, hook | shortcut_cycle_v2 P (v0.34f): rcvChangeProfileLeverSw entry `movm [d2,a2],(sp); add -12,sp` -> `jmp sc_p`; replayed, back to 0x60ccaad8. **A layer that hooks the profile control must chain here** |
| 0xa2aea600–0xa2aea650 (80 B; cached 0x62aea600) | RAM | shortcut_cycle_v2 state log (SHORTCUT_CYCLE §10), after crash_log's record in its free range; magic `SCL1` |
| 0x60ce2df4, 0x60cebd4f (rel32 of `call 0x60cc8929,[d2,d3],12` at 0x60ce2df3 / 0x60cebd4e) | 6, hook | B / C: Multi Function sub-function reads in the Fn-release popup opener 0x60ce2da0 and in select-state case 18 -> `sc_b` / `sc_c` (else `jmp 0x60cc8929`). The other four callers of 0x60cc8929 stay stock |
| 0x6203bcb2 (1 B) | .bss | the cycle flag (CA task only, cached alias): 1 = "Multi Function stands on Aspect" between press 2 and press 3. The shelved keyhook layer's Fn stage byte (keyhook section); keyhook's `check_stage` proof is re-run by the build. 0x6203bcb3 (the shelved diag layer's log gate) is not touched |
| 0x61fb0dd8 (stock word) | RAM | written by `sc_a` on the step press only: the select exit's replay word (stock writers 0x60cebd19 / 0x60cebd70, reader + clear 0x60ceb980) |
<!-- shortcut_cycle_v2: end -->

<!-- movie_quality: begin -->
## rls_page (patches/rls_page, docs/RLS_PRIORITY.md; camera-tested)

| Range | Sec | Use |
|---|---|---|
| 0x607d6f00–0x607d7000 (claim; .rpd 0x607d6f08, 152 B) | 5 dead sdk api handlers | item records of settings 79 / 80, list A, row list, the A2 row's texts |
| 0x61150338 (6 B), 0x6114b310 (8 B), 0x6119cb94 | 6 data | column mode 109, 2CNL kind 36 list A, screen (14, 36): item key 22 |
| 0x611c2c7c, 0x611d0448 (8 B each) | 6 data | item key 22 in both trees: the two records |
| 0x6117da40, 0x6115ff44 (row id, label, help) | 6 data | page A's record of row 1303 -> row 5150 "Release Priority" |
| 0x61148124, 0x61148274 (row id, group, key) | 6 data | its transitions in page A's lists B and C -> screen (14, 36) |
| 0x6025a7d4, 0x61150ba6 | .data image, 6 data | menu_a2's row list of column mode 102, with the row at its end |

## drive_menu (patches/drive_menu, docs/DRIVE_MENU.md; camera-tested)

| Range | Sec | Use |
|---|---|---|
| 0x61148d24–0x61148db4 (144 B) | 6 data | list B of 2CNL kind 35: the six limiters' transitions; 2CNL kind 85's stock list B, which no record names once menu_a2 is in |
| 0x611457fc (96 B), 0x61147a64 (48 B) | 6 data | help text of row 5090; its label and the label texts "8.7" / "6.3"; the stock list Bs of 2CNL kinds 35 - 38 and 39 / 40 |
| 0x61150330, 0x6114b2f0, 0x6114b2f4 (8 B); 0x6114b318, 0x6114b33c, 0x6114b360, 0x6114b384, 0x6114b3a8 (8 B each) | 6 data | column mode 108 and 2CNL kind 35: 14 rows, the new list B; kinds 36 - 40: no list B |
| 0x6119cb7c; 0x611c2cdc, 0x611c2ce8, 0x611d04a8, 0x611d04b4 (8 B each); 0x611c3ebc, 0x611d1710 | 6 data | screen (14, 35): item key 26; key 26's entry in both trees: the 14 records and the title of key 22; row 1166's key |
| 0x60e8a9a2 (12 B), 0x60e8ab32 (3 B) | 5 code | value drawer of item keys 26 / 27, in place: L's or H's numbers by the row; other rows draw their plain value |
| 0x611bd6c2, 0x611bd70a, 0x611bd752, 0x611bd79a, 0x611bd7e2, 0x611bd84e; 0x611cae2e, 0x611cae76, 0x611caebe, 0x611caf06, 0x611caf4e, 0x611cafba (2 B each) | 6 data | the six Max fps records' labels: the drive modes' names |
| 0x6117da1c, 0x6115ff20 (row id, label, help) | 6 data | page A's record of row 5083 -> row 5090 "Drive Mode Customization" |
| 0x61148184, 0x6114828c (row id, group, key) | 6 data | its transitions in page A's lists B and C -> screen (14, 35) |
| 0x6025a7d4 (12 B), 0x61150ba6 | .data image, 6 data | menu_a2's row list of column mode 102, with the row at its end |
| 0x611bd22c, 0x611bd250, 0x611ca998, 0x611ca9bc (36 B each); 0x611bd444, 0x611bd474, 0x611cabb0, 0x611cabe0 (48 B each) | 6 data | Max fps lists of rows 1159 / 1160: 1 / 5 / 10 and 1 / 5 / 10 / 15 fps |
| 0x604cc3c2 (6 B), 0x604cc3c8 (8 B) | 1 data | the validator lists of settings 1159 / 1160: the same values |
| 0x611bcee4, 0x611bcf2c, 0x611ca650, 0x611ca698 (72 B each); 0x611bd0a4, 0x611bd134, 0x611ca810, 0x611ca8a0 (144 B each); 0x604cb608 (12 B), 0x604cb614 (24 B) | 6 data, 1 data | Max fps lists and validator lists of rows 430 / 768: 4 .. 8 / 8.7 and 1 .. 6 / 6.3 / 7 .. 10 / 15 fps |
| 0x6119a4f0, 0x6119a508 (8 B each) | 6 data | screens (8, 444) / (8, 445): the viewer of screens (8, 48) / (8, 49) |

## menu_a2 (patches/menu_a2, docs/MENU_A2.md; the page and its rows camera-tested)

| Range | Sec | Use |
|---|---|---|
| 0x61147b70, 0x61147c90 (4 B each), 0x6114d170 (8 B), 0x611581ec (8 B), 0x61161120 (8 B), 0x6117b2e4 (8 B), 0x6117eb9e (4 B), 0x6117ebdc (6 B) | 6 data | the entries of page 5076 (H. EVF, not on the tab) become page 5072's (A2. AF/MF) |
| 0x60fd9dc8, 0x60fda408, 0x60fdaa48, 0x6100ec8c, 0x6100e64c, 0x6100df44; 0x60fd9e90, 0x60fda4d0, 0x60fdab10, 0x6100ed54, 0x6100e714, 0x6100e00c (4 B each) | 6 data | the icon strip's first / second place, icon number 1 (open page, other pages, page under the cursor): bitmaps 7256 / 7234 / 7231 ("A") -> 4773 / 4793 / 4745 ("A1"); 4774 / 4775 / 4746 ("A2") |
| 0x6117b27e, 0x6117e9d6, 0x61160f3a (2 B each) | 6 data | page A's title: string 0x210 -> 0xb6f ("A1. AF/MF") |
| 0x610dc1f4 (4 B) | 6 data | the five-step value column's scale: bitmap 1712 (placeholder) -> 631 |
| OSD component: bitmap 631's stream and encoded size | 0x101 | the five-step scale with arrows for its "Hi" / "Lo" badges, in place |
| OSD component: the streams and encoded sizes of bitmaps 4793, 4775, 4745 and 4746 | 0x101 | "J2" / "A3" of the open pages' set -> "A1" / "A2" of the other set; two unlisted icons of the cursor's set -> its "A1" / "A2"; in place |
| 0x6114c33c (24 B) | 6 data | 2CNL kind 85: page A's lists A, B and C |
| 0x6025a7d4 (10 B), 0x61150ba6 (2 B) | .data image, 6 data | column mode 102's rows: 1101, 598, 1039, 169, 570 |
| 0x61150a66 (20 B), 0x61150ad6 (2 B) | 6 data | the Custom Menu tab's page list: 5072 after 3324, 11 pages; the last id in the first slot of the unread key-11 list (0x61150a78) |
## custom_modes (patches/custom_modes, docs/CUSTOM_MODES.md; camera-tested)

| Range | Sec | Use |
|---|---|---|
| 0x61147698, 0x61147728 (8 B each) | 6 data | Shooting Menu 1's Reset row (2CNL kind 62, lists B / C): screen (8, 133) -> (14, 2) |
| 0x61145cb8, 0x61147638 (8 B each) | 6 data | the Reset row of screen (14, 2) (2CNL kind 128): (8, 7) / (8, 12) -> (8, 133) |
| 0x611d7a4c, 0x611d7a58, 0x611d7a34; 0x611d7d1c, 0x611d7d28, 0x611d7d04 (8 B each) | 6 data | Button Function picker labels and helps of codes 453 / 770 / 285 -> codes 3470 / 3471 / 3472 "Custom Mode C1" - "C3" |
| 0x611bb0dc, 0x611bb130, 0x611bb0e8; 0x611c8848, 0x611c889c, 0x611c8854 (12 B each) | 6 data | the same codes' value labels in both menu trees: label kind 5, the texts "C1" / "C2" / "C3" at 0x60716ddd / 0x60716de1 / 0x60716de5 (stock bytes) |
| 0x604cae3c (52 of 72 B), 0x604cafd4 (56 of 58 B); the byte counts of records 0x604cda08 / 0x604cda1c / 0x604cda30 / 0x604cdabc | 1 data | the code lists of settings 47 / 48 / 49 and 56: the three codes before Off (inside the buttons and lens_fn edits) |
## grid_page (patches/grid_page, docs/GRID_PAGE.md; camera-tested)

| Range | Sec | Use |
|---|---|---|
| 0x6117dd10, 0x61160214 (row id, label string, help label) | 6 data | page C's records of row 5034 -> row 5092 "Grid Settings" |
| 0x6114858c, 0x61148724 (row id, group, key) | 6 data | its transitions in page C's lists B and C -> screen (14, 56) |
| 0x6025a162 (2 B) | .data image | C1's row list (column mode 91), the slot of row 155: row 5092 |
| 0x61150684 (2 B) | 6 data | column mode 120 (the grid page): 2 rows |

## peaking_page (patches/peaking_page, docs/PEAKING_PAGE.md; dev layer on v0.36.1; camera-tested)

| Range | Sec | Use |
|---|---|---|
| 0x61148670, 0x61148808 (8 B each) | 6 data | Custom Menu C's transitions of row 566 (Peaking Color), group and key: (8, 189) -> (14, 84), the stock peaking page. No code space |

## movie_quality (patches/movie_quality, docs/RE_MOVIE.md "Movie quality layer"; layer after v033b, alternative to movie_bitrate; emulator-verified, not camera-tested)

| Range or site | Section | Owner |
|---|---|---|
| **0x601e074d–0x601e07c0 (claim; code 0x601e0750–0x601e07bb, 107 B: mq_get 0x601e0750, mq_ceil 0x601e079c)** | 1 | **movie_quality** `mq_get` + `mq_ceil`. grain_g2's unused r2 piece 0x601e074d–0x601e084d (not look_hw's 0x601e05e0.., not v033b's), written into the grain_cpu edit; the layer moves `grain_g2.unused_r2` on to 0x601e07c0. Pins: 0x6100a55a, 0x601e10f5 (inside tone_ends' `mov 63153,d0`). Reference scan as v033b's; coincidences pinned (unaligned data, instruction bytes) |
| 0x6031bf37 (8 B) | 2, hook | mv_slot_quality_get head `mov d0,d2; exthu d2; mov 0xf031,d0` -> `jmp mq_get` + 3 nop; the rest of the stock body is dead (no reference from outside it) |
| 0x60e1e917, 0x60e1e947, 0x60e974a2, 0x60e97670, 0x60e9784e (1 B each) | 6, data in code | imm8 of `cmp 8` -> 9 in the slot editor's cursor predicates and drawers |
| 0x60539bf8 / c08 / c18, 0x60539c00 / c10 / c20 (4 B each) | 2, data | 4K SF 150 M and N 60 M cells. **Shares the table rule of movie_bitrate**: one of the two layers only |
| 0x603d19db (6 B) | 2, hook | encoder setter `mov 105000000,d0` -> `jmp mq_ceil` + nop (mq_ceil in the claim above): 157.5 M for ulBitRate > 100 M, else 105 M; back to 0x603d19e1. 0x603d19db is a branch target (0x603d19c2 / 0x603d19ca): the jmp starts there. **A layer that edits this instruction must chain** |
<!-- movie_quality: end -->

## ae_bkt (patches/ae_bkt; dev layer on v0.36.1, after any layer that adds rows to page C2; camera-tested on one E-P7)

| Range | Sec | Use |
|---|---|---|
| **0x607d6d00–0x607d6e00 (256 B claim)** | 5 | **ae_bkt** `.bka`: bk_get, bk_set, bk_evs, bk_on, bk_k (226 B; v0.37: bk_on gives no AE bracket while Focus BKT is On, the keyed reads share bk_k) and page C2's row list, at 0x607d6d08. Dead `sdk api` handlers (CODE_SPACE_SURVEY §2; needs extras_pages' sdk cut); nothing outside the dead handlers and their table refers into the claim (build.py scans it). 8 B stock guards at both ends |
| **0x601e0620–0x601e0660 (claim; code 57 B)** | 1 | **ae_bkt** `.bkg`: bk_gg, bk_gs, bk_ge, each `btst 1,(0xa272e421)` (section 9, the last to load); not loaded -> `jmp` to the call's stock target, else `jmp bk_get` / `bk_set` / `bk_evs`. The exposure code (section 2) runs while the sections load when the lens has no contacts. The head of grain_g2's unused r2 piece 0x601e0620–0x601e06c2 (after look_hw's), written into the grain_cpu edit; the layer moves `grain_g2.unused_r2` on to 0x601e0660. Pinned false positive: 0x601e05f7 (inside look_hw's `jmp` at 0x601e05f5, read as a call d16) |
| 0x601e06b4–0x601e06bf (11 B) | 1 | **ae_bkt** `.bkl`: the C2 row's literal label "Bracketing" (record label kind 5), the same in every language. The tail of the r2 piece `.bkg` starts; `grain_g2.unused_r2` keeps 0x601e0660–0x601e06b4 |
| 15 call sites 0x60421dd3 … 0x60429e16 (rel32, 4 B each) | hooks | the exposure code's reads of the bracket type, frames and step (keys 0x85f1, 0x8281, 0x80ea): `call prop_get` -> `call bk_gg` |
| 0x604274c6 (rel32, 4 B) | hook | the exposure code's store of the bracket's frame index after a shot: `call prop_set` -> `call bk_gs` (bk_set: the store; after a bracket's last frame in a sequential drive, bit 0 of the take sequencer's abort word 0x6223e33c) |
| 0x60426992, 0x60427b0d, 0x602a92d0 (rel32, 4 B each) | hooks | the exposure code's two reads of the EV step and the take parameters' one: `call prop_get` -> `call bk_ge` (bk_evs: while the menu's bracket is on, a step the bracket's step fits) |
| 0x6117dd7c, 0x61160280 (36 B each) | 6 data | the Custom Menu C pages' record of row 271 (Frame Rate), both menu trees -> row 605 (Bracketing) |
| 0x6114ae24 (12 B), 0x6116121c (4 B), 0x611485d4 (24 B) | 6 data | list A of 2CNL kinds 73 / 74 and the value-column types: the entries of row 271 -> 605; the C pages' transition of row 5111 -> 605's to the Bracketing page (14, 31) |
| 0x61150b74 (8) | 6 data | page C2's row record -> the list in `.bka` (as found, with 605 at its end) |
| 0x6114fef4 (2 B), 0x61150504 (2 B) | 6 data | the Bracketing page's row list and count: 476, 608, 614, 606, 616, 860 -> 476 AE BKT, 860 Focus BKT |

<!-- look_hw_ui: begin -->

## focus_bkt (patches/focus_bkt; after ae_bkt; v0.37 (re-release): every lens, the step floor and the per-frame drive; camera-tested with an OM 14-42 EZ)

| Range | Sec | Use |
|---|---|---|
| 0x601e07c4–0x601e0844 (128 B) | 1 | **focus_bkt** `.fbc`: fb_get, fb_cal (a bracket's first frame: the capture sequence's frame count; later frames: fb_dx if the stock bracket drive has not run, then fb_lim; the planner's count 16). grain_g2's unused r2 piece 0x601e07c0–0x601e084d, after 0x601e07c1 (a jmp d16 target read from data at 0x601ca7b5); written into the grain_cpu edit. Pinned false positive 0x601e1177 (inside lv_art's `mov 0xf6b1,d0` at 0x601e1176). `grain_g2.unused_r2` goes on from 0x601e0844 |
| 0x601e0660–0x601e06a7 (71 B; claim to 0x601e06b4) | 1 | **focus_bkt** `.fbn`: fb_k (`jmp prop_get`), fb_n (every lens; the Olympus-lens test 0x601f4694 is not called). The r2 piece between ae_bkt's `.bkg` and its `.bkl` (0x601e0660–0x601e06b4); 0x601e06a7–0x601e06b4 unused r2 bytes |
| **0x607d6e00–0x607d6f00 (256 B claim)** | 5 | **focus_bkt** `.fbu` at 0x607d6e08: fb_dif, fb_dn (68 B), the Focus BKT page's list B (4 × 24 B at 0x607d6e50) and list C (24 B after it). Dead `sdk api` handlers after ae_bkt's claim; the only words naming them are in the api table 0x60aa2b30–0x60aa6088 |
| 0x602af6a7, 0x606d2caf (rel32, 4 B each) | hooks | reads of key 0x96e2 (setting 1542): `call prop_get` -> `call fb_get` |
| 0x6065ff72 (rel32, 4 B) | hook | the focus planner's read of key 0x96e2: `call prop_get` -> `call fb_cal` |
| 0x601e09e8–0x601e0af0 (264 B, claim to 0x601e0b30) | 1 | **focus_bkt** `.fbx`: fb_st (the planner's step: at least differential x the lens's \|near (rec+34) - infinity (rec+24)\| / 64 pulses; the frames from the lens pulse rec+40 down to infinity and the rest of the last step, in the planner's first two table targets 0x622beb10 / 0x622beb12) fb_lim (the frame count at or below those frames; the step before the last frame = the rest) and fb_dx (one FCS drive request, 0x601ffd57 as the stock bracket drive posts it: channel 0, code 10, the lens pulse rec+40 one step towards infinity, not past it, none while channel 0 is busy). Halation h2's dead `.text` tail after high_res's `.pld` (to 0x601e09e6); KH.scan: only dead h2 bytes, the dead EVF step-table words and two section-7 data words (0x612d5e96, 0x612d5f08, hits on the section-5 alias only) refer into it (build-checked) |
| 0x60660083 (6 B) | hook | the planner's step store `movhu d2,(0x622beb2e)` (frame 0) -> `jmp fb_st` + nop, back to 0x60660089; nothing in the planner branches into its bytes 1..5 (build-checked) |
| 0x60660098 (5 B) | hook | the planner's path for a count outside 3..15 (log, 15, build) -> `jmp 0x6066029f`, its output tail: no tables for fb_cal's count 16; nothing outside the path branches into it (build-checked) |
| 0x6071688f (26 B) | data | the planner's frames before / after the focus point for 3..15 frames -> 0 / n - 1 |
| 0x6114c6ec (16 B) | 6 data | the Focus BKT page's 2CNL record: list B -> 0x607d6e50 (4), list C -> 0x607d6eb0 (1) |

## look_hw_ui (patches/look_hw_ui, docs/EXTRAS_MENU_V2.md section 6; v0.34b dev layer after look_hw; emulator-verified, not camera-tested)

Build: the v0.34a chain command with `--extra look_hw_ui=patches/look_hw_ui/build.py` last. Independent of movie_bitrate /
movie_quality and shortcut_cycle_v2 (no shared bytes).

| Range | Sec | Owner / notes |
|---|---|---|
| **0x607d9300–0x607d9b00 (2 KB claim)** | 5 | **look_hw_ui** code `.luc` 0x607d9310–0x607d9880 (1392 B): lu_get / lu_cnt / lu_val / lu_av / lu_set (fronts that fall through to extras_pages' xp_*), lu_eq / lu_put / lu_dec (mix rows, +60), lu_lang, lu_guide. Dead `sdk api` handlers (CODE_SPACE_SURVEY section 2; needs extras_pages' sdk cut). Inside the run 0x607d92dc–0x607d9bcc into which no reference from outside the dead code points (full scan of 0x607c9c20–0x607e87c5 on the v0.34a image, all four aliases + d16 / d32 call / jmp, no pin). 16 B stock guards at both ends; **free inside the claim: 0x607d9880–0x607d9af0** |
| **0x607d9be0–0x607da1c0 (1504 B claim)** | 5 | **look_hw_ui** data `.lud` 0x607d9bf0–0x607da0a8 (1208 B): `lu_tab` (5 mixes x 11 strengths x 6 B), list bounds, `lu_en` / `lu_zh` (4-aligned pointer tables), UTF-16 strings (2-aligned). Inside the next such run 0x607d9bcd–0x607da1dc (same scan, no pin). 16 B stock guards; **free inside: 0x607da0a8–0x607da1b0** |
| 0x60acb0e4, 0x60acb0f4, 0x60acb0f8, 0x60acb100 (data) | 5 | facade +8 / +24 / +28 / +36: xp_get / xp_cnt / xp_val / xp_av -> lu_get / lu_cnt / lu_val / lu_av (each falls through to the xp_ routine). **A layer that takes these words must chain** |
| 0x607fa356 (rel32) | 5, hook | GUI setter `call xp_set,[d2,d3,a2],16` -> `call lu_set` (falls through to xp_set) |
| 0x6025aa98 (data) | .data init image | guide part word i18n_gd -> lu_guide (runs i18n_gd's chain first, then relabels Colour & Light 9..12) |
| 0x605b775d (1 B, inside the SD loader v3 edit) | 3, data | SD loader range span of slot +60: 0 -> 84 (lo stays 0) |
| slot +60 (COLOR slots of P+32) | heap | look_hw_ui: the Extras Mix / Strength memory, 8 (10 - strength) + mix. +61 is the last free COLOR slot byte |
<!-- look_hw_ui: end -->

<!-- i18n_ja: begin -->
### i18n_ja (Japanese guide labels, docs/I18N_JA.md; layer after look_hw_ui, shipped in v0.34a)

| Range (end exclusive) | Section | Owner |
|---|---|---|
| **0x607e1b00–0x607e2100 (1536 B claim)** | 5 | **i18n_ja** code `ja_gd` + whole-label table `z_tab`, 1356 B at 0x607e1b10. Dead `sdk api` handlers (CODE_SPACE_SURVEY §2; needs extras_pages' sdk cut). Inside the run 0x607e1add–0x607e21dc into which no reference from outside the dead code points (full scan of 0x607c9c20–0x607e87c5 on the v0.35a image, all four aliases + d16 / d32 call / calls / jmp, false positives included, no pin); build check `CL.refs` over the claim. 16 B stock guards; **free inside: 0x607e205c–0x607e20f0** |
| **0x607ccf62–0x607cd660 (1790 B claim)** | 5 | **i18n_ja** token table (data only, read by `ja_gd` through `mov ep7_tok,a2`), 1740 B at 0x607ccf72. The whole run 0x607ccf61–0x607cd660 of the same scan less its first byte. 16 B stock guards; **free inside: 0x607cd63e–0x607cd650** (18 B: more tokens need another run) |
| 0x6025aa98 (data) | .data init image | guide part word lu_guide -> ja_gd (runs lu_guide's chain first, then translates kind-5 labels when the loaded strings are Japanese) |
<!-- i18n_ja: end -->

<!-- owner_footer: begin -->
## spot_af (patches/spot_af, docs/SPOT_AF.md; dev layer on v0.36.1; camera-tested)

| Range | Sec | Use |
|---|---|---|
| **0x607e3ed0–0x607e3fd0 (256 B claim)** | 5 | **spot_af** `.spa`: Shooting Menu 1's row list, the value list and the texts (label "Spot Metering", values "Center" / "AF Target", help), 144 B at 0x607e3ee0. Dead `sdk api` handlers (CODE_SPACE_SURVEY §2; needs extras_pages' sdk cut). Inside the run 0x607e3ebb–0x607e3ff9, into which nothing outside the dead handlers and their table 0x60aa2b30 refers (build.py scans the claim). 16 B stock guards at both ends. **Free inside: 0x607e3f70–0x607e3fc0** |
| 0x60428c05, 0x60428c22, 0x60428c45 (12 B each) | code | the reads of keys 0xf931 / 0xf941 (settings 1076 / 1077) -> key 0x9681 (setting 1075), operands only |
| 0x6114acbc (12), 0x6117a114 (12), 0x6117a3a8 (12), 0x6117af24 (8), 0x6117a064 (8), 0x6117ed32 (4) | 6 data | Shooting Menu 1's records of row 685 (list A, label, help, two value lists, Menu_Viewer value-column type) -> row 1075 |
| 0x61150ab4 (8) | 6 data | Shooting Menu 1's row record -> the list in `.spa` (as found, with 1075 after 1) |

## owner_footer (patches/owner_footer, docs/OWNER_FOOTER.md; v0.34a dev layer after i18n_ja; emulator-verified, not camera-tested)

| Range | Sec | Owner / notes |
|---|---|---|
| **0x607e2200–0x607e2600 (1 KB claim)** | 5 | **owner_footer** `of_paint` / `of_draw` + style, rect and the 104-B owner block `of_block` 0x607e238c (all zero in the release; caduceus.py writes it at build time), 484 B at 0x607e2210. Dead `sdk api` handlers (CODE_SPACE_SURVEY §2; needs extras_pages' sdk cut). No reference from outside the dead code into it (scan of 0x607c9c20–0x607e87c5 on the v0.34a image, four aliases + d16 / d32 call / calls / jmp; build check `JA.check_claim`). 16 B stock guards; **free inside: 0x607e23f4–0x607e25f0** |
| 0x60d005fb (6 B) | 6, hook | GE window paint, the only vtbl +160 (children paint) call: `mov (160,a2),a2; calls (a2)` -> `jmp of_paint` + nop, back to 0x60d00601. Runs on every window paint from boot (the draw is gated). **A layer that hooks this call must chain** |
<!-- owner_footer: end -->

<!-- mdial: begin -->
## raw_hist (patches/raw_hist, docs/RAW_HIST.md; dev layer on v0.36.1; static checks only, not camera-tested)

| Range | Sec | Use |
|---|---|---|
| **0x607e4560–0x607e4860 (768 B claim)** | 5 | **raw_hist** `.rha`: rh_hg, rh_do (the histogram's task: 56 B, no file / heap / CRC call), rh_ap, rh_ld (the loader, entered from ap_post in HLS_EVENT with P valid, so with all sections loaded; it calls fm_crc in section 9) and the path "C:\EP7MOD\RAWHIST.BIN", 254 B at 0x607e4570. Dead `sdk api` handlers (CODE_SPACE_SURVEY §2; needs extras_pages' sdk cut). Inside the run 0x607e4533–0x607e487a, into which nothing outside the dead handlers and their table 0x60aa2b30 refers (call / jmp encodings and address words, whole image; build.py repeats the scan for the claim). 16 B stock guards at both ends. **Free inside: 0x607e466e–0x607e4850** |
| 0x60e9edca (7 B) | code | guiDrawHistogram::draw_shooting's data fetch `mov (a0),a2; mov (20,a2),a2; calls (a2)` -> `jmp rh_hg; nop; nop` |
| 0x601df730 (5, rel32) | hook | ap_post's once-per-power-on `call ap_load,[d2,d3,a2,a3],24` (with high_res: `call hr_ap`, d16) -> `jmp rh_ap`: that call, then rh_ld (RAWHIST.BIN), then `jmp 0x601df735`, ap_post's tail. Order on the first half-press: AP.BIN, HIGHRES.BIN, RAWHIST.BIN. **A layer that takes this call after raw_hist has to chain behind rh_ap** (the site no longer holds a d16 call) |
| heap P+792 (4 B) | heap | the blob's state: 0 before the loader ran (the first half-press of a power-on), 1 no usable blob, else its block (4096 B, malloc; stored after the header check). Written by rh_ld (HLS_EVENT) only; the histogram's task reads it |

## mdial (patches/mdial; port of phocean/omsystem-ep7 dial_iso + dial_expcomp, Apache-2.0; camera-tested there, not in this chain)

| Range | Sec | Owner / notes |
|---|---|---|
| **0x607e3a00–0x607e3c00 (512 B claim)** | 5 | **mdial** `dl_fn` (76 B at 0x607e3a10, phocean's code; their address 0x60210900 is our bundle table). Same scan and check as owner_footer's claim. **Free inside: 0x607e3a5c–0x607e3bf0** |
| 0x60cdc837 (9 B) | 6, hook | dial routine 0x60cdc82c `mov d0,a3; call 0x60cc8be9,[d2,d3],8` -> `jmp dl_fn` + 4 nop, resume 0x60cdc840 |
| 0x604bb43c (8 B), 0x611d6d32 (2 B), 0x611d6d4a (2 B), 0x6044afda (1 B) | 2 / 6 data | dial_expcomp: M/B list first entry {3,4} -> {4,2}; the two M/B label lists; rule-engine byte (exp comp allowed in M) |
<!-- mdial: end -->

<!-- dial_func: begin -->
## hist_menu (patches/hist_menu, docs/RAW_HIST.md "Menu"; dev layer after raw_hist and spot_af; static checks only, not camera-tested)

| Range | Sec | Use |
|---|---|---|
| **0x607e52b0–0x607e5430 (384 B claim)** | 5 | **hist_menu** `.hma`: page C2's row list, setting 1076's validator values, the value list and the texts of the row "Histogram", 176 B at 0x607e52c0. Dead `sdk api` handlers (CODE_SPACE_SURVEY §2; needs extras_pages' sdk cut). Inside the run 0x607e529e–0x607e54c3, into which nothing outside the dead handlers and their table refers (build.py scans the claim). 16 B stock guards at both ends. **Free inside: 0x607e5370–0x607e5420** |
| 0x604d1ad0 (10 B) | data | validator record 1040 (setting 1076): list -> {0, 1, 2} in `.hma`, 3 bytes |
| 0x6117de54, 0x61160358 (36 B each) | 6 data | the Custom Menu C pages' record of row 318 (Histogram Settings), both menu trees -> row 1076 |
| 0x6114ae48 (12 B), 0x61161214 (4 B) | 6 data | list A of 2CNL kinds 73 / 74 and the Custom Menu viewer's value-column types: the entries of row 310 (Mode Guide) -> 1076 |
| 0x61150b74 (8) | 6 data | page C2's row record (column mode 92) -> the list in `.hma` (as found, with 1076 at its end) |

## dial_func (patches/dial_func, docs/DIAL_FUNC.md; issue #60; v0.35c dev layer after page_wheel; emulator-verified, not camera-tested)

| Range | Sec | Owner / notes |
|---|---|---|
| **0x607deb00–0x607df100 (1536 B claim)** | 5 | **dial_func** data block, 1472 B at 0x607deb10: 4 element lists (4 x 64 B, P / A / S / M), 4 alt code lists (4 x u32), 8 label lists (4 x 12 B). Dead `sdk api` handlers (CODE_SPACE_SURVEY §2; needs extras_pages' sdk cut). No reference from outside the dead code into it (scan of the v0.35b image; build check `JA.check_claim`). 16 B stock guards; **free inside: 0x607df0d0–0x607df0f0** |
| 0x604ccd3c / 0x604ccd50 / 0x604ccd64 / 0x604ccd78 (10 B each) | data | validator records of sids 70 / 74 / 72 / 76 (Dial Function P / A / S / M), +4..+14: list, alt, bytes 128 -> 256 |
| 0x611d714e / 62 / 76 / 8a (2 B), 0x611d7154 / 68 / 7c / 90 (8 B) | data | view-56 records param 0..3: count 2 -> 4; list1 / list2 -> the new label lists |
<!-- dial_func: end -->

<!-- high_res: begin -->
## high_res (patches/high_res, docs/HIGH_RES.md; High Res Shot, last on v0.36.1; never with plugin_loader)

| Range | Sec | Owner / notes |
|---|---|---|
| 0x601e1c68–0x601e1d15 (173 B, claim to 0x601e1d3c) | 1 | **high_res** `.pla`: hr_ap (ap_load, then fopen / fclose of `EP7MOD/HIGHRES.BIN`; armed only if hr_chk passes), hr_sid (v0.37: also Bracketing Off and RAW alone), hr_p, path string. plugin_loader's `.pla` placement |
| 0x601e1a8c–0x601e1b1d (145 B, claim to 0x601e1b3c) | 1 | high_res `.plb`: hr_r (through hr_hd), hr_chk (v0.37: the HIGHRES.BIN header: magic `EP7H`, build ID, size, CRC-32 by fm_core's routine; failing, the block is freed and the layer stays off). plugin_loader's `.plb` placement |
| 0x601de960–0x601de9e4 (132 B, claim to 0x601dea2a) | 1 | high_res `.plc`: hr_h, hr_j (through hr_hd), hr_blob, hr_hd (v0.37: High Res Shot On, High Res drive row, Bracketing Off, RAW alone). Halation h2's dead `.hlb` tail (unused since h6), inside halation's edit; build-checked |
| 0x601e08d0–0x601e09e6 (278 B, claim to 0x601e0b30) | 1 | high_res `.pld`: hr_gb, hr_e17, hr_lk, hr_sr, hr_hp (v0.37), Shooting Menu 1's rows, a zero sensor position. Halation h2's `.text` (no longer run since h6), inside halation's edit |
| 0x601e0850–0x601e08a9 (89 B, claim to 0x601e08c2) | 1 | high_res `.ple`: hr_apx (v0.37: the read at B+1004, then hr_chk), hr_ga. Halation h2's `.text` head, between grain r2 and crash_log's pin |
| 0x604af3bc–0x604af6ce (786 B, claim to 0x604af6fc) | 2 | high_res `.plh`: hr_lk2 (v0.37: Bracketing Off), hr_raw (v0.37: quality RAW alone, through the settings facade 0x607f9062 +8 / +28), hr_fo, hr_c, hr_fc, hr_is, hr_dl, hr_tk, hr_hct, hr_cl, hr_qc, hr_sv, hr_sync. The drive setting's second row table, read by nothing once its descriptor points into the first |
| 0x601e3ae4–0x601e3b33 | 1 | pro_capture `.pcv` (halation h2's `.hlc`, no longer run since h6) |
| 0x607c751f–0x607c7583 | 5 | **Not free.** Inside halation h6's claim and `KH.scan`-clean, but overwriting it (even with `nop`) stops the camera from booting. The rest of the h6 claim's free part is unverified |
| 0x601df730 (5, d16) | hook | ap_post's `call ap_load,[d2,d3,a2,a3],24` -> hr_ap (as plugin_loader's pl_ap) |
| 0x601df735 (5, rel32) | hook | v0.37: ap_post's tail `add 4,sp; movm (sp),[d2,d3,a2,a3]` (every half-press, after hr_ap) -> `jmp hr_hp`: with section 2 loaded hr_sync through the facade (RAW alone in the armed High Res drive, the kept quality at P+944 back outside it), the two instructions, back to 0x601df73a. Nothing in ap_custom's code branches into its bytes 2..4 (build-checked). **A layer that edits ap_post's tail must chain here** |
| 0x60935320 (7, rel32) | hook | JudgeSeqAtt's `call sid_get,[],4` after `mov 758,d0` -> hr_sid |
| 0x6005d92f (6) | hook | parameter lookup -> `jmp hr_lk; nop` |
| 0x6029b5e6 (6), 0x6029ba72 (10) | hooks | frame manager's High Res tests -> `jmp hr_ga` / `jmp hr_gb` |
| 0x60298f32 (2), 0x602984e3 (14), 0x6029850f (2) | values | take proxy: 8 requests, its request queue 8 x 4 B at 0x6223cf48, the second queue 17 entries |
| 0x602a4fca (6), 0x602a344d (10), 0x602a485a (7), 0x6029d900 (6) | hooks | take sequencer -> hr_c, hr_e17, hr_dl, hr_tk |
| 0x601158cb (6), 0x602a1177 (6), 0x602a10d0 (6) | hooks | the mode ND: stabiliser position getter -> hr_sr; take sequencer, the frame count that ends the burst -> hr_fc, the stabiliser command after a frame -> hr_is |
| 0x6042d76c (4) | data | the sequencer's state table word of HsContTake's entry 0x602a0d95 -> hr_hct |
| 0x603e6827 (7), 0x603e14ef (5), 0x603ec127 (6) | hooks | record layer -> hr_h, hr_j, hr_r |
| 0x6062fc77 (8) | hook | FILECLBK's dispatcher -> `jmp hr_fo` |
| 0x60942579 (11) | hook | "recording done": `mov (716,a3),a0; call 0x609166e4` -> `jmp hr_cl; nop x5` (no controller: on at 0x609425e4) |
| 0x60de9c71, 0x60dea8a6, 0x60de2e94, 0x60e773a3, 0x60ce4e03 (3 each) | values | quality UI: `mov 867,dn` -> `mov 10,dn` / `mov 866,dn` (in the High Res drive the quality setting of the other drives) |
| 0x60acb0f4 (4) | data | facade +24 (count of a setting's values): the routine it held (lu_cnt on v0.36.1) -> hr_qc, which goes on to that routine (quality in the High Res drive: 1, RAW alone) |
| 0x60acb0dc (4) | data | facade +0 (value write, stock 0x607fa129) -> hr_sv, which calls it and after a write of the drive keeps / sets back the quality (hr_sync). **The layers that pin this word as stock are applied before high_res** |
| Shooting Menu 1 rows and page, drive rows / descriptors / rule maps / lists, bitmaps 5527 and 5534, string 2441 | data | the High Res Shot menu item, the drive row and its icons, the Charge Time row's symbol |
| heap P+896, P+940, P+944 | heap | +944 the quality kept while the drive is High Res; +896 'EP7X' armed (written last), +940 the 16-KB block (HIGHRES.BIN at its +1020, the blob's hook word at its end); P+896..959 reserved |

## hr_mode (patches/hr_mode, docs/HIGH_RES.md "ND"; dev layer after high_res and spot_af; camera-tested on one E-P7; the greying static checks only)

| Range | Sec | Use |
|---|---|---|
| **0x607e6800–0x607e69c0 (448 B claim)** | 5 | **hr_mode** `.hmb`: page C2's row list, setting 1077's validator values, the value lists and the texts of the row "Computational Mode", its condition byte and routine (27 B of code), 396 B at 0x607e6810. Dead `sdk api` handlers (CODE_SPACE_SURVEY §2; needs extras_pages' sdk cut); nothing outside the dead handlers and their table refers into the claim (build.py scans it) but two pinned false positives: the `mov imm32,d0` at 0x607ec66e and 0x607ec688, whose bytes from +1 read as a call d16 to 0x607e697b / 0x607e698d. 16 B stock guards at both ends |
| 0x604d1ae4 (10 B) | data | validator record 1041 (setting 1077): list -> {0, 1, 2, 3, 5, 6, 7} in `.hmb`, 7 bytes |
| 0x6117de78, 0x6116037c (36 B each) | 6 data | the Custom Menu C pages' record of row 310 (Mode Guide), both menu trees -> row 1077 |
| 0x6114ae30 (12 B), 0x61161234 (4 B) | 6 data | list A of 2CNL kinds 73 / 74 and the Custom Menu viewer's value-column types: the entries of row 681 -> 1077 |
| 0x61150b74 (8) | 6 data | page C2's row record (column mode 92) -> the list in `.hmb` (as found, with 1077 at its end) |
| 0x60adff08 (12 B) | data | the menu's condition record of row 310 -> row 1077, one condition (103) |
| 0x60ade2e0 (4) | data | the menu condition routines' entry 103 (stock 0x60829c7d, in no row's conditions) -> the routine in `.hmb`: 1 (greyed) while setting 775, High Res Shot, is 0 |
<!-- high_res: end -->

## pro_capture (patches/pro_capture, after high_res)

| Range | Section | Owner |
|---|---|---|
| 0x604af2fc–0x604af3bc (192 B) | 2 data | drive rows 17-19: Pro Capture H (38), Pro Capture L (39), High Res (36). high_res `.plh` starts behind them |
| 0x604ad268 (12 B) | 2 data | drive values 38, 39, 36 |
| 20 x 4 B in 0x6043faf4–0x604400e4 | 2 data | drive rule maps: one entry each becomes `38 -> stock target` |
| 0x6115371c, 0x61153728, 0x60242fac, 0x60242fb8 (4 B each) | 6 data, .data image | drive show table and its copy: entries of 38 and 39 without the third sid |
| 0x601e3ae4–0x601e3b1b (55 B, claim to 0x601e3b33) | 1 | `.pcv` pc_ev. Halation h2's `.hlc`, no longer run since h6 |
| 0x60289a4d (8 B) | hook | take task command search -> `jmp pc_ev`, 3 nop |
## ettr (patches/ettr, docs/ETTR.md; static checks)

| Range | Sec | Use |
|---|---|---|
| 0x607d7000–0x607d7200 (claim; .et 0x607d7008, 212 B) | 5 dead sdk api handlers | et_case, ettr, the texts "ETTR" and its help |
| 0x60f48ee8 (4 B) | data | class-2 action jump table: action 6 (MYSET_4, code 3473) -> et_case |
| a spare entry of each moved label table (btn_labels, below) | 5 data | code 3473's picker label, help and value labels: kind 5 |
| 0x604cb00e (list), 0x604cdadc / f0 (byte counts) | 2 data | 3473 before Off for settings 51 / 53 (with btn_arrows, while the list has room) |
| 0x604cae3c, 0x604cafd4 (lists), 0x604cda14 / 28 / 3c, 0x604cdac8 (byte counts) | 2 data | 3473 before Off for settings 47 / 48 / 49 and 56 |

## btn_labels (patches/btn_labels, docs/BUTTONS.md "Label tables"; built by the first layer that needs it)

| Range | Sec | Use |
|---|---|---|
| 0x607d1400–0x607d1e00 (claim; tables 0x607d1408, 0x607d166c, 0x607d18d0, 0x607d1b40; 2472 B) | 5 dead sdk api handlers | the Button Function picker's labels and helps (43 + 8 entries each) and the two value-label tables (44 + 8 each) |
| 0x611d7dd0 (21 x 28 B) | 6 data | picker records: labels and helps pointers and counts |
| the button settings' item records (29 a menu tree; 8 B each) | 6 data | value-label pointer and count |
