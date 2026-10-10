# C0 UI XML usage catalog

ANALYST / **DERIVED** from selected open text. Exact defaults, evaluation rules and rendering are **UNKNOWN — needs C2**.

Control elements are counted only in documents rooted at Context; StyleSheet definitions, ColorAtlas, font metadata and GameData are not mislabelled as controls. Strict XML errors are retained; lexical tags in those files remain observations, not proof the client accepts them.

Each type shard lists attribute frequencies, observed value grammars, values with file:line evidence, and methods linked by same-stem Lua/XML control ID. This linkage is a candidate under loader precedence; untyped instance/parameter receivers are not assigned to a control type by name alone. Text/tooltip prose is suppressed. XML links retain their source order; same-stem Lua attachment is an inference, not a measured load order.

Resource shards list names only (plus evidence/counts), including extensions and symbolic setter/XML names. Computed/database-supplied names cannot be enumerated from literals and remain UNKNOWN. No assets are copied or opened.

41 element types; 44703 elements; 406 contexts; 2017 categorized resource names.

| Element | Frequency | Attributes | Linked Lua methods |
|---|---:|---:|---:|
| `Image` | 8798 | 28 | 30 |
| `Label` | 7146 | 31 | 26 |
| `Box` | 4661 | 19 | 21 |
| `AlphaAnim` | 3419 | 19 | 17 |
| `Grid` | 3386 | 39 | 19 |
| `Button` | 3300 | 34 | 35 |
| `Stack` | 2421 | 17 | 25 |
| `ShowOnMouseOver` | 1705 | 0 | 0 |
| `Line` | 1368 | 7 | 6 |
| `GridButton` | 1302 | 23 | 20 |
| `Instance` | 1160 | 3 | 0 |
| `Container` | 918 | 13 | 17 |
| `ScrollPanel` | 439 | 18 | 21 |
| `ScrollBar` | 431 | 7 | 5 |
| `DownButton` | 421 | 5 | 2 |
| `UpButton` | 421 | 5 | 2 |
| `LuaContext` | 419 | 6 | 2 |
| `Context` | 406 | 12 | 16 |
| `SlideAnim` | 380 | 11 | 4 |
| `TextButton` | 369 | 22 | 11 |
| `CheckBox` | 287 | 31 | 12 |
| `ScrollAnim` | 182 | 9 | 3 |
| `TextureBar` | 163 | 10 | 5 |
| `FlipAnim` | 157 | 12 | 1 |
| `PullDown` | 155 | 16 | 12 |
| `GridData` | 148 | 8 | 0 |
| `EditBox` | 141 | 16 | 8 |
| `RadioButton` | 133 | 16 | 6 |
| `Bar` | 107 | 8 | 5 |
| `HideOnMouseOver` | 76 | 0 | 0 |
| `WorldAnchor` | 62 | 5 | 6 |
| `Slider` | 55 | 13 | 9 |
| `ToolTipType` | 39 | 1 | 0 |
| `Meter` | 32 | 7 | 2 |
| `InstanceData` | 19 | 1 | 0 |
| `ButtonData` | 18 | 0 | 0 |
| `ScrollPanelData` | 18 | 6 | 0 |
| `Shuttle` | 18 | 4 | 0 |
| `StackData` | 18 | 4 | 0 |
| `ReplayMap` | 3 | 4 | 1 |
| `BoxButton` | 2 | 4 | 3 |

## Full attribute and resource tables

Element/attribute grammars: [Part 1](ui-xml-schema-001.md).

Referenced resource names: [Part 1](ui-resource-list-001.md).

Untyped control-method calls are explicitly listed in the JSON index. Same-stem IDs, named instance factories and ContextPtr receivers support the typed links; inherited/returned controls and unresolved aliases do not acquire a type by guesswork.

Grammar labels describe the lexical corpus, not accepted ranges: number, percentage, layout-keyword (Full/Auto), tuples, enum letters, symbolic names, localization keys and asset paths. Values such as 0/1 are recorded as numbers; boolean coercion is UNKNOWN.
