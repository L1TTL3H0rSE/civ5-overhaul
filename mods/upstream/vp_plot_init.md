# Draft PR: initialize the plot free-movement counter

Target: Community-Patch-DLL Release-5.4.6 (`dcb33a654cd9e8efb038a0733b4025e19cbcd8ba`).
Patch: `host/vp_plot_init.patch`. Local draft; no upstream PR submitted.

`CvPlot::reset` leaves `m_iFreeMoveAcross` unwritten. A positive garbage value can grant
free movement into an owned destination through `CvUnitMovement.cpp`. Initialize the
counter to zero beside the other movement modifiers. No layout, serializer order,
movement formula or improvement rule changes. Existing saves still supply their stored
counter; this patch fixes new/reset plots rather than repairing old stored values.

V2 keeps this fix in one patch: it is no longer duplicated in `vp_state_init.patch` or
`vp_x64.patch`. Apply it once with ordinary `git apply` to the clean tag.

Engine history: the x86 plot-init profile and V1 x86/43-civ combined profile passed real
gameplay and fresh-process map-hash regressions; R2 AMD64 batch/Rust scenarios also
verified plot-init. The initial V1 stock triple did not reproduce the intermittent bug;
a later historical suite did. Neither result is discarded. Evidence:
`stand/evidence/v1-state-init.json`, `stand/evidence/r2-x64-play.json`.


V2 verified profile (2026-10-09): I386/x86, LLVM19 Release, 43 civilizations.
Candidate SHA256 `07c7374c43cc7d81d8651190901b290d730f87f54671c577c5173424e29a7fde`. All eight scenarios passed three batch and three Rust
processes each (48), plus 14 full/final diagnostic processes. All nine unchanged semantic
PATHS and pinned journals pass; map/support/player raw hashes repeat across each triple,
without the stock-map exception. The unchanged historical `stand.test_real` also passes
on its original SHA-pinned stock/plot-init/P15 profiles (62 processes).
The candidate has no P15 instrumentation; its Austria required projection passes separately.
Evidence: `stand/evidence/v2-state-fixes.json`; exact input hashes: `stand/evidence/v2-inputs.zip`.
No V2 x64 rebuild or original game-client run; shared x64 patch composition apply-check PASS.
