# C4h bounded implementation questions

This is IMPLEMENTER evidence, not an amendment to the analyst contracts. Final measured states and file:line references are appended after the complete ten-area pass.

- **MEASURE-C4G-BINDING / CL-C4G-APPLICATION**: `m2-ui-surface-native-01.json` and its sibling descriptors give `actual_stack_exact: 0` for `TextControl.SetText`, `TextControl.SetString`, `ControlBase.SetToolTipType` and `ControlBase.SetToolTipString`, while their arguments read slot 2. The implementation preserves their existing qualified text/tooltip rules instead of treating every normal self/value call as a failed zero-stack call. Other positive exact counts are enforced before mutation. Analyst clarification of these four descriptor fields is required.
- **CL-C4G-MOD-REGISTRY**: the inherited owner profile retains unresolved include winners and declared missing sources. No collision winner or replacement source is invented. Baseline on the final CL5 bundle: 77/125 clean full lifecycles, 78/125 capture-stage, 0/22 executed addins.
- **CL-C4G-SESSION**: unchanged launch-main `--sv` on CL5 failed with `CL3 resume dialogue changed; explicit choice required`. The failure precedes a T129 SV frame; it is not a C4h rendering regression. The new client must use the CL5 interactive continuation and the recorded owner choices with full current legality checks.

Owner pixel conformance remains NOT VERIFIED pending the independent Astra M2 reference and qualified phase/compositing evidence.
