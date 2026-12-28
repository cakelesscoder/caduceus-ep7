// Olympus OM-D E-M10 Mark IV (E140, fw 1.1) port (hessius/Caduceus-EM10IV): reads the Caduceus LOOKS.BIN v3/v4 at
// EM10MOD/LOOKS.BIN on the ART Filter slots (31). Same container, header and CRCs as the E-P7 file; two bytes
// mean something else on this body, so the export translates them (CONTROL_PANEL.md: body differences go in the target):
//  - Split toning: the E-M10 IV firmware (v0.3) reads it from the v4 extension, ext[7] (shadows) / ext[8] (highlights),
//    packed as on the E-P7 (colour | strength << 4), not from record +61/+62. The export writes it there instead.
//  - Wide colour mix (firmware v0.5.2): a mix beyond +-64 is stored halved, with ext[10] (matrixScale) = 1. The camera
//    weakens a mix whose final coefficients exceed about +-511 (an estimate, not a measured hardware limit).
// Record +24 is the shared NR byte: the E-M10 IV reads it as the look's Noise Filter (firmware v0.5.1).
// Everything else is the shared record byte for byte. The E-M10 IV has no monochrome (Mono Profile) slots, and
// saturation -5 alone leaves blues and greens coloured there, so a monochrome look is sent as a colour record with
// saturation -5 and a colour mix whose three rows are identical (R = G = B out): see greyLook.
import { crc32, decodeLooksBin, encodeLooksBin, firmware, looksHeader, setFirmware, validateLook, type Fw } from '../format';
import { MATRIX_MAX, blankLook, lookSplitOk, type Look, type Pack } from '../pack';
import type { Target } from './types';

export const EM10IV_REPO = 'https://github.com/hessius/Caduceus-EM10IV';
export const EM10IV_DIR = 'EM10MOD';

const HDR = 64, REC = 64, EXT = 16, SPLIT_SH = 7, SPLIT_HL = 8, MIX = 1, MIX_SCALE = 10;
/** The E-P7 file layout the E-M10 IV firmware reads (v0.24 saturation nibbles, v0.34 v4 extension). Pinned so later
 *  E-P7-only record changes do not reach this body unreviewed. */
const FW_LAYOUT: Fw = 36;
const packSplit = (c: number, v: number) => (c & 15) | ((v & 15) << 4);
const unpackSplit = (b: number): [number, number] => [b & 15, (b >> 4) > 7 ? (b >> 4) - 16 : b >> 4];
const isWide = (l: Look) => l.kind === 'colour' && !!l.matrix?.some((v) => Math.abs(v) > MATRIX_MAX);
const half = (v: number) => Math.sign(v) * Math.round(Math.abs(v) / 2);
const splitOn = (l: Look) => !!l.split && (l.split.sh !== 0 || l.split.hl !== 0) && lookSplitOk(l.split);   // as lookRecord

/** Grey colour mixes, [m01, m02, m10, m12, m20, m21] in 1/128 (hessius/Caduceus-EM10IV starter looks Tri-X 400 and
 *  HP5 Plus, camera-tested there): rows R/G/B are 40/64/24 for a yellow filter, 43/43/42 for anything else. */
const MIX_YELLOW = [64, 24, 40, 24, 40, 64];
const MIX_FLAT = [43, 42, 43, 42, 43, 43];

/** A monochrome look as the colour record that renders grey on this body. Fields a mono look does not apply on the
 *  E-P7 (12 colours, tone, curve, split, tints) are cleared, so nothing hidden in the editor reaches the camera. */
function greyLook(l: Look): Look {
  if (l.kind !== 'mono') return l;
  const n = blankLook('colour', l.name);
  return { ...l, kind: 'colour', hue: n.hue, light: n.light, sat: n.sat.map(() => -5), tone: n.tone, curve: undefined,
    split: undefined, art_effect: 'off', effect: l.effect && { type: l.effect.type, strength: l.effect.strength },
    matrix: [...(l.advice.mono_filter?.colour === 'yellow' ? MIX_YELLOW : MIX_FLAT)] };
}

/** EM10MOD/LOOKS.BIN bytes for the pack's looks (throws PackError / Error with a readable message). */
export function encodeEm10ivLooksBin(pack: Pack): Uint8Array {
  const looks = pack.looks.map(greyLook);
  const was = firmware();
  let base: Uint8Array;
  setFirmware(FW_LAYOUT);
  try {
    // Split goes in the extension below, so the shared encoder must not also put it in the name tail.
    base = encodeLooksBin({ ...pack, looks: looks.map((l) => ({ ...l, split: undefined })), slots: {} });
  } finally { setFirmware(was); }
  const n = looks.length, v3len = HDR + REC * n;
  const v4 = base.length > v3len || looks.some(splitOn);
  const out = new Uint8Array(v3len + (v4 ? EXT * n : 0));
  out.set(base.subarray(0, Math.min(base.length, out.length)));
  looks.forEach((l, j) => {
    if (isWide(l)) {
      const e = v3len + EXT * j;
      l.matrix!.forEach((v, i) => { out[e + MIX + i] = half(v) & 0xff; });
      out[e + MIX_SCALE] = 1;
    }
    if (splitOn(l)) {
      const e = v3len + EXT * j;
      out[e + SPLIT_SH] = packSplit(l.split!.sh_color, l.split!.sh);
      out[e + SPLIT_HL] = packSplit(l.split!.hl_color, l.split!.hl);
    }
  });
  out.set(looksHeader(n, 0, v4 ? crc32(out.subarray(v3len)) : undefined), 0);
  new DataView(out.buffer).setUint32(16, crc32(out.subarray(0, 16), out.subarray(20, v3len)), true);
  return out;
}

/** Open an EM10MOD/LOOKS.BIN (this export, or one from the port's own make_looks_bin.py with values in the shared
 *  ranges): split back from ext[7]/ext[8] and a wide mix from ext[10], then the shared decoder. */
export function decodeEm10ivLooksBin(d: Uint8Array, name?: string): Pack {
  const ver = d.length >= 6 ? d[4] | (d[5] << 8) : 0;
  const n = d.length >= 26 ? d[24] | (d[25] << 8) : 0, v3len = HDR + REC * n;
  if (ver !== 4 || n < 1 || d.length !== v3len + EXT * n) return decodeLooksBin(canonicalHeader(d, n, ver), name);
  const c = Uint8Array.from(d);
  const splits: ([number, number, number, number] | null)[] = [];
  const wides: (number[] | null)[] = [];
  for (let j = 0; j < n; j++) {
    const e = v3len + EXT * j, sh = c[e + SPLIT_SH], hl = c[e + SPLIT_HL];
    splits.push(sh || hl ? [...unpackSplit(sh), ...unpackSplit(hl)] : null);
    c[e + SPLIT_SH] = c[e + SPLIT_HL] = 0;
    const wide = c[e + MIX_SCALE] === 1;
    wides.push(wide ? Array.from(c.subarray(e + MIX, e + MIX + 6), (b) => ((b << 24) >> 24) * 2) : null);
    if (wide) c[e + MIX_SCALE] = 0;
  }
  const p = decodeLooksBin(canonicalHeader(c, n, ver), name);
  p.looks.forEach((l, j) => {
    const s = splits[j], w = wides[j];
    if (w && l.kind === 'colour') l.matrix = w;
    if (s && l.kind === 'colour' && (s[1] || s[3])) l.split = { sh_color: s[0], sh: s[1], hl_color: s[2], hl: s[3] };
  });
  return p;
}

/** The firmware's own files may carry a different build id / hash prefix / layout CRC in the header (the camera
 *  checks none of them); give them the shared header so the shared decoder accepts them. */
function canonicalHeader(d: Uint8Array, n: number, ver: number): Uint8Array {
  if (n < 1 || (ver !== 3 && ver !== 4) || d.length < HDR + REC * n) return d;
  const c = Uint8Array.from(d), v3len = HDR + REC * n;
  c.set(looksHeader(n, 0, ver === 4 ? crc32(c.subarray(v3len)) : undefined), 0);
  new DataView(c.buffer).setUint32(16, crc32(c.subarray(0, 16), c.subarray(20, v3len)), true);
  return c;
}

export const em10iv: Target = {
  id: 'em10iv-caduceus',
  label: 'Olympus OM-D E-M10 Mark IV (Caduceus port)',
  status: 'ready',
  doc: EM10IV_REPO,
  note: 'For Caduceus for the E-M10 IV v0.5.2 (hessius/Caduceus-EM10IV, camera-tested by its author). EM10MOD/LOOKS.BIN: '
    + 'the ART Filter slots hold the first 31 looks, in order. Applied: 12-sector hue / lightness / saturation, '
    + 'colour mix (to +-128, very strong mixes are weakened), per-look noise reduction, base curve (not yet camera-checked), Blacks and Whites, split toning, Glow / Clarity and Halo (with its colour). '
    + 'Not applied: Highlights / Midtones / Shadows, WB shift, vignette, Art Effects and lens correction. '
    + 'Grain is chosen on the camera (Grain row); monochrome looks are sent as grey colour looks (yellow filter or flat).',
  supports(look) {
    const p = validateLook(look);
    return p.length ? p[0].message : true;
  },
  export: (pack) => [{ name: `${EM10IV_DIR}/LOOKS.BIN`, data: encodeEm10ivLooksBin(pack) }],
  import: (d, name) => decodeEm10ivLooksBin(d, name),
};
