// Olympus OM-D E-M5 Mark II (fw 4.1) port (yogihybo/Olympus-EM5ii-Firmware):
// reads unmodified Caduceus LOOKS.BIN v3/v4 at E118MOD/LOOKS.BIN on Color Creator Slots 1..29.
import { encodeLooksBin, validateLook } from '../format';
import type { Target } from './types';

export const em5ii: Target = {
  id: 'em5ii-caduceus',
  label: 'Olympus E-M5 Mark II (Caduceus port)',
  status: 'ready',
  doc: 'https://github.com/yogihybo/Olympus-EM5ii-Firmware',
  note: 'For Olympus E-M5 Mark II fw 4.1 (yogihybo/Olympus-EM5ii-Firmware; currently volatile RAM only via Wi-Fi U_SHELL telnet — no permanent flash release yet). Unmodified LOOKS.BIN v3/v4 copied to E118MOD/LOOKS.BIN. Color Creator Slots 1–29 hold the first 29 looks (Slot 0 = stock); Vivid -4 selects 10 built-in B&W film stocks. Art Effects and lens shading correction are ignored on E-M5 II.',
  supports(look) {
    const p = validateLook(look);
    return p.length ? p[0].message : true;
  },
  export: (pack) => [{ name: 'E118MOD/LOOKS.BIN', data: encodeLooksBin(pack) }],
};
