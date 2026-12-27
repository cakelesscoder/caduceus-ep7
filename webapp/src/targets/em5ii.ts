// Olympus OM-D E-M5 Mark II (fw 4.1) port (yogihybo/Olympus-EM5ii-Firmware):
// reads unmodified Caduceus LOOKS.BIN v3/v4 at E118MOD/LOOKS.BIN (1.2: the first 29 looks, on Color Creator; 1.3 test versions: all 32, from a list).
import { encodeLooksBin, validateLook } from '../format';
import type { Target } from './types';

export const em5ii: Target = {
  id: 'em5ii-caduceus',
  label: 'Olympus E-M5 Mark II (Caduceus port)',
  status: 'ready',
  doc: 'https://github.com/yogihybo/Olympus-EM5ii-Firmware',
  note: 'For Olympus E-M5 Mark II fw 4.1 (yogihybo/Olympus-EM5ii-Firmware; released and camera-tested by its owner). Unmodified LOOKS.BIN v3/v4 copied to E118MOD/LOOKS.BIN. Version 1.2 uses the first 29 looks, on Color Creator (0 = stock; Vivid -4 = 10 built-in B&W film stocks); the 1.3 test versions list all 32. Art Effects and lens shading correction are ignored on E-M5 II.',
  supports(look) {
    const p = validateLook(look);
    return p.length ? p[0].message : true;
  },
  export: (pack) => [{ name: 'E118MOD/LOOKS.BIN', data: encodeLooksBin(pack) }],
};
