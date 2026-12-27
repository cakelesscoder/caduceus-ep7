// Camera ports and family projects, credited in the panel's "Camera ports" dialog.
// Keep in step with docs/BODIES.md (the full notes live there).
export interface Body {
  body: string;      // camera
  project: string;   // project name as its repo shows it
  repo: string;
  by: string;        // GitHub owner(s)
  status: string;    // one short line
  panel?: boolean;   // this Control Panel exports its card file
}

export const BODIES: Body[] = [
  { body: 'PEN E-P7', project: 'Caduceus', repo: 'https://github.com/cakelesscoder/caduceus-ep7', by: 'cakelesscoder', status: 'Released, camera-tested. The original port.', panel: true },
  { body: 'OM-3', project: 'Caduceus for OM-3', repo: 'https://github.com/androidfanman/caduceus-om3', by: 'androidfanman', status: 'Released, camera-tested.', panel: true },
  { body: 'OM-3', project: 'Nostalgia-OM', repo: 'https://github.com/SengokuCola/Nostalgia-OM', by: 'SengokuCola', status: 'Pre-release, built on Caduceus for OM-3. Reads the OM-3 card file.', panel: true },
  { body: 'E-M5 Mark II', project: 'Olympus-EM5ii-Firmware', repo: 'https://github.com/yogihybo/Olympus-EM5ii-Firmware', by: 'yogihybo', status: 'Released, camera-tested (v1.2). Reads the shared LOOKS.BIN in E118MOD/.', panel: true },
  { body: 'E-M10 Mark IV', project: 'Caduceus-EM10IV', repo: 'https://github.com/hessius/Caduceus-EM10IV', by: 'hessius', status: 'Released, camera-tested (v0.3). Reads the shared LOOKS.BIN in EM10MOD/.', panel: true },
  { body: 'E-M10 Mark II', project: 'Caduceus-EM10II', repo: 'https://github.com/jbierling/Caduceus-EM10II', by: 'jbierling', status: 'Experimental (v0.3.0), runs on its owner\'s camera. Its guide: use the E-P7 export, saved as EM10MOD/LOOKS.BIN.' },
  { body: 'E-M10 Mark I', project: 'om10mi-mods', repo: 'https://github.com/Meghnus/om10mi-mods', by: 'Meghnus', status: 'Released, tested by its owner. Looks are built into the firmware.' },
  { body: 'E-M1 Mark II', project: 'emudojo/caduceus', repo: 'https://github.com/emudojo/caduceus/tree/omdem12-implement-colors-more', by: 'emudojo', status: 'In progress, first camera runs.' },
  { body: 'OM-5 Mark II', project: 'caduceus-om5', repo: 'https://github.com/xulfr/caduceus-om5', by: 'xulfr', status: 'Alpha, working on its owner\'s camera.' },
  { body: 'OM-5', project: 'caduceus-om5 (om5-port)', repo: 'https://github.com/tadejs/caduceus-om5/tree/om5-port', by: 'tadejs', status: 'Paused after its first safety steps.' },
  { body: 'E-M5 Mark III', project: 'olympus-firmware-notes', repo: 'https://github.com/nsud-dev/olympus-firmware-notes', by: 'nsud-dev', status: 'Research: Live ND and handheld high-res on the body.' },
  { body: 'E-PL9', project: 'epl9-lab', repo: 'https://github.com/RemeraLl1/epl9-lab', by: 'RemeraLl1', status: 'Research build, not camera-tested.' },
  { body: 'E-PL9', project: 'caduceus-epl9', repo: 'https://github.com/JuiceLee999/caduceus-epl9', by: 'JuiceLee999', status: 'Stalled: the updater refuses the file.' },
  { body: 'PEN-F', project: 'oly_fw_analysis', repo: 'https://github.com/fishcu/oly_fw_analysis', by: 'fishcu', status: 'The PEN-F HSL mod that inspired Caduceus, and shared firmware research.' },
  { body: 'PEN E-P7', project: 'omsystem-ep7', repo: 'https://github.com/phocean/omsystem-ep7', by: 'phocean', status: 'Personal build derived from Caduceus; its M-mode dial is in Caduceus.' },
];
