# C4h bounded implementation questions

This is IMPLEMENTER evidence, not an amendment to the analyst contracts. Final measured states and file:line references are appended after the complete ten-area pass.

- **MEASURE-C4G-BINDING / CL-C4G-APPLICATION**: the surface descriptors contain ten count/slot contradictions: `TextControl.SetText`, `TextControl.SetString`, `ControlBase.SetToolTipType`, `ControlBase.SetToolTipString` specify exact stack 0 but read slot 2; `ButtonControl`, `GridButtonControl`, `TextButtonControl` and `TextControl.LocalizeAndSetText` specify 1 but read 2; `Modding.IsModInstalled` specifies 1 but reads 2; `table.fill` specifies 2 but has a three-argument overload. The implementation preserves their qualified area rules. Consistent positive control counts are enforced before mutation. Analyst clarification of these ten descriptor fields is required.
- **CL-C4G-MOD-REGISTRY**: the inherited owner profile retains unresolved include winners and declared missing sources. No collision winner or replacement source is invented. Baseline on the final CL5 bundle: 77/125 clean full lifecycles, 78/125 capture-stage, 0/22 executed addins.
- **CL-C4G-SESSION**: unchanged launch-main `--sv` on CL5 failed with `CL3 resume dialogue changed; explicit choice required`. The failure precedes a T129 SV frame; it is not a C4h rendering regression. The new client must use the CL5 interactive continuation and the recorded owner choices with full current legality checks.

Owner pixel conformance remains NOT VERIFIED pending the independent Astra M2 reference and qualified phase/compositing evidence.

- **CL-C4G-UI-SELECTION**: CL5 supplies copied timer/UI state and actual selection objects, but its published header has no game semaphore mutation, city-screen blocking/refresh operation, or owner art-override read bridge. These routes fail explicitly; unit wrappers retain native type/owner and are never converted to unit zero. `m2_nativeui.cpp` implements the qualified supplied-state rules; current core snapshots are retained separately.

- **CL-C4G-LOCALIZATION**: literal UTF-8 adapters are implemented, including native truncation cutoffs. Number/currency/roman/spellout/ordinal wrappers retain their value and pattern but require the qualified transform provider. No public CL5 formatting export is present. Existing `textkey` substitutions and core `Game.GetTurnString` number-pattern path are not replaced with client-made dates or a host-locale formatter.
