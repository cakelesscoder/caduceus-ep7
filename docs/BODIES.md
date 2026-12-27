# Which other Olympus bodies could run Caduceus?

Status: the **PEN E-P7** is tested here. Other people have ported Caduceus, or built mods in the same family, for
other bodies; each one lives in its owner's repo, with its own install guide, releases and bug reports. **Never flash an
E-P7 build on any other body.** Use the port made for your camera, and report problems there. This page is a map of
what we know, updated as we learn more (last checked 2026-11-29).

## Ports and family projects

**Port owners:** please add your camera to the one shared Control Panel rather than building your own look editor or
code format, so looks and share codes work on every body. See [`CONTROL_PANEL.md`](CONTROL_PANEL.md).

| Body | Project | Owner | Where it stands |
|---|---|---|---|
| **OM-3** | [Caduceus for OM-3](https://github.com/androidfanman/caduceus-om3) | androidfanman | **Released and camera-tested**, latest v0.40.3 (2026-11-23); v0.41 in test versions (beta4, 2026-11-27). Films, HSL on COLOR 1-4, grain, halation and more. Control Panel export supported: vendored at its v0.40.2, which v0.40.3 reads unchanged (`docs/OM3_NOTES.md`) |
| **OM-3** | [Nostalgia-OM](https://github.com/SengokuCola/Nostalgia-OM) | SengokuCola | **Pre-release** fork-v0.2.0 (2026-11-24), built on Caduceus for OM-3: its own film picker and LookLab copy. Reads the OM-3 `LOOKS.BIN`, so the panel's OM-3 export applies |
| **E-M10 Mark IV** | [Caduceus-EM10IV](https://github.com/hessius/Caduceus-EM10IV) | hessius | **Released, camera-tested**, latest v0.3.0 (2026-12-13). Film looks on the ART Filter slots (31) from the shared `LOOKS.BIN` at `EM10MOD/LOOKS.BIN`, with split toning, Glow / Clarity, Halo, grain and base curves. The Control Panel exports it (camera *E-M10 IV*) |
| **E-M10 Mark II** | [Caduceus-EM10II](https://github.com/jbierling/Caduceus-EM10II) | jbierling | **Experimental, runs on one camera**, latest v0.3.0 (2026-12-23) for firmware 1.4. A port of the E-M10 IV port: 30 looks on the Art Filter places and Color Creator, grain, halation, split toning, a manual-lens list. Its release notes say which parts were checked on the camera and which only in an emulator. No export target of its own here yet: its guide says to export for the E-P7 and save the file as `EM10MOD/LOOKS.BIN` (not checked by us) |
| **E-M10 Mark I** | [om10mi-mods](https://github.com/Meghnus/om10mi-mods) | Meghnus | **Released, tested by its owner**, latest version 94 (2026-11-24). Film looks with their own colour, a 12-sector colour editor and a 60-minute video limit. Looks are built into the firmware by its own builder (`.cube` / `.xmp` look tool), not read from a card file, so the panel has no export for it. Uses Caduceus as a design reference |
| **E-M1 Mark II** | [emudojo/caduceus](https://github.com/emudojo/caduceus/tree/omdem12-implement-colors-more) (branch `omdem12-implement-colors-more`) | emudojo | **In progress, first camera runs** (last change 2026-11-14, v0.4c15: card looks load on the camera). Looks from the card, focus stacking on every lens, longer video, 65:24 and 21:9. Its `EM1MOD/LOOKS.BIN` is the E-P7 v3 file, so an E-P7 export copied to `EM1MOD/` is its card file. No public release yet |
| **E-M5 Mark II** | [Olympus-EM5ii-Firmware](https://github.com/yogihybo/Olympus-EM5ii-Firmware) | yogihybo | **Released, camera-tested**, latest v1.2.0 (2026-12-26) for firmware 4.1; v1.3.0 in test versions (alpha 3, 2026-12-27). Reads unmodified E-P7 `LOOKS.BIN` v3/v4 at `E118MOD/LOOKS.BIN`: 12-sector H/S/L, WB shift, colour matrix and base curve, split toning, tone, grain, glow and halation, look names on screen and in EXIF. In 1.2: 29 colour looks and 10 built-in B&W stocks on the Color Creator dial, a look's settings shown and changed on the camera, Preset MF, a focus distance bar and a Custom Features menu. The 1.3 alphas replace the wheel with a list of looks (all 32 of a pack), up to two extra packs, and My Looks, which saves changed looks to the card as an ordinary look pack. Users build the update in their browser from the official E-M5 II 4.1 and PEN-F 3.1 files. The Control Panel exports it (camera *E-M5 II*) |
| **OM-5 Mark II** | [xulfr/caduceus-om5](https://github.com/xulfr/caduceus-om5) | xulfr | **Alpha**, latest v0.2.0-alpha1 (2026-11-20), reported working on its owner's camera. Looks, colour profiles and Live ND32/64. Its own LookLab and `OM5F` card file for now; joining the shared panel is on its roadmap ([its issue #4](https://github.com/xulfr/caduceus-om5/issues/4)) |
| **OM-5** | [tadejs/caduceus-om5](https://github.com/tadejs/caduceus-om5/tree/om5-port) (branch `om5-port`) | tadejs | **Paused** since 2026-11-08. The first five safety steps passed on a camera; no features yet. Notes: [przestaw/OM-5-firmware-patches](https://github.com/przestaw/OM-5-firmware-patches) (research only) |
| **E-PL9** | [epl9-lab](https://github.com/RemeraLl1/epl9-lab) | RemeraLl1 | **Research build, not camera-tested** (last change 2026-11-12). Film looks in place of the Watercolor Art Filters |
| **E-PL9** | [JuiceLee999/caduceus-epl9](https://github.com/JuiceLee999/caduceus-epl9) | JuiceLee999 | **Stalled** since 2026-11-08. A look patch is built, but the camera's updater refuses the file |
| **E-M5 Mark III** | [olympus-firmware-notes](https://github.com/nsud-dev/olympus-firmware-notes) | nsud-dev | **Research only**, active (2026-11-27). A firmware wiki and tools; no builds. The owner has offered to help with a port ([issue #45](https://github.com/cakelesscoder/caduceus-ep7/issues/45)) |
| **PEN-F** | [oly_fw_analysis](https://github.com/fishcu/oly_fw_analysis) | fishcu | **Alpha releases**, latest alpha-20261017. The PEN-F HSL mod that inspired Caduceus, plus shared firmware research and tools |

Related E-P7 project: [omsystem-ep7](https://github.com/phocean/omsystem-ep7) by phocean, a personal build derived from Caduceus (the profile lever applies the last profile with no list, COLOR/MONO profiles never write RAW, and the M-mode dial sets ISO or exposure comp with a manual lens), in daily use on one E-P7 (no tagged releases; last change 2026-11-17).

Related, not Caduceus ports: [EPM2Mod](https://github.com/cfu288/EPM2Mod) by cfu288 (PEN E-PM2: film looks in the Art
Filters, interval shooting, level gauge, focus peaking; tested on the camera by its owner) and
[em10_1](https://github.com/matozoid/em10_1) by matozoid (E-M10 Mark I firmware and Wi-Fi research).

We haven't tested any of these on our camera and can't vouch for them. Read each project's own safety notes first.

## Where each body stands here

| Body | Closeness to the E-P7 | Home for looks | Status |
|---|---|---|---|
| **E-M10 IV** | Closest: same file size and load address, 47% of edits match by signature | No COLOR profiles: looks live on the ART Filter slots | **Ported and camera-tested** by hessius ([Caduceus-EM10IV](https://github.com/hessius/Caduceus-EM10IV), see above); the Control Panel exports it. Background: `docs/PORT_EM10IV.md`, [issue #21](https://github.com/cakelesscoder/caduceus-ep7/issues/21) |
| **E-M5 III** | 36% match; SD loader and log hook don't match | None | Second choice (`docs/PORT_EM5III.md`); see nsud-dev's notes above |
| **E-M1 III** | Larger file and different load address; match not worked out | None | Firmware analysed on disk only |
| **E-M1 II** | Not run here | Color Creator | Port by emudojo (above) |
| **E-M10 III, E-PL9** | Same main size; match not run | E-PL9: COLOR engine present, per JuiceLee999's fork | E-PL9 ports above; E-M10 III not analysed |
| **PEN-F** | Older generation | **Yes, it has COLOR profiles** | Served by fishcu's PEN-F HSL mod |
| **OM-3** | Same kind of firmware; 26% of edits match | **Yes, it has COLOR profiles** | Working port by androidfanman (above) |
| **OM-1, OM-1 II, OM-5** | Same kind of firmware; 22-28% of edits match across the OM series | Partial profile settings, no profile screens | Quick check only; OM-5 port paused (above) |
| **E-M10 II** | Closer to PEN-F by layout | Has Color Creator, but predates COLOR profiles | Research only |

"Match" is a static check (`tools/port_sigmatch.py`): how many E-P7 edits can be found in another body's firmware by their surrounding bytes. A match says the code looks alike. It does not say the edit is correct or safe on that body.

## How a new body gets tested

Nothing goes to another camera until each step has passed on that body, in this order, with an owner who has read the risks:

1. The official OM firmware file through the camera's own updater.
2. A stock restore round trip.
3. A small harmless text change on the firmware screen, plus restoring stock.
4. A small data edit.
5. A hook that does nothing, then real features one at a time.

**The honest risk:** the camera's SD updater recovered the E-P7 from a boot loop once (battery out, then OK + power, then a stock restore). That is proven only on the E-P7, and only once. A fault early enough in boot might stop the updater from starting on any body, so a failed flash could mean a repair.

## One Control Panel for every camera

Looks stay in one format, made and shared through the same [Control Panel](https://cakelesscoder.github.io/caduceus-ep7/) and share codes. Differences between cameras are handled by a translation step on export, so a look made for one camera can be exported for another, including non-Olympus ones (such as Canon Picture Styles, `docs/PORT_CANON_1100D.md`).

Today the panel exports for the E-P7 and the OM-3 (and so for Nostalgia-OM; an E-P7 file also loads on the E-M1 Mark II port). **Port owners:** to add your camera, open an issue or PR here with a camera profile and an export target (`AGENTS.md`), rather than a separate panel or look format.

## Credit

This project exists because of [u/fischgurke](https://www.reddit.com/user/fischgurke/) and their PEN-F HSL firmware mod, which showed an Olympus body could get in-camera HSL editing.

**Ports:** each port owns its firmware, but builds on Caduceus's research, tools and formats. Ports are asked to keep
our `NOTICE` and to say "Based on Caduceus for the Olympus PEN E-P7 by cakelesscoder" in their README and About text
([`AGENTS.md`](../AGENTS.md)).
