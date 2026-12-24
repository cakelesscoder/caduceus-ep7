# ettr: a button that exposes to the right

Status: checked statically (`patches/ettr/verify.py`). On one E-P7, on the right arrow key with a dim scene at
ISO 6400: the compensation goes from 0.0 to +2.3 (EV step 1/3), the display shows it, and the raw histogram's
rightmost bar moves from about 3 stops below the clipping line to just left of it. The raw file and a clipping
scene are not checked.

## Use

Button Function: assign **ETTR** to a button (Fn / REC / AEL, an arrow key, or Lens Fn with lens_fn). In P, A and S a press sets
the exposure compensation so that the brightest metering zone sits 0.3 EV below the raw file's clipping, rounded
down to the EV step. A second press after live view has settled refines it: a scene that clips in live view reads
as at least clipping, so the first press may take back too little.

In M the compensation changes only what Auto ISO does; with a fixed ISO a press has no effect on the exposure.

## What it does

`patches/ettr/build.py BASE.json --out NEW.json`, after custom_modes and ae_bkt.

- The function table has the code 3473 with the action 6 (`MYSET_4`, class 2). The class-2 jump table 0x60f48ed4
  (index action - 1, read at 0x60ce02c1) sends actions 3 - 6 to the custom mode handler; this body has three custom
  modes. The layer points action 6's entry at `et_case` (`et.s.in`, 212 B at 0x607d7008, claim 0x607d7000 -
  0x607d7200 in the dead `sdk api` handlers).
- `ettr` reads what the raw histogram reads (docs/RAW_HIST.md): the 324 zones of the newest metering context and the
  shot's tv + av - sv; the raw clipping is 870 above it. New compensation = setting 2 + (clipping - brightest zone)
  - 77, down to the EV step (setting 64), at most +-5 EV, written through the menus' setter 0x60ccf98c as the
  AF Limiter button's action writes its setting.
- 3473 is offered as "ETTR" before Off in the lists custom_modes extends and, with btn_arrows, in the arrow keys'
  list (settings 51 / 53) while it has room. No setting's list has 3473.
- The code's picker label, help and two value labels are spare entries of the moved label tables
  (`patches/btn_labels`, docs/BUTTONS.md "Label tables"): label kind 5, the layer's texts. No stock entry changes.

## Limits

The raw histogram's: zone averages, not pixels (a small highlight inside a zone is not seen); the green channel's
clipping; the clipping mark from one comparison, good to about 0.4 EV; live view must follow the shot's exposure
(not with long exposures or Live View Boost).

## Camera test

1. Assign ETTR to Fn. A mode, a scene with a bright area, exposure compensation 0.
2. Press Fn. Does the compensation change, and does the display show the new value?
3. RAW + raw histogram (ETTR mode): after the press the rightmost bar should sit just left of the clipping line.
4. Take the shot: in a raw editor the brightest area should be close to, not at, clipping.
5. Point at a scene that clips, press: the compensation should go down; press again until it stops changing.
