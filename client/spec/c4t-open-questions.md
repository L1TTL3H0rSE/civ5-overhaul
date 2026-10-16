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

Inherited incomplete contexts: 7 (composed height), 16 and 20 (native deal
getters), 19 (TextureBar submission), 35 (tutorial service), 71 (guarded native
locale), 104 (case/mod property provider), 76 and 110 (deferred, no show request).
Row 103 is already complete in C4r. Radial Meter remains MEASURE-C4S-METER.
Original GPU precision/resource-dispatch equivalence remains MEASURE-C4S-PIPELINE.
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
