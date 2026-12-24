# AF Limiter

The E-P7 firmware carries the AF Limiter of the E-M5 III; its menu row is not listed. `patches/af_limiter` lists it.

## What is in the firmware (static, 1.1)

- **[V] Settings.** Sid 1149 Off / On (validator `0x604d1c84`, values 0, 1), sid 1150 the distance set in use
  (`0x604d1c98`, values 0, 1, 2), sids 1151 / 1153 / 1155 the three near distances and 1152 / 1154 / 1156 the three
  far distances (keys 0x53b2 and 0x53c2, index 0-2; no validator record), sid 1274 the unit (values 0, 1).
- **[V] The focus module reads them.** Its parameter print (`0x606bc8a5` ..) names keys 0x5391, 0x53a1, 0x5651,
  0x53c2, 0x53b2 `focus_limit`, `select_mode`, `unit`, `far_distance`, `near_distance`; the sid key table gives the
  sids above. The module has the limit code: strings `fcs_limit_calc_dof_pulse`, `fcs_limit_calc_ff`,
  `fcs_limit_calc_fl`, `fcs_limit_drive_exec`, `focus_limit.ldp_near`, `focus_limit.ldp_far`.
- **[V] Menu row.** Custom Menu A holds row 1149's records like the Focus Ring row's: list A entry, value-column
  type 1, row records in both trees (`0x6117d9f8`, `0x6115fefc`) with the values Off / On. Only the page's row list
  leaves it out.
- **[V] Distance screen.** Cursor_Move mode 180 (record `0x61150a28`) lists sids 1150 and 1157;
  `Plural_Cursor_Move_Set_Mode_Actuator::Initialize_focus_limiter` (`0x60e200f2`) and the panel
  `GCPanel_FOCUS_LIMITER` (`0x60d6b94f`) are present. How the row opens it was not traced.
- **[V] Button.** Function code 1149 is action 38; its handler (`0x60ce3260`) toggles sid 1149. The code is in the
  stock lists of the lens buttons (sids 54-56) and not in the body buttons' lists.

## af_limiter

Data only, after lens_info and lens_fn:

- 1149 at the end of Custom Menu A's row list (7 rows, the page's limit);
- function code 1149 after AF Stop in the L-Fn button's list (sid 56).

Camera (E-P7, 2026-12-12): the row shows and switches Off / On; On opens the distance screen with the three sets, a
range setter for each and the release priority row.

## The range editor: a misaligned table (camera, v0.38 test build, 2026-12-24)

Changing a digit in a distance set's range editor restarted the camera: CRASH.BIN `MISSA`, PC 0x60dde5aa, a0
0x6114d982. Up / Down sends the digit column event 36876; its handler (0x60dde523) takes the fourth word of the
mode's row in the choice-mode table (0x6114e4c0, 16 B a row) as a table of 12-byte records and reads it with a word
load (0x60dde593). For modes 183 (a digit) and 184 (the unit) the stock data names the u16 row list itself there
(0x6114d982, 0x6114d99a), and on this body both lie at 2 mod 4. The layer sets the two words (0x6114ef1c,
0x6114ef2c) to 0: no transition table, as most modes have it. The emulator does not fault on alignment, so the
menu test now audits every traced word and halfword access.

## How exact the range is [V emulator, lens values assumed]

- The focus module reads what the editor stores: tenths of a metre (tenths of a foot with setting 1274 = 1, divided
  by 3.28084), the pair of the set in use (1150 = 0 / 1 / 2 -> 1151/1152, 1153/1154, 1155/1156). Far = 9999 means no
  far limit.
- Distance becomes lens position by a two-point model from the lens record: `pulse = P_inf + (P_closest - P_inf) x
  closest_distance / d` (`fcs_limit_calc_fl` 0x6069166d). No depth-of-field margin.
- With an OM 14-42 EZ at 14 mm the model puts the limits nearer than set (about 0.8 x the distance), and beyond 2 m
  the whole range to infinity is about 30 pulses, inside the depth of field: indoors at 14 mm no boundary shows.
- A lens outside the range is driven to the nearer limit (`drive(LIMIT)` 0x606d4fe9); the scan then runs between
  the limits. The screen's "Pri. Rls" row (setting 1157) has no reader on this body.
- Stored defaults: 5.0, 10.0 and 50.0 m to 999.9 m.

