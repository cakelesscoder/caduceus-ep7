# New atlas entries: the class-2 button action dispatch. E-P7 1.1. Stock code and data only.
# Same structure as atlas_data.py: E(addr, name, kind, subsystem, conf, sig, notes, source). Merged by gen.py.
SRC = 'docs/ETTR.md'

E(0x60ce026a, 'ca_key_action_class2', 'code', 'ui', 'V', 'frame [d2,d3,a2,a3],60; d2 action, a2 CA module, a3 event record', 'Class-2 (one-shot) button actions from ca_key_generic: kmap, a CANEXEC check (0x60cce3dc), then `jmp` through 0x60f48ed4 by action - 1; every case calls 0x60cd423b first and returns with `ret [d2,d3,a2,a3],60`', SRC)
E(0x60f48ed4, 'ca_action_class2_jump', 'table', 'ui', 'V', 'u32 per action, index action - 1 (actions 1 .. 90)', 'Cases of 0x60ce026a. Actions 3 .. 6 (MYSET_1 .. 4) -> 0x60ce036c (custom mode handler 0x60ce3739), 38 (FOCUS_LIMIT_CHANGE) -> 0x60ce0589', SRC)
