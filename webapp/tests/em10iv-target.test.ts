// E-M10 IV export target (src/targets/em10iv.ts, hessius/Caduceus-EM10IV).
import { describe, expect, it } from 'vitest';
import { CAMERAS } from '../src/cameras';
import { crc32, encodeLooksBin, firmware, setFirmware } from '../src/format';
import { blankLook, parsePack, type Look, type Pack, GRAIN_BYTE } from '../src/pack';
import { targetById } from '../src/targets';
import { decodeEm10ivLooksBin, em10iv, encodeEm10ivLooksBin } from '../src/targets/em10iv';
import libraryJson from '../src/data/packs/standard-1.0.json';

const LIB = parsePack(libraryJson);
const dv = (d: Uint8Array) => new DataView(d.buffer, d.byteOffset, d.byteLength);

/** The camera's looks_check (Caduceus-EM10IV port/patches/feature_sd_loader/sd_loader.s): '' = accepted. */
function fwCheck(d: Uint8Array): string {
  const v = dv(d);
  if (String.fromCharCode(...d.subarray(0, 4)) !== 'EP7B' || v.getUint16(6, true) !== 64 || v.getUint16(26, true) !== 64) return 'header';
  const n = v.getUint16(24, true);
  if (n < 1 || n > 32 || v.getUint32(12, true) !== 64 * n) return 'count';
  const ver = v.getUint16(4, true), v3len = 64 + 64 * n;
  if (ver === 4) {
    if (v.getUint16(36, true) !== 16 || d.length !== v3len + 16 * n) return 'v4 size';
    if (crc32(d.subarray(v3len)) !== v.getUint32(32, true)) return 'ext crc';
  } else if (ver !== 3 || d.length !== v3len) return 'version/size';
  return crc32(d.subarray(0, 16), d.subarray(20, v3len)) === v.getUint32(16, true) ? '' : 'crc';
}

// Written by the port's own tool, port/scripts/emu_harness/make_looks_bin.py build_looks_bin (Caduceus-EM10IV
// @ ac6868f, its v0.3.0), for the four looks in looks() below. Its header carries its own build id, hash prefix and
// layout CRC (which the camera does not check), and its split toning sits in ext[7] / ext[8].
const PORT_TOOL_B64 =
  'RVA3QgQAQABMBAAAAAEAAB5GuXxfK/s2BABAAAAAAABtICbBEAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAQC/v3+AAIDAgECAwECAf/+/wABAgEAAQAAAAABAwACAQL//QIDMvLuHyIiAQABAlBvcnRyYSBTcGxpdAAAAAAAAgD9/P4AAgQDAQAAAAAAAAAAAAAAAAAAAAAAAgQAAgH/AQAAAFRFIkNVNAEAAQFIYWxvIFJlZAAAAAAAAAAA+v0AAgQC/vr5+vv6AAEBAQAAAQEBAQEBAAAAAAMDAAIBBP4AAAQxIxEhMyMBAAEAQ2xhcml0eSBUZWFsAAAAAAEAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAACAQAAAAAAAAAAAAAAAQABAFBsYWluAAAAAAAAAAAAAAABBvYE+vgEGBEAAAAAAAAABQAAAAAAAAAAAAAAAAAAAAAA+gwE9grnIQAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA';
const PORT_TOOL = new Uint8Array(Buffer.from(PORT_TOOL_B64, 'base64'));

function looks(): Look[] {
  const mk = (name: string, f: (l: Look) => void) => { const l = blankLook('colour', name); f(l); return l; };
  return [
    mk('Portra Split', (l) => {
      l.hue = [4, 2, -2, -3, -2, 0, 2, 3, 2, 1, 2, 3]; l.light = [1, 2, 1, -1, -2, -1, 0, 1, 2, 1, 0, 1];
      l.sat = [2, 3, 2, -1, -2, -2, -1, 1, 2, 2, 2, 2];
      l.tone = { blacks: 2, whites: -1, highlights: -3, midtones: 2, shadows: 3 };
      l.matrix = [6, -10, 4, -6, -8, 4]; l.curve = 'standard';
      l.effect = { type: 'bloom', strength: 3, tint: 'amber' };
      l.split = { sh_color: 8, sh: 1, hl_color: 1, hl: 1 };
    }),
    mk('Halo Red', (l) => {
      l.hue = [0, 2, 0, -3, -4, -2, 0, 2, 4, 3, 1, 0]; l.sat = [4, 5, 5, 4, 2, 2, 3, 4, 5, 5, 4, 3];
      l.tone = { blacks: -1, whites: 1, highlights: 0, midtones: 0, shadows: 0 }; l.curve = 'pop';
      l.effect = { type: 'halation', strength: 4, tint: 'red' };
    }),
    mk('Clarity Teal', (l) => {
      l.hue = [-6, -3, 0, 2, 4, 2, -2, -6, -7, -6, -5, -6]; l.light = [0, 1, 1, 1, 0, 0, 1, 1, 1, 1, 1, 1];
      l.sat = [1, 3, 3, 2, 1, 1, 1, 2, 3, 3, 3, 2];
      l.tone = { blacks: 4, whites: -2, highlights: 0, midtones: 0, shadows: 4 }; l.matrix = [0, -6, 12, 4, -10, 10];
      l.effect = { type: 'clarity', strength: 3 };
      l.split = { sh_color: 7, sh: -2, hl_color: 1, hl: 2 };
    }),
    mk('Plain', (l) => { l.hue[0] = 1; }),
  ];
}
const pack = (ls: Look[]): Pack => ({ ...LIB, looks: ls, slots: {} });

describe('E-M10 IV export target', () => {
  it('is a ready target behind the E-M10 IV port profile', () => {
    expect(targetById('em10iv-caduceus')).toBe(em10iv);
    expect(em10iv.status).toBe('ready');
    expect(CAMERAS.em10iv.port?.target).toBe('em10iv-caduceus');
    expect(CAMERAS.em10iv.port?.repo).toBe('https://github.com/hessius/Caduceus-EM10IV');
    expect(CAMERAS.em10iv.mono).toBe(false);
  });

  it('exports the built-in library as one EM10MOD/LOOKS.BIN the camera accepts, colour class only', () => {
    const files = em10iv.export(LIB);
    expect(files.map((f) => f.name)).toEqual(['EM10MOD/LOOKS.BIN']);
    const d = files[0].data as Uint8Array;
    expect(fwCheck(d)).toBe('');
    expect(dv(d).getUint16(24, true)).toBe(LIB.looks.length);
    for (let j = 0; j < LIB.looks.length; j++) {
      expect(d[64 + 64 * j + 24]).toBe(GRAIN_BYTE[LIB.looks[j].grain]);    // record +24: the look's Noise Filter
      expect(d[64 + 64 * j + 45]).toBe(0);    // colour class
    }
  });

  it('matches the port\'s own tool on every byte the camera reads', () => {
    const ours = encodeEm10ivLooksBin(pack(looks()));
    expect(fwCheck(PORT_TOOL)).toBe('');
    expect(fwCheck(ours)).toBe('');
    expect(ours.length).toBe(PORT_TOOL.length);
    for (const k of [0, 1, 2, 3, 4, 5, 6, 7, 12, 13, 14, 15, 24, 25, 26, 27, 32, 33, 34, 35, 36, 37]) expect([k, ours[k]]).toEqual([k, PORT_TOOL[k]]);
    const n = 4, v3len = 64 + 64 * n;
    const read = [...Array(24).keys(), 28, 29, 32, 33, 34, 35, 36, 37, 38, 39, 40, 41, 42, 43, 44, 47, ...Array.from({ length: 16 }, (_, i) => 48 + i)];
    for (let j = 0; j < n; j++) {
      const r = 64 + 64 * j;
      for (const k of read) expect([j, k, ours[r + k]]).toEqual([j, k, PORT_TOOL[r + k]]);
      expect(ours[r + 31] & 2).toBe(PORT_TOOL[r + 31] & 2);    // H/L enable bit (the camera tests only this one)
      for (let k = 0; k < 16; k++) expect([j, 'ext', k, ours[v3len + 16 * j + k]]).toEqual([j, 'ext', k, PORT_TOOL[v3len + 16 * j + k]]);
    }
  });

  it('puts split toning in ext[7]/ext[8], not in the name tail (record +61/+62)', () => {
    const l = looks()[0];
    l.name = 'Twelve Chars';
    l.curve = undefined; l.matrix = undefined;    // split alone still makes a v4 file
    const d = encodeEm10ivLooksBin(pack([l]));
    expect(fwCheck(d)).toBe('');
    expect(dv(d).getUint16(4, true)).toBe(4);
    expect(String.fromCharCode(...d.subarray(64 + 48, 64 + 60))).toBe('Twelve Chars');
    expect(d.subarray(64 + 60, 64 + 64).every((b) => b === 0)).toBe(true);
    expect([d[128 + 7], d[128 + 8]]).toEqual([8 | (1 << 4), 1 | (1 << 4)]);
    expect(d.subarray(128 + 9, 128 + 16).every((b) => b === 0)).toBe(true);
  });

  it('does not depend on the E-P7 firmware chosen in the panel, and leaves it as it was', () => {
    const was = firmware();
    try {
      setFirmware(36);
      const a = encodeEm10ivLooksBin(pack(looks()));
      setFirmware(23);
      const b = encodeEm10ivLooksBin(pack(looks()));
      expect(Buffer.from(b).equals(Buffer.from(a))).toBe(true);
      expect(firmware()).toBe(23);
    } finally { setFirmware(was); }
  });

  it('sends monochrome looks as grey colour looks: saturation -5, identical colour-mix rows', () => {
    const tri = LIB.looks.find((l) => l.name === 'Tri-X 400')!, hp5 = LIB.looks.find((l) => l.name === 'HP5 Plus')!;
    expect([tri.kind, hp5.kind]).toEqual(['mono', 'mono']);
    const dirty = blankLook('mono', 'Dirty'); dirty.hue[0] = 3; dirty.tone.blacks = 2; dirty.curve = 'pop';
    const d = encodeEm10ivLooksBin(pack([tri, hp5, dirty]));
    expect(fwCheck(d)).toBe('');
    const back = decodeEm10ivLooksBin(d).looks;
    expect(back.map((l) => [l.name, l.kind])).toEqual([['Tri-X 400', 'colour'], ['HP5 Plus', 'colour'], ['Dirty', 'colour']]);
    expect(back.map((l) => l.matrix)).toEqual([[64, 24, 40, 24, 40, 64], [43, 42, 43, 42, 43, 43], [43, 42, 43, 42, 43, 43]]);
    for (const l of back) {
      expect(l.sat).toEqual(Array(12).fill(-5));
      const [a, b, c, e, f, g] = l.matrix!;
      const rows = [[128 - a - b, a, b], [c, 128 - c - e, e], [f, g, 128 - f - g]];
      expect(rows[1]).toEqual(rows[0]);
      expect(rows[2]).toEqual(rows[0]);
    }
    expect([back[2].hue[0], back[2].tone.blacks, back[2].curve]).toEqual([0, 0, undefined]);
    expect(em10iv.supports(tri)).toBe(true);
    const bad = blankLook('colour', 'Bad'); bad.hue[0] = 9;
    expect(em10iv.supports(bad)).toMatch(/hue/i);
  });

  it('opens its own export and the port tool\'s file, split toning included', () => {
    for (const d of [encodeEm10ivLooksBin(pack(looks())), PORT_TOOL]) {
      const back = em10iv.import!(d, 'card');
      expect(back.looks.map((l) => l.name)).toEqual(looks().map((l) => l.name));
      back.looks.forEach((l, j) => {
        const want = looks()[j];
        for (const k of ['hue', 'light', 'sat', 'tone', 'curve', 'matrix', 'effect', 'split'] as const) expect([j, k, l[k]]).toEqual([j, k, want[k]]);
        expect(l.grain).toBe(want.grain);
      });
    }
    // Re-export of what was opened is byte-identical
    const once = encodeEm10ivLooksBin(pack(looks()));
    expect(Buffer.from(encodeEm10ivLooksBin(decodeEm10ivLooksBin(once))).equals(Buffer.from(once))).toBe(true);
  });

  it('a pack without split toning or a wide mix is the shared v4 file', () => {
    const ls = looks().map((l) => ({ ...l, split: undefined }));
    const shared = Uint8Array.from(encodeLooksBin(pack(ls)));
    const ours = encodeEm10ivLooksBin(pack(ls));
    expect(ours.length).toBe(shared.length);
    expect(Buffer.from(ours.subarray(20)).equals(Buffer.from(shared.subarray(20)))).toBe(true);
  });

  it('stores a wide mix halved with matrixScale 1 (ext[10]), reads it back, and keeps narrow mixes unchanged', () => {
    const swap = { ...blankLook('colour', 'Swap'), matrix: [0, 128, 0, 0, 128, 0] };
    const narrow = { ...blankLook('colour', 'Narrow'), matrix: [64, -64, 0, 0, 0, 0] };
    const d = encodeEm10ivLooksBin(pack([swap, narrow]));
    expect(fwCheck(d)).toBe('');
    const e = 64 + 64 * 2;
    expect([...d.subarray(e + 1, e + 7)]).toEqual([0, 64, 0, 0, 64, 0]);
    expect([d[e + 10], d[e + 16 + 10]]).toEqual([1, 0]);
    const back = decodeEm10ivLooksBin(d);
    expect(back.looks.map((l) => l.matrix)).toEqual([swap.matrix, narrow.matrix]);
    expect(Buffer.from(encodeEm10ivLooksBin(back)).equals(Buffer.from(d))).toBe(true);
  });

  it('clamps a wide mix to -64..64 in the shared E-P7 file', () => {
    const d = encodeLooksBin(pack([{ ...blankLook('colour', 'Swap'), matrix: [-128, 128, 0, 0, 128, 0] }]));
    expect([...d.subarray(128 + 1, 128 + 7)].map((b) => (b << 24) >> 24)).toEqual([-64, 64, 0, 0, 64, 0]);
  });
});
