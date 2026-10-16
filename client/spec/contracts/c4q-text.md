# C4-QTEXT — TopPanel text and extent

ANALYST 14a. Initialized bitmap TextButton/Label, supplied ASCII and resolved icon runs; C2-TEXT and C4-RICHTEXT remain authoritative.

See [C4q contract](../c4q-contract.md) and [data](../c4q-data.json).
Every numerical result is a contract expectation, not an original-client run.

| Rule | Class | Evidence | Required observable behavior |
|---|---|---|---|
| C4-QTEXT-01 | BINARY | UI-C4Q-TEXTBUTTON-SIZE; UI-C7C-TEXTBUTTON-SET | TextButton:SetText rebuilds layout, assigns measured width and height to the control, then reanchors. It does not retain a previous fixed width or add generic button padding. This rule does not resize ordinary Button controls such as FaithIcon or GpIcon. |
| C4-QTEXT-02 | DATA | c4q-data.json text_samples/fonts; loaded IconFontMapping/IconFontTextures | Use the hashed bitmap data: baseline TwCenMT14=10, TwCenMT16=12, TwCenMT20=13; respective line steps 19,21,27. Icon advances come from the joined icon font, not portrait dimensions. All 20 retained TopPanel text sizes match the supplied fresh calculations. IGE raw key is 142x13; source translation is 81x13 but absent from pinned DB. |
| C4-QTEXT-03 | BINARY | UI-TEXT-METRICS; UI-TEXT-GLYPH; UI-C4L-TEXT-LAYOUT | Advance is per-glyph trunc(a+b+c), without pair kerning. Main label height uses main baseline/line step. With spacing s, ordinary glyph draw rectangle is (penX+a-s,penY+baseline-originY-s,width+2s,height+2s); spacing expands sampling and ink bounds, not advance. Icon quads may exceed main label height under C4-RICHTEXT-04. |
| C4-QTEXT-04 | UNKNOWN | MEASURE-C4Q-HUD | Capture the selected bitmap pages/style layers, actual native text/ink rectangles and scale-2 pixels. Non-bitmap/IME/ReduceOnTruncate and state-specific GPU sampling are not qualified by matching 20 logical sizes. |
