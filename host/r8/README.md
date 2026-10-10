# R8 retained reload experiment

These tools and `host/vp_r8_*_candidate.patch` are isolated research artifacts. They
are not in `build_x64.py` and are not a qualified replacement for its eight patches.
The diagnostic patch records actual stream ranges and separately serialized cache
values. It never substitutes a success result for an engine call.

The retained base is `host/work/r8/vp43`, the pinned VP archive with the eight normal
patches in their existing order, paired with `host/out/x64-43` objects. Exact source,
binary and command manifests are under `host/work/r8/`; frozen commit-0 binaries are
under `host/out/commit0-x64{,-43}`. All are on the task's private D: junctions.

From this worktree, with those retained inputs, use new labels/directories:

    python host/r8/build_probe.py r8-reproduce
    python host/r8/run_probe.py baseline-reproduce r8-reproduce

To reproduce the full danger hypothesis, append
`host/vp_r8_danger_candidate.patch` to the build command. Add
`host/vp_r8_worked_candidate.patch` for its worked-plot-order ablation. The separate
`host/vp_r8_native_candidate.patch` applies after the diagnostic patch, without the
two ablation patches; it enables native-only cache state and reload bookkeeping,
and fixes the seven espionage-reader append operations. It is an experimental
profile, not a category-4 acceptance. Every profile must finish building before a
runner starts; the runner also performs a one-turn trace/pin calibration.

The later cumulative order, after the automatically applied diagnostic patch, is:

    host/vp_r8_native_candidate.patch
    host/vp_r8_trade_candidate.patch
    host/vp_r8_lifecycle_candidate.patch
    host/vp_r8_flavor_probe.patch
    host/vp_r8_flavor_candidate.patch
    host/vp_r8_rng_probe.patch
    host/vp_r8_city_candidate.patch
    host/vp_r8_culture_candidate.patch
    host/vp_unit_name_lifetime.patch
    host/vp_r8_homeland_candidate.patch

Pass these paths as build arguments. `--selection` additionally stores the actual host UI
selected player/unit in a private history layout, marked `host-events-r8-selection` and
rejected by the production decoder. The R9 lifetime patch is copied byte-for-byte from
commit `12a792ecd15f12f11bdaddd845d775ddea7e0eab`; this does not merge R9 or change its worktree.
The city profile omits the culture patch; the flavor profiles omit city/selection and R9.
The culture patch has an explicit `CIV5_R8_DROP_BOREDOM` loss control. Qualification
reloads must leave it unset. A loss-control run is evidence of the hypothesis, never PASS
for determinism. The RNG probe records actual name-choice inputs using `CIV5_R8_CHOICES`.
The Homeland patch also has `CIV5_R8_DROP_HOMELAND`; qualification runners explicitly
remove both loss-control variables. Preserving the Homeland flag did not fix the
remaining builder scores. The exact map entries are in `host/work/r8/builder-field-proof.json`.

The probe-free candidate combines the real native-state changes, preserving the normal
eight-patch order. It has no diagnostic visitors or loss controls. Reproduce in a new profile:

    python host/r8/build_probe.py r8-clean-reproduce --raw-only --selection host/vp_r8_native_complete_candidate.patch host/vp_unit_name_lifetime.patch
    python host/r8/run_probe.py clean-reproduce r8-clean-reproduce

Append `host/vp_r8_trait_candidate.patch` to that build command for the isolated trait
constructor fix. The retained trait profile reused the clean profile's unchanged objects,
compiled only `CvTraitClasses.cpp`, and linked to a new output directory; its build manifest
records the parent, exact source/patch and commands. An initial response-file guard refused
before linking; the corrected derivative is `host/work/r8/trait_recover.py`. No parent binary
was overwritten. The full build command above recompiles that translation unit as well.
Neither rollup nor trait patch is promoted into the normal builder.

The runner uses the R7 sparse profile through turn 99, then records full raw hashes
and tagged fields at 100..105. One uninterrupted process writes a real save at 100,
freezing its command-journal provenance, and continues to 105. Two fresh processes
load that same save and each continue five turns. No process timeout kills an engine.

    python host/r8/compare_fields.py LEFT save_boundary_100 RIGHT turn_100 OUTPUT.json
    python host/r8/compare_paths.py LEFT RIGHT OUTPUT.json
    python host/r8/compare_raw.py SOURCE RELOAD1 RELOAD2 OUTPUT.json

`compare_paths.py` compares the original UTF-8 JSON bytes of all nine PATHS and all
raw state components, without sorting/canonicalizing or excluding game/player hashes.
`compare_raw.py` additionally compares actual complete DLL bytes at all 12 checkpoints,
including lengths, SHA256 and the first differing byte; its boundary self-checks run at import.
`compare_fields.py` checks every stream byte and aligns source-tagged field keys in
order; it refuses to hide a changed field order. Its small self-checks run at import.
The TSVs contain nested ranges and repeated global-cache observations, not millions
of distinct fields. AStar secondary partial-move nodes and scratch storage are outside
the cache probe; full normal DLL serialization is still byte-covered.

The failed early native build/run controls are retained and excluded from qualification:
an incomplete build was launched, its DLL link correctly failed with a file lock,
and a subsequent recovery used a stale host response file. No process was killed.
The corrected profile validates every output/object path, and the runner now refuses
incomplete build metadata and calibrates every profile before the 100-turn experiment.
The first culture preparation refused an untracked/not-yet-created patch before producing
any binary. Its work directory is retained; only `r8-culture-probe2` is an engine profile.

No retained fixture, pin, reference bundle or other worktree is modified. Nothing is
deleted. `host/work/r8/cleanup.json` lists private disposable directories.

## R10 continuation

R10 isolated the remaining builder input to `m_assignedDirectives`, consumed by
`CvUnit::DoFinishBuildIfSafe` before route planning. The research-only
`vp_r10_builder_assignment_candidate.patch` extends the R8 candidate for this
causal experiment. Its explicit unit/coordinate/build loss control is in ignored
`host/work/r10`; it is not part of the supported patch chain.

The supported x64 chain is now checked by `host/check_v3_patches.py`: original
V3 nine patches, four common R10 patches (espionage reader, trait initialization,
team counter initialization, city needs getters), then game name hashes and
`vp_runtime_save_v2.patch`. The last patch contains the actual R8 state fields and
builder assignments without diagnostic visitors, traces or loss switches.
Use `--save-version 2` for the new profile; see `host/save_format.md` for the
versioned envelope and all persisted fields. The retained R8 private save marker
continues to be rejected by the supported decoder.

R10 also compares the complete expanded v2 writer, including its added caches,
against the straight run. That check caught `CvCity::read` recalculating the saved
city-strategy yield modifiers and abundant/deficient indices (190 bytes at turn
100, first offset 14739924). The supported patch now skips only this v2 load-time
recalculation. Ordinary imports retain their existing behavior. Both the failed
control and the final fresh-process results are retained in R10 evidence.
