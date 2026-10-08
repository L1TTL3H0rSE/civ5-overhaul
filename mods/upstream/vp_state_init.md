# Draft: initialize serialized plot, player, trait, culture and notification state

Target: LoneGazebo/Community-Patch-DLL, Release-5.4.6 (`dcb33a654cd9e8efb038a0733b4025e19cbcd8ba`).
Draft only; no PR has been opened.

Fresh objects can serialize fields which their initialization paths never write. The
most visible example is `CvPlot::m_iFreeMoveAcross`: a positive garbage value grants
free movement into an owned destination (`CvUnitMovement.cpp:35`). Initialize ten
members at their existing initialization sites, without changing layout, serializer
order, formulas, AI decisions or balance rules.

| Member | Initial value and reason |
|---|---|
| `CvPlot::m_iFreeMoveAcross` | `0`: no free-movement improvement has been applied |
| `CvPlayer::m_iTotalArtsyAid` | `0`: no accumulated aid, matching the science counter and city arts counter |
| `CvPlayerTraits::m_bHasYieldFromTileEarn` | `false`: the trait aggregation path only sets this flag to true |
| `CvPlayerTraits::m_bHasYieldFromTilePurchase` | `false`: same one-way aggregation |
| `CvPlayerTraits::m_bHasYieldFromTileCultureBomb` | `false`: same one-way aggregation |
| `CvPlayerCulture::m_eOpinion` | `NO_PUBLIC_OPINION`: the existing neutral value in `DoPublicOpinion` |
| `CvPlayerCulture::m_ePreferredIdeology` | `NO_POLICY_BRANCH_TYPE`: no preferred ideology initially |
| `CvPlayerCulture::m_eOpinionBiggestInfluence` | `NO_PLAYER`: no ideological influence initially |
| `CvNotifications::Notification::m_ePlayerID` | `NO_PLAYER`: cleared notification slots have no recipient |
| `CvNotifications::Notification::m_iExtraGameData` | `-1`: the existing default for absent notification payload |

`DoPublicOpinion` returns before its assignments when the player has no ideology.
Consequently its three fields can remain unwritten throughout the early game, while
getters and serialization already expose them. `CvNotifications::Serialize` writes
the entire notification array, including cleared unused slots; `Clear` previously
omitted two scalar fields. The three trait flags and player arts counter also reach
the save visitor without an unconditional initial write. The trait getters currently
have no gameplay call sites in this tag; their demonstrated defect is serialized state.

The patch has ten insertion-only hunks, one per member, with a one-line reason.
Apply to the tag with `git apply --unidiff-zero host/vp_state_init.patch`. The plot
assignment includes the existing `host/vp_plot_init.patch` fix. Loading still reads
the saved values: this patch does not repair garbage already persisted in old saves.

Evidence and validation are recorded in `stand/evidence/v1-state-init.json`. The
cross-reference script discovers 3,065 serialized member references in 141 classes,
including all eight requested core classes. It flags 115 members for review; ten are
fixed, 101 have an existing initializer/default constructor or a producer which writes
them before use. The same LLVM19 recipe's 172 translation units were checked with
`cppcoreguidelines-pro-type-member-init`; warnings are retained, not called a clean
dataflow proof. Seven pure regression checks cover the audit's negative control, parser,
build job cap, reserved-array coverage and process gate.

The one stock baseline series ran the three affected scenarios in three fresh
processes each. Execution, semantic pins and raw-map repeatability all passed in
this series; the historical intermittent raw-map failure did not reproduce. This
does not invalidate the missing-initialization source proof. No retry was used to
manufacture a stock failure.

Four serialized fields remain category 5: `CvDllNetInitInfo::{m_bStatReporting,
m_iNumVictories,m_iPitbossTurnTime}` and `CvReplayInfo::m_eGameType`. Their missing
constructor writes are visible, but their correct network/replay producer values
are not established by the new-game harness. They need separate consumer probes;
no guessed sentinel was added. Sixteen further nonserialized constructor warnings
were traced to initialization helpers, scratch-buffer producers, first/next iterators,
executable-hook setup or unused declarations. All individual decisions are in the evidence.

The fixed I386 DLL (`08310d6397e54d9ecc6fa26866cdd55a0a3b29213abea5c8dd8bc1253ccf4014`)
passed all eight scenarios in three fresh processes each: execution, unchanged semantic
pins and raw-map repeatability PASS. The three stock scenarios need no raw-map exclusion.
The raw players hash, which varied across each stock baseline triple, also matches at
all checkpoints of all eight fixed-DLL triples. This is evidence for the combined patch;
individual fields were not isolated with separate poisoned-memory builds.

The audit also identifies 18 `CvTeam` array tails: physical `REALLY_MAX_TEAMS/PLAYERS`
capacity is 80, reset loops initialize the 64 legal IDs, and `Firaxis::Array` serialization
writes all 80. Reserved indices 64..79 have no legal gameplay reader in this profile.
They are left as category 4 unused capacity; raw teams hashes remain outside the stand's
repeatability projection. Raw game bytes also retain the existing nested-vector/pointer
serialization issue. No serializer layout or save compatibility change is included.

The full historical `python -m unittest stand.test_real -v` run passed both methods
without skips: 48 batch/Rust processes and 14 full/final diagnostic processes. Original
scenario hashes selected stock, plot-init and P15 DLLs. V1 was supplied in `CIV5_DLLS`
and `CIV5_SESSION_DLL` and qualified separately through the 24 candidate runs above;
the historical suite does not silently substitute a DLL with a different SHA. Austria
retained snapshot conformance; historical P15 also retained decision-trace conformance.
The stock city batch reproduced the raw-map defect in this later mandatory suite:
one triple has raw-map-only repeatability FAIL, accepted by the existing
`STOCK_MAP_DEFECT` exception. All 48 historical executions and pins passed; the other
45 repeatability records passed. The V1 series passed every raw-map comparison
without invoking that exception. The initial stock baseline verdicts are retained.
No universal whole-game determinism, old-save repair, multiplayer handshake or
installed-game qualification is claimed.
