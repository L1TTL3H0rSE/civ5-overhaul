# Own PLAY adjacent pathfinder preview

Status: `done`. The native adjacent path and real M-key movement are accepted. Parent: [x64 playthrough](2026-11-17-overnight-playable-x64.md).

## Goal and boundary

Unblock the proven original `UI.SendPathfinderUpdate` call on M and mouse hover. Provide real SDK `Events.UIPathFinderUpdate` rows through the supported core boundary. Preserve the SDK's exact signed/precise `turn` integer. No command submission, mode changes, guessed ABI, original binary analysis or gamecore rebuild.

This first own visual presentation supports only the active human head's visible tile and an immediately adjacent visible legal move offer. The SDK uses ordinary flags 0, so any alternate route or unsupported destination clears stale indicators with an empty array. Broader path/waypoint presentation remains open. Frozen packages and other workers' memory/input changes stay untouched.

## Starting state

Separate worktree `civ5-pathpreview-20261122`, base `c3a7b24758f0e06db7db2fecc55d23b8d1745cee`. Original CP InGame M and VP WorldView hover call a missing provider. The public `ICvGameContext1::TEMPCalculatePathFinderUpdates` is already supported by the native SDK and returns typed `ICvEnumerator` / `ICvPathFinderUpdate1` values. `sv_path` is diagnostic and lacks the exact UI encoding; `GetPlayerMovePaths` supplies the accepted visible-information movement candidates.

## Steps and checks

1. Add a copied-JSON core export with active ownership, native legal-offer, visibility and direct-segment checks. Distinguish legitimate empty path from API failure; release SDK interfaces normally.
2. Add own PLAY provider using current hover coordinates and the existing queued Lua event dispatcher. Regression covers exact scalar preservation, callback arity, empty clearing and malformed rows.
3. Build only in an isolated bundle using matching-source CL30 host/core workflow; keep the qualified CL30-r1 and VP DLL unchanged. Run a loaded native regression and the actual Lua consumers, with observation equality and negative controls.
4. Commit owned files locally. Parent independently reviews and qualifies the integrated client; live M acceptance remains separate.

Ready when the export/provider compile, focused regressions pass with recorded source/binary identities, native rows reach consumers without gameplay changes, and remaining package/live limitations are explicit.

## Checkpoint

Implementation prepared, including the connected mode-reset fix: input snapshot replay now skips the imperative setter when the requested mode already equals the current mode; direct same-mode requests retain CL19 toggle semantics.

Current-base and narrow-release core translation units compiled successfully. Release source is a separate worktree based on `bb17fd5`: all 134 CL30 build-04 source pins matched except the new core delta and the exact preserved CL30-r1 `private_save_io.cpp` fix (`e4d3d1bb...`); `save.cpp` already matches the r1 `f81c6c88...` pin. The link uses the r1 save object and preserves every other published payload. No gamecore rebuild.

The released core source is `7228ebb`. Four client translation units compiled against the new interface. The final package `cl30-r2-pathfinder-20261122-02` has SHA256SUMS digest `c1745d25feea6958ef6d241dfbcf11ffd50afc53aaa3e481c14d074d0b59b4d7`. `E:/civ5-pathfinder-20261122-01/native-05/report.json` records the real adjacent SDK path and the hidden, outside, cancellation and state-preservation cases. The tracked probe matches the tested source bytes.

In the qualified 3D client the player armed and cancelled M, then issued a successful adjacent move through the original Lua world handler. A standalone hover-only path image remains unverified. See the [playthrough](2026-11-17-overnight-playable-x64.md).
