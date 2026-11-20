# Overnight x64 client playthrough

Status: `blocked` for the remaining full C5z and same-mode 3D reload. Owner: Astra. The owner authorized local execution from 17:07 MSK through approximately 22:00 MSK on 2026-11-20. The scoped client is published. Project work is paused at the end of this window.

## Published result

**On main at `206294a`, the player can load Rome T128 in 3D, answer diplomacy, choose Archer in Rome, move by right click, fortify, advance to T130 and make a manual save.** In a fresh process, select that same save in the original Load Game menu in ordinary mode. The restored observation matched all 399,797 bytes of the final observation from the 3D process. The fresh session displayed the T130 world and exited normally with the private profile intact.

- **Save:** `Augustus Caesar_0130 BC-0750` in `D:/civ5-remote-20261101/local-c5z-integrated-20261120-02/private-saves`. The checkpoint hash is `bcb7ddaf97e2d6ad8a38436aec8c50726e8ecf2e8f3205c97665b3683629bca6`. The common observation hash is `d77972862d45863b5aa4f41b09a53f0f21b03d74e611b14fb9a6f43a38337d9c`.
- **Playable 3D:** zooming preserved selection of the Rome banner and warrior 1758 at (67,31). At fixed zoom, the terrain and three unit anchors moved left by 30.66 pixels in a horizontal pan and the Rome banner moved left by 31 pixels. A click on (59,40), occupied by a hidden Spearman in the core, disclosed only fog. The map uses the client's own low-detail patterned surfaces and faceted hills.
- **Verification:** the qualified x64 executable has SHA256 `afb73dfda3bfa9acd7f62de32191af982c8c58ecf2308d326c8a2ad1afbeec3d`. The qualified client and the published source share commit `206294a`. The required machine checks completed with their documented inherited M1/M2 and SV limits. The host, stand, bench, play, VP patch and contract checks are recorded in `E:/civ5-overnight-20261120/publication-checks-206294a`.
- **Evidence:** the Save Game and fresh T130 world frames and the full before/after observations are identified in `E:/civ5-overnight-20261120/integration-move-key-03/cross-mode-reload-independent-review.json`. In the same directory, `integrated-play-and-visual-review.json` covers object selection and visibility, and `constant-pan-independent-review.json` binds the fixed-zoom pan frames. Original inputs and unsuccessful runs were preserved.

## Open issues and next run

1. **Same-mode 3D reload.** The core loaded the exact T130 checkpoint. Before the world appeared the 3D client crashed with `0xC0000005`. Its peak reached the full 8 GiB per-process limit while Windows still had over 17 GiB of commit headroom. The specific failing allocation is unknown. Local branch `codex/overnight-b14-reload-memory-20261120` at `49ed652` preserves the startup trace on disk and releases completed call payloads earlier. Next run: qualify that source through the existing manifest at `D:/civ5-remote-20261101/overnight-b14-reload-memory-qualification-20261120-01/manifest.json`, then check a real 3D manual reload, comparable memory samples and full observation equality under the existing limit.
2. **M then left click.** Pressing M on the published build reaches an unavailable `UI.CanDoInterfaceMode` provider. Right click worked during the accepted route. Local branch `codex/overnight-b14-move-eligibility-20261120` at `51e0688` connects the original UI to native eligibility and the adjacent move command. Next run: qualify the source, select a movable unit, press M, click one legal adjacent tile and verify the core order and destination. Test cancellation and refusal as well.

Both follow-ups passed focused source review and actual compilation of the changed C++ translation units in isolation (two for reload memory, three for M). Their independently reviewed compile receipts are in `E:/civ5-overnight-20261120/reload-memory-syntax-20261120-01` and `E:/civ5-overnight-20261120/move-eligibility-syntax-20261120-01`. Full executable qualification, measured memory improvement and live acceptance of the proposed fixes remain outstanding. They are kept on local branches. Full C5z remains open.

## Running the qualified local build

Both launch commands passed their final preflight on this PC with the prepared package, an unused evidence path and the execution flag omitted. Use the task-owned observation launcher for a new supervised session on this PC. It opens the original menu with a private T128 import. Choose a new evidence directory for every session. The runner verifies the package and closes the session at its 30-minute deadline.

```powershell
$env:PYTHONDONTWRITEBYTECODE = '1'
$runRoot = 'D:/civ5-remote-20261101'
& C:/Python313/python.exe -B E:/civ5-local-run-20261110/c5z-20261120-helper/live-observation-integrated.py `
    --manifest "$runRoot/overnight-b14-integrated-qualification-20261120-01/manifest.json" `
    --review E:/civ5-overnight-20261120/integration-move-key-03/qualification-review-m2.json `
    --evidence "$runRoot/local-c5z-user-$(Get-Date -Format yyyyMMdd-HHmmss)" --execute
```

To view the preserved T130 checkpoint on the same PC, use the ordinary reload command below. Select **Augustus Caesar_0130 BC-0750** in the original Load Game menu. This verification session checks that the private save directory still matches the recorded census on exit.

```powershell
$env:PYTHONDONTWRITEBYTECODE = '1'
$runRoot = 'D:/civ5-remote-20261101'
& C:/Python313/python.exe -B E:/civ5-local-run-20261110/c5z-20261120-helper/live-observation-ordinary-reload.py `
    --manifest "$runRoot/overnight-b14-integrated-qualification-20261120-01/manifest.json" `
    --review E:/civ5-overnight-20261120/integration-move-key-03/qualification-review-m2.json `
    --resume-observation "$runRoot/local-c5z-integrated-20261120-02" `
    --evidence "$runRoot/local-c5z-user-reload-$(Get-Date -Format yyyyMMdd-HHmmss)" --execute
```

## Starting point

B14 accepted an Archer order through the original Rome CityView on T129. The core updated Rome's queue and handed control back for unit orders. The accepted source was published as `codex/cityview-b14-accepted` at `548c8d2`. An earlier ordinary client already demonstrated movement, fortification, T130, manual save and fresh-process reload. Use its scenario and comparison as the reference for closing C5z on the current package. See [B14 acceptance](2026-11-10-cityview-production-acceptance.md) and the [existing playthrough and evidence](2026-11-02-playable-continuation.md).

At startup check current local and remote refs, active worktrees, owned processes and outstanding tasks. Identify the candidate source, executable and package. Preserve useful running work, frozen inputs, newer main infrastructure and unrelated edits. If main has advanced, prepare integration in an isolated checkout early enough to run acceptance on the intended publication candidate.

## Results in priority order

1. **Play a turn and resume it from a manual save.** Launch from the original menu and load the private copy of the Rome T128 save. Follow the game's decision order through diplomacy, production and unit orders. Move an eligible unit through the map, verify its destination, issue Fortify where the C5z scenario requires it and advance the turn. At the settled state record the turn, unit identity, position and orders, Rome's production queue and the full reference observation. Make a uniquely named manual save through SaveMenu, exit normally, then launch a fresh client and load that exact save through the menu. Run the existing C5z checks, including full observation equality, and inspect the save and reload frames. Strategic view is acceptable for this milestone.
2. **Play the same route in 3D.** In the normal playable 3D mode, inspect textured terrain, then move the camera, select a visible object and move a unit or advance the turn. Verify that terrain, banner and selection agree on the object's tile and that picking still works after the view changes. Choose a tile or object with a known player-visibility state. Compare what the player can see and select with what the game permits, including an example that must stay hidden. Record the state and inspect saved frames before and after. If the C5z run already covers these observations, use its evidence. Keep measured T129 terrain scoped to its qualified state. An own rendering solution may use the existing C++/D3D11 path while preserving game rules, visibility and object anchors. Universal H6 reconstruction is a separate research objective.
3. **Publish the accepted client.** Integrate the accepted client changes with current main, preserve the newer runner, complete the required checks against the final source and bind the playable package and live evidence to that revision. Commit and push with the publication authority in the overnight instruction. Verify the remote revision and record how to launch the accepted package.
4. **Use remaining time for actual play.** Reload the verified save and play on. Pick the first reproducible defect that prevents the next turn or makes the map misleading. Record the player action and expected state, fix the connected cause, repeat the action in the client and obtain independent acceptance. Continue from the last good checkpoint after each accepted result. If one track is blocked, preserve the failure and advance another available result above. If play works, advance through ordinary decisions and retain a resumable save at cutoff.

## Execution and handoff

Use the existing supervisor, private profile, resource limits and one heavy build or game run at a time. Keep implementation and independent review separate. Parallelize only work with distinct ownership. Follow the repository's model allocation and ten-minute agent waits. Review concrete changes and new evidence. Preserve clean-room boundaries for unknown original behavior and keep VP rules, save integrity and original Lua/UI compatibility in scope.

Allow time for a normal exit and evidence capture before cutoff. At cutoff pause the work. For a machine, quota or access failure that prevents further progress, leave a recoverable checkpoint with the exact failed action and the condition for resuming.

The morning handoff should fit in one short update: what the owner can now do, the published commit and launch command, the save and screenshots that demonstrate it, and the first remaining player-visible blocker. Identify component checks, live gameplay and visual acceptance separately wherever their coverage differs.
