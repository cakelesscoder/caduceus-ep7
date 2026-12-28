// What the editor offers on each camera. The pack keeps one format; this only shapes the controls and preview, and
// out-of-range values are kept until the user moves that control. A new camera = one more entry here plus an export target.
import { OM3, OM3_ARTS } from './om3';
import type { Look } from './pack';

export type Cam = 'ep7' | 'om3' | 'em5ii' | 'em10iv';
export interface CameraProfile {
  /** Set for community ports (not E-P7/OM-3): listed in the camera chooser and exported through `target` (src/targets). */
  monoAsGrey?: boolean;                    // no mono slots (mono: false), but the export target sends mono looks as grey
  port?: { name: string; by: string; repo: string; target: string; help: string };
  short: string;
  hl: number; sat: number; wb: number;     // hue and light; saturation; WB shift
  mono: boolean; tints: boolean; lensCorrection: boolean;
  arts: readonly Look['art_effect'][];
  settings: boolean;                       // Contrast, Sharpness and Shading are saved in the look
  lookNr: boolean;                         // NR is saved in the look (OM-3); E-P7 v0.27: Grain and NR belong to each COLOR profile
  lookHw: boolean;                         // base curve + colour matrix (E-P7 v0.34, docs/LOOK_FORMAT_V4.md)
  mixMax?: number;                         // colour mix slider range where wider than the format's 64 (E-M10 IV)
  halo: boolean;                           // the Halo row (E-P7 0.31+; OM-3: Halation from its v0.28, translated in targets/om3.ts)
}
export const CAMERAS: Record<Cam, CameraProfile> = {
  ep7: { short: 'E-P7', hl: 7, sat: 5, wb: 7, mono: true, tints: true, lensCorrection: true, arts: ['off', 'star_light', 'pin_hole'], settings: false, lookNr: false, lookHw: true, halo: true },
  om3: { short: 'OM-3', hl: OM3.hl, sat: OM3.sat, wb: OM3.wb, mono: false, tints: false, lensCorrection: true, arts: OM3_ARTS, settings: true, lookNr: true, lookHw: false, halo: true },
  em5ii: { short: 'E-M5 II', hl: 7, sat: 5, wb: 7, mono: true, tints: true, lensCorrection: false, arts: ['off'], settings: false, lookNr: false, lookHw: true, halo: true,
    port: { name: 'Olympus OM-D E-M5 Mark II', by: 'yogihybo', repo: 'https://github.com/yogihybo/Olympus-EM5ii-Firmware', target: 'em5ii-caduceus',
      help: 'For the E-M5 II fw 4.1 port. Exports E118MOD/LOOKS.BIN. The firmware is a separate project: never use E-P7 firmware on an E-M5 II.' } },
  // E-M10 IV: no monochrome slots (sent as grey) or Art Effects; Grain is the camera's own row; record +24 is the look's Noise Filter.
  em10iv: { short: 'E-M10 IV', hl: 7, sat: 5, wb: 7, mono: false, monoAsGrey: true, tints: true, lensCorrection: false, arts: ['off'], settings: false, lookNr: true, lookHw: true, mixMax: 128, halo: true,
    port: { name: 'Olympus OM-D E-M10 Mark IV', by: 'hessius', repo: 'https://github.com/hessius/Caduceus-EM10IV', target: 'em10iv-caduceus',
      help: 'For Caduceus for the E-M10 IV v0.5.2 or later (fw 1.1). Exports EM10MOD/LOOKS.BIN for the ART Filter slots. The firmware is a separate project: never use E-P7 firmware on an E-M10 IV.' } },
};
