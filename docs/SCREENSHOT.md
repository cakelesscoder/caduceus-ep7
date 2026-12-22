# screenshot: a button that saves the screen's overlays

Status: checked statically (`patches/screenshot/verify.py`, with a model run of the routine). On one E-P7 a
button's press writes the file on a menu page, and the right arrow key's press writes it in live view; the Button
Function lists show the entry. A live view file holds the shooting information, the F-number, the exposure
compensation and the histogram as on screen (seen with an earlier build of the same routine). Playback and the
Super Control Panel are not tested.

## Use

Button Function: assign **Screenshot** to a button (Fn / REC / AEL) or an arrow key. A press of a button, in any
screen, or of the arrow key in a shooting screen, writes one 24-bit BMP of 800 x 600 into
the card's current directory, named after the tick counter (8 hex digits, e.g. `0A1B2C3D.BMP`). It holds what the
camera draws itself: menus, the shooting information, grid, AF frame, histogram. The live view or playback picture
under the overlays is not in it: the overlays are laid over black.

## What the stock firmware has

- The overlays are three layers of two buffers each (one shown, one drawn into), 8 bit a pixel, 896 B a row, 800 x
  600 used. The six buffers lie 537600 B apart from 0xafcec800; the stock dump's table 0x606dd2c0 gives each its
  palette: layer 0 palette 2 (256 colours), layer 1 palette 1 (32), layer 2 palette 0 (32). The palettes' entries
  {R, G, B, x} are at 0x622f8304, 0x622f8b04, 0x622f8c04 (pointers at 0x60ee3cb4).
- A palette entry is {R, G, B, alpha}, alpha 0 .. 31 (31 opaque). The stock dump writes the entry's four bytes
  into the BMP's palette, so its files show them. On one E-P7 in live view (six dumps of one screen):
  - layer 0 (256 colours): the shooting information and grid; its background index 255 and index 0 have alpha 0,
    the grid's grey alpha 25, text 31 with edges of 8 .. 17;
  - layer 1: a black of alpha 17 behind the F-number and exposure compensation, else index 31 / 0 / 255, all of
    alpha 0;
  - layer 2: the battery mark and the histogram; the histogram's box is a black of alpha 19.
  Taking layer 1 as the lowest, then layer 0, then layer 2 gives the screen as seen; with layer 1 over layer 0
  the two values come out at half brightness [I: the order is from that, not from the display's registers].
- GPIInitPlatform (0x60d115d4) clears each layer with its last colour (31, or 255 for the 256-colour layer) and
  gives that index to setTransparent (0x6079a60d).
- The back buffer's index is the byte 0x61fb2938 (docs/RE_DRAW_PLUGIN.md §2.3).
- The console command `sync dp osd ADDRESS` (0x605bd9e9) writes one buffer as an 8-bit BMP of 896 x 600
  (`OSD11.BMP` .. `OSD32.BMP`), `sync dp img 0|1` the picture layer as a 32-bit BMP (`IMG*.BMP`; in live view its
  size is 0 and the file is a bare header). Both end in `file memdump NAME ADR LEN` (0x60c4ec4e).
  Camera-tested on one E-P7: layer 0 holds the shooting information, layer 2 the battery mark and the raw
  histogram, layer 1 was empty.

- A button's action runs only in the shooting screens. The key's event reaches the application in every screen:
  with a menu page open the console trace shows the movie button's press as `appevent::Wait_Event .. [0200120A]`.
  The event wait is 0x602c7f18; it passes each event through a filter (0x602c88a6) before returning it. The table
  0x60a690f0 pairs events with key codes ({u32 event, u32 key code} x 64; press 0x0200xxxx, release 0x0201xxxx):
  0x02001208 = 15 (Fn1), 0x02001209 = 16, 0x0200120a = 11 (movie), 0x02001205 = 12 (INFO), 0x02000089 = 9 (MENU).
  The key table 0x60f389a8 gives the settings: 15 = 47, 16 = 49, 11 = 48.

## What the layer does

`patches/screenshot/build.py BASE.json --out NEW.json`, after custom_modes and ae_bkt.

- The event wait's store of the event and its call of the filter (7 B at 0x602c80fb) become `call sc_evt`. `sc_evt`
  does both, and for the filtered event 0x02001208 / 9 / a reads setting 47 / 49 / 48: with 385 there it calls
  `shot`. The event goes on unchanged.
- The function code 385 (action 21, DIAL_LOCK, class 2) has its own entry in the class-2 jump table 0x60f48ed4, and
  no setting's list has the code. The layer points the entry at `sc_case` (`sc.s.in`, 495 B at 0x607d7408, claim
  0x607d7400 - 0x607d7600 in the dead `sdk api` handlers). The arrow keys' events are not taken in the event wait,
  as the arrows move through the menus: `sc_case` calls `shot` when setting 51 or 53 holds 385, so an arrow key
  writes in the shooting screens only.
- `shot` takes a buffer of 54 + 1440000 B from the pool the stock picture dump uses, writes the BMP header and the
  rows from the last up. A pixel starts black; layer 1, layer 0 and layer 2 are laid over it in that order, each
  from the buffer on screen (buffer 1 - the byte 0x61fb2938) through its palette: alpha 0 leaves the pixel, else
  each channel c becomes c + ((the entry's - c) x a >> 5) with a = alpha + (alpha >> 4). Then the stock
  `file memdump` call, and the buffer is freed. No buffer: nothing is written.
- 385 is offered as "Screenshot" before Off for settings 47 / 48 / 49 (and 56 with lens_fn when its list has
  room) and, with btn_arrows, in the arrow keys' list (settings 51 / 53) while it has room.
- The code's picker label, help and two value labels are spare entries of the moved label tables
  (`patches/btn_labels`, docs/BUTTONS.md "Label tables"): label kind 5, the layer's texts. No stock entry changes.

## Open

- The layers' order is inferred from one screen's dumps.
- `shot` runs in the application's task, before the screen has handled the key; the stock dump runs in the
  console's. The screen does not react for the time of the write.
- The shooting screens' release and long-press handlers (0x60ce11eb, 0x60ce129b; words in the states' tables) look
  the key's action up again (0x60cc872f) and act on 19, 20, 21 and 32 outside the class-2 jump table. For action
  21 the release only logs; the long press toggles setting 385 (the dial lock), and its event comes from the timer
  that the stock press handler 0x60ce1103 starts, which `sc_case` does not call. For action 19 (code 15130,
  Underwater mode) the release acts on the mode: a build of this layer on that code left the camera in underwater
  mode after presses.
- With Screenshot on a button and on an arrow key, the button's press in a shooting screen writes two files.
- The action's conditions (0x60cce3dc; DIAL_LOCK's record) decide where the arrow key's press arrives; they are
  not decoded.
- No state is excluded: a press while pictures are being written, or in a movie, writes too. With the dial on
  Movie the movie button records whatever its setting (0x60cc8a49); with Screenshot there it also writes a BMP.
- `sc_evt` runs for every event of the application. A fault in it shows at power-on.

## Camera test

1. Assign Screenshot to a button. Press it in live view, on a menu page, in the Super Control Panel, in playback.
2. On the card: one BMP a press, not two. Does it open, is the picture complete (not half drawn), are the colours right?
3. Does the histogram or battery mark lie over the information as on screen?
