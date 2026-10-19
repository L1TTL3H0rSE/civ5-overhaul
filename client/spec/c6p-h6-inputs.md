# C6p: scalar terrain inputs to H6

STATUS: PARTIAL — supplied-input scalar behavior and captured T129 idle fields; exact generation-entry state and generated heights remain open.

This contract describes the map-cell writer before H6. It accepts a present/absent plot, a signed 32-bit terrain integer, supplied hill and mountain predicates, a continent byte, and optional resolved feature information (`type`, `natural_wonder`). A null feature represents a missing feature or failed lookup. Output contains `mask`, `tag`, and initially false `occupied`.

An absent plot produces mask 16384 and tag 0. For a present plot, apply these rules in order:

1. Terrain 5 produces mask 8192 and tag 0; terrain 6 produces mask 16384 and tag 0. These branches precede hill and mountain predicates.
2. Otherwise, a true mountain predicate produces mask 1024 and retains the continent tag.
3. Otherwise, flat terrain 0/2/3/4 produces masks 1/4/8/16 respectively; any other terrain integer produces mask 2. A true hill predicate multiplies the mask by 32. Retain the continent tag.
4. A resolved feature with a true natural-wonder flag restores the original continent tag and applies the named wonder mask below. `FOUNTAIN_YOUTH` and `EL_DORADO` retain the base mask. Unknown natural-wonder types produce mask 262144. Ordinary features leave mask and tag unchanged.

Occupancy is false at this writer's initial assignment. This does not establish the absence of indirect changes before H6.

| Natural wonder | Mask |
|---|---:|
| GEYSER | 32768 |
| CRATER | 65536 |
| GIBRALTAR | 67108864 |
| FUJI | 262144 |
| MESA | 524288 |
| REEF | 1048576 |
| VOLCANO | 2097152 |
| POTOSI | 131072 |
| ULURU | 4194304 |
| MT_SINAI | 8388608 |
| MT_KAILASH | 16777216 |
| SRI_PADA | 33554432 |
| KILIMANJARO | 2048 |
| LAKE_VICTORIA | 4096 |
| SOLOMONS_MINES | 4 |

Names above have the `FEATURE_` prefix. The supported type-string domain excludes embedded NUL characters; within that domain string equality is exact. Natural-wonder classification comes from the resolved feature flag, independently of its name.

For the captured nonwrapped owner case, the logical map is 166×118 and the padded input is 170×122. Every plot `(x, y)` maps to `(x+2, y+2)`. The entire padded input initially has mask 8192, tag 255 and false occupancy; its 1,152 border cells retain that initialization under the scalar writer. H6 later enumerates 21,924 expanded anchors, as specified in corrected C6m.

The two existing owner dumps provide matching inputs for all 19,588 cells and matching metadata for 25 features at T129 idle. Extraction follows loaded SDK getter targets, the actual map pointer and plot stride. The loaded core code matches the installed DLL after relocation. The captured core's mountain predicate includes terrain 7 as well as mountain plot type. The scalar writer takes that predicate as input and does not infer it from terrain alone.

The private captured-field table and the derived scalar grid are separate evidence products. Neither is an observed H6 entry snapshot. The two dumps represent one loaded session; equal fields do not prove no changes after load. No independent reload, coast topology, complete pre-H6 RNG state, placement replay, seven raw16 values or full height table was generated.

The public corpus has 62 literal cases: 49 valid examples and 13 malformed-input rejections. These check the supplied-input contract and add no native acceptance. The checker uses public files and the Python standard library only:

```text
python -B client/tools/c6p_inputs_check.py --self-test
```

The next evidence needed for H6 replay is either a qualified generation-entry grid or a verified absence of intervening mutations, followed by the full pre-H6 RNG state and placement-to-height sampling rules.

## C6s continuation

[c6s-save-scalar.md](c6s-save-scalar.md) qualifies the pinned T128 save against
the captured T129 fields. One ordinary FOREST-to-none difference remains, while
all 20,740 derived scalar cells agree. This independently qualified parsed-input
comparison does not identify the exact writer DLL or observe an H6-entry grid.
