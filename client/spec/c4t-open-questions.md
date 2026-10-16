# C4t implementation boundaries

IMPLEMENTER 14a. No analysis artifacts or Firaxis executable/library inspection.

Part A uses the single version-scoped exclusion list in `src/mod_selection.cpp`.
Normal `--m2` / `--sv` startup supplies it to client mod selection: active mods,
VFS imports/includes and activated addin queries share the policy. The installed
mod, core registry, gameplay/localization databases and save remain unchanged.
The historical 22-addin manifest is retained to distinguish an explicit exclusion
from a failed or unexecuted active addin. Historical isolated vector profiles do
not silently acquire a different activation policy.

The C4r/C4p run directories were deleted before launch. C4t records its input
recovery separately: exact CL8 DLLs and C5d gameplay/localization/save identities;
the core registry's original full hash recovered by LF-to-CRLF conversion; a
preserved client profile relocated from CL10 with its core replaced by CL8.
ModsDB/ModUserData differences remain explicit, and no historical pin is changed.

Baseline incomplete contexts: 7, 16, 19, 20, 35, 71, 76, 104 and 110.
Part B closes row 19 through actual TextureBar submission. Remaining contexts:

| ID | Context | Retained cause / owner |
|---|---|---|
| 7 | CityBannerManager | MEASURE-C6H-HEIGHT: composed height. |
| 16 | NotificationPanel | UI.HasMadeProposal native deal getter, CL10. |
| 20 | MPList | UI.ProposedDealExists native deal getter, CL10. |
| 35 | Tutorial | CL-C4O-TUTORIAL real engine service. |
| 71 | RelationsPanel | TXT_KEY_AT_WAR_WITH native locale/arity guard, CL10. |
| 104 | GameMenu | Modding.AnyActivatedModsContainPropertyValue and uppercase locale. |
| 76 | EndGameReplay | DeferLoad; no source-owned show request. |
| 110 | TouchControlsMenu | DeferLoad; no source-owned show request. |

Row 103 is already complete in C4r. Radial Meter remains MEASURE-C4S-METER.
Original GPU precision/resource-dispatch equivalence remains MEASURE-C4S-PIPELINE.
MEASURE-C4S-MUTATION remains explicit for non-finite/overflowing inputs,
negative extents, resource failure/replacement and reconstruction. The bounded
implementation rejects unsupported resource changes instead of reporting a draw.
The C5D-PREGAME-PENDING engine boundary is outside this task.

## Part A measured result

Corrected A preserves 116/125, executes all 21 selected addins (19 root chunks
complete), and removes IGE from activation/VFS/Lua and the TopPanel. All three
P2 frames are identical; TopPanel value rectangles have no overlap. Pixels
below physical y=64 equal baseline. M1 707/707, self-test, the exact P2 frame,
SV 915/22/131 and the exact C5d first-leader boundary are retained.

## Input recovery and the retained identity failure

The first recovered-profile attempt measured 115/125: it lacked the two
previously qualified Denmark/Mongol Pak mounts and therefore regressed row37.
The unchanged `c4p_paks.py` and `c4p_paks.py --mongol-tail` restored those
declarations through the own DATA loader, checking descriptor/container/payload
hashes. The original launch executable then reproduced 116/125 and 22/20 addins.
Baseline M1 is 707/707, self-test and P2 `8f206612...`; SV is 915/22/131.
The C5d first-pending observation is exactly
`10fcc5255c6bd088f603b55d442fd0e1fefc035d48950c218500c3d96d7f1b1c`.

The extra historical native C4 sweep is 1606 PASS / 1 FAIL / 233 NOT RUN.
`C4-VFS.owner-import-and-fallthrough-winners` still reports
`C4j ModsDB identity differs`: the old snapshot was deleted, and the available
CL10 client metadata is different. No fixture, pin, guard or expected vector was
rewritten. This is not a clean historical C4 conformance claim.

## TextureBar acceptance boundary

The implementer harness separates inputs from analyst expectations and uses
the real Lua control setters, submitted windows and D3D11 renderer. Native
point/wrap, shader tint, color-only Bar output and additive-alpha blending are
read back through a float target; the screen HUD still uses RGBA8 UNORM.
Two independent DDS mip tests distinguish regular implicit LOD from the smooth
path's explicit mip-zero loads. Packed resources use the existing reconstructed
logical image at mip zero; original BC decoding/interpolation/edge precision is
not newly qualified by those interior samples.

The C4s inventory stimuli are its 22 explicitly hashed XML DATA files. The
current full context manifest additionally declares a TextureBar named
`ResearchMeter` in `mods/(2) Vox Populi/Core Files/New UI/VassalageOverview.xml`.
That extra declaration is reported separately; it is neither silently excluded
from the client nor counted as a new live/raster pass. The existing C4s files and
expectations remain unchanged.

Five source-branch vectors, `C4-STEXTUREBAR.build-source-call-0` through `-4`,
remain NOT RUN as isolated gameplay scenarios. The renderer does not fabricate
city production inputs or replace the original source branch. Actual T128
BuildMeter calls and both percentages must instead be checked in the live
receipt. Constructor defaults and radial state vectors do not close Meter's
`MEASURE-C4S-METER` raster boundary.

Final per-part receipts, HUD inspection and remaining context IDs are recorded
in [C4t evidence](../../stand/evidence/c4t-m2.json).

## Regression adapter correction

The old C4-PROGRESS harness assigned an absent `initial_direction` as an
empty string. Once Bar layout became functional for every qualified direction,
that invalid synthetic state caused three failures (clamp-below, clamp-above
and wrong-arity-no-store). The adapter now preserves the real constructor
default when the stimulus omits the field. No fixture or expectation changed.
Candidate failures and NOT RUN gates remain recorded in the evidence.

## Final owner result and visible limits

Final build c74e5b5ac7d5b7322eac629d7dc328fc469c2ae72835e93f50d9371f603bab18
passes M1 707/707, self-test and the exact P2 hash, preserves SV 915/22/131
per ID, and reaches the same C5d first pending T128 observation and leader stop.
M2 is 117/125; all 21 selected addins execute, 19 complete. CameraView (139)
retains the composed-height stop; YnaemInGame (149) retains its YnaemDefines
include failure. IGE is explicitly excluded, not counted as a failed active addin.

Actual independent BuildMeter q values are 0.29523810744285583,
0.8058252334594727 and 0.2631579041481018: secondary heights 19/52/17.
Each primary has p=0 and zero height; original Lua calls, selected DDS/index
hashes, native point/wrap, logical 64x256 extent and submitted UVs are recorded.
All ten TopPanel Bars remain DRAWN. Native C4s is 136 PASS / 0 FAIL / 5 NOT RUN,
with two additional regular-mip GPU checks passing.

All six 1917x1060 previews were inspected. SV's three 3834x2120 captures are
byte-identical. T128 frames 1/2 match; frame 3 changes only CurrentTime from
14:31 to 14:32 (191 pixels); every pixel outside its measured draw bounds and
all other control values are unchanged. No IGE or overlapping TopPanel value
rectangles remain. The ordinary HUD-only capture still has a black world and
empty minimap; left city/unit labels remain crowded/clipped. SV draws its map,
resources, borders and entities on the declared camera, with city banners and
functional minimap absent. This does not qualify original HUD/camera pixels.

## Process coordination limit

C4t ran at most one of its native cores at once and waited before loads while
other native processes were visible. External CL10 started new core processes
after those admission checks during M3 and SV. This is recorded rather than
claimed as globally exclusive execution. No process was killed or deleted.
Cross-worktree exclusive scheduling needs owner coordination; no host code or
other worktree was changed to enforce it. Memory/disk gates passed throughout;
recorded native-process waits total 840 seconds.
