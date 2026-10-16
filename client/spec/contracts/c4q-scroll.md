# C4-QSCROLL — zero-height ScrollPanel

ANALYST 14a. Finite nonnegative viewport/content extents and finite normalized value; no wheel/arrow-step claim at zero.

See [C4q contract](../c4q-contract.md) and [data](../c4q-data.json).
Every numerical result is a contract expectation, not an original-client run.

| Rule | Class | Evidence | Required observable behavior |
|---|---|---|---|
| C4-QSCROLL-01 | BINARY | UI-C4Q-SCROLL-ZERO | CalculateInternalSize seeds content extent C with viewport V, then expands with eligible children. Stored ratio is V/C if C is nonzero, otherwise V. Thus zero/zero is zero, zero/positive is zero, positive/empty is one. GetRatio returns that stored ratio; never synthesize one for zero/zero. |
| C4-QSCROLL-02 | BINARY | UI-C4Q-SCROLL-CHROME | For ratio 0 or ratio>=1, automatic chrome hides up/down buttons and slider; for 0<ratio<1 it shows them. With automatic chrome disabled, update the scroll-disabled bit instead and preserve explicit chrome visibility. A zero-sized shuttle can be set even while hidden; this does not establish safe wheel/step arithmetic. |
| C4-QSCROLL-03 | BINARY | UI-C4Q-SCROLL-VALUE | Finite SetValue clamps stored normalized value to [0,1], then sets translation floor((V-C)*clampedValue). Recalculation reapplies stored value without resetting it. Zero/zero translation is zero. A later resize recomputes ratio/translation from new C,V and the retained value. Out-of-range input follows a diagnostic path before clamping; do not infer handling of NaN or infinity. |
| C4-QSCROLL-04 | CORPUS | NotificationPanel.lua:353-355,395-401 | Source sets height from the empty SmallStack, reanchors, calculates internal size, then chooses X offset 18 when ratio<1, else 0. At ratio zero it takes offset 18 even with automatic chrome hidden. No source callback is suppressed or viewport height substituted. |
| C4-QSCROLL-05 | UNKNOWN | MEASURE-C4Q-SCROLL | Capture ratio, chrome flags, stored value and translations for zero/zero, zero/nonzero and positive recovery. Separately qualify wheel/arrow/shuttle step counts at zero, negative/nonfinite dimensions and scroll during resize; internal zero division in step arithmetic is not a public NaN-ratio contract. |
