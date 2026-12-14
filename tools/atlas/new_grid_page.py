# New atlas entries: the grid page. E-P7 1.1. Stock data only.
# Same structure as atlas_data.py: E(addr, name, kind, subsystem, conf, sig, notes, source). Merged by gen.py.
ui = 'ui'
SRC = 'docs/GRID_PAGE.md'

E(0x6114bf40, 'grid_page_2cnl', 'data', ui, 'V', '2CNL {127, 3, mode 120, A 0x6114ab00 (2), B 0x61146cb4 (3)}', 'Screen (14, 56): Display Color 1118 (presets 0 / 1 -> editors (8, 432) / (8, 433), actuator 13, viewer 0x7f), Displayed Grid 155, Apply Settings to EVF 1120 -> (8, 104). Column mode 120 at 0x6115067c. No list of this body opens it [camera: the page opens, the colour changes the grid and holds over a restart; a basic reset leaves it]', SRC)
E(0x6117dc80, 'custom_menu_c_row_records', 'data', ui, 'V', '19 x 36 B row records', 'Page C (C1 / C2; second tree 0x61160184): 3452, 3390, 3477, 5101, 5034 Multi Function Settings, 36, 386, 605, 5111, 5112, 460, 155, 566, 1076, 1077, 828, 1043, 3447, 82. Lists B / C of 2CNL kinds 73 / 74: 0x611484fc / 0x61148694 (17 each)', SRC)
