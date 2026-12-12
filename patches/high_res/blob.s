/* High Res blob: an 80 MP ORF in the camera (quality RAW only), merged by the CPU. The burst's 8 raw frames
 * (5200 x 3904, 16 B per 10 pixels, rows of 8320 B, frame k + 1 at 0xb0000000 + k x 0x1efa000) go sample by sample
 * to the doubled grid: the frame whose image sits (ey, ex) half pixels from frame 1's (q_tab; the E-P7's sensor steps)
 * puts its sample (y, x) at cell (2y - ey, 2x - ex + 1). Frames 1, 3, 5, 6 and frames 2, 4, 7, 8 each give all four
 * Bayer sites at one half of the cells, which are the output mosaic's green sites: a green pixel is the sample of
 * its own site there, a red or blue pixel the rounded mean of that colour's samples at the four cells next to it,
 * or 4095 when one of the four is clipped. Where a cell's two green samples (two frames' samples of one place)
 * differ, the scene moved, and the cell's values move towards frame 1's there (bilinear from its pixels of each
 * colour), the more the larger the difference (`mot`).
 * Before that `hot` replaces the sensor's hot pixels in all 8 frames, and `flk` measures each frame's brightness
 * (the mean of its unclipped samples): when the frames differ by 0.1 % or more, each frame's samples' levels above
 * black are raised in proportion towards the brightest frame (a table a frame, 255 at most); else no sample is
 * changed. This evens out a light that gets brighter or darker as a whole during the burst. Light that changes by
 * place or in colour between the frames (screens, mixed or moving artificial light) leaves a fine pattern that no
 * such gain mends: indoors under artificial light the mode is of limited use.
 * Display: during the start delay (the firmware layer's point 4, once a second) the seconds left as a number,
 * from its end a notice (two lines of text, the first with the frame of the burst that is exposed: point 5; point 6 a burst's begin),
 * during the merge a progress bar under it, all turned for a body held
 * on its side, all with the stock rectangle call on GUI layer 2 (white, colour 2; notice and bar on its
 * translucent dark colour 6, the number on the delay's black screen); cleared (`clc`) at the delay's end and at `orf`'s.
 *
 * The stock High Res burst's first save job becomes a Mode-0x100c job of the burst's frames (8; ND2 / ND4: 2 / 4)
 * (`grp`, at the job set-up) and keeps
 * its stock pass; it is frame 0's final stage, and its file buffer (ctx+136, kept at its record function) holds
 * frame 0's ORF. At the next job set-up (frame 1's job; or at hr_r, when that is reached for the grouped job) `orf`
 * copies that ORF up to its raw strip, waits until the jobs of the frames from 2 on are queued (every frame has then had the
 * stock in-place pixel correction, which runs before a frame's job is queued), cancels the jobs of the frames from 1 on the
 * way the stock cancel does, merges into bus 0xc8000000 (7792 rows of 16640 B; not CPU-addressable, so through a
 * pool-3 buffer and the DMA copy), has the camera's raw compressor pack the output from there to 0xb1efa000 (frames
 * 1..4's buffers) and writes header and stream beside the burst's stock ORF (frame 0's: its path from the DCF
 * layer's new-file request, h_fop), under its name with 'H' for the first character, or without that path or a
 * handle for it as EP7MOD/HRnnnnnn.ORF (the first number not on the card), opened with
 * mode "wd" (the file system then writes whole sectors straight from the caller's buffer; with "w" it copies 16 KB
 * at a time). blob.py builds HIGHRES.BIN.
 */
/* fw ep7_palloc = 0x603ecb42 */
/* fw ep7_pfree = 0x603ecbe1 */
/* fw ep7_dly = 0x600313ef */
/* fw ep7_fwrite = 0x60635041 */
/* fw ep7_dmacp = 0x6035175e */
/* fw ep7_rcomp = 0x60bb33f8 */
/* fw ep7_rwto = 0x60bb34df */
/* fw ep7_mbxref = 0x6003483e */
/* fw ep7_npath = 0x60615edf */
/* fw ep7_grect = 0x60d129d0 */
/* fw ep7_ostart = 0x6079bad5 */
/* fw ep7_oend = 0x6079bb4a */
/* fw ep7_gcopy = 0x60d12adf */
/* fw ep7_orient = 0x6006d157 */
/* fw ep7_ovclr = 0x6005dabf */
/* fw ep7_creq = 0x60056716 */
/*
 * ctx: +28 pExifParam (cap), +56 Handle[0..8], +136 the file buffer, +194 Mode, +236 MultiNum. Block B (uncached):
 * +1024..+13759 this blob; +13760 / +14088 / +14416 `hot`'s lists
 * (CPU 1 / CPU 2 / this CPU); +14800 / +14840 / +14880 their packets (`wch`), +14920 0 when CPU 2 is used;
 * +14924 1 when the merge scales, +14928 its values (`gan`: 16 B a kind of cell), +15056 `msr`'s sums, +15120
 * the frames' gains, +15280 their two values;
 * state from +15616: +15616 something is drawn on the display, +15624 the frame's number in the burst, +15628 the burst's frames, +15632 the job's Mode and handles, +15668 the grouped ctx (0 / 1: none), +15740 the file
 * buffer, +15744 the raw strip's offset, +15748 the compressed length, +15752 the file handle, +15756 the pool-3
 * buffer, +15768 the frames' jobs' Kind, +15800 the compressor's description, +15872 the mailbox state read,
 * +15960 a new-file request's parameters, +15964 the stock file's saving ended,
 * +15992 the output's path, +16000 the stock file's path (64 B), +16064 a path being checked.
 */
/* blob end B+13760 */
/* mul div */
/*
 * hook (calls; d0 = B, a0 = the hooked function's sp), by d1: 0 hr_j, 1 hr_r, 'FOPN' hr_fo (FILECLBK's dispatcher),
 * 0x5452pvvv a point p of the firmware layer with value vvv (4 the start delay's seconds left, 5 a frame begins, 6 a
 * burst begins, 7 the application's "recording done"), another value under 5 nothing, else hr_h (d1 = the IMGPRO parameters). Keeps d2, d3, a2, a3 and sp;
 * returns with rets.
 */
body:
 add -4,sp                            /* the High Res property's PARAMDT override, as the stock loader builds it */
 mov d0,a2                            /* for a CSV line `0xF0C1,1,1`: with no table yet (0xa26ffa84 = 0) its 4096 */
 movhu (0xa26ffa84),d0                /* entries' pointers cleared; then the record (key, count 1, the byte 1) */
 cmp 0,d0                             /* at the end of the loader's record area, entry 0xf0c (key, count, the */
 bne 1f                               /* byte's address) and the table switched on. The firmware layer lets a */
 mov -1569686904,a0                   /* lookup reach this entry only in the High Res drive */
 mov 4096,d0
 call ep7_ovclr,[],0
1:
 mov 61633,d0
 movhu d0,(0x624b63f0)
 movhu d0,(0xa270f2e8)
 mov 1,d0
 movhu d0,(0x624b63f2)
 movbu d0,(0x624b63f4)
 movhu d0,(0xa270f2ea)
 mov 1649107956,d0
 mov d0,(0xa270f2ec)
 mov 1,d0
 movhu d0,(0xa26ffa84)
 mov a2,d0
 add 4,sp
 mov d0,a0
 clr d1
 mov d1,(15616,a0)
 mov d1,(15624,a0)
 mov d1,(15668,a0)
 mov d1,(15740,a0)
 mov d1,(15960,a0)
 mov d1,(15964,a0)
 mov a0,a1
 add 16000,a1
 movbu d1,(a1)
 mov a0,d0
 mov d0,d1
 add -1073740800,d1
 add hook - blob,d1
 mov d1,(16380,a0)
 rets

hook:
 cmp 0,d1
 bne 1f
 jmp h_job
1:
 cmp 1,d1
 bne 1f
 jmp h_rec
1:
 cmp 1313886022,d1                    /* 'FOPN' */
 bne 1f
 jmp h_fop
1:
 cmp 1414660096,d1                    /* 0x5452pvvv ('TR' in the upper half): a point of the firmware layer */
 bcs 1f
 cmp 1414725632,d1
 bcc 1f
 movm [d2,d3,a2,a3],(sp)
 add -4,sp
 mov d0,a3                            /* a3 = B */
 mov d1,d2
 and 4095,d2
 lsr 12,d1
 and 15,d1
 mov d1,d3
 cmp 4,d3                             /* point 4: the seconds left of the start delay (0: it is over) */
 bne 2f
 mov d2,d0
 call cnt,[d2,d3,a2,a3],24
2:
 cmp 5,d3                             /* point 5: a frame of the burst begins */
 bne 2f
 call frm,[d2,d3,a2,a3],20
 mov (15624,a3),d0                    /* the last (`nfr`): the application's sequence attributes (0x61facd64) lose */
 call nfr,[],4
 cmp d1,d0                            /* ATT_PIXSHIFT 0x4000 before the burst's end is reported, so the */
 bne 2f                               /* application ends the sequence as a normal one (this body has no combine */
 mov (0x61facd64),d0                  /* that would end a High Res one and hand the UI back) */
 and -16385,d0
 mov d0,(0x61facd64)
2:
 cmp 6,d3                             /* point 6: a burst begins */
 bne 2f
 clr d0
 mov d0,(15624,a3)
 call nfr,[],4                        /* its frames */
 mov d1,(15628,a3)
2:
 cmp 7,d3                             /* point 7: the application's "recording done" with ATT_PIXSHIFT still set: */
 bne 2f                               /* taken off as at the 8th frame */
 mov (0x61facd64),d0
 and -16385,d0
 mov d0,(0x61facd64)
2:
 jmp h_out
1:
 cmp 5,d1
 bcc 1f
 rets
1:
 movm [d2,d3,a2,a3],(sp)
 add -4,sp
 mov d0,a2                            /* a2 = B */
 mov (24,a0),a1                       /* ctx */
 cmp 0,a1
 beq h_out
 movhu (236,a1),d0
 cmp 0,d0
 beq h_out
 mov (15668,a2),d0                    /* the job this blob grouped */
 mov a1,d1
 cmp d1,d0
 bne h_out
 mov (136,a1),d1                      /* its file buffer (frame 0's ORF, quality RAW only) */
 mov d1,(15740,a2)
h_out:
 add 4,sp
 movm (sp),[d2,d3,a2,a3]
 rets

h_fop:                                /* FILECLBK's dispatcher: d0 = B, a0 = its sp ((12,sp) the request's code,
                                         (16,sp) its parameters). While a job is grouped or its file buffer kept
                                         and B+16000 has no path: the parameters of a "new file" request (code
                                         0x32) are kept (B+15960) until the next request, when their +24 is the
                                         new file's node (in the DCF layer's drive state, with a directory at
                                         +8): its path (ep7_npath) to B+16064 and, with "DCIM" from its 4th
                                         character and "ORF" at its end, on to B+16000. With a path there, the request 0x33 that ends a
                                         file's saving sets B+15964 */
 movm [d2,d3],(sp)
 mov d0,a1
 mov (12,a0),d2
 mov (16,a0),d3
 mov (15740,a1),d1
 cmp 0,d1
 bne 1f
 mov (15668,a1),d1
 cmp 2,d1
 bcc 1f
 jmp 9f
1:
 mov a1,a0
 add 16000,a0
 movbu (a0),d0
 cmp 0,d0
 beq 2f
 cmp 51,d2
 beq 8f
 jmp 9f
8:
 mov 1,d0
 mov d0,(15964,a1)
 jmp 9f
2:
 mov (15960,a1),a0
 clr d0
 cmp 50,d2
 bne 3f
 mov d3,d0
3:
 mov d0,(15960,a1)
 cmp 0,a0
 bne 3f
 jmp 9f
3:
 mov (24,a0),a0                       /* the node */
 mov a0,d0
 add 1569165192,d0                    /* - 0xa2787078, the drive states */
 cmp 4096,d0
 bcs 3f
 jmp 9f
3:
 mov (8,a0),d0
 cmp 1610612736,d0
 bcc 3f
 jmp 9f
3:
 mov a1,d3                            /* d3 = B */
 add 16064,a1
 call ep7_npath,[d2,d3,a2,a3],72
 mov d3,a1
 add 16064,a1
 movbu (3,a1),d0
 cmp 68,d0
 bne 9f
 movbu (4,a1),d0
 cmp 67,d0
 bne 9f
 movbu (5,a1),d0
 cmp 73,d0
 bne 9f
 movbu (6,a1),d0
 cmp 77,d0
 bne 9f
 mov 62,d1
4:
 movbu (a1),d0
 cmp 0,d0
 beq 5f
 inc a1
 add -1,d1
 bne 4b
 bra 9f
5:
 movbu (-1,a1),d0
 cmp 70,d0
 bne 9f
 movbu (-2,a1),d0
 cmp 82,d0
 bne 9f
 movbu (-3,a1),d0
 cmp 79,d0
 bne 9f
 mov d3,a0
 mov a0,a1
 add 16064,a1
 add 16000,a0
 mov 63,d1
6:
 movbu (d1,a1),d0
 movbu d0,(d1,a0)
 add -1,d1
 bge 6b
9:
 movm (sp),[d2,d3]
 rets

h_job:                                /* the job set-up: d0 = B, a2 = ctx, a3 = cap */
 movm [d2,d3,a2,a3],(sp)
 add -4,sp
 mov d0,a1
 mov (15668,a1),d0
 cmp 0,d0
 beq 1f
 cmp 1,d0
 beq 1f
 mov d0,a0                            /* a ctx still grouped: its end as at hr_r (RAW only: hr_r is not reached) */
 call rst,[],0
 movbu (280,a2),d0                    /* this job's Kind: the frames' jobs' */
 mov d0,(15768,a1)
 mov a1,a3
 bra r_orf
1:
 call grp,[],0
 bra r_out

h_rec:                                /* the record set-up: d0 = B, a0 = its sp */
 movm [d2,d3,a2,a3],(sp)
 add -4,sp
 mov d0,a1
 mov (16,a0),a2                       /* ctx */
 mov (15668,a1),d0
 mov a2,d1
 cmp d1,d0
 bne r_out
 mov a2,a0
 call rst,[],0
 movbu (280,a2),d0
 mov d0,(15768,a1)
 mov a1,a3                            /* a3 = B */
r_orf:
 call orf,[d2,d3,a2,a3],28
r_out:
 add 4,sp
 movm (sp),[d2,d3,a2,a3]
 rets

orf:                                  /* call orf,[d2,d3,a2,a3],28 (a3 = B): the 80 MP ORF from the 8 frames and
                                         frame 0's ORF in its file buffer (B+15740, starting 'IIRO'): the raw
                                         strip's offset from IFD0 tag 273; a pool-3 buffer for `mrg` and, behind
                                         `mrg`'s part, the ORF up to its raw strip; the wait for the frames' jobs;
                                         their cancel words; the merge; the output compressed (0x60bb33f8 /
                                         0x60bb34df, description at B+15800) from 0xc8000000 to 0xb1efa000;
                                         IFD0's 256 / 257 / 278 / 279 set to 10400 / 7792 / 7792 / the compressed
                                         length (description +8 after the wait); the header and that many bytes
                                         from the compressor's destination written to the next free file name;
                                         the buffer given back */
 mov (15740,a3),a2
 cmp 0,a2
 beq o_fail
 mov (a2),d0
 cmp 1330792777,d0
 bne o_fail
 movhu (8,a2),d2                      /* IFD0 (at +8): the raw strip's offset */
 mov a2,a1
 add 10,a1
 clr d3
1:
 movhu (a1),d0
 cmp 273,d0
 bne 2f
 movhu (8,a1),d3                      /* the entries are 2 B off a word: halfword accesses */
 movhu (10,a1),d0
 asl 16,d0
 or d0,d3
2:
 add 12,a1
 add -1,d2
 bne 1b
 cmp 0,d3
 beq o_out
 mov d3,(15744,a3)
 cmp 2060288,d3
 bhi o_fail
 mov 5292032,d0                       /* from pool 3: 3 x 64 rows of 16640 B for `mrg`, then 2 MB for the header */
                                      /* (its last 36 KB the CPUs' strip buffers) */
 mov 1,d1
 mov d1,(4,sp)
 mov 910,d1
 mov d1,(8,sp)
 clr d1
 mov 3,a1
 mov 1616108316,a0                    /* 0x6053db1c */
 call ep7_palloc,[d2,d3,a2,a3],52
 cmp 0,d0
 beq o_fail
 mov d0,(15756,a3)
 mov d0,a0                            /* frame 0's ORF up to its raw strip, before this task sleeps: the file */
 add 3194880,a0                       /* buffer is given back when the stock pass's correction is through */
 mov (15740,a3),a1
 mov (15744,a3),d3
 add 3,d3
 lsr 2,d3
3:
 mov (a1),d0
 mov d0,(a0)
 inc4 a0
 inc4 a1
 add -1,d3
 bne 3b
 mov 100,d2                           /* until the jobs of the frames from 2 on (`nfr` - 2) lie in REC_IMAGE's mailbox (each */
1:                                    /* frame is corrected in place before its job is queued), at most 100 */
 movhu (0x60040d70),d0                /* x 50 ticks */
 exth d0
 mov a3,a0
 add 15872,a0
 call ep7_mbxref,[d2,d3,a2,a3],24
 mov (15876,a3),d0
 call nfr,[],4
 add -2,d1
 cmp d1,d0
 bcc 2f
 mov 50,d0
 call ep7_dly,[d2,a2,a3],16
 add -1,d2
 bne 1b
2:
 mov (15768,a3),d0                    /* the jobs of the frames from 1 on cancelled as the stock cancel does: word 0 of */
 cmp 3,d0                             /* the frame ID's record, 8 B an ID from 1, 216 B a Kind from 0xa26a0a0c; */
 bcc 4f                               /* the record task's receive and send test it and set Status 0x1f01 */
 mov d0,d1
 asl 7,d0
 mov d1,d2
 asl 6,d2
 add d2,d0
 mov d1,d2
 asl 4,d2
 add d2,d0
 asl 3,d1
 add d1,d0
 add -1570109436,d0                   /* the record of ID 0 */
 mov a3,a1
 add 15640,a1                         /* the frame IDs of frames 1.. */
 call nfr,[],4
 mov d1,d2
 add -1,d2
3:
 mov (a1),d1
 cmp 0,d1
 beq 5f
 cmp 27,d1
 bhi 5f
 asl 3,d1
 add d0,d1
 mov d1,a0
 mov 1,d1
 mov d1,(a0)
5:
 inc4 a1
 add -1,d2
 bne 3b
4:
 mov 8,d0
 call bsy,[d2,d3,a2,a3],20
 call hsp,[d2,d3,a2,a3],20
 call ndm,[],4
 cmp 0,d0
 beq o_flk
 clr d0
 mov d0,(14924,a3)                   /* ND: no gain between the frames */
 bra o_mrg
o_flk:
 call flk,[d2,d3,a2,a3],20
o_mrg:
 mov (15756,a3),a0
 call mrg,[d2,d3,a2,a3],88
 cmp 0,d0
 beq 1f
 jmp o_free
1:
 mov 100,d0                           /* the last rows' copy */
 call ep7_dly,[d2,a2,a3],16
 mov a3,a2                            /* the description: source, destination, size, width, height, bits */
 add 15800,a2
 mov -939524096,d0                    /* 0xc8000000 */
 mov d0,(a2)
 mov -1309696000,d0                   /* 0xb1efa000 */
 mov d0,(4,a2)
 call rwb,[],4                        /* the source's bytes, width and rows */
 call hgt,[],4
 mulu d1,d0
 mov d0,(8,a2)
 call wdt,[],4
 movhu d1,(12,a2)
 call hgt,[],4
 movhu d1,(14,a2)
 call n14,[],4                        /* the input's bits: 12, or 14 with a 14-bit ND mode */
 add d0,d0
 add 12,d0
 movhu d0,(16,a2)
 mov a2,a0
 call ep7_rcomp,[d2,d3,a2],16
 mov 10000,d0                         /* the compressor's end, for at most 10000 ticks */
 mov a2,a0
 call ep7_rwto,[d2,a2],20
 mov (8,a2),d1                        /* the compressed length (the completion handler's register 0x140) */
 mov d1,(15748,a3)
 mov (15756,a3),a2                   /* IFD0 of the copied header */
 add 3194880,a2
 movhu (8,a2),d2
 mov a2,a1
 add 10,a1
4:
 movhu (a1),d0
 call wdt,[],4
 cmp 256,d0
 beq 5f
 call hgt,[],4
 cmp 257,d0
 beq 5f
 cmp 278,d0
 beq 5f
 mov (15748,a3),d1
 cmp 279,d0
 bne 6f
5:
 movhu d1,(8,a1)
 movhu (2,a1),d0
 cmp 3,d0
 beq 6f
 lsr 16,d1
 movhu d1,(10,a1)
6:
 add 12,a1
 add -1,d2
 bne 4b
 call n14,[],4                        /* 14-bit ND: the maker note's ValidBits (tag 0x611 at file offset 0x140a) */
 cmp 0,d0                             /* 12 -> 14 */
 beq o_vb
 mov (15756,a3),a0
 add 3194880,a0
 add 5130,a0
 movhu (a0),d0
 cmp 1553,d0
 bne o_vb
 movhu (8,a0),d0
 cmp 12,d0
 bne o_vb
 mov 14,d0
 movhu d0,(8,a0)
o_vb:
 mov 100,d2                           /* the stock file's path and its saving's end (h_fop): at most 100 waits of 50 */
1:
 mov a3,a0
 add 16000,a0
 movbu (a0),d0
 cmp 0,d0
 beq 2f
 mov (15964,a3),d0
 cmp 0,d0
 bne 4f
2:
 mov 50,d0
 call ep7_dly,[d2,a2,a3],16
 add -1,d2
 bne 1b
 clr d1
 bra 3f
4:
 mov a0,(15992,a3)
 mov 300,d0                           /* the end request is seen when it arrives: time for it to be done */
 call ep7_dly,[d2,a2,a3],16
 mov a3,a0                            /* the output's name: the stock name with 'H' for its first character */
 add 16000,a0
5:
 movbu (a0),d0
 inc a0
 cmp 0,d0
 bne 5b
 call ndm,[],4                        /* the name's first character: H, with ND N */
 cmp 0,d0
 mov 72,d0
 beq o_nam
 mov 78,d0
o_nam:
 movbu d0,(-13,a0)
 mov 1,d1
3:
 cmp 0,d1
 beq 3f
 jmp o_open
3:
o_cnt:
 mov a3,a0
 add 1024 + f_path - blob,a0
 mov a0,(15992,a3)
 mov 2000,d2                          /* the next file number not on the card: the name's 6 digits count up */
8:
 mov a3,a0
 add 1024 + f_path - blob + 17,a0
9:
 movbu (a0),d0
 inc d0
 cmp 58,d0
 bne 7f
 mov 48,d0
 movbu d0,(a0)
 add -1,a0
 bra 9b
7:
 movbu d0,(a0)
 mov a3,a0
 add 1024 + f_path - blob,a0
 mov a3,a1
 add 1024 + f_modr - blob,a1
 call ep7_fopen,[],4
 cmp 0,a0
 beq 7f
 call ep7_fclose,[d2,a2,a3],16
 add -1,d2
 bne 8b
7:
o_open:
 mov (15992,a3),a0
 mov a3,a1
 add 1024 + f_mode - blob,a1
 call ep7_fopen,[],4
 cmp 0,a0
 bne 7f
 mov (15992,a3),a0
 mov a3,a1
 add 1024 + f_modw - blob,a1
 call ep7_fopen,[],4
7:
 mov a0,(15752,a3)
 mov (15752,a3),a1
 cmp 0,a1
 bne 7f
 mov a3,d0                            /* no handle: for the DCIM name the counted one, else no file */
 add 1024 + f_path - blob,d0
 mov (15992,a3),d1
 cmp d0,d1
 beq o_free
 jmp o_cnt
7:
 mov (15756,a3),a0
 add 3194880,a0
 mov (15744,a3),d0
 mov 1,d1
 call ep7_fwrite,[d2,d3,a2,a3],24
 mov -1309696000,a0                   /* 0xb1efa000: the compressor's destination */
 mov (15748,a3),d0
 mov 1,d1
 mov (15752,a3),a1
 call ep7_fwrite,[d2,d3,a2,a3],24
 mov (15752,a3),a0
 call ep7_fclose,[d2,a2,a3],16
o_free:
 mov (15756,a3),d0
 mov 1,d1
 mov d1,(4,sp)
 mov 911,d1
 mov d1,(8,sp)
 clr d1
 mov 3,a1
 mov 1616108316,a0
 call ep7_pfree,[d2,d3,a2,a3],32
o_fail:
o_out:
 clr d0
 call bsy,[d2,d3,a2,a3],20
 clr d0
 mov d0,(15740,a3)
 ret [d2,d3,a2,a3],28

.macro pair_e o                       /* d0 = the pixel pair of cell \o / 8, Y even: mean | site 1 << 12; the
                                         mean is 4095 when one of its four samples is clipped (4000 or more) */
 movhu (\o,a0),d0
 movhu (\o,a2),d1
 add d1,d0
 movhu (\o-8,a1),d1
 add d1,d0
 movhu (\o,a1),d1
 add d1,d0
 cmp 4000,d0
 bcs 1f
 cmp 4000,d1
 bcc 2f
 movhu (\o,a0),d1
 cmp 4000,d1
 bcc 2f
 movhu (\o,a2),d1
 cmp 4000,d1
 bcc 2f
 movhu (\o-8,a1),d1
 cmp 4000,d1
 bcs 1f
2:
 mov 16380,d0
1:
 add 2,d0
 lsr 2,d0
 movhu (\o+2,a1),d1
 asl 12,d1
 or d1,d0
.endm

.macro pair_o o                       /* d0 = the pixel pair of cell \o / 8, Y odd: site 2 | mean << 12; the mean
                                         as in pair_e */
 movhu (\o,a0),d0
 movhu (\o,a2),d1
 add d1,d0
 movhu (\o+6,a1),d1
 add d1,d0
 movhu (\o+14,a1),d1
 add d1,d0
 cmp 4000,d0
 bcs 1f
 cmp 4000,d1
 bcc 2f
 movhu (\o,a0),d1
 cmp 4000,d1
 bcc 2f
 movhu (\o,a2),d1
 cmp 4000,d1
 bcc 2f
 movhu (\o+6,a1),d1
 cmp 4000,d1
 bcs 1f
2:
 mov 16380,d0
1:
 add 2,d0
 lsr 2,d0
 asl 12,d0
 movhu (\o+4,a1),d1
 or d1,d0
.endm

.macro group pair                     /* 5 cells' pairs (24 bit each) as a group's 4 words to a3 */
 \pair 0
 mov d0,d2
 \pair 8
 mov d0,d1
 asl 24,d1
 or d2,d1
 mov d1,(a3)
 lsr 8,d0
 mov d0,d2
 \pair 16
 mov d0,d1
 asl 16,d1
 or d2,d1
 mov d1,(4,a3)
 lsr 16,d0
 mov d0,d2
 \pair 24
 asl 8,d0
 or d2,d0
 mov d0,(8,a3)
 \pair 32
 mov d0,(12,a3)
 add 40,a0
 add 40,a1
 add 40,a2
 add 16,a3
.endm

.macro pair_el o g m                  /* pair_e with the mean and the green each raised by its table's byte for
                                         the value >> 5: the tables at a3 + \m and a3 + \g (`tb1`). Uses d3 */
 movhu (\o,a0),d0
 movhu (\o,a2),d1
 add d1,d0
 movhu (\o-8,a1),d1
 add d1,d0
 movhu (\o,a1),d1
 add d1,d0
 cmp 4000,d0
 bcs 1f
 cmp 4000,d1
 bcc 2f
 movhu (\o,a0),d1
 cmp 4000,d1
 bcc 2f
 movhu (\o,a2),d1
 cmp 4000,d1
 bcc 2f
 movhu (\o-8,a1),d1
 cmp 4000,d1
 bcs 1f
2:
 mov 16380,d0
1:
 add 2,d0
 lsr 2,d0
 mov d0,d3
 lsr 5,d3
 add \m,d3
 movbu (d3,a3),d3
 add d3,d0
 movhu (\o+2,a1),d1
 mov d1,d3
 lsr 5,d3
 add \g,d3
 movbu (d3,a3),d3
 add d3,d1
 asl 12,d1
 or d1,d0
.endm

.macro pair_ol o g m                  /* pair_o raised as pair_el */
 movhu (\o,a0),d0
 movhu (\o,a2),d1
 add d1,d0
 movhu (\o+6,a1),d1
 add d1,d0
 movhu (\o+14,a1),d1
 add d1,d0
 cmp 4000,d0
 bcs 1f
 cmp 4000,d1
 bcc 2f
 movhu (\o,a0),d1
 cmp 4000,d1
 bcc 2f
 movhu (\o,a2),d1
 cmp 4000,d1
 bcc 2f
 movhu (\o+6,a1),d1
 cmp 4000,d1
 bcs 1f
2:
 mov 16380,d0
1:
 add 2,d0
 lsr 2,d0
 mov d0,d3
 lsr 5,d3
 add \m,d3
 movbu (d3,a3),d3
 add d3,d0
 asl 12,d0
 movhu (\o+4,a1),d1
 mov d1,d3
 lsr 5,d3
 add \g,d3
 movbu (d3,a3),d3
 add d3,d1
 or d1,d0
.endm

.macro groupl pair ga ma gb mb        /* as group with a3 the row's tables: the cells take the tables \ga / \ma
                                         and \gb / \mb in turn; the 4 words go by way of (76,sp) .. to the
                                         output position (72,sp), which moves on */
 \pair 0,\ga,\ma
 mov d0,d2
 \pair 8,\gb,\mb
 mov d0,d1
 asl 24,d1
 or d2,d1
 mov d1,(76,sp)
 lsr 8,d0
 mov d0,d2
 \pair 16,\ga,\ma
 mov d0,d1
 asl 16,d1
 or d2,d1
 mov d1,(80,sp)
 lsr 16,d0
 mov d0,d2
 \pair 24,\gb,\mb
 asl 8,d0
 or d2,d0
 mov d0,(84,sp)
 \pair 32,\ga,\ma
 mov a3,d2
 mov (72,sp),a3
 mov d0,(12,a3)
 mov (76,sp),d0
 mov d0,(a3)
 mov (80,sp),d0
 mov d0,(4,a3)
 mov (84,sp),d0
 mov d0,(8,a3)
 add 16,a3
 mov a3,(72,sp)
 mov d2,a3
 add 40,a0
 add 40,a1
 add 40,a2
.endm

tbl:                                  /* call tbl,[d2,d3,a2,a3],24: a0 = `gan`'s values (16 B a kind of cell), a1 =
                                         2048 B: the 16 tables of 128 B, per Y & 3: the green's for cells of
                                         even, of odd parity, the mean's for even, for odd */
 mov a0,a2
 mov a1,a3
 mov 8,d2
1:
 mov (a2),d0
 mov (4,a2),d1
 mov a3,a1
 call tb1,[d2,d3],12
 mov (8,a2),d0
 mov (12,a2),d1
 mov a3,a1
 add 256,a1
 call tb1,[d2,d3],12
 add 16,a2
 add 128,a3
 btst 1,d2
 beq 2f
 add 256,a3
2:
 add -1,d2
 bne 1b
 ret [d2,d3,a2,a3],24

tb1:                                  /* call tb1,[d2,d3],12: a1 = 128 B: byte b = what a value of 32 b .. 32 b +
                                         31 is raised by: (d0 + 32 b x d1) >> 15 (d0 for the first bin's
                                         middle, with the rounding; d1 a sample's step), 0 at least and at
                                         most 255 and what keeps the value's bin under 4096 (4064 - 32 b) */
 mov d1,d2
 asl 5,d2
 mov d0,d3
 mov 4064,a0
1:
 mov d3,d0
 asr 15,d0
 bge 2f
 clr d0
2:
 mov a0,d1
 cmp d1,d0
 bls 3f
 mov d1,d0
3:
 cmp 255,d0
 bls 4f
 mov 255,d0
4:
 movbu d0,(a1)
 inc a1
 add d2,d3
 add -32,a0
 cmp -32,a0
 bne 1b
 ret [d2,d3],12

flk:                                  /* call flk,[d2,d3,a2,a3],20 (a3 = B): the frames' brightness measured
                                         (`msr`: q_tab's frames 0..2 CPU 1, 3..5 CPU 2, 6..7 this CPU; without
                                         CPU 2 0..4 and 5..7), then `gan` */
 mov 3,d0
 mov d0,(14816,a3)
 mov d0,(14896,a3)
 clr d0
 mov d0,(14800,a3)
 mov 8,d0
 mov d0,(14884,a3)
 mov 5,d1
 mov (14920,a3),d0
 cmp 0,d0
 bne 1f
 mov 3,d1
 mov d1,(14856,a3)
 mov d1,(14840,a3)
 mov 6,d1
 mov d1,(14844,a3)
 mov d1,(14880,a3)
 mov 3,d1
 bra 2f
1:
 mov d1,(14880,a3)
2:
 mov d1,(14804,a3)
 call run,[d2,d3,a2,a3],20
 cmp 0,d0
 bne 3f
 call gan,[d2,d3,a2,a3],32
 ret [d2,d3,a2,a3],20
3:
 clr d0
 mov d0,(14924,a3)
 ret [d2,d3,a2,a3],20

msr:                                  /* call msr,[d2,d3,a2,a3],48 (a0 = a packet, a3 = B): for q_tab's frames
                                         from the packet's +0 to before its +4 the sum and the number of the
                                         samples under 3600 in rows 8, 9, 24, 25 ... 3880, 3881, 6 runs of 22
                                         groups a row (88 groups apart), unpacked to the packet's first strip
                                         buffer; to B+15056 + 8 x frame.
                                         (4,sp) the frame, (8) the row, (12) the runs left, (16) the sum, (20)
                                         the number, (24) the frame after the last, (28) the run's address */
 mov (4,a0),d0
 mov d0,(24,sp)
 mov (12,a0),a2
 mov (a0),d0
 mov d0,(4,sp)
ms_f:
 clr d0
 mov d0,(16,sp)
 mov d0,(20,sp)
 mov 8,d0
 mov d0,(8,sp)
ms_r:
 mov (4,sp),d0
 asl 3,d0
 mov q_tab,a0
 add d0,a0
 mov (a0),d1
 add -1073741824,d1
 mov (8,sp),d0                        /* 8320 B a frame row */
 mov d0,d3
 asl 13,d0
 asl 7,d3
 add d3,d0
 add d1,d0
 mov d0,(28,sp)
 mov 6,d0
 mov d0,(12,sp)
ms_c:
 mov (28,sp),a0
 mov a2,a1
 call unp,[d2,d3],12
 mov (28,sp),d0
 add 1408,d0
 mov d0,(28,sp)
 mov a2,a0
 mov 110,d2
 mov (16,sp),d3
 mov (20,sp),a1
1:
 movhu (a0),d0
 cmp 3600,d0
 bcc 2f
 add d0,d3
 inc a1
2:
 movhu (10,a0),d0
 cmp 3600,d0
 bcc 3f
 add d0,d3
 inc a1
3:
 add 16,a0
 add -1,d2
 bne 1b
 mov d3,(16,sp)
 mov a1,(20,sp)
 mov (12,sp),d0
 add -1,d0
 mov d0,(12,sp)
 bne ms_c
 mov (8,sp),d0
 inc d0
 btst 1,d0
 bne 4f
 add 14,d0
4:
 mov d0,(8,sp)
 cmp 3882,d0
 bcc 5f
 jmp ms_r
5:
 mov (4,sp),d0
 asl 3,d0
 mov a3,a0
 add d0,a0
 mov (16,sp),d1
 mov d1,(15056,a0)
 mov (20,sp),d1
 mov d1,(15060,a0)
 mov (4,sp),d0
 inc d0
 mov d0,(4,sp)
 mov (24,sp),d1
 cmp d1,d0
 beq 6f
 jmp ms_f
6:
 ret [d2,d3,a2,a3],48

gan:                                  /* call gan,[d2,d3,a2,a3],32 (a3 = B): from `msr`'s sums a gain a frame and
                                         what its samples are raised by. A frame's level = 256 x (its mean less
                                         black, 254); its gain = 32768 x the highest level / its level,
                                         at B+15120 + 4 x frame. With the highest gain from
                                         32801 (0.1 %) to 49152 (1.5) B+14924 = 1; a frame's rise is then a
                                         line through black: its value x 32768 for the first table bin's
                                         middle (sample 16; with the rounding) and its step a sample (the gain
                                         less 32768), at B+15280 + 8 x frame; and, for g_map's 8 kinds of cell
                                         (Y & 3, then the cell's parity), 16 B from B+14928: the green's
                                         frame's two values, then the mean of the red or blue mean's four
                                         frames'. Else, or with a level under 8 or a frame with under 256
                                         samples, B+14924 = 0: no scaling.
                                         (4,sp) a count, then the highest gain; (8) / (12) sums */
 clr d0
 mov d0,(14924,a3)
 clr d3
 clr d2
1:
 mov d2,d0
 asl 3,d0
 mov a3,a0
 add d0,a0
 mov (15060,a0),d1
 mov (15056,a0),d0
 mov d1,a1
 asl 8,d1
 sub d1,d0
 mov a1,d1
 add d1,d0
 add d1,d0
 lsr 8,d1
 cmp 0,d1
 bne 2f
 jmp g_out
2:
 mov d1,(4,sp)
 clr d1
 mov d1,mdr
 mov (4,sp),d1
 divu d1,d0
 cmp 2048,d0
 bcc 2f
 jmp g_out
2:
 cmp 1048576,d0
 bls 2f
 jmp g_out
2:
 mov d2,d1
 asl2 d1
 mov a3,a0
 add d1,a0
 mov d0,(15120,a0)
 cmp d3,d0
 bls 2f
 mov d0,d3
2:
 inc d2
 cmp 8,d2
 bne 1b
 clr d2
 mov d2,(4,sp)
3:
 mov d3,d0
 lsr 17,d0
 mov d0,mdr
 mov d3,d0
 asl 15,d0
 mov d2,d1
 asl2 d1
 mov a3,a2
 add d1,a2
 mov (15120,a2),d1
 divu d1,d0
 mov d0,(15120,a2)
 mov (4,sp),d1
 cmp d1,d0
 bls 4f
 mov d0,(4,sp)
4:
 inc d2
 cmp 8,d2
 bne 3b
 mov (4,sp),d0
 cmp 32801,d0
 bcs g_out
 cmp 49152,d0
 bhi g_out
 clr d2
6:
 mov d2,d0
 asl2 d0
 mov a3,a0
 add d0,a0
 mov (15120,a0),d3
 add -32768,d3
 mov d3,d1                            /* 238 x the step: the first bin's middle is 238 under black */
 asl 8,d1
 mov d3,d0
 asl 4,d0
 sub d0,d1
 mov d3,d0
 add d0,d0
 sub d0,d1
 mov 16384,d0
 sub d1,d0
 mov d2,d1
 asl 3,d1
 mov a3,a0
 add d1,a0
 mov d0,(15280,a0)
 mov d3,(15284,a0)
 inc d2
 cmp 8,d2
 bne 6b
 mov g_map,a2
 mov a3,a1
 add 14928,a1
 mov 8,d3
5:
 movbu (a2),d0
 inc a2
 call gfr,[],4
 mov (a0),d0
 mov d0,(a1)
 mov (4,a0),d0
 mov d0,(4,a1)
 clr d0
 mov d0,(8,sp)
 mov d0,(12,sp)
 mov 4,d2
6:
 movbu (a2),d0
 inc a2
 call gfr,[],4
 mov (a0),d0
 mov (8,sp),d1
 add d1,d0
 mov d0,(8,sp)
 mov (4,a0),d0
 mov (12,sp),d1
 add d1,d0
 mov d0,(12,sp)
 add -1,d2
 bne 6b
 mov (8,sp),d0
 asr 2,d0
 mov d0,(8,a1)
 mov (12,sp),d0
 asr 2,d0
 mov d0,(12,a1)
 add 16,a1
 add -1,d3
 bne 5b
 mov 1,d0
 mov d0,(14924,a3)
g_out:
 ret [d2,d3,a2,a3],32

gfr:                                  /* call gfr,[],4 (a3 = B): a0 = the two values of frame d0; uses d0 */
 asl 3,d0
 mov a3,a0
 add d0,a0
 add 15280,a0
 ret [],4

hsp:                                  /* call hsp,[d2,d3,a2,a3],20 (a3 = B): the CPUs' strip buffers (the pool-3
                                         buffer's last 36 KB, 12 KB a CPU, through the cached alias); CPU 2 asked for the job that only loads: B+14920 = 0
                                         when its mark comes within 200 ms, and it is used; then the hot-pixel
                                         pass with frame 0's rows shared out (CPU 1 2..1401, CPU 2 1402..2801,
                                         this CPU 2802..3901; without CPU 2 2..2101 and 2102..3901), each CPU
                                         with a list of its own (328 B apart from B+13760). d0 = the pixels
                                         replaced */
 mov (15756,a3),d0
 add -1068486656,d0
 mov d0,(14812,a3)
 add 12288,d0
 mov d0,(14852,a3)
 add 12288,d0
 mov d0,(14892,a3)
 mov 2,d0
 mov d0,(14856,a3)
 mov a3,a0
 add 14840,a0
 call snd,[d2,d3,a2,a3],20
 mov a3,a0
 add 14840,a0
 mov 200,d0
 call wt,[d2,d3,a2,a3],20
 mov d0,(14920,a3)
 mov 1,d1
 mov d1,(14816,a3)
 mov d1,(14896,a3)
 clr d1
 mov d1,(14088,a3)
 mov a3,a0
 mov a0,(14808,a3)
 add 328,a0
 mov a0,(14848,a3)
 add 328,a0
 mov a0,(14888,a3)
 mov 2,d1
 mov d1,(14800,a3)
 mov 3902,d1
 mov d1,(14884,a3)
 mov 2102,d1
 mov d1,d2
 cmp 0,d0
 bne 1f
 mov 1,d1
 mov d1,(14856,a3)
 mov 1402,d1
 mov 2802,d2
 mov d1,(14840,a3)
 mov d2,(14844,a3)
1:
 mov d1,(14804,a3)
 mov d2,(14880,a3)
 call run,[d2,d3,a2,a3],20
 ret [d2,d3,a2,a3],20

run:                                  /* call run,[d2,d3,a2,a3],20 (a3 = B): `rns`, then `rnw` (d0 its) */
 call rns,[d2,d3,a2,a3],20
 call rnw,[d2,d3,a2,a3],20
 ret [d2,d3,a2,a3],20

rns:                                  /* call rns,[d2,d3,a2,a3],20 (a3 = B): the packets of CPU 1 and, when it is
                                         used, CPU 2 sent */
 mov a3,a0
 add 14800,a0
 mov 1,d0
 call snd,[d2,d3,a2,a3],20
 mov (14920,a3),d0
 cmp 0,d0
 bne 1f
 mov a3,a0
 add 14840,a0
 mov 2,d0
 call snd,[d2,d3,a2,a3],20
1:
 ret [d2,d3,a2,a3],20

rnw:                                  /* call rnw,[d2,d3,a2,a3],20 (a3 = B): this CPU's packet sent (its job runs
                                         inside `snd`), then the other CPUs' marks waited for, 4 s each at
                                         most; d0 = 0, or 1 when one did not come */
 mov a3,a0
 add 14880,a0
 clr d0
 call snd,[d2,d3,a2,a3],20
 mov a3,a0
 add 14800,a0
 mov 4000,d0
 call wt,[d2,d3,a2,a3],20
 cmp 0,d0
 bne 2f
 mov (14920,a3),d0
 cmp 0,d0
 bne 1f
 mov a3,a0
 add 14840,a0
 mov 4000,d0
 call wt,[d2,d3,a2,a3],20
 ret [d2,d3,a2,a3],20
1:
 clr d0
2:
 ret [d2,d3,a2,a3],20

pgr:                                  /* call pgr,[d2,d3,a2,a3],20: the progress bar for d0 of the 7792 rows, with
                                         ND twice d0 of the 3904:
                                         d0 / 32 + d0 / 64 + d0 / 256 + d0 / 1024 pixels */
 mov d0,d1
 call ndm,[],4
 cmp 0,d0
 beq p_hr
 add d1,d1
p_hr:
 mov d1,d0
 lsr 5,d0
 lsr 6,d1
 add d1,d0
 lsr 2,d1
 add d1,d0
 lsr 2,d1
 add d1,d0
 call bar,[d2,d3,a2,a3],24
 ret [d2,d3,a2,a3],20

snd:                                  /* call snd,[d2,d3,a2,a3],20 (a3 = B): the packet a0 with its mark cleared
                                         to CPU d0 for `wch` (the stock task-level call request, which calls
                                         `wch` at once when d0 is this CPU) */
 mov a0,a1
 clr d1
 mov d1,(20,a1)
 mov a3,(32,a1)
 mov wch,a0
 call ep7_creq,[d2,d3,a2,a3],56
 ret [d2,d3,a2,a3],20

wt:                                   /* call wt,[d2,d3,a2,a3],20: the mark of the packet a0 waited for, 1 ms at a
                                         time, d0 times at most; d0 = 0, or 1 when
                                         it did not come */
 mov a0,a2
 mov d0,d2
1:
 mov (20,a2),d0
 cmp 0,d0
 bne 2f
 mov 1,d0
 call ep7_dly,[d2,a2,a3],16
 add -1,d2
 bne 1b
 mov 1,d0
 ret [d2,d3,a2,a3],20
2:
 clr d0
 ret [d2,d3,a2,a3],20

wch:                                  /* entered by `calls` in a task of the packet's CPU, a0 = the packet (40 B,
                                         uncached: +0 first Y, +4 rows, +8 target, +12 strip buffers, +16 job,
                                         +20 mark, +24 first strip, +28 the strip after the last, +32 B).
                                         Job 0 `mch`, 1 `hot` (+0 first row, +4 the row after the
                                         last, +8 the list's address less 13760), 3 `msr` (+0 first frame, +4 the frame
                                         after the last), else 16 KB of frame 0
                                         loaded (the strip buffers' lines leave this CPU's cache); then mark =
                                         1. Keeps d2, d3, a2, a3. It calls no firmware; the strip buffers are
                                         each one CPU's alone */
 movm [d2,d3,a2,a3],(sp)
 add -4,sp
 mov a0,a2
 mov (32,a2),a3
 mov (16,a2),d0
 cmp 0,d0
 bne 1f
 call mch,[d2,d3,a2,a3],124
 bra 3f
1:
 cmp 1,d0
 bne 1f
 mov (8,a2),a3
 mov a2,a0
 call hot,[d2,d3,a2,a3],48
 bra 3f
1:
 cmp 3,d0
 bne 2f
 mov a2,a0
 call msr,[d2,d3,a2,a3],48
 bra 3f
2:
 mov 1879048192,a0
 mov 4096,d0
4:
 mov (a0),d1
 inc4 a0
 add -1,d0
 bne 4b
3:
 mov 1,d0
 mov d0,(20,a2)
 add 4,sp
 movm (sp),[d2,d3,a2,a3]
 rets

mrg:                                  /* call mrg,[d2,d3,a2,a3],88 (a0 = the pool-3 buffer, a3 = B; d0 = 0, or 1
                                         when it gave up): the merge, 64 output rows at a time (the last time
                                         48), the strips shared out: CPU 1 strips 0..9, CPU 2 10..19, this CPU
                                         20..25; without CPU 2 (B+14920) CPU 1 0..14 and this CPU 15..25
                                         (`run`). The rows fill
                                         one of the buffer's three parts, which is then queued for the DMA
                                         copy to bus 0xc8000000 on (rows of 16640 B) and written again two
                                         passes later; the progress bar and the notice in between. The packets:
                                         B+14800 CPU 1's, B+14840 CPU 2's, B+14880 this CPU's.
                                         (4,sp) the rows' first Y, (32) the buffer part in use, (36) the
                                         buffer, (40) the bus destination, (44) the rows this time, (56) B,
                                         (64) the DMA copy's refusals */
 mov a0,(32,sp)
 mov a0,(36,sp)
 mov -939524096,d0                    /* 0xc8000000 */
 mov d0,(40,sp)
 mov a3,(56,sp)
 clr d0
 mov d0,(64,sp)
 mov d0,(4,sp)
 mov d0,(14824,a3)
 mov d0,(14816,a3)
 mov d0,(14896,a3)
 mov 26,d1
 mov d1,(14908,a3)
 mov 15,d1
 mov (14920,a3),d0
 cmp 0,d0
 bne 1f
 mov d0,(14856,a3)                    /* CPU 2's job is `mch` only when it is used */
 mov 10,d1
 mov 20,d0
 mov d1,(14864,a3)
 mov d0,(14868,a3)
 mov d0,(14904,a3)
 bra 2f
1:
 mov d1,(14904,a3)
2:
 mov d1,(14828,a3)
 call n14,[],4                        /* 14 bit: 29 strips; CPU 1 0..10, CPU 2 11..21, this CPU 22..28; without */
 cmp 0,d0                             /* CPU 2 CPU 1 0..15 and this CPU 16..28 */
 beq m_chunk
 mov 29,d0
 mov d0,(14908,a3)
 mov (14920,a3),d0
 cmp 0,d0
 bne 3f
 mov 11,d0
 mov d0,(14828,a3)
 mov d0,(14864,a3)
 mov 22,d0
 mov d0,(14868,a3)
 mov d0,(14904,a3)
 bra m_chunk
3:
 mov 16,d0
 mov d0,(14828,a3)
 mov d0,(14904,a3)
m_chunk:
 mov (4,sp),d0
 call hgt,[],4
 sub d0,d1
 cmp 64,d1
 bls 1f
 mov 64,d1
1:
 mov d1,(44,sp)
 mov (56,sp),a3                       /* the packets: first Y, rows, the part */
 mov d0,(14800,a3)
 mov d0,(14840,a3)
 mov d0,(14880,a3)
 mov d1,(14804,a3)
 mov d1,(14844,a3)
 mov d1,(14884,a3)
 mov (32,sp),d0
 mov d0,(14808,a3)
 mov d0,(14848,a3)
 mov d0,(14888,a3)
 call rns,[d2,d3,a2,a3],20
 mov (4,sp),d0                        /* while the other CPUs work: before every second pass the bar and the */
 cmp 0,d0                             /* notice in one draw batch (the stock display paints over them at times) */
 beq 2f
 btst 64,d0
 bne 2f
 call bop,[],4
 mov (4,sp),d0
 call pgr,[d2,d3,a2,a3],20
 mov t_l3,a0
 mov 222,d0
 mov t_l1,a1
 mov 312,d1
 call bst,[d2,d3,a2,a3],28
 call bcl,[],4
2:
 mov (56,sp),a3
 call rnw,[d2,d3,a2,a3],20
 cmp 0,d0
 beq m_dma
 mov 1,d0
 ret [d2,d3,a2,a3],88

ndm:                                  /* call ndm,[],4: d0 = 1 with the menu's mode ND (setting 1077's bank byte,
                                         0x6250f941, its low 2 bits 1, 2, 3 = 2, 4, 8 frames; bit 2 a 14-bit
                                         output; 0 with bit 3: High Res with `mot`), else 0 */
 movbu (0x6250f941),d0
 and 3,d0
 cmp 0,d0
 beq 1f
 mov 1,d0
1:
 ret [],4

nfr:                                  /* call nfr,[],4: d1 = the burst's frames: 8, or with the mode's low 2 bits 1 / 2
                                         (ND2 / ND4) 2 / 4 */
 movbu (0x6250f941),d1
 and 3,d1
 cmp 1,d1
 beq 1f
 cmp 2,d1
 beq 2f
 mov 8,d1
 ret [],4
1:
 mov 2,d1
 ret [],4
2:
 mov 4,d1
 ret [],4

fend:                                 /* call fend,[],4: d0 = the end of the burst's frames, 0xb0000000 + 0x1efa000 x
                                         `nfr` */
 movbu (0x6250f941),d0
 and 3,d0
 cmp 1,d0
 beq 1f
 cmp 2,d0
 beq 2f
 mov -1082327040,d0
 ret [],4
1:
 mov -1277214720,d0
 ret [],4
2:
 mov -1212252160,d0
 ret [],4

hgt:                                  /* call hgt,[],4: d1 = the output's rows, 7792 or with ND a frame's 3904 */
 movbu (0x6250f941),d1
 and 3,d1
 cmp 0,d1
 bne 1f
 mov 7792,d1
 ret [],4
1:
 mov 3904,d1
 ret [],4

wdt:                                  /* call wdt,[],4: d1 = the output's width: 10400, with ND a frame's 5200, with
                                         14-bit ND 5220 (580 groups of 9) */
 movbu (0x6250f941),d1
 btst 3,d1
 bne 1f
 mov 10400,d1
 ret [],4
1:
 btst 4,d1
 bne 2f
 mov 5200,d1
 ret [],4
2:
 mov 5220,d1
 ret [],4

rwb:                                  /* call rwb,[],4: d0 = the bytes of an output row: 16640, with ND 8320, with
                                         14-bit ND 9280 */
 movbu (0x6250f941),d0
 btst 3,d0
 bne 1f
 mov 16640,d0
 ret [],4
1:
 btst 4,d0
 bne 2f
 mov 8320,d0
 ret [],4
2:
 mov 9280,d0
 ret [],4

n14:                                  /* call n14,[],4: d0 = 1 with a 14-bit ND mode (bit 2 of setting 1077's bank
                                         byte 0x6250f941), else 0 */
 movbu (0x6250f941),d0
 lsr 2,d0
 and 1,d0
 ret [],4

nch:                                  /* `mch` for the mode ND, in its frame: a0 = a packet (first Y, rows, target, a
                                         buffer of this CPU, first strip, the strip after the last): those strips
                                         of those rows into the target, each the samples of the burst's 2, 4 or 8
                                         frames (1 << the mode's low 2 bits) added (`nad`, u16 sums in the
                                         buffer) and the sums of 2 or 4 made eighths (x 4, x 2). 12 bit: strips
                                         of 20 groups (320 B, 200 pixels) of a row, the rounded eighths packed
                                         (`npk`, 320 B). 14 bit: strips of 18 groups (288 B, 180 pixels), the
                                         sums' halves packed (`npf`, 320 B); in strip 28 the pixels past 5199
                                         repeat the pixel two to their left. The frames are read through the
                                         cached alias.
                                         (4,sp) the rows' first Y, (8) the strip, (12) Y, (16) the frame's
                                         groups, (20) frames left, (24) 1 with 14 bit, (28) the output position,
                                         (32) the target, (44) the rows, (36) the frames, (40) the sums' shift,
                                         (48) rows left, (52) the strip's offset in a row, (56) the sums, (60)
                                         the source's bytes a strip, (64) the strip after the last */
 mov (a0),d0
 mov d0,(4,sp)
 mov (4,a0),d0
 mov d0,(44,sp)
 mov (8,a0),d0
 mov d0,(32,sp)
 mov (12,a0),d0
 mov d0,(56,sp)
 mov (28,a0),d0
 mov d0,(64,sp)
 mov (24,a0),d0
 mov d0,(8,sp)
 movbu (0x6250f941),d0
 and 3,d0
 mov 1,d1
 asl d0,d1
 mov d1,(36,sp)
 mov 3,d1
 sub d0,d1
 mov d1,(40,sp)
 call n14,[],4                        /* 14 bit: strips of 18 groups (288 B, 180 pixels), else 20 (320 B) */
 mov d0,(24,sp)
 mov 320,d1
 cmp 0,d0
 beq n_strip
 mov 288,d1
n_strip:
 mov d1,(60,sp)
 mov (8,sp),d0                        /* the output's strip: 320 B a strip */
 mov d0,d1
 asl 8,d0
 asl 6,d1
 add d1,d0
 mov (32,sp),d1
 add d0,d1
 mov d1,(28,sp)
 mov (24,sp),d1                       /* the source's strip: 320 or 288 B a strip */
 cmp 0,d1
 beq 1f
 mov (8,sp),d1
 asl 5,d1
 sub d1,d0
1:
 mov d0,(52,sp)
 mov (4,sp),d0
 mov d0,(12,sp)
 mov (44,sp),d0
 mov d0,(48,sp)
n_row:
 mov (56,sp),a0                       /* the sums cleared: 100 words, or 90 with 14 bit */
 mov 100,d0
 mov (24,sp),d1
 cmp 0,d1
 beq 1f
 mov 90,d0
1:
 clr d1
1:
 mov d1,(a0)
 inc4 a0
 add -1,d0
 bne 1b
 mov (12,sp),d0                       /* frame 0's groups: 0x70000000 + 8320 Y + the strip's offset */
 mov d0,d1
 asl 13,d0
 asl 7,d1
 add d1,d0
 mov (52,sp),d1
 add d1,d0
 add 1879048192,d0
 mov d0,(16,sp)
 mov (36,sp),d0
 mov d0,(20,sp)
n_frm:
 mov (16,sp),a0
 mov (56,sp),a1
 mov (60,sp),d0
 call nad,[d2,d3,a2,a3],20
 mov (16,sp),d0
 add 32481280,d0                      /* 0x1efa000: the next frame */
 mov d0,(16,sp)
 mov (20,sp),d0
 add -1,d0
 mov d0,(20,sp)
 bne n_frm
 mov (40,sp),d1                       /* the sums of 2 or 4 frames to eighths: x 4 or x 2, two u16 a word */
 cmp 0,d1
 beq 1f
 mov (56,sp),a0
 mov 100,d0
 mov (24,sp),d2
 cmp 0,d2
 beq 2f
 mov 90,d0
2:
 mov (a0),d2
 asl d1,d2
 mov d2,(a0)
 inc4 a0
 add -1,d0
 bne 2b
1:
 mov (24,sp),d0
 cmp 0,d0
 bne 1f
 mov (56,sp),a0
 mov (28,sp),a1
 call npk,[d2,d3,a2,a3],20
 bra 4f
1:
 mov (8,sp),d0                        /* 14 bit, strip 28: pixels 5200..5219 repeat the pixel two to their left */
 cmp 28,d0
 bne 1f
 mov (56,sp),a0
 add 320,a0
 mov 20,d0
3:
 movhu (-4,a0),d1
 movhu d1,(a0)
 add 2,a0
 add -1,d0
 bne 3b
1:
 mov (56,sp),a0
 mov (28,sp),a1
 call npf,[d2,d3,a2,a3],20
4:
 call rwb,[],4
 mov (28,sp),d1
 add d1,d0
 mov d0,(28,sp)
 mov (12,sp),d0
 inc d0
 mov d0,(12,sp)
 mov (48,sp),d0
 add -1,d0
 mov d0,(48,sp)
 beq 1f
 jmp n_row
1:
 mov (8,sp),d0
 inc d0
 mov d0,(8,sp)
 mov (64,sp),d1
 cmp d1,d0
 beq 1f
 mov (60,sp),d1
 jmp n_strip
1:
 ret [d2,d3,a2,a3],124

nad:                                  /* call nad,[d2,d3,a2,a3],20: the samples of d0 / 16 groups (10 pixels of 12
                                         bit in 4 words) from a0 added to u16 sums from a1 */
 mov a0,a2
 add d0,a2
1:
 mov (a0),d0
 mov d0,d1
 and 4095,d1
 movhu (a1),d3
 add d1,d3
 movhu d3,(a1)
 mov d0,d1
 lsr 12,d1
 and 4095,d1
 movhu (2,a1),d3
 add d1,d3
 movhu d3,(2,a1)
 lsr 24,d0
 mov (4,a0),d2
 mov d2,d1
 and 15,d1
 asl 8,d1
 or d1,d0
 movhu (4,a1),d3
 add d0,d3
 movhu d3,(4,a1)
 mov d2,d1
 lsr 4,d1
 and 4095,d1
 movhu (6,a1),d3
 add d1,d3
 movhu d3,(6,a1)
 mov d2,d1
 lsr 16,d1
 and 4095,d1
 movhu (8,a1),d3
 add d1,d3
 movhu d3,(8,a1)
 lsr 28,d2
 mov (8,a0),d0
 mov d0,d1
 extbu d1
 asl 4,d1
 or d1,d2
 movhu (10,a1),d3
 add d2,d3
 movhu d3,(10,a1)
 mov d0,d1
 lsr 8,d1
 and 4095,d1
 movhu (12,a1),d3
 add d1,d3
 movhu d3,(12,a1)
 lsr 20,d0
 movhu (14,a1),d3
 add d0,d3
 movhu d3,(14,a1)
 mov (12,a0),d0
 mov d0,d1
 and 4095,d1
 movhu (16,a1),d3
 add d1,d3
 movhu d3,(16,a1)
 lsr 12,d0
 and 4095,d0
 movhu (18,a1),d3
 add d0,d3
 movhu d3,(18,a1)
 add 16,a0
 add 20,a1
 cmp a2,a0
 bne 1b
 ret [d2,d3,a2,a3],20

npk:                                  /* call npk,[d2,d3,a2,a3],20: 20 groups packed to a1 from the u16 sums of 8
                                         samples at a0, each (sum + 4) / 8 */
 mov a1,a2
 add 320,a2
1:
 movhu (a0),d0
 add 4,d0
 lsr 3,d0
 movhu (2,a0),d1
 add 4,d1
 lsr 3,d1
 asl 12,d1
 or d1,d0
 movhu (4,a0),d2
 add 4,d2
 lsr 3,d2
 mov d2,d1
 asl 24,d1
 or d1,d0
 mov d0,(a1)
 lsr 8,d2
 movhu (6,a0),d1
 add 4,d1
 lsr 3,d1
 asl 4,d1
 or d1,d2
 movhu (8,a0),d1
 add 4,d1
 lsr 3,d1
 asl 16,d1
 or d1,d2
 movhu (10,a0),d3
 add 4,d3
 lsr 3,d3
 mov d3,d1
 asl 28,d1
 or d1,d2
 mov d2,(4,a1)
 lsr 4,d3
 movhu (12,a0),d1
 add 4,d1
 lsr 3,d1
 asl 8,d1
 or d1,d3
 movhu (14,a0),d1
 add 4,d1
 lsr 3,d1
 asl 20,d1
 or d1,d3
 mov d3,(8,a1)
 movhu (16,a0),d0
 add 4,d0
 lsr 3,d0
 movhu (18,a0),d1
 add 4,d1
 lsr 3,d1
 asl 12,d1
 or d1,d0
 mov d0,(12,a1)
 add 20,a0
 add 16,a1
 cmp a2,a1
 bne 1b
 ret [d2,d3,a2,a3],20

npf:                                  /* call npf,[d2,d3,a2,a3],20: 180 u16 sums of 8 samples at a0 packed to a1 as
                                         20 groups of 16 B, each 9 pixels of 14 bit from bit 0 up (2 bits left at
                                         the top), a pixel (sum + 1) / 2 */
 mov a1,a2
 add 320,a2
1:
 mov a0,a3
 add 18,a3
 clr d0
 clr d1
2:
 movhu (a0),d2
 add 2,a0
 add 1,d2
 lsr 1,d2
 mov d2,d3
 asl d1,d3
 or d3,d0
 add 14,d1
 cmp 32,d1
 bcs 3f
 mov d0,(a1)
 add 4,a1
 add -32,d1
 mov 14,d3
 sub d1,d3
 lsr d3,d2
 mov d2,d0
3:
 cmp a3,a0
 bne 2b
 mov d0,(a1)
 add 4,a1
 cmp a2,a1
 bne 1b
 ret [d2,d3,a2,a3],20

mch:                                  /* call mch,[d2,d3,a2,a3],124: a0 = a packet (first Y, rows, target, strip
                                         buffers, first strip, the strip after the last): those strips of those
                                         output rows into the target. Of 26 strips of 200 cells
                                         (400 output pixels) in turn, so that the strip buffers stay in the
                                         cache: three cell rows of 232 cells x 4 sites (u16; cell 16 is the
                                         strip's first). Per output row Y: the cell row Y + 1 unpacked (`qrow`),
                                         then the row's 40 groups from the cell rows Y - 1 (a0), Y (a1), Y + 1
                                         (a2): Y even, the red mean (site 0: cells j - 1 and j of row Y, cell j
                                         of rows Y - 1, Y + 1) and the green site 1; Y odd, the green site 2 and
                                         the blue mean (site 3: cells j and j + 1 of row Y, cell j of rows
                                         Y - 1, Y + 1); then the three cell rows change roles. The frames are
                                         read through the cached alias (- 0x40000000).
                                         (4,sp) the rows' first Y, (8) the strip, (12) Y, (16) / (20) / (24) the
                                         cell rows Y - 1, Y, Y + 1, (28) the output position, (32) the target,
                                         (44) the rows, (48) rows left in the strip, (52) the strip's offset in
                                         a frame row plus the alias offset, (56) the strip buffers (+8192 `mot`'s
                                         buffer; + 1 for a strip's first cell row), (60) the
                                         alias offset, (64) the strip after the last, (68) the scaled loops'
                                         count, (72) their output position, (76) a group's first 3 words, (104)
                                         the scaling tables (`tbl`: behind the strip buffers, 512 B a Y & 3; the
                                         strip's first cell is of even parity) or 0: no scaling */
 movbu (0x6250f941),d0
 and 3,d0
 cmp 0,d0
 beq m_hr
 jmp nch
m_hr:
 mov (a0),d0
 mov d0,(4,sp)
 mov (4,a0),d0
 mov d0,(44,sp)
 mov (8,a0),d0
 mov d0,(32,sp)
 mov (12,a0),d0
 mov d0,(56,sp)
 mov -1073741824,d0
 mov d0,(60,sp)
 mov (28,a0),d0
 mov d0,(64,sp)
 mov (24,a0),d0
 mov d0,(8,sp)
 mov (32,a0),a1
 mov (14924,a1),d0
 cmp 0,d0
 beq 1f
 mov a1,a0
 add 14928,a0
 mov (56,sp),a1
 add 5568,a1
 mov a1,(104,sp)
 call tbl,[d2,d3,a2,a3],24
 bra 2f
1:
 mov d0,(104,sp)
2:
m_strip:
 mov (8,sp),d0                        /* 320 B a strip in a frame row, from one group before the strip's first */
 mov d0,d1
 asl 8,d0
 asl 6,d1
 add d1,d0
 add -16,d0
 mov (60,sp),d1
 add d1,d0
 mov d0,(52,sp)
 mov (56,sp),a0
 mov a0,(16,sp)
 add 1856,a0
 mov a0,(20,sp)
 add 1856,a0
 mov a0,(24,sp)
 mov (4,sp),d0
 add -1,d0
 mov (52,sp),d1
 mov (16,sp),a0
 mov (56,sp),a1
 add 8193,a1
 call qrow,[d2,d3,a2,a3],36
 mov (4,sp),d0
 mov (52,sp),d1
 mov (20,sp),a0
 mov (56,sp),a1
 add 8192,a1
 call qrow,[d2,d3,a2,a3],36
 mov (4,sp),d0
 mov d0,(12,sp)
 mov (8,sp),d0                        /* 640 B a strip in an output row */
 mov d0,d1
 asl 9,d0
 asl 7,d1
 add d1,d0
 mov (32,sp),d1
 add d1,d0
 mov d0,(28,sp)
 mov (44,sp),d0
 mov d0,(48,sp)
m_row:
 mov (12,sp),d0
 inc d0
 mov (52,sp),d1
 mov (24,sp),a0
 mov (56,sp),a1
 add 8192,a1
 call qrow,[d2,d3,a2,a3],36
 mov (16,sp),a0
 add 128,a0
 mov (20,sp),a1
 add 128,a1
 mov (24,sp),a2
 add 128,a2
 mov (28,sp),a3
 mov 40,d3
 mov (104,sp),d1
 mov (12,sp),d0
 cmp 0,d1
 bne m_sc
 btst 1,d0
 bne m_odd
m_ev:
 group pair_e
 add -1,d3
 beq 1f
 jmp m_ev
1:
 jmp m_next
m_odd:
 add 6,a0
 add 6,a2
m_od:
 group pair_o
 add -1,d3
 beq 1f
 jmp m_od
1:
 jmp m_next
m_sc:
 mov 20,d3
 mov d3,(68,sp)
 mov a3,(72,sp)
 mov d0,d3
 and 3,d3
 asl 9,d3
 add d3,d1
 mov d1,a3
 btst 1,d0
 bne m_sodd
m_sev:
 groupl pair_el,0,256,128,384
 groupl pair_el,128,384,0,256
 mov (68,sp),d3
 add -1,d3
 mov d3,(68,sp)
 beq 1f
 jmp m_sev
1:
 jmp m_next
m_sodd:
 add 6,a0
 add 6,a2
m_sod:
 groupl pair_ol,0,256,128,384
 groupl pair_ol,128,384,0,256
 mov (68,sp),d3
 add -1,d3
 mov d3,(68,sp)
 beq m_next
 jmp m_sod
m_next:
 mov (28,sp),d0
 add 16640,d0
 mov d0,(28,sp)
 mov (16,sp),d0
 mov (20,sp),d1
 mov d1,(16,sp)
 mov (24,sp),d1
 mov d1,(20,sp)
 mov d0,(24,sp)
 mov (12,sp),d0
 inc d0
 mov d0,(12,sp)
 mov (48,sp),d0
 add -1,d0
 mov d0,(48,sp)
 beq 6f
 jmp m_row
6:
 mov (8,sp),d0
 inc d0
 mov d0,(8,sp)
 mov (64,sp),d1
 cmp d1,d0
 beq 6f
 jmp m_strip
6:
 ret [d2,d3,a2,a3],124

m_dma:
 mov (32,sp),d2                       /* the rows to the bus destination */
 mov (40,sp),d3
 mov (44,sp),a2
7:
 call rwb,[],4
 mov d3,a0
 mov d2,a1
 call ep7_dmacp,[d2,d3,a2,a3],56
 cmp 0,d0
 beq 8f
 mov (64,sp),d0                       /* refused: a tick's pause and the same row again; after 5000 refusals */
 inc d0                               /* the merge is given up */
 mov d0,(64,sp)
 cmp 5000,d0
 bcs 6f
 mov 1,d0
 ret [d2,d3,a2,a3],88
6:
 mov 1,d0
 call ep7_dly,[d2,a2,a3],16
 bra 7b
8:
 call rwb,[],4
 add d0,d2
 add d0,d3
 add -1,a2
 cmp 0,a2
 bne 7b
 mov d3,(40,sp)
 mov (32,sp),d0                       /* the next of the buffer's three parts */
 add 1064960,d0
 mov (36,sp),d1
 add 3194880,d1
 cmp d1,d0
 bne 6f
 mov (36,sp),d0
6:
 mov d0,(32,sp)
 mov (4,sp),d0
 mov (44,sp),d1
 add d1,d0
 mov d0,(4,sp)
 call hgt,[],4
 cmp d1,d0
 beq 9f
 jmp m_chunk
9:
 call pgr,[d2,d3,a2,a3],20
 mov (56,sp),a3                       /* the strip buffers out of the CPUs' caches */
 mov 2,d0
 mov d0,(14816,a3)
 mov d0,(14856,a3)
 mov d0,(14896,a3)
 call run,[d2,d3,a2,a3],20
 clr d0
 ret [d2,d3,a2,a3],88

cnt:                                  /* call cnt,[d2,d3,a2,a3],24 (a3 = B): d0 = the seconds left of the start
                                         delay, as a white number in the middle of GUI layer 2 (the one shown
                                         during the delay, black then); the first time after `dsp`. 0: the
                                         number's place cleared, then `bst`. (4,sp) the seconds */
 mov d0,(4,sp)
 cmp 0,d0
 bne 1f
 mov 280,d0
 mov 188,d1
 mov 136,a0
 mov 104,a1
 call clc,[d2,d3,a2,a3],44
 mov 1,d0
 call fnt,[d2,d3,a2,a3],20
 ret [d2,d3,a2,a3],24
1:
 mov 2,d3
 mov (15616,a3),d0
 cmp 0,d0
 bne 2f
 call dsp,[d2,d3,a2,a3],20
2:
 mov (4,sp),d0
 mov 300,d1
 mov 204,a0
 call num,[d2,d3,a2,a3],32
 ret [d2,d3,a2,a3],24

bsy:                                  /* call bsy,[d2,d3,a2,a3],20 (a3 = B): the merge's start: the notice with
                                         t_l3 as its second line, the progress bar d0 wide; with nothing drawn yet after
                                         `dsp`. 0: `wipe` */
 cmp 0,d0
 bne 1f
 call wipe,[d2,d3,a2,a3],20
 ret [d2,d3,a2,a3],20
1:
 mov d0,a2
 mov (15616,a3),d0
 cmp 0,d0
 bne 2f
 call dsp,[d2,d3,a2,a3],20
2:
 mov t_l3,a0
 mov 222,d0
 mov t_l1,a1
 mov 312,d1
 call bst,[d2,d3,a2,a3],28
 mov a2,d0
 call bar,[d2,d3,a2,a3],24
 ret [d2,d3,a2,a3],20

frm:                                  /* call frm,[d2,d3,a2,a3],20 (a3 = B): a frame of the burst begins: its
                                         number (B+15624, one more, 8 at most), then `fnt` */
 mov (15624,a3),d0
 cmp 8,d0
 bcc 1f
 inc d0
1:
 mov d0,(15624,a3)
 call fnt,[d2,d3,a2,a3],20
 ret [d2,d3,a2,a3],20

fnt:                                  /* call fnt,[d2,d3,a2,a3],20 (a3 = B): the exposures' notice, "BUSY n/8" (n =
                                         d0, 1..8; for 8 the frames, `nfr`) over t_l2; the first time after `dsp` */
 add 17,d0
 mov t_l4,a0
 movbu d0,(5,a0)
 call nfr,[],4
 add 17,d1
 movbu d1,(7,a0)
 mov (15616,a3),d0
 cmp 0,d0
 bne 1f
 call dsp,[d2,d3,a2,a3],20
1:
 mov t_l2,a0
 mov 150,d0
 mov t_l4,a1
 mov 276,d1
 call bst,[d2,d3,a2,a3],28
 ret [d2,d3,a2,a3],20

bst:                                  /* call bst,[d2,d3,a2,a3],28: the notice above the bar's place on GUI layer
                                         2: a translucent box 428 x 76 at x 134, y 164 with the text a1 from x
                                         d1 as its first line and the text a0 from x d0 as its second, both
                                         centred on 348, in white. The box goes out as the pieces around the
                                         two lines' cells and `txt` paints every pixel of a cell once, so
                                         drawing the notice again changes nothing that is seen.
                                         (4,sp) the first line's text, (8) its x */
 mov a1,(4,sp)
 mov d1,(8,sp)
 mov a0,a2
 mov d0,a3
 mov 6,d2
 mov 2,d3
 mov 134,d0
 mov 164,d1
 mov 428,a0
 mov 8,a1
 call rct,[d2,d3,a2,a3],44
 mov 134,d0
 mov 193,d1
 mov 428,a0
 mov 11,a1
 call rct,[d2,d3,a2,a3],44
 mov 134,d0
 mov 225,d1
 mov 428,a0
 mov 15,a1
 call rct,[d2,d3,a2,a3],44
 mov (8,sp),d0
 add -134,d0
 mov d0,a0
 mov 134,d0
 mov 172,d1
 mov 21,a1
 call rct,[d2,d3,a2,a3],44
 mov (8,sp),d1
 mov d1,d0
 add -134,d0
 mov d0,a0
 mov 696,d0
 sub d1,d0
 mov 172,d1
 mov 21,a1
 call rct,[d2,d3,a2,a3],44
 mov a3,d0
 add -134,d0
 mov d0,a0
 mov 134,d0
 mov 204,d1
 mov 21,a1
 call rct,[d2,d3,a2,a3],44
 mov a3,d0
 add -134,d0
 mov d0,a0
 mov 696,d0
 sub a3,d0
 mov 204,d1
 mov 21,a1
 call rct,[d2,d3,a2,a3],44
 mov (4,sp),a0
 mov (8,sp),d0
 mov 172,d1
 call txt,[d2,d3,a2,a3],52
 mov a2,a0
 mov a3,d0
 mov 204,d1
 call txt,[d2,d3,a2,a3],52
 ret [d2,d3,a2,a3],28

txt:                                  /* call txt,[d2,d3,a2,a3],52: the text at a0 (glyph numbers of `font`, 255
                                         ends it) from x d0, y d1 on GUI layer 2, white on the box's colour,
                                         each font pixel 3 x 3, 18 pixels a character (the last 3 a gap); a
                                         row goes out as one rectangle a run of lit or of unlit pixels.
                                         (4,sp) the character's x, (8) the row's y, (12) the text, (16) the
                                         glyph's next row, (20) rows left, (24) the row's bits, (28) the bit in
                                         turn, (32) its x */
 mov d0,(4,sp)
 mov d1,(8,sp)
 mov a0,(12,sp)
t_ch:
 mov (12,sp),a0
 movbu (a0),d0
 inc a0
 mov a0,(12,sp)
 cmp 255,d0
 bne 1f
 ret [d2,d3,a2,a3],52
1:
 mov d0,d1                            /* 7 B a glyph */
 asl 3,d0
 sub d1,d0
 mov font,a0
 add d0,a0
 mov a0,(16,sp)
 mov 7,d0
 mov d0,(20,sp)
t_row:
 mov (16,sp),a0
 movbu (a0),d0
 inc a0
 mov a0,(16,sp)
 add d0,d0                            /* 6 bits: the last the gap */
 mov d0,(24,sp)
 mov 32,d0
 mov d0,(28,sp)
 mov (4,sp),d0
 mov d0,(32,sp)
t_bit:
 mov (28,sp),d1
 cmp 0,d1
 beq t_rend
 mov (24,sp),d3
 and d1,d3                            /* the run's kind: lit or not */
 clr d2
1:
 add 3,d2
 lsr 1,d1
 cmp 0,d1
 beq 2f
 mov (24,sp),d0
 and d1,d0
 beq 3f
 cmp 0,d3
 bne 1b
 bra 2f
3:
 cmp 0,d3
 beq 1b
2:
 mov d1,(28,sp)
 mov d2,a0
 mov (32,sp),d0
 mov d0,d1
 add d2,d1
 mov d1,(32,sp)
 mov (8,sp),d1
 mov 3,a1
 mov 6,d2
 cmp 0,d3
 beq 4f
 mov 2,d2
4:
 mov 2,d3
 call rct,[d2,d3,a2,a3],44
 bra t_bit
t_rend:
 mov (8,sp),d0
 add 3,d0
 mov d0,(8,sp)
 mov (20,sp),d0
 add -1,d0
 mov d0,(20,sp)
 bne t_row
 mov (8,sp),d0
 add -21,d0
 mov d0,(8,sp)
 mov (4,sp),d0
 add 18,d0
 mov d0,(4,sp)
 jmp t_ch

bar:                                  /* call bar,[d2,d3,a2,a3],24: the whole progress bar on GUI layer 2 (the
                                         stock display may have painted over it), in pieces that do not overlap:
                                         a translucent border 12 wide (a box 428 x 56 at x 134, y 240), a white
                                         frame 404 x 32 at x 146, y 252, inside it d0 pixels (400 at most) white
                                         from the left and the rest translucent. (4,sp) the width */
 cmp 400,d0
 bls 1f
 mov 400,d0
1:
 mov d0,(4,sp)
 mov 6,d2
 mov 2,d3
 mov 134,d0
 mov 240,d1
 mov 428,a0
 mov 12,a1
 call rct,[d2,d3,a2,a3],44
 mov 134,d0
 mov 284,d1
 mov 428,a0
 mov 12,a1
 call rct,[d2,d3,a2,a3],44
 mov 134,d0
 mov 252,d1
 mov 12,a0
 mov 32,a1
 call rct,[d2,d3,a2,a3],44
 mov 550,d0
 mov 252,d1
 mov 12,a0
 mov 32,a1
 call rct,[d2,d3,a2,a3],44
 mov 2,d2
 mov 146,d0
 mov 252,d1
 mov 404,a0
 mov 2,a1
 call rct,[d2,d3,a2,a3],44
 mov 146,d0
 mov 282,d1
 mov 404,a0
 mov 2,a1
 call rct,[d2,d3,a2,a3],44
 mov 146,d0
 mov 254,d1
 mov 2,a0
 mov 28,a1
 call rct,[d2,d3,a2,a3],44
 mov 548,d0
 mov 254,d1
 mov 2,a0
 mov 28,a1
 call rct,[d2,d3,a2,a3],44
 mov (4,sp),d0
 cmp 0,d0
 beq 2f
 mov d0,a0
 mov 148,d0
 mov 254,d1
 mov 28,a1
 call rct,[d2,d3,a2,a3],44
2:
 mov 400,d1
 mov (4,sp),d0
 sub d0,d1
 beq 3f
 mov d1,a0
 add 148,d0
 mov 254,d1
 mov 28,a1
 mov 6,d2
 call rct,[d2,d3,a2,a3],44
3:
 ret [d2,d3,a2,a3],24

dsp:                                  /* call dsp,[d2,d3,a2,a3],20 (a3 = B): B+15616 = 1 (something is drawn) and
                                         the body's orientation for everything drawn until `wipe` */
 mov 1,d0
 mov d0,(15616,a3)
 call ep7_orient,[],0
 exthu d0
 mov rmode,a0
 mov d0,(a0)
 ret [d2,d3,a2,a3],20

wipe:                                 /* call wipe,[d2,d3,a2,a3],20 (a3 = B): with something drawn (B+15616), the
                                         notice's box and the bar's cleared (`clc`) */
 mov (15616,a3),d0
 cmp 0,d0
 beq 1f
 clr d0
 mov d0,(15616,a3)
 mov 134,d0
 mov 164,d1
 mov 428,a0
 mov 132,a1
 call clc,[d2,d3,a2,a3],44
1:
 ret [d2,d3,a2,a3],20

clc:                                  /* call clc,[d2,d3,a2,a3],44: the area x d0, y d1, a0 wide, a1 high (turned
                                         by `rot`) of GUI layer 2's two buffers made transparent: the stock
                                         block copy, within each buffer, 56 rows at a time, from the same x at
                                         y 540, in the rows below the part the panel shows, where nothing is
                                         drawn (a rectangle cannot do it: none of the layer's colours 1..15 is
                                         transparent, and colour 0 is not drawn). (4,sp) .. (20,sp) the copy's
                                         width, height, target x, target y, layer; (24) the rows left */
 call rot,[d2,d3,a2,a3],20
 mov a0,(4,sp)
 mov d0,(12,sp)
 mov d1,(16,sp)
 mov a1,(24,sp)
 mov 2,d0
 mov d0,(20,sp)
 call ep7_ostart,[],4
3:
 mov (24,sp),d0
 cmp 0,d0
 beq 4f
 cmp 56,d0
 bls 5f
 mov 56,d0
5:
 mov d0,(8,sp)
 mov 1648798392,a2
 mov 2,d3
1:
 mov (a2),a0
 cmp 0,a0
 beq 2f
 mov a0,a1
 mov (12,sp),d0
 mov 540,d1
 call ep7_gcopy,[d2,d3,a2,a3],108
2:
 add 4,a2
 add -1,d3
 bne 1b
 mov (8,sp),d0
 mov (16,sp),d1
 add d0,d1
 mov d1,(16,sp)
 mov (24,sp),d1
 sub d0,d1
 mov d1,(24,sp)
 bra 3b
4:
 call ep7_oend,[],4
 ret [d2,d3,a2,a3],44

rot:                                  /* call rot,[d2,d3,a2,a3],20: the rectangle x d0, y d1, a0 wide, a1 high
                                         turned about the panel's middle (348, 240) for the orientation `rmode`:
                                         8 a quarter clockwise, 6 a quarter the other way, else as it is */
 mov rmode,a2
 mov (a2),d2
 cmp 8,d2
 bne 1f
 mov a1,d3                            /* x' = 588 - y - h, y' = x - 108 */
 mov 588,d2
 sub d1,d2
 sub d3,d2
 mov d0,d1
 add -108,d1
 mov d2,d0
 bra 2f
1:
 cmp 6,d2
 bne 3f
 mov a0,d3                            /* x' = y + 108, y' = 588 - x - w */
 mov 588,d2
 sub d0,d2
 sub d3,d2
 mov d1,d0
 add 108,d0
 mov d2,d1
2:
 mov a0,a2
 mov a1,a0
 mov a2,a1
3:
 ret [d2,d3,a2,a3],20

num:                                  /* call num,[d2,d3,a2,a3],32: the number d0 (0..99) at x d1, y a0, the units
                                         56 pixels on, a number below 10 in the middle of the two places; d3 layer.
                                         (4,sp) x, (8) y, (12) the units */
 mov d1,(4,sp)
 mov a0,(8,sp)
 clr d1
1:
 cmp 10,d0
 blt 2f
 add -10,d0
 inc d1
 bra 1b
2:
 mov d0,(12,sp)
 cmp 0,d1
 beq 4f
3:
 mov d1,d0
 mov (4,sp),d1
 mov (8,sp),a0
 call dig,[d2,d3,a2,a3],32
 mov (12,sp),d0
 mov (4,sp),d1
 add 56,d1
 mov (8,sp),a0
 call dig,[d2,d3,a2,a3],32
 ret [d2,d3,a2,a3],32
4:
 mov 10,d0                            /* below 10: both places blank, the digit in the middle */
 mov (4,sp),d1
 mov (8,sp),a0
 call dig,[d2,d3,a2,a3],32
 mov 10,d0
 mov (4,sp),d1
 add 56,d1
 mov (8,sp),a0
 call dig,[d2,d3,a2,a3],32
 mov (12,sp),d0
 mov (4,sp),d1
 add 28,d1
 mov (8,sp),a0
 call dig,[d2,d3,a2,a3],32
 ret [d2,d3,a2,a3],32

dig:                                  /* call dig,[d2,d3,a2,a3],32: the digit d0 (10: blank) at x d1, y a0, 40 x 72
                                         pixels: each of its 7 segments (seg_g) as a rectangle, white (colour 2)
                                         when lit (seg_m), else black (colour 1); d3 layer.
                                         (4,sp) x, (8) y, (12) the segments left */
 mov d1,(4,sp)
 mov a0,(8,sp)
 mov seg_m,a2
 add d0,a2
 movbu (a2),d0
 mov d0,(12,sp)
 mov seg_g,a2
 mov 7,a3
1:
 mov 1,d2
 mov (12,sp),d0
 btst 1,d0
 beq 2f
 mov 2,d2
2:
 mov (a2),d0
 mov (4,sp),d1
 add d1,d0
 mov (4,a2),d1
 mov (8,sp),a0
 add a0,d1
 mov (8,a2),a0
 mov (12,a2),a1
 call rct,[d2,d3,a2,a3],44
 mov (12,sp),d0
 lsr 1,d0
 mov d0,(12,sp)
 add 16,a2
 add -1,a3
 cmp 0,a3
 bne 1b
 ret [d2,d3,a2,a3],32

rct:                                  /* call rct,[d2,d3,a2,a3],44: a filled rectangle, x d0, y d1, a0 wide, a1
                                         high (turned by `rot`), colour index d2, into both buffers of GUI layer d3 (0..2;
                                         VRAM_INFO pointers at 0x6246aaa8 + 8 x layer), as a draw batch of its
                                         own unless one is open (`bop`).
                                         (4,sp) / (8) / (12) the drawer's height, colour, layer;
                                         (16) x, (20) y, (24) the width */
 call rot,[d2,d3,a2,a3],20
 mov d0,(16,sp)
 mov d1,(20,sp)
 mov a0,(24,sp)
 mov a1,(4,sp)
 mov d2,(8,sp)
 mov d3,(12,sp)
 mov d3,d0
 asl 3,d0
 add 1648798376,d0
 mov d0,a2
 mov bopen,a0
 mov (a0),d0
 cmp 0,d0
 bne 3f
 call ep7_ostart,[],4
3:
 mov (a2),a0
 cmp 0,a0
 beq 1f
 mov (16,sp),d0
 mov (20,sp),d1
 mov (24,sp),a1
 call ep7_grect,[d2,d3,a2,a3],92
1:
 mov (4,a2),a0
 cmp 0,a0
 beq 2f
 mov (16,sp),d0
 mov (20,sp),d1
 mov (24,sp),a1
 call ep7_grect,[d2,d3,a2,a3],92
2:
 mov bopen,a0
 mov (a0),d0
 cmp 0,d0
 bne 4f
 call ep7_oend,[],4
4:
 ret [d2,d3,a2,a3],44

bop:                                  /* call bop,[],4: a draw batch opened that takes in every `rct` until `bcl` */
 call ep7_ostart,[],4
 mov bopen,a0
 mov 1,d0
 mov d0,(a0)
 ret [],4

bcl:                                  /* call bcl,[],4: that draw batch closed */
 mov bopen,a0
 clr d0
 mov d0,(a0)
 call ep7_oend,[],4
 ret [],4

hot:                                  /* call hot,[d2,d3,a2,a3],48 (a0 = a packet, a3 = its list's address less
                                         13760): the sensor's hot pixels out of the burst's frames, before the merge
                                         spreads each over 8 places. Frame 0's rows from the packet's +0 to
                                         before its +4 (within 2..3901), a strip of 200 pixels at a time
                                         unpacked to the packet's first strip buffer: a pixel over twice its
                                         left and its right neighbour of its colour (`hq`'s measure) goes to
                                         h_cand, which lists it when `hq` holds in frame 0 and in the last frame (High Res: image
                                         2.5 rows and 1.5 pixels off, so no detail of the scene passes both).
                                         Then every listed pixel, in every frame, becomes the rounded mean of
                                         the two beside it, stored through the cached alias and through the
                                         uncached address. The list: +13760 the count, from +13768 8 B a pixel
                                         (its group's address in frame 0, cached alias; its number in the
                                         group), 40 at most.
                                         (4,sp) the row, (8) the strip, (12) the address of the group before the
                                         strip, (16) the row after the last, (20) the list entry, (24) the
                                         pixel's group in a frame, (28) its left neighbour, then the mean */
 mov (12,a0),a2
 mov (4,a0),d0
 mov d0,(16,sp)
 mov (a0),d0
 mov d0,(4,sp)
 clr d0
 mov d0,(13760,a3)
h_row:
 clr d0
 mov d0,(8,sp)
h_strip:
 mov (4,sp),d0                        /* 8320 B a frame row, 320 B a strip, from one group before the strip */
 mov d0,d1
 asl 13,d0
 asl 7,d1
 add d1,d0
 mov (8,sp),d1
 asl 6,d1
 add d1,d0
 asl2 d1
 add d1,d0
 add 1879048176,d0                    /* frame 0 through the cached alias, less 16 */
 mov d0,(12,sp)
 mov d0,a0
 mov a2,a1
 call unp,[d2,d3],12
 mov a2,a1
 add 80,a1
 mov 100,d2
h_px:
 movhu (a1),d0
 add 190,d0
 movhu (-16,a1),d1
 add d1,d1
 cmp d0,d1
 bge 1f
 movhu (16,a1),d1
 add d1,d1
 cmp d0,d1
 bge 1f
 mov a1,d0
 sub a2,d0
 lsr 3,d0
 mov (12,sp),a0
 call h_cand,[d2,d3,a2],16
1:
 movhu (10,a1),d0
 add 190,d0
 movhu (-6,a1),d1
 add d1,d1
 cmp d0,d1
 bge 2f
 movhu (26,a1),d1
 add d1,d1
 cmp d0,d1
 bge 2f
 mov a1,d0
 sub a2,d0
 lsr 3,d0
 inc d0
 mov (12,sp),a0
 call h_cand,[d2,d3,a2],16
2:
 add 16,a1
 add -1,d2
 bne h_px
 mov (8,sp),d0
 inc d0
 mov d0,(8,sp)
 cmp 26,d0
 beq 3f
 jmp h_strip
3:
 mov (4,sp),d0
 inc d0
 mov d0,(4,sp)
 mov (16,sp),d1
 cmp d1,d0
 beq 5f
 jmp h_row
5:
 mov (13760,a3),d3
 cmp 0,d3
 beq h_end
 mov a3,a0
 add 13768,a0
 mov a0,(20,sp)
h_ent:
 mov q_tab,a2
 mov 8,d2
h_frm:
 call fend,[],4                       /* a buffer past the burst's frames: left out */
 mov (a2),d1
 cmp d0,d1
 bcc h_skp
 mov (20,sp),a0
 mov (a0),d0
 mov (a2),d1                          /* the frame's buffer for frame 0's */
 add d1,d0
 add 1342177280,d0
 mov d0,(24,sp)
 mov d0,a0
 mov (20,sp),a1
 mov (4,a1),d0
 mov -2,d1
 call gnb,[d2],8
 mov d0,(28,sp)
 mov (24,sp),a0
 mov (20,sp),a1
 mov (4,a1),d0
 mov 2,d1
 call gnb,[d2],8
 mov (28,sp),d1
 add d0,d1
 inc d1
 lsr 1,d1
 mov d1,(28,sp)
 mov (24,sp),a0
 mov (20,sp),a1
 mov (4,a1),d0
 call spx,[d2,d3],12
 mov (24,sp),a0                       /* and through the uncached address: in RAM at once for the other CPUs */
 add 1073741824,a0
 mov (20,sp),a1
 mov (4,a1),d0
 mov (28,sp),d1
 call spx,[d2,d3],12
h_skp:
 add 8,a2
 add -1,d2
 bne h_frm
 mov (20,sp),a0
 add 8,a0
 mov a0,(20,sp)
 add -1,d3
 bne h_ent
h_end:
 ret [d2,d3,a2,a3],48

h_cand:                               /* call h_cand,[d2,d3,a2],16 (a3 as `hot`'s): a0 = a group in frame 0, d0 = a pixel
                                         counted from that group's first; listed when `hq` holds for it there
                                         and in the burst's last frame and the list has room. Keeps a1 */
1:
 cmp 10,d0
 blt 2f
 add -10,d0
 add 16,a0
 bra 1b
2:
 mov d0,d2
 mov a0,a2
 call hq,[d2,d3,a2],20
 cmp 0,d0
 beq 3f
 mov a2,a0
 call fend,[],4
 add d0,a0
 add 1309696000,a0                    /* the last frame's buffer for frame 0's */
 mov d2,d0
 call hq,[d2,d3,a2],20
 cmp 0,d0
 beq 3f
 mov (13760,a3),d0
 cmp 40,d0
 bcc 3f
 mov d0,d1
 inc d1
 mov d1,(13760,a3)
 asl 3,d0
 mov a3,a0
 add d0,a0
 mov a2,(13768,a0)
 mov d2,(13772,a0)
3:
 ret [d2,d3,a2],16

hq:                                   /* call hq,[d2,d3,a2],20: d0 = 1 when the pixel d0 of the group at a0, less
                                         black (254), is over 64 plus twice each of the four pixels of its colour
                                         next to it (2 pixels left and right, 2 rows up and down), else 0.
                                         Keeps a1. (4,sp) the pixel */
 mov a0,a2
 mov d0,(4,sp)
 call gpx,[d2],8
 mov d0,d3
 add 190,d3
 mov a2,a0
 mov (4,sp),d0
 mov -2,d1
 call gnb,[d2],8
 add d0,d0
 cmp d3,d0
 bge 1f
 mov a2,a0
 mov (4,sp),d0
 mov 2,d1
 call gnb,[d2],8
 add d0,d0
 cmp d3,d0
 bge 1f
 mov a2,a0
 add -16640,a0
 mov (4,sp),d0
 call gpx,[d2],8
 add d0,d0
 cmp d3,d0
 bge 1f
 mov a2,a0
 add 16640,a0
 mov (4,sp),d0
 call gpx,[d2],8
 add d0,d0
 cmp d3,d0
 bge 1f
 mov 1,d0
 ret [d2,d3,a2],20
1:
 clr d0
 ret [d2,d3,a2],20

gnb:                                  /* call gnb,[d2],8: as gpx for the pixel d0 + d1 (d1 = -2 or 2), which may
                                         lie in the group before or after */
 add d1,d0
 bge 1f
 add 10,d0
 add -16,a0
 bra gpx
1:
 cmp 10,d0
 blt gpx
 add -10,d0
 add 16,a0
gpx:                                  /* call gpx,[d2],8: d0 = the pixel d0 (0..9) of the group at a0: 12 bits
                                         from bit 12 x d0 of the group's 16 bytes. Keeps a1 */
 mov d0,d2
 and 1,d2
 mov d0,d1
 lsr 1,d1
 add d1,d0
 add d0,a0
 movbu (1,a0),d0
 asl 8,d0
 movbu (a0),d1
 or d1,d0
 cmp 0,d2
 beq 1f
 lsr 4,d0
1:
 and 4095,d0
 ret [d2],8

spx:                                  /* call spx,[d2,d3],12: the pixel d0 (0..9) of the group at a0 = d1 */
 mov d0,d2
 and 1,d2
 mov d0,d3
 lsr 1,d3
 add d3,d0
 add d0,a0
 cmp 0,d2
 bne 1f
 movbu d1,(a0)
 lsr 8,d1
 movbu (1,a0),d0
 and 240,d0
 or d1,d0
 movbu d0,(1,a0)
 ret [d2,d3],12
1:
 mov d1,d0
 lsr 4,d0
 movbu d0,(1,a0)
 and 15,d1
 asl 4,d1
 movbu (a0),d0
 and 15,d0
 or d1,d0
 movbu d0,(a0)
 ret [d2,d3],12

qrow:                                 /* call qrow,[d2,d3,a2,a3],36: d0 = a cell row Y, d1 = the strip's offset in
                                         a frame row, a0 = the cell row's buffer. The four frames of Y's parity
                                         (q_tab) each give one row y = floor(Y / 2) + the table's offset (below
                                         0: + 2 until it is not), 22 groups from the strip's offset, to the cells from the
                                         table's cell offset on, sites 2 (y & 1) and 2 (y & 1) + 1. Of a row
                                         whose parity differs from Y's only the pixels of the red or blue site
                                         are unpacked (y odd: the odd ones, y even: the even ones), its green
                                         site is not used; with bit 3 of the mode (`ndm`) all are, and `mot`
                                         follows (a1 its buffer). The first strip's 10 pixels before the frame
                                         row and the last strip's 10 after it are not image: the nearest two of
                                         each side are written as the row's first / last pixel of their colour
                                         (the cells further out are not read). (4,sp) the strip's offset, (8)
                                         Y & 1, (12) y & 1, (16) `mot`'s buffer */
 mov a1,(16,sp)
 mov d1,(4,sp)
 mov a0,a3
 mov d0,d3
 asr 1,d3
 mov q_tab,a2
 and 1,d0
 mov d0,(8,sp)
 beq 1f
 add 32,a2
1:
 mov 4,d2
2:
 movhu (4,a2),d0
 exth d0
 add d3,d0
 bra 3f
9:
 add 2,d0
3:
 cmp 0,d0
 blt 9b
 mov d0,d1
 and 1,d1
 mov d1,(12,sp)
 asl2 d1
 mov d1,a1
 add a3,a1
 movhu (6,a2),d1
 add d1,a1
 mov d0,d1                            /* 8320 B a frame row */
 asl 13,d0
 asl 7,d1
 add d1,d0
 mov (4,sp),d1
 add d1,d0
 mov (a2),d1
 add d1,d0
 mov d0,a0
 movbu (0x6250f941),d0
 btst 8,d0
 bne 4f
 mov (12,sp),d0
 mov (8,sp),d1
 cmp d0,d1
 beq 4f
 cmp 0,d0
 beq 5f
 call unp_o,[d2,d3],12
 bra 6f
5:
 call unp_e,[d2,d3],12
 bra 6f
4:
 call unp,[d2,d3],12
6:
 mov (4,sp),d0
 cmp -1073741840,d0
 bne 7f
 movhu (-1680,a1),d0                  /* the first strip: pixels 10 and 11 also as the two before each */
 movhu d0,(-1696,a1)
 movhu d0,(-1712,a1)
 movhu (-1670,a1),d0
 movhu d0,(-1686,a1)
 movhu d0,(-1702,a1)
 bra 8f
7:
 cmp -1073733840,d0
 bne 8f
 movhu (-96,a1),d0                    /* the last strip: pixels 208 and 209 also as the two after each */
 movhu d0,(-80,a1)
 movhu d0,(-64,a1)
 movhu (-86,a1),d0
 movhu d0,(-70,a1)
 movhu d0,(-54,a1)
8:
 add 8,a2
 add -1,d2
 bne 2b
 mov d3,d0
 add d0,d0
 mov (8,sp),d1
 add d1,d0
 mov (4,sp),d1
 mov a3,a0
 add 112,a0
 mov (16,sp),a1
 movbu (0x6250f941),d1
 btst 8,d1
 beq 1f
 mov (4,sp),d1
 call mot,[d2,d3,a2,a3],64
1:
 ret [d2,d3,a2,a3],36

unp:                                  /* call unp,[d2,d3],12: 22 groups (10 pixels of 12 bit in 4 words) from a0
                                         to u16 8 B apart from a1 on, the odd pixels 2 B further */
 mov 22,d2
1:
 mov (a0),d0
 mov d0,d1
 and 4095,d1
 movhu d1,(a1)
 mov d0,d1
 lsr 12,d1
 and 4095,d1
 movhu d1,(10,a1)
 lsr 24,d0
 mov (4,a0),d3
 mov d3,d1
 and 15,d1
 asl 8,d1
 or d1,d0
 movhu d0,(16,a1)
 mov d3,d0
 lsr 4,d0
 and 4095,d0
 movhu d0,(26,a1)
 mov d3,d0
 lsr 16,d0
 and 4095,d0
 movhu d0,(32,a1)
 lsr 28,d3
 mov (8,a0),d0
 mov d0,d1
 extbu d1
 asl 4,d1
 or d1,d3
 movhu d3,(42,a1)
 mov d0,d1
 lsr 8,d1
 and 4095,d1
 movhu d1,(48,a1)
 lsr 20,d0
 movhu d0,(58,a1)
 mov (12,a0),d0
 mov d0,d1
 and 4095,d1
 movhu d1,(64,a1)
 lsr 12,d0
 and 4095,d0
 movhu d0,(74,a1)
 add 16,a0
 add 80,a1
 add -1,d2
 bne 1b
 ret [d2,d3],12

.macro mvw o                          /* d0 = the weight of frame 1 (0 .. 256) for the cell \o / 8: 0 while its
                                         green sites differ by up to T = 48 + 1/32 of the larger, rising to 256
                                         at 3 T. Uses d1, a1 */
 movhu (\o+2,a3),d0
 movhu (\o+4,a3),d1
 cmp d1,d0
 bcc 1f
 mov d0,a1
 mov d1,d0
 mov a1,d1
1:
 mov d0,a1
 sub d1,d0
 asl 5,d0
 mov a1,d1
 add 1536,d1
 sub d1,d0
 cmp 0,d0
 bgt 2f
 clr d0
 bra 3f
2:
 mov d1,a1
 add d1,d1
 cmp d1,d0
 bcs 2f
 mov 256,d0
 bra 3f
2:
 asl 7,d0
 clr d1
 mov d1,mdr
 mov a1,d1
 divu d1,d0
3:
.endm

.macro mix o                          /* the site at \o of a3 moved towards a0 by the weight at (4,sp) / 256 */
 mov a0,d0
 movhu (\o,a3),d1
 sub d1,d0
 mov d1,a1
 mov (4,sp),d1
 mul d1,d0
 asr 8,d0
 add a1,d0
 movhu d0,(\o,a3)
.endm

.macro bsi o dy dx f                  /* the site at \o of both cells of the pair a3 moved towards the first
                                         frame's values of its colour there (`bl2`) by the weight at (4,sp);
                                         \f = 1: the weight is 256, the values stored */
.if \dy
 mov (12,a2),d0
.else
 mov (8,a2),d0
.endif
 mov d2,d1
.if \dx
 add -2,d1
.endif
 mov (16,a2),a0
.if \dy
 add 4,a0
.endif
 mov \dx,a1
 call bl2,[d2,d3],28
.if \f
 movhu d0,(\o,a3)
 movhu d1,(\o+8,a3)
.else
 mov d1,(8,sp)
 mov d0,a0
 mix \o
 mov (8,sp),a0
 mix \o+8
.endif
.endm

.macro pair f                         /* the sites of the pair a3 at column d2 that the merge reads: 0, 3 and the
                                         green of Y's parity (1 even, 2 odd); \f as `bsi` */
 bsi 0,0,0,\f
 mov (4,a2),d0
 btst 1,d0
 bne 1f
 bsi 2,0,1,\f
1:
 mov (4,a2),d0
 btst 1,d0
 beq 2f
 bsi 4,1,0,\f
2:
 bsi 6,1,1,\f
.endm

.macro qt o                           /* to 4f unless the cell \o / 8's green sites differ by at most 48 */
 movhu (\o+2,a3),d0
 movhu (\o+4,a3),d1
 sub d1,d0
 add 48,d0
 cmp 96,d0
 bhi 4f
.endm

.macro mx1 o                          /* the byte at \o of a0 raised to d0 */
 movbu (\o,a0),d1
 cmp d1,d0
 bcs 1f
 movbu d0,(\o,a0)
1:
.endm

.macro mx3                            /* d0 = the largest of the three slots' bytes at a0 */
 movbu (a0),d0
 movbu (104,a0),d1
 cmp d1,d0
 bcc 1f
 mov d1,d0
1:
 movbu (208,a0),d1
 cmp d1,d0
 bcc 2f
 mov d1,d0
2:
.endm

mot:                                  /* call mot,[d2,d3,a2,a3],64: d0 = a cell row Y, d1 = the strip's offset in
                                         a frame row, a0 = the row's cell 14, a1 = `mot`'s buffer (+ 1: the
                                         strip's first cell row, S cleared): its first 3712 B rows of the first frame,
                                         then the state S: +0 the last row's cell 14, +4 the slot of row Y, +8
                                         three slots of 104 B, a weight / 2 for each of the 102 cell pairs
                                         14 .. 217 (bytes 1 .. 102), +320 a byte a slot,
                                         nonzero when the slot has a weight, +328 / +332 the first rows
                                         (Bayer row 0 / 1) `frw` holds. A cell's two green
                                         sites are two frames' samples of one place: row Y's pairs get the
                                         larger weight of their two cells (`mvw`; below 16: none), as do the pairs beside
                                         them (the largest), in the slot of the row before Y - 1. Then row
                                         Y - 1, whose weights are final: each pair takes the largest of its
                                         weights in rows Y - 2 .. Y and moves towards q_tab's first frame by
                                         it (`blp`). In half pixels a cell lies at row Y and, from the strip's
                                         offset, column 2 (j - 6) or 2 (j - 6) - 1 (Y odd) for cell j. (4,sp)
                                         Y - 1, (8) / (12) the row weight of a colour of Bayer row 0 / 1 there,
                                         (16) the first frame's rows, (20) the strip's offset, (24) 1 once those
                                         are unpacked, (28) S, (32) the slots' pointer, (36) row Y's cell 14,
                                         (40) 1 for the strip's first cell row (its weights only), (44) the
                                         row's weights or'ed; a2 = sp */
 mov d1,(20,sp)
 add -1,d0
 mov d0,(4,sp)
 mov a0,(36,sp)
 clr d1
 mov d1,(40,sp)
 mov sp,a2
 mov a1,d1
 and -2,d1
 mov d1,(16,sp)
 add 3712,d1
 mov d1,(28,sp)
 mov a1,d0
 mov d1,a1
 btst 1,d0
 beq 1f
 mov a0,(a1)                          /* the strip's first cell row: S cleared */
 mov 81,d3
 clr d1
3:
 add 4,a1
 mov d1,(a1)
 add -1,d3
 bne 3b
 mov -2147483648,d1                   /* no rows in `frw`'s buffer */
 mov d1,(4,a1)
 mov d1,(8,a1)
 mov 1,d0
 mov d0,(40,sp)
 mov (28,sp),a1
1:
 mov (4,a1),d1                        /* row Y's slot: the next one */
 add 104,d1
 cmp 312,d1
 bcs 2f
 clr d1
2:
 mov d1,(4,a1)
 add 8,d1
 add a1,d1
 mov d1,a0                            /* the slot cleared */
 clr d0
 mov 26,d3
3:
 mov d0,(a0)
 add 4,a0
 add -1,d3
 bne 3b
 mov d0,(44,sp)
 inc d1
 mov d1,d2
 mov (36,sp),a3
 mov 102,d3
5:
 qt 0
 qt 8
6:
 inc d2
 add 16,a3
 add -1,d3
 bne 5b
 bra 7f
4:
 mvw 0
 cmp 256,d0
 beq 8f
 mov d0,a0
 mvw 8
 cmp a0,d0
 bcc 8f
 mov a0,d0
8:
 lsr 1,d0
 cmp 8,d0                             /* a weight below 16 / 256: none */
 bcc 1f
 jmp 6b
1:
 mov d2,a0
 mov (44,sp),d1
 or d0,d1
 mov d1,(44,sp)
 mx1 -1
 mx1 0
 mx1 1
 bra 6b
7:
 mov (28,sp),a1                       /* the slot's byte at +320: slot offset x 5 / 512 */
 mov (4,a1),d0
 mov d0,d1
 asl 2,d0
 add d1,d0
 lsr 9,d0
 add a1,d0
 mov d0,a0
 mov (44,sp),d1
 movbu d1,(320,a0)
 mov (a1),a3                          /* row Y - 1: its cell 14, then Y's for the next row */
 mov (36,sp),d0
 mov d0,(a1)
 mov (40,sp),d0
 cmp 0,d0
 bne 1f
 mov (320,a1),d0
 cmp 0,d0
 bne 2f
1:
 ret [d2,d3,a2,a3],64
2:
 mov (4,sp),d0
 mov d0,d1
 and 3,d1
 mov d1,(8,sp)
 add 2,d0
 and 3,d0
 mov d0,(12,sp)
 clr d1
 mov d1,(24,sp)
 mov (4,sp),d0
 and 1,d0
 mov 16,d2
 sub d0,d2
 mov (28,sp),a0
 add 9,a0
 mov 102,d3
8:
 movbu (a0),d0
 movbu (104,a0),d1
 or d1,d0
 movbu (208,a0),d1
 or d1,d0
 cmp 0,d0
 beq 9f
 mov a0,(32,sp)
 mx3
 add d0,d0
 call blp,[d2,d3,a2,a3],28
 mov (32,sp),a0
9:
 inc a0
 add 16,a3
 add 4,d2
 add -1,d3
 beq 1f
 jmp 8b
1:
 ret [d2,d3,a2,a3],64

blp:                                  /* call blp,[d2,d3,a2,a3],28 from `mot` (a2 its locals, a3 the pair, d2 its
                                         column), d0 = the weight: both cells move towards q_tab's first frame
                                         by it; the first such pair of a row has that frame's rows unpacked
                                         (`frw`). (4,sp) the weight, (8) the second cell's value */
 mov d0,(4,sp)
 mov (24,a2),d0
 cmp 0,d0
 bne 6f
 inc d0
 mov d0,(24,a2)
 mov (4,a2),d0
 mov (20,a2),d1
 mov (16,a2),a0
 call frw,[d2,d3,a2,a3],28
6:
 mov (4,sp),d0
 cmp 256,d0
 beq 7f
 pair 0
 ret [d2,d3,a2,a3],28
7:
 pair 1
 ret [d2,d3,a2,a3],28

.macro frow off oy dy                 /* the first frame's row 2 floor((Y - 2 \oy) / 4) + \oy + 2 \dy, kept in
                                         the frame by steps of 2, unpacked to a2 + \off */
 mov (8,sp),d0
.if \oy
 add -2,d0
.endif
 asr 2,d0
 add d0,d0
.if \oy
 inc d0
.endif
.if \dy
 add 2,d0
.endif
1:
 cmp 0,d0
 bge 2f
 add 2,d0
 bra 1b
2:
 cmp 3904,d0
 blt 3f
 add -2,d0
 bra 2b
3:
 mov d0,d1                            /* 8320 B a frame row */
 asl 13,d0
 asl 7,d1
 add d1,d0
 mov (4,sp),d1
 add d1,d0
 mov (q_tab),d1
 add d1,d0
 mov d0,a0
 mov a2,a1
 add \off,a1
 call unp,[d2,d3],12
 mov a2,a0
 add \off,a0
 mov (4,sp),d0
 cmp -1073741840,d0
 bne 4f
 movhu (80,a0),d1                     /* the first strip: pixels 10, 11 also as 8, 9 and 6, 7 */
 movhu d1,(64,a0)
 movhu d1,(48,a0)
 movhu (90,a0),d1
 movhu d1,(74,a0)
 movhu d1,(58,a0)
 bra 5f
4:
 cmp -1073733840,d0
 bne 5f
 movhu (1664,a0),d1                   /* the last strip: pixels 208, 209 also as 210, 211 and 212, 213 */
 movhu d1,(1680,a0)
 movhu d1,(1696,a0)
 movhu (1674,a0),d1
 movhu d1,(1690,a0)
 movhu d1,(1706,a0)
5:
.endm

frw:                                  /* call frw,[d2,d3,a2,a3],28: d0 = Y, d1 = the strip's offset in a frame
                                         row, a0 = 3712 B: the first frame's four rows around Y (`unp`'s
                                         layout): +0 / +1856 the rows of Bayer row 0, +4 / +1860 those of Bayer
                                         row 1; a pair that the buffer holds already (`mot`'s S +328 / +332)
                                         is kept. (4,sp) the offset, (8) Y */
 mov d1,(4,sp)
 mov d0,(8,sp)
 mov a0,a2
 asr 2,d0
 add d0,d0
 mov (3712+328,a2),d1
 cmp d1,d0
 beq 6f
 mov d0,(3712+328,a2)
 frow 0,0,0
 frow 1856,0,1
6:
 mov (8,sp),d0
 add -2,d0
 asr 2,d0
 add d0,d0
 inc d0
 mov (3712+332,a2),d1
 cmp d1,d0
 beq 7f
 mov d0,(3712+332,a2)
 frow 4,1,0
 frow 1860,1,1
7:
 ret [d2,d3,a2,a3],28

.macro vr0 o s                        /* (\s,sp) = 4 x the pixel at \o of a0 (row weight 0) */
 movhu (\o,a0),d2
 asl 2,d2
 mov d2,(\s,sp)
.endm

.macro vrt o s                        /* (\s,sp) = 4 x the pixel at \o of a0 + the row weight d3 x (the pixel
                                         below - it) */
 movhu (\o,a0),d2
 movhu (\o+1856,a0),d0
 sub d2,d0
 mul d3,d0
 asl 2,d2
 add d2,d0
 mov d0,(\s,sp)
.endm

bl2:                                  /* call bl2,[d2,d3],28: d0 = the row weight (0 .. 3 quarters), d1 = the
                                         column in half pixels from the strip's offset of a pair's first cell
                                         less 2 a1, a0 = a colour's upper row in `frw`'s buffer, a1 = the
                                         colour's Bayer column (0, 1): d0 / d1 = the colour's value at the first
                                         / second cell (2 half pixels further), bilinear from its four nearest
                                         pixels, in rows a0 and a0 + 1856 and of the colour's columns
                                         c = 2 floor(d1 / 4) + a1, c + 2, c + 4: (4,sp) / (8) the first two
                                         x 4 interpolated between the rows */
 mov d0,d3
 mov d1,d2
 and 3,d1
 asr 2,d2
 add d2,d2
 add a1,d2
 mov d2,d0                            /* `unp`: pixel n at 8 n, the odd ones 2 B further */
 asl 3,d0
 btst 1,d2
 beq 1f
 add 2,d0
1:
 add d0,a0
 cmp 0,d3
 bne 4f
 vr0 0,4
 vr0 16,8
 bra 5f
4:
 vrt 0,4
 vrt 16,8
5:
 mov (8,sp),d0                        /* the first cell: c, c + 2 */
 mov (4,sp),d2
 sub d2,d0
 mov d0,a1
 mul d1,d0
 asl 2,d2
 add d2,d0
 cmp 2,d1
 bcc 2f
 mov a1,d2                            /* the second, weight + 2 < 4: c, c + 2 */
 add d2,d2
 add d0,d2
 bra 3f
2:
 mov d0,a1                            /* the second, weight - 2: c + 2 and, with a weight, c + 4 */
 add -2,d1
 bne 6f
 mov (8,sp),d2
 asl 2,d2
 bra 8f
6:
 movhu (32,a0),d0
 cmp 0,d3
 beq 7f
 movhu (1888,a0),d2
 sub d0,d2
 mul d3,d2
 asl 2,d0
 add d2,d0
 bra 9f
7:
 asl 2,d0
9:
 mov (8,sp),d2
 sub d2,d0
 mul d1,d0
 asl 2,d2
 add d0,d2
8:
 mov a1,d0
3:
 add 8,d0
 asr 4,d0
 add 8,d2
 asr 4,d2
 mov d2,d1
 ret [d2,d3],28

unp_e:                                /* call unp_e,[d2,d3],12: as unp, the even pixels only */
 mov 22,d2
1:
 mov (a0),d0
 mov d0,d1
 and 4095,d1
 movhu d1,(a1)
 lsr 24,d0
 mov (4,a0),d3
 mov d3,d1
 and 15,d1
 asl 8,d1
 or d1,d0
 movhu d0,(16,a1)
 lsr 16,d3
 and 4095,d3
 movhu d3,(32,a1)
 mov (8,a0),d0
 lsr 8,d0
 and 4095,d0
 movhu d0,(48,a1)
 mov (12,a0),d0
 and 4095,d0
 movhu d0,(64,a1)
 add 16,a0
 add 80,a1
 add -1,d2
 bne 1b
 ret [d2,d3],12

unp_o:                                /* call unp_o,[d2,d3],12: as unp, the odd pixels only */
 mov 22,d2
1:
 mov (a0),d0
 lsr 12,d0
 and 4095,d0
 movhu d0,(10,a1)
 mov (4,a0),d0
 mov d0,d3
 lsr 4,d0
 and 4095,d0
 movhu d0,(26,a1)
 lsr 28,d3
 mov (8,a0),d0
 mov d0,d1
 extbu d1
 asl 4,d1
 or d1,d3
 movhu d3,(42,a1)
 lsr 20,d0
 movhu d0,(58,a1)
 mov (12,a0),d0
 lsr 12,d0
 and 4095,d0
 movhu d0,(74,a1)
 add 16,a0
 add 80,a1
 add -1,d2
 bne 1b
 ret [d2,d3],12

rst:                                  /* call rst,[],0: a0 = ctx, a1 = B; uses d0 */
 movhu (194,a0),d0
 cmp 4108,d0
 bne 1f
 movhu (236,a0),d0
 cmp 0,d0
 beq 1f
 clr d0
 movhu d0,(236,a0)
 mov d0,(60,a0)
 mov d0,(64,a0)
 mov d0,(68,a0)
 mov d0,(72,a0)
 mov d0,(76,a0)
 mov d0,(80,a0)
 mov d0,(84,a0)
 mov (15632,a1),d0
 movhu d0,(194,a0)
1:
 mov 1,d0
 mov d0,(15668,a1)
 retf [],0

grp:                                  /* call grp,[],0: a1 = B, a2 = ctx, a3 = cap; uses d0..d3, a0 */
 mov (28,a2),d0
 mov a3,d1
 cmp d1,d0
 bne j_out
 movhu (194,a2),d1
 cmp 4097,d1
 bne j_out
 mov 24776,a0
 add a3,a0
 movbu (a0),d1
 cmp 20,d1
 bne j_out
 movhu (236,a2),d1
 cmp 0,d1
 bne j_out
 mov (15668,a1),d1                    /* 0 or 1: no ctx grouped */
 cmp 1,d1
 bhi j_out
 mov 1,d2                             /* k: handle 0x4f00 + k */
j_k:
 mov 1646514576,a0                    /* the table entry of ID 1 */
 mov 1,d3                             /* the ID */
j_i:
 movhu (a0),d1
 cmp 7,d1
 bne j_n
 movhu (2,a0),d1
 mov 20224,d0
 add d2,d0
 cmp d0,d1
 beq j_f
j_n:
 add 24,a0
 inc d3
 cmp 26,d3
 bne j_i
 bra j_out
j_f:
 mov d2,d0
 asl2 d0
 add a1,d0
 mov d0,a0
 mov d3,(15632,a0)                     /* B+15632 + 4k */
 inc d2
 mov (15628,a1),d0                    /* the burst's frames */
 inc d0
 cmp d0,d2
 bne j_k
 mov (15636,a1),d0
 mov (56,a2),d1
 cmp d0,d1
 bne j_out
 mov 2,d2
j_c:
 mov d2,d0
 asl2 d0
 mov d0,d3
 add a1,d0
 mov d0,a0
 mov (15632,a0),d1
 mov d3,d0
 add a2,d0
 mov d0,a0
 mov d1,(52,a0)                       /* Handle[k - 1] */
 inc d2
 mov (15628,a1),d0
 inc d0
 cmp d0,d2
 bne j_c
 mov (15628,a1),d0
 movhu d0,(236,a2)
 movhu (194,a2),d0
 mov d0,(15632,a1)
 mov 4108,d0
 movhu d0,(194,a2)
 mov a2,d0
 mov d0,(15668,a1)
 clr d0
 mov d0,(15960,a1)                    /* no file path of this burst yet */
 mov d0,(15964,a1)
 mov a1,a0
 add 16000,a0
 movbu d0,(a0)
j_out:
 retf [],0

 .balign 4

blob_data:
q_tab:                                /* per frame: its raw buffer, its row offset, 8 x its cell offset (cell 0 of a
                                         strip buffer is 16 cells before the strip); cell rows Y even, then odd */
 .long 0xb0000000
 .short 0, 48
 .long 0xb3df4000
 .short -1, 64
 .long 0xb7be8000
 .short -1, 40
 .long 0xb9ae2000
 .short -2, 40
 .long 0xb1efa000
 .short 1, 64
 .long 0xb5cee000
 .short -1, 56
 .long 0xbb9dc000
 .short -2, 56
 .long 0xbd8d6000
 .short -2, 64
g_map:                                /* per kind of cell (Y & 3, then the cell's parity, even first): q_tab's
                                         frame of its green sample, then the four of its red or blue mean */
 .byte 3, 0, 3, 4, 7
 .byte 0, 0, 3, 5, 6
 .byte 4, 4, 5, 2, 3
 .byte 5, 4, 5, 1, 0
 .byte 2, 1, 2, 4, 7
 .byte 1, 1, 2, 5, 6
 .byte 7, 6, 7, 2, 3
 .byte 6, 6, 7, 0, 1
seg_m:                                /* a digit's segments: bit n = entry n of seg_g */
 .byte 0x3f, 0x06, 0x5b, 0x4f, 0x66, 0x6d, 0x7d, 0x07, 0x7f, 0x6f, 0
 .balign 4
seg_g:                                /* a segment's x, y in the digit, width, height (none overlap) */
 .long 8, 0, 24, 8
 .long 32, 4, 8, 30
 .long 32, 38, 8, 30
 .long 8, 64, 24, 8
 .long 0, 38, 8, 30
 .long 0, 4, 8, 30
 .long 8, 32, 24, 8
rmode:                                /* the orientation the display is drawn for (`dsp`) */
 .long 1
bopen:                                /* 1 while a draw batch is open (`bop`) */
 .long 0
t_l3:                                 /* MERGING IMAGES */
 .byte 7, 5, 10, 16, 17, 8, 16, 0, 17, 7, 1, 16, 5, 11, 255
t_l1:                                 /* BUSY */
 .byte 2, 13, 11, 14, 255
t_l2:                                 /* DON'T TOUCH THE CAMERA */
 .byte 4, 9, 8, 15, 12, 0, 12, 9, 13, 3, 6, 0, 12, 6, 5, 0, 3, 1, 7, 5, 10, 1, 255
t_l4:                                 /* BUSY n/8 (`fnt` sets n and the frames) */
 .byte 2, 13, 11, 14, 0, 18, 26, 25, 255
font:                                 /* 5 x 7 glyphs, a byte a row, bit 4 the left pixel: space A B C D E H M N O
                                         R S T U Y ' G I 1 2 3 4 5 6 7 8 / */
 .byte 0, 0, 0, 0, 0, 0, 0
 .byte 0x0e, 0x11, 0x11, 0x1f, 0x11, 0x11, 0x11
 .byte 0x1e, 0x11, 0x11, 0x1e, 0x11, 0x11, 0x1e
 .byte 0x0e, 0x11, 0x10, 0x10, 0x10, 0x11, 0x0e
 .byte 0x1e, 0x11, 0x11, 0x11, 0x11, 0x11, 0x1e
 .byte 0x1f, 0x10, 0x10, 0x1e, 0x10, 0x10, 0x1f
 .byte 0x11, 0x11, 0x11, 0x1f, 0x11, 0x11, 0x11
 .byte 0x11, 0x1b, 0x15, 0x15, 0x11, 0x11, 0x11
 .byte 0x11, 0x19, 0x15, 0x13, 0x11, 0x11, 0x11
 .byte 0x0e, 0x11, 0x11, 0x11, 0x11, 0x11, 0x0e
 .byte 0x1e, 0x11, 0x11, 0x1e, 0x14, 0x12, 0x11
 .byte 0x0f, 0x10, 0x10, 0x0e, 0x01, 0x01, 0x1e
 .byte 0x1f, 0x04, 0x04, 0x04, 0x04, 0x04, 0x04
 .byte 0x11, 0x11, 0x11, 0x11, 0x11, 0x11, 0x0e
 .byte 0x11, 0x11, 0x0a, 0x04, 0x04, 0x04, 0x04
 .byte 0x04, 0x04, 0x08, 0, 0, 0, 0
 .byte 0x0e, 0x11, 0x10, 0x17, 0x11, 0x11, 0x0f
 .byte 0x0e, 0x04, 0x04, 0x04, 0x04, 0x04, 0x0e
 .byte 0x04, 0x0c, 0x04, 0x04, 0x04, 0x04, 0x0e
 .byte 0x0e, 0x11, 0x01, 0x02, 0x04, 0x08, 0x1f
 .byte 0x1f, 0x02, 0x04, 0x02, 0x01, 0x11, 0x0e
 .byte 0x02, 0x06, 0x0a, 0x12, 0x1f, 0x02, 0x02
 .byte 0x1f, 0x10, 0x1e, 0x01, 0x01, 0x11, 0x0e
 .byte 0x06, 0x08, 0x10, 0x1e, 0x11, 0x11, 0x0e
 .byte 0x1f, 0x01, 0x02, 0x04, 0x08, 0x08, 0x08
 .byte 0x0e, 0x11, 0x11, 0x0e, 0x11, 0x11, 0x0e
 .byte 0x01, 0x01, 0x02, 0x04, 0x08, 0x10, 0x10
f_path:
 .asciz "C:\\EP7MOD\\HR000000.ORF"
f_mode:
 .asciz "wd"
f_modw:
 .asciz "w"
f_modr:
 .asciz "r"
