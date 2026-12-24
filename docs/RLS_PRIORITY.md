# rls_page: release priority in S-AF and C-AF

Status: on one E-P7 (M.Zuiko 8-25mm F4 PRO) the row is on page A2, the page opens, both rows open their list and
set the setting, and the camera releases by it (below). The rows show no value on the page. Static checks in
`patches/rls_page/verify.py`.

Layer `patches/rls_page`, after `menu_a2`, `ae_bkt` (its dead-code helpers) and `drive_menu`, data only. Page A2
gets the row **Release Priority**, which opens a page with **Rls Priority S** and **Rls Priority C** (Off / On).

## What the firmware has

| Setting | Key | Stored default | Read by |
|---|---|---|---|
| 79 Rls Priority S | 0x8df1 | 0 (Off) | the focus code in S-AF and S-AF+MF (0x6018fabd: the S-AF AE timing, texts `SAF_AE0` .. `SAF_AE2`); the release sequence (0x606d35e1) |
| 80 Rls Priority C | 0x8e01 | 1 (On) | the focus code in C-AF and C-AF+TR; the release sequence (0x606d35e1) |

- Validator records 302 / 303: 0 and 1. Strings 0xde "Rls Priority S", 0xdd "Rls Priority C"; help strings 0x45f /
  0x460. Entries in the grey-out table (eleven conditions each) and in the Custom Menu's value-column types (type 1).
  Setting 79 has rules: forced Off while setting 15206 is 1, forced On while Intrvl. Sh. is On.
- No row of this body names 79 or 80.
- A Custom Menu row's list is the cursor mode of the row's number (actuator table 0x6114efd0, cursor inits
  0x61151474, column modes 0x61150328). Modes 79 and 80 are the Elec. Zoom Speed page (rows 650 / 651) and the
  Shooting Menu 1 tab. A Custom Menu row 79 or 80 shows its value and opens no list.

## What the layer does

- .rpd (0x607d6f08, dead `sdk api` handlers): two item records, each row 1171's (Off / On) with the setting and its
  label string; the rows' list A entries; their row list; the A2 row's label and help texts.
- Screen (14, 36), whose rows `drive_menu` moved to screen (14, 35): column mode 109 gets the row list, 2CNL kind 36
  list A, the screen item key 22 (`drive_menu` moved its page to key 26), whose entry in both menu trees gets the
  two records. The page title is key 22's, the Sequential L symbol.
- Page A's record of Preset MF distance (1303, no value column, on no page of this body) becomes row 5150 in both
  menu trees, label "Release Priority" and help of kind 5; its transitions in page A's lists B and C open screen
  (14, 36). Page A2's row list gets the row at its end.

## Camera (one E-P7, M.Zuiko 8-25mm F4 PRO, lens cap on)

| Test | Result |
|---|---|
| `prm setval 8df1 1`, S-AF, full press | releases without focus |
| `prm setval 8e01 0`, C-AF, full press | the AF lamp stays on, no release |
| The rows on page A2 as Custom Menu rows (79 / 80; also under the numbers 5150 / 5151 mapped to 79 / 80) | the value shows, no list opens |
| The page: both rows | open their list; the setting follows (`prm getval` 1 / 0 after On / Off) |
| Both Off | the lens drives, then the camera releases |
| On | releases at once |
| The page's value column | empty for 79 and 80; row 1171 on the same page with the same record shows "Off" |

Not found: why the page draws no value for settings 79 / 80. Ruled out: the grey-out lists, the value-column type
entries, the item key's value drawer. Not tested: the grey-out in the High Res drive and in movie mode.

## Blank page and missing values (camera, v0.38 test build, 2026-12-24)

- **Blank page:** the column init (0x60de21b0) puts the cursor on the first row that is not greyed. With every row
  greyed the cursor stays 0xffff and the viewer draws no row. Rows 79 and 80 are both greyed in the High Res drive
  (predicate 60) and in movie and scene modes, and the row that opened the page (5150) had no condition record. It
  now has row 1303's record with setting 80's conditions (a subset of 79's), so it greys with them.
- **No values:** viewer 49 draws a page's value column with the routine of the page's item key when the key has
  one (table 0x611d1718). Key 22's routine (0x60e8f22c) draws the stock drive rows by number and no other row. No
  other screen has the key, so its entry has no routine now and each row's value comes from its record's list.
  (The table 0x611c3ec4 ruled out above is viewer 50's.)

