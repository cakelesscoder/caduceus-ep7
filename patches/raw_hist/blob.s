/* RAWHIST.BIN: the shooting histogram's bars from the live view metering, as a forecast of the raw file.
 * Entered by `calls` with a0 = the histogram drawer's buffer (from +4 two series of 128 words, a bar's height
 * 0..64). The first series from the metering's 324 zones as measured (s16, brightness in 1/256 EV, APEX scale:
 * 0x62294518 + 648 x the context whose mask at 0x62293d44 has bit 0), each at its distance from the raw file's
 * clipping for the exposure the shot will use (s16 tv + av - sv of the block 0x622959dc, at +6, +14, +10; the
 * green channel clips 870 above it): 16 units a bar (16 bars a stop), clipping at bar 125, a zone spread over 3
 * bars, a zone more than 7.7 stops below clipping left out, the highest bar 64, an occupied bar 4 or more. The second series: a mark of 5 every stop below clipping
 * (bars 13, 29 .. 109), 64 at bar 125, and bars 126, 127 at 16 + 2 x the zones at or above clipping (64 at
 * most) when there are any. With the hist_menu layer (setting 1076 at 0x6114ae4c, an inline entry of the
 * Custom Menu C pages' list A) the bank byte of setting 1076, 0x6250f940, switches the blob: 0 leaves the buffer as the
 * stock code filled it, 1 leaves the second series empty, 2 draws both. Position-independent; keeps d2, d3, a2, a3. blob.py builds the file.
 */
 .am33_2
 .section .blob,"ax"
blob:
 .ascii "RWH1"
 movhu (0x6114ae4c),d0
 cmp 1076,d0
 bne 14f
 movbu (0x6250f940),d0
 cmp 0,d0
 bne 14f
 rets
14:
 movm [d2,d3,a2,a3],(sp)
 mov a0,a2
 add 4,a2
 mov a2,a0
 mov 256,d0
 clr d1
1:
 mov d1,(a0)
 inc4 a0
 add -1,d0
 bne 1b
 mov 1646869828,a0
 mov 1646871832,a1
 mov 4,d0
1:
 mov (a0),d1
 btst 1,d1
 bne 2f
 inc4 a0
 add 648,a1
 add -1,d0
 bne 1b
 mov 1646871832,a1
2:
 movhu (0x622959e2),d3
 exth d3
 movhu (0x622959ea),d0
 exth d0
 add d0,d3
 movhu (0x622959e6),d0
 exth d0
 sub d0,d3
 add 870,d3
 mov 0,a3
 mov 324,d2
3:
 movhu (a1),d0
 exth d0
 add 2,a1
 sub d3,d0
 asr 4,d0
 add 125,d0
 cmp 2,d0
 blt 12f
 cmp 125,d0
 blt 4f
 add 1,a3
 mov 125,d0
4:
 asl2 d0
 mov a2,a0
 add d0,a0
 mov (a0),d0
 add 2,d0
 mov d0,(a0)
 mov (4,a0),d0
 inc d0
 mov d0,(4,a0)
 mov (-4,a0),d0
 inc d0
 mov d0,(-4,a0)
12:
 add -1,d2
 bne 3b
 mov a2,a0
 mov 128,d2
 clr d3
5:
 mov (a0),d0
 cmp d3,d0
 bls 6f
 mov d0,d3
6:
 inc4 a0
 add -1,d2
 bne 5b
 cmp 0,d3
 bne 13f
 inc d3
13:
 mov a2,a0
 mov 128,d2
7:
 mov (a0),d0
 cmp 0,d0
 beq 8f
 asl 6,d0
 clr d1
 mov d1,mdr
 divu d3,d0
 cmp 4,d0
 bcc 8f
 mov 4,d0
8:
 mov d0,(a0)
 inc4 a0
 add -1,d2
 bne 7b
 movhu (0x6114ae4c),d0
 cmp 1076,d0
 bne 15f
 movbu (0x6250f940),d0
 cmp 2,d0
 bne 10f
15:
 add 52,a0
 mov 8,d2
 mov 5,d0
9:
 mov d0,(a0)
 add 64,a0
 add -1,d2
 bne 9b
 mov 64,d0
 mov d0,(-64,a0)
 mov a3,d0
 cmp 0,d0
 beq 10f
 add d0,d0
 add 16,d0
 cmp 64,d0
 bls 11f
 mov 64,d0
11:
 mov d0,(-60,a0)
 mov d0,(-56,a0)
10:
 movm (sp),[d2,d3,a2,a3]
 rets
blob_end:
