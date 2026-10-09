# Draft PR: initialize serialized player, culture and notification state

Target: Community-Patch-DLL Release-5.4.6 (`dcb33a654cd9e8efb038a0733b4025e19cbcd8ba`).
Patch: `host/vp_state_init.patch`. Local draft; no upstream PR submitted.

Fresh objects can serialize fields their initialization paths never write. Initialize
these six fields at their existing reset/clear sites:

| Member | Initial value |
|---|---|
| `CvPlayer::m_iTotalArtsyAid` | `0`, matching the science counter |
| `CvPlayerCulture::m_eOpinion` | `NO_PUBLIC_OPINION` |
| `CvPlayerCulture::m_ePreferredIdeology` | `NO_POLICY_BRANCH_TYPE` |
| `CvPlayerCulture::m_eOpinionBiggestInfluence` | `NO_PLAYER` |
| `CvNotifications::Notification::m_ePlayerID` | `NO_PLAYER` |
| `CvNotifications::Notification::m_iExtraGameData` | `-1` |

Public-opinion calculation returns early before these writes when there is no ideology.
Notification serialization includes cleared, unused slots. Arts aid has not accrued on
reset. The patch changes no layout, serializer order, balance formula or AI algorithm.
Loading retains the saved values; it does not repair these fields in existing saves.

Apply with ordinary `git apply`. V2 separates the original ten-member V1 patch into
disjoint files: these six fields, `vp_plot_init.patch` (one field), and the three resets
in `vp_trait_yield_flags.patch`. Apply each once to a clean tag; no `--unidiff-zero` needed.

Verified engine history: V1 I386/x86, LLVM19 Release/43-civ DLL
`08310d6397e54d9ecc6fa26866cdd55a0a3b29213abea5c8dd8bc1253ccf4014`:
eight scenarios x three fresh processes passed execution, unchanged semantic pins,
raw map and raw player repeatability. These are combined-fix tests, not ten individually
poisoned DLL builds. The audit covered 141 classes and 3,065 serialized references;
four unrelated network/replay fields remain unresolved. See `stand/evidence/v1-state-init.json`.


V2 verified profile (2026-10-09): I386/x86, LLVM19 Release, 43 civilizations.
Candidate SHA256 `07c7374c43cc7d81d8651190901b290d730f87f54671c577c5173424e29a7fde`. All eight scenarios passed three batch and three Rust
processes each (48), plus 14 full/final diagnostic processes. All nine unchanged semantic
PATHS and pinned journals pass; map/support/player raw hashes repeat across each triple,
without the stock-map exception. The unchanged historical `stand.test_real` also passes
on its original SHA-pinned stock/plot-init/P15 profiles (62 processes).
The candidate has no P15 instrumentation; its Austria required projection passes separately.
Evidence: `stand/evidence/v2-state-fixes.json`; exact input hashes: `stand/evidence/v2-inputs.zip`.
No V2 x64 rebuild or original game-client run; shared x64 patch composition apply-check PASS.

The six state initializations have no new x64 engine qualification.
