# raw_hist: a histogram of what the raw file will hold

> **Not in release builds (from v0.38.1).** On the camera, with the RAW or ETTR histogram on screen, a High Res or
> ND shot left the camera stuck in live view after its merged file was written (v0.38, withdrawn; and again with
> the file load moved to the half-press, so the cause is the blob running in the histogram's draw around the end
> of a merge, not the load). The layers `raw_hist` and `hist_menu` stay in the repository and are not in the release
> chain. `ettr` does not depend on them.

Status: checked statically (`patches/raw_hist/verify.py`). On one E-P7 the forecast is drawn in A and in M, with the
clipping line and the stop marks.

The stock histogram counts the processed picture on its way to the display, so picture mode, contrast and white
balance shape it. This layer lets a card blob replace its bars. The blob in this directory draws a forecast of the
raw file from the live view metering: where each of the camera's 324 metering zones will sit below the raw file's
clipping point for the exposure the shot will use.

## Use

1. Build with the layer (`patches/raw_hist/build.py BASE.json --out NEW.json`) and flash.
2. `python3 -I patches/raw_hist/blob.py RAWHIST.BIN`, copy the file to `EP7MOD/` on the card.
3. Shooting screen, histogram on (INFO). The bars are the forecast: 8 EV wide, 16 bars a stop. The full-height
   line near the right edge is the raw file's clipping; the short marks left of it are one stop apart. The gap
   between the rightmost bar and the line is the headroom. A block right of the line means zones at or above
   clipping; it grows with their number. Zones more than 7.7 stops below clipping are not drawn.

Without the file the stock histogram is drawn. The file is looked for once per power-on, at the first half-press
of the shutter button, where `AP.BIN` and `HIGHRES.BIN` are loaded: until then the histogram is the stock one.
Drawing the histogram never touches the card.

## Menu (the hist_menu layer)

`patches/hist_menu/build.py BASE.json --out NEW.json` (after raw_hist and spot_af; data only) adds the row
**Histogram** at the end of Custom Menu page C2:

| Value | Shows |
|---|---|
| Standard | the stock histogram |
| RAW | the forecast of the raw file |
| ETTR | the forecast with the clipping line, the stop marks and the clipping warning |

The default is Standard; the choice is saved and reset as any setting. It is setting 1076, a stock setting no menu
of this body lists; its one reader, in the exposure code, reads setting 1075 once spot_af is built, which is why
this layer needs it. Its validator record gets the values 0, 1, 2. The row takes the Custom Menu C pages' record of
row 318 (Histogram Settings) and, in list A and in the Custom Menu viewer's table of value-column types
(0x61161214; a row without an entry there gets a bare value box in place of the drop-down list), the entries of
row 310 (Mode Guide), rows the pages carry and this body does
not list. A main menu tab draws seven rows at most, so the row is on a Custom Menu page. The values are
the stock strings "Standard" and "RAW" and the literal "ETTR". The blob reads the
setting's bank byte itself and only when it finds 1076 in the pages' list A (0x6114ae4c); without this layer the
blob draws the raw histogram with its marks whenever the file is on the card. Status: static checks
(`patches/hist_menu/verify.py`); on one E-P7 the row shows its three values.

## Limits

- 324 zone averages, not pixels: a small blown highlight disappears in its zone.
- One brightness per zone, no colour channels. The clipping mark was fitted to the green channel; a strongly
  coloured light can clip red or blue earlier.
- A zone outside what live view's own exposure can measure sits at the end of its range, so it is "at least" or
  "at most" that far from clipping. This matters when live view does not follow the shot's exposure (long
  exposures, Live View Boost).
- The clipping mark (870) comes from one hand-held comparison with a raw file: good to about 0.4 EV.

## How it works

| Part | Where | Size | What it does |
|---|---|---|---|
| `rh.s.in`, drawing | 0x607e4570 (section 5, dead `sdk api` handlers) | 56 B | `rh_hg`: the stock data fetch, then `rh_do`; `rh_do`: with the card table P and a block at P+880, calls the blob with the bar buffer. No file call, no malloc / free, no CRC |
| `rh.s.in`, loader | 0x607e45a8 | 198 B | `rh_ap`: the call ap_post made (ap_load, or high_res's hr_ap), then `rh_ld`; `rh_ld`: opens the file, reads it into a 4096-B block, checks the header (magic, build ID, size, CRC-32), stores the block at P+880 or frees it |
| site | 0x60e9edca | 7 B | the fetch in guiDrawHistogram::draw_shooting -> `jmp rh_hg` |
| site | 0x601df730 | 5 B | ap_post's once-per-power-on call (first half-press, HLS_EVENT) -> `jmp rh_ap` |
| `blob.s` -> `EP7MOD/RAWHIST.BIN` | a 4096-B heap block | 288 B | fills the bars |

The file: a 16-byte header, then the code. The header is `RWH1`, the build ID (stock main's ID and the loader's
source, `build.build_id()`), the file's size and the CRC-32 of the bytes after the header; `rh_ld` takes the file
only when all four match and the file is smaller than the block, as high_res takes `HIGHRES.BIN`. Any other file
(cut short, changed, built for another firmware layer, larger than 4095 bytes) is not run: the block is freed and
the stock histogram is drawn until the next power-on.

The blob contract: the code is position-independent, is entered by `calls` with a0 = the bar buffer through the
block's cached alias, keeps d2, d3, a2, a3 and returns with `rets`. `blob.py` assembles a source at two addresses
and rejects it when the bytes differ or a branch leaves the blob, then writes the header. Another blob with this
contract can be built with `blob.py` and loaded in its place.

Two contexts. The card is read in HLS_EVENT only, on the first half-press of a power-on, as every other card file of
this firmware: ap_post (ap_custom) runs its loader call once per power-on with the card table P valid (so all nine
sections are loaded); the layer puts `jmp rh_ap` over that call, and `rh_ap` makes the call as it was (AP.BIN and,
with high_res, HIGHRES.BIN, in that order and unchanged), then `rh_ld`, then goes on with ap_post's tail. P+880 is 0
until then, 1 when there is no usable file (one failed `fopen` when there is none), else the block, written in one
word store after the last check. The histogram's task only reads that word: 0 or 1 is the stock histogram. v0.38
read the file from the histogram's task at the first histogram after P was valid, which could fall right after a
capture, while the record task and FILECLBK were busy (file calls are synchronous requests to FILECLBK with no
timeout, docs/FIRMWARE_GUIDE.md section 8).
P+880 is outside P+0..815, which the looks loader writes: BUNDLES.BIN at +0..679 and the eight look names'
staging copy at +688..815, which stays after the load (a build check).

## Firmware facts

| What | Where | Notes |
|---|---|---|
| Shooting histogram drawer | 0x60e9ed8e | fetches through the shooting interface's vtable +20 into a buffer at its frame's +24; from +4 two series of 128 words, a bar's height 0..64 (`(height x value) >> 6` in 0x60e9f80c) |
| Hardware histogram | display block (registers HIST1..3 beside GAM, TVTFT, HILIGHT) | every source it offers is the processed picture |
| Metering contexts | 0x62293d98, 4 x 480 B; masks 0x62293d44 | the last four live view frames; +112 the zones as measured, +116 clamped to the metering's working range |
| Zones as measured | 0x62294518 + 648 x context | 18 x 18 s16, APEX brightness in 1/256 EV; covers about 5..96 % of the frame's height and 2..98 % of its width; flat at a ceiling where live view's exposure saturates |
| Clamped copy | 0x62294f38 + 648 x context | bv_std - 921 .. bv_std + 691 + drange_offset; what `exp movie bvall` and `exp movie clip` print |
| The shot's exposure | 0x622959dc, 76 B | s16: +0 tv + av - sv with the compensation (a placeholder, 0x7eee, in M), +2 the metered brightness, +6 tv, +10 sv, +14 av, +16 the compensation; kept current while framing |
| Raw clipping | tv + av - sv of the three fields above, plus 870 | green channel, one comparison at ISO 6400 |
| Console | `exp movie clip`, `exp movie bvall`, `exp movie mode`, `sys mdump ADDR SIZE` | print the map, the exposure state, memory |

## Build, check

```
python3 -I patches/raw_hist/build.py releases/v0.37/edits.json --out generated/raw_hist/edits.json
python3 -I patches/raw_hist/verify.py releases/v0.37/edits.json generated/raw_hist/edits.json
python3 -I patches/raw_hist/blob.py RAWHIST.BIN
```

The layer needs ap_custom (the card table P and `ap_P`) and extras_pages (its cut makes the `sdk api` handlers dead
code). Without high_res it hooks ap_post's call of ap_load; in a chain with high_res it builds after it and hooks
the call of hr_ap.
