# Dual I.S. with a Panasonic lens: research notes

Firmware 1.1. Addresses are for the decoded main, base `0x60020020`. Camera tests: piratenpanda, with the Panasonic
Lumix G Vario 35-100mm f/4-5.6 (H-FS35100, lens firmware 1.3, no stabiliser switch).

There is no patch behind this document. It records how the body and a Panasonic lens stabiliser can be run together,
what was measured, and where the work stops. With this lens the body alone gives the sharpest pictures.

## Result

Stills at 100mm, 1/13 s, ISO 200, f/9, hand-held, ten frames per setting. Edge sharpness = the steepest text edges
against the edge contrast, centre half of the raw frame, per axis; higher is sharper.

| Setting | Horizontal (mean) | Vertical (mean) | Frames with both axes above 0.30 |
|---|---|---|---|
| Body alone (stock) | 0.45 | 0.37 | 7 of 10 |
| Shared 50/50, lens share resent before every frame | 0.34 | 0.39 | 2 of 10 |

The same pair at ISO 800, f/18, the share set once: body alone 0.40 / 0.37 (10 of 10), shared 0.28 / 0.32 (4 of 10).

Live view at 14x, 100mm, the image tracked against the on-screen markers: drift within half a second, median, in
percent of the AF frame's width, horizontal / vertical:

| Setting | Drift |
|---|---|
| Body alone | 46 / 51 |
| Lens on pitch and yaw, body on roll and shift | 77 / 68 |
| Shared, lens 50%, body 50% | 57 / 68 |
| Shared, lens 25%, body 75% | 38 / 56 |
| Lens 25%, body 25% | image wanders and smears |

Ten-second hand-held clips differ by about a third between takes, so the clips rank the settings only roughly.

Not measured: exposures of 1/2 s and longer, where the body alone runs out of travel, and focal lengths above 100mm.

## Stock behaviour

### Which stabiliser runs

- The IS selector `0x6054c12c` sets `is#type` (`0x622351b6`: 0 body, 1 lens), `is#lens#en` (`0x622351b9`),
  `is#lens#act` (`0x622351ba`) and `is#lens#typ` (`0x622351bb`).
- The lens record's byte +9432: bit 0 the lens has a stabiliser, bit 1 it has a switch, bit 2 the switch is on.
- A lens without a switch stabilises only with Lens I.S. Priority on. That is setting 490, key `0xdeb1`. The E-P7
  has no menu row for it and it reads 0.
- Key `0xdeb1` has four readers: the selector (`0x6054c173`), the lens stabiliser mode (`0x600f84b9`), the
  stabiliser task's flags (`0x6010a043`) and the shot parameters (`0x6028d0b9`).
- The lens stabiliser mode `g_lens_is_mode` (`0x621d1388`) is decided by `0x600f84b9`. A change is sent to the lens by
  `0x601f03df`.

### The body's correction mode

`0x6010a631` returns the mode byte of the stabiliser chip's start command. It is an axis mask: bits 0 and 1 are pitch
and yaw, bit 2 is roll, bits 3 and 4 are the two shifts. The stock values are 13, 22 and 31 for the three IS modes.
`bc dbginfo` prints the value in use as `corr_mode`.

Measured: with the lens stabilising, mask 7 gives two systems working against each other; mask 28 (roll and shifts)
does not.

### Sync IS is compiled in and switched off

- `0x601f0807` returns a constant 0. 31 call sites compare its result with 1.
- In the E-M5 III's firmware 1.7 the same check is `0x60206422`. It tests the lens record's +1088 bit 29, which
  Olympus Sync IS lenses set.
- The stabiliser code is otherwise the same in both bodies. Neither sends chip parameters for Sync IS: the body's
  share goes in the start command's ratio bytes.
- The E-M5 III computes a ratio per axis (`0x6010558b`). The E-P7 has one ratio byte for both axes (`0x621d190a`,
  computed at `0x600fd114`, read by `0x600fd1d6`).

## The body's pitch and yaw share

The stabiliser chip corrects a part of pitch and yaw when two things are set together:

- bit 1 of the flags byte in command 24's block (`0x621db3e4` +0). Stock sets it only while `blcis_mode`
  (`0x621db0fd`) is non-zero: `0x60113eb6`. `0x6011476c` builds the flags without it.
- the ratio bytes, 128 = all of it. Stock writes 128 at `0x60112840` (start request), `0x60114741` (command 24's
  block, +6 and +7), `0x60113e72` (its update), `0x6010fc82` (start command sender) and `0x60114873` (start block).

Measured with the 35-100 and the lens stabiliser off:

| Flag bit 1 | Ratio | Result |
|---|---|---|
| clear | 0 | stabilised as stock; the maker note's pitch and yaw fields are non-zero |
| set | 0 | no pitch and yaw correction in live view and in the picture; the fields are zero |
| set | 64 | correcting; used for the shared tests |

The ratio bytes alone change nothing. `bc getprm` for tags `0x40`–`0x5f` and `0xf0`–`0xff`, and `bc getprm2` for
`0x4c` and `0xf0`–`0xfe`, show no gain pair: the E-M1's chip parameters (`0x4c`, `0xf7`, `0xf8`) do not exist here.

The maker note's stabiliser block (Olympus FocusInfo, tag `0x1600`) shows the state of a frame: byte 3 is `0x01` with
the body alone and `0x19` with the lens stabilising, and the four 16-bit values at bytes 55–62 are zero when the body
does not correct pitch and yaw.

## The lens bus

- One request is in flight at a time (pointer `0x621d0b18`). `0x602045f6` runs a request and reports an error when
  another is in flight.
- A wire command is four bytes: group, code, argument low, argument high.
- `0x601eed25` is the driver's query call: a number below 100 and a 16-bit argument go in, the first four reply bytes
  and a status come back through a callback. `0x601eecde` is the waiting form.
- The query builder `0x601fc600` takes the wire bytes from a jump table at `0x6020ec48`, 100 entries. Unused numbers:
  10–15, 23–31, 35, 38–47, 49–63, 91–95. A reply for a number without its own case is passed on as its first four
  bytes (`0x601fce57`).
- Every reply lands in one fixed buffer, `0xa268db40` (pointer at `0xa271ca7c`). The status poll overwrites its first
  37 bytes within milliseconds.
- The live-view command builder is `0x601fa778`. Command 96 gives `6080` with a 10-byte payload. Command 102 gives
  `6010` with two more bytes, the lens stabiliser mode and 0. Some `6080` commands carry an eleventh byte.
  `0x601f03df` sends 102 when `0x601f46dc` returns 1, else 96, and only at a mode change.

With the 35-100 the stock body sends, at mount: `b0f2`, `c0f6`, `c0f4`, `c1f9`, `8110`, `60f0`, `b188`, `6010`; then
`6080`, `b188` and `b189` in live view. It sends none of `81ed`, `e0fd`, `e0ff`, `e0fe` or `81ee`.

## What the lens answers

Each of these was sent through the driver's query call, with the wire bytes added to unused numbers.

| Command | Argument | Reply |
|---|---|---|
| `81ed` | 0 | `0x0ce5`: capabilities, with the Dual I.S. 2 bit (bit 2) and the table bits set |
| `e0fd` | `0x0006` | none; status 0 |
| `e0ff`, `e0fe` | `0x01a4` (420 µm) | none; status 0 |
| `81e8` | 0 | `00 00`, `34 34`, `28 28`, then two gains of 994 (0.971 in Q10) |
| `81eb` | 0 | starts `00 08 10 18` |
| `81ea` | 0 | 12 × 32 entries, all 307: 0.30° at every zoom and focus position |
| `81ec` | 1 | header `20 05 00 02`, then 16-bit entries of about 12265 µm |
| `81ee` | 0 | mode byte 0 |
| `81ee` | `0x40`, value | mode byte 0, or `0x40` when a shared-mode `81ee` came before it without an exposure in between |

The lens record's Panasonic fields read `0xc001` (function flags, +35468) and `0x19` (status, +35602).

### The value in `81ee 40 xx`

Measured with the body off pitch and yaw: 0 is as stable as the lens alone, and it gets worse through `0x01`, `0x32`,
`0x64` to `0xc8`. With the value `0x96`, a body share of 25% wanders and a body share of 75% is steady. So on this lens
the value is the part the lens hands over, in half percent. This is the reverse of the lens weight described for
Panasonic bodies (see the sources).

### The split a Panasonic body computes

With the formula and the 600 µm body cap documented for the GX9 and G9, and this lens's tables:

| Focal length | Lens reach on the sensor | Lens share | Mode |
|---|---|---|---|
| 35mm | 183 µm | 23% | body only (below 31%) |
| 52mm | 272 µm | 31% | sharing starts |
| 70mm | 366 µm | 38% | shared |
| 100mm | 523 µm | 47% | shared |

The E-P7's own sensor travel is not known.

## The shared state as tested

Set up by hand, per power-on:

1. The body keeps all five axes, with flag bit 1 and ratio 64.
2. The lens stabiliser runs: key `0xdeb1` = 1, and the selector's branch for a lens without a switch leaves `is#type`
   at 0 so the body stays on.
3. `e0fd 0x0006`, `e0ff` and `e0fe` with 420 µm, `81ee` with mode `0x40` and value `0x64`.
4. The `6010` command at the mode change carries a weight word after its two mode bytes: the value, then `0x80`.

Observations:

- Both stabilisers run in every frame of a series (maker note byte 3 = `0x19`, pitch and yaw fields non-zero).
- Sending `81ee` again before each frame does not change the result.
- The loss against the body alone is on the horizontal axis. The lens's two gains are equal, so they do not explain
  it.
- Sending every `6080` command as `6010` breaks autofocus: the lens focuses, then moves away. The eleventh byte of
  some focus commands ends up behind the mode bytes.

## Not done

- The lens's position reply (`81ee` bytes 1–8, `81ef`) is not read. Panasonic bodies feed it into the sensor's
  position.
- The share goes to the lens at a mode change only, not with every stabiliser start.
- The three byte pairs of `81e8` are not used; their meaning is not known.
- What the stabiliser chip does differently with flag bit 1 set, apart from honouring the ratio, is not known.
- No test with another lens.

## Console

Through the Wi-Fi shell (`PARAMDT/CP000001.CSV`):

| Command | Does |
|---|---|
| `lens ois info` | prints `g_lens_is_mode` and the switch state |
| `lens ssc log` | prints the last lens commands with timing and status |
| `lens com <group+code> <lo> <hi>` | sends one command from the console's list (table `0x6019d2b0`), prints the status and four reply bytes. Hex without `0x`; both arguments are required. **Sends to the lens.** |
| `bc dbginfo` | prints the stabiliser's state. The console has no prompt afterwards. |
| `bc getprm <tag>`, `bc getprm2 <tag>` | read one chip parameter |
| `sys mem_get1`/`2`/`4 <address>` | read memory, through the base shell |
| `sys mdump <address> <size>` | dump memory, 16 bytes per line |

`lens ssc rst`, `lens ssc set`, `bc setprm`, `bc com`, `bc exec` and `sys mem_put*` write. A read at an invalid
address restarts the camera.

## Sources and credits

- **elenhinan/em1-mft-dual-is** (https://github.com/elenhinan/em1-mft-dual-is, at `67bc232`): the Dual I.S.
  implementation for the E-M1 Mark I, firmware 4.6. From it: the approach (both stabilisers on, a body share, the
  mount handshake), the command names and their order, and the E-M1's chip parameters that were looked for here. No
  code from it is used.
- **flickering-star/lumix-firmware-research** (https://github.com/flickering-star/lumix-firmware-research, at
  `c278b9e`, `docs/reference/stabilization/abi.md`): the Dual I.S. protocol as reconstructed from GX9 1.5 and G9 2.7
  body firmware. From it: the `e0fd` parameter rule, the capability bits, the 10-byte layout of `81e8`, the table
  layouts of `81ea` and `81ec`, `81ee` as a stabiliser-start command with its modes, the weight word of `6010`, and
  the split formula with its 31% and 80% limits and the 600 µm cap. No code or text from it is used.
- **fishcu/oly_fw_analysis** (the repository's submodule): the container tool that decodes the firmware images.
- The E-M5 III comparison uses OM Digital Solutions' firmware 1.7 for that body, downloaded from OM's update server
  and decoded locally. No firmware is part of this repository.
