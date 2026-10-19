# C6s — pinned save to scalar comparison

Status: **PARTIAL**. The pinned T128 save and two same-load T129 idle dumps differ
in one of 19,588 feature IDs. Applying accepted C6p scalar rules to either input
table produces equal 20,740-cell padded candidates. Neither candidate is an
observed H6-entry grid. Generated raw16 remains **0/7**.

The JSON contract pins source identities, qualification, counts and limits. This
block adds an offline comparison and supplied-input examples; it does not add a
save loader or change generation code.

## Qualified comparison

The save is identified by SHA256
`613bc25e528579afc21fa44181edf2b6e74ef301cef72b426ccd04f2e04a2fff`.
Its outer version is 8, game/build is `1.0.3.279 (403694)` / `403694`, and recorded
mod versions are Community Patch 151, Vox Populi 17 and InfoAddict 22. These
labels do not identify the exact writer DLL. Captured DLL and dump identities
are inherited from C6p and pinned separately.

The private parse checks source-declared field widths and order, the map header,
all plot domains, 64 team rows and the repeated 64-bit marker in every plot.
The 57-entry resource count is corroborated by the qualified SDK getter and
loaded vector in both dumps. Both saved resource-quantity arrays match all
parsed plots, as do 12,032 land and 1,021 owned plots. Following containers
contain 299 areas, 98 landmasses and 17 continents; their IDs, plot memberships
and tile totals validate the plot boundary independently of scalar equality.
Source-interpreted area city/wonder totals are 181/0 versus plot/map 103/12;
those interpretations are excluded. This is a qualification of the selected
plot fields and bounded structure for one save, not a complete schema claim.

Feature IDs are serialized as `FeatureTypes` int32. The scalar continent tag is
the trailing uint8 art type, not the earlier int16 continent ID. Hill and
mountain predicates use the qualified core getter semantics: `plot_type == 1`
and `plot_type == 0 or terrain == 7`. The serialized hill bit is a separate field.

| Compared value | Differing cells | Basis |
| --- | ---: | --- |
| Terrain | 0 | Parsed save / captured core |
| Hill predicate | 0 | Derived from plot type |
| Mountain predicate | 0 | Derived from plot type and terrain |
| Feature ID | 1 | Parsed save / captured core |
| Continent art type | 0 | Parsed save / captured core |
| Natural-wonder predicate | 0 | Both resolved through the captured 25-entry feature catalog |

At `(127, 80)`, the save has feature 5, `FEATURE_FOREST`; idle has no feature.
Terrain 0, flat predicates and continent 4 agree. FOREST is ordinary, so both
scalar results are `{mask: 1, tag: 4, occupied: false}`. The cause and time of the
feature change are unproved. Natural-wonder status is not independently stored
as the compared per-plot flag.

## Derived result and remaining boundary

Both derivations use the C6p translation `(x + 2, y + 2)` into a 170×122 grid,
including the same 1,152 initialized border cells. All mask, tag and initial
occupancy values agree. Ordinary-feature invariance explains this particular
difference; natural wonders can change a mask or tag, and different inputs can
also collide in the scalar result.

Bounded static inspection finds readers that copy grid data into separate basis
and coast storage, and a coast path that publishes an alias of the input grid.
That alias requires a transitive write/escape audit; inspected bodies do not
close the whole call graph. T128 versus T129 agreement provides no runtime
ordering proof. H6-entry fields, indirect mutations, coast/pre-H6 RNG, seeded
placement, the seven raw16 values and independent reload remain open.

## Public checks

`python -B client/tools/c6s_scalar_check.py --self-test` checks 16 literal pairs,
9 malformed/scope rejections, 17 contract/vector corruptions and normalized
LF/CRLF hashes. It reuses and validates the accepted C6p evaluator. The corpus
contrasts ordinary-feature invariance, natural-wonder changes and scalar
collisions, with fixed literal expected masks, tags and equality values.
The checker reads public files only and does not rerun the private save/dump
comparison. Whole-contract and corpus pins protect the evidence boundary;
passing the supplied examples is not native or generation acceptance.
