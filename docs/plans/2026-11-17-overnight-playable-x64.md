# Overnight x64 client playthrough

Status: `done`. The x64 C5z cycle, M-key movement, same-mode 3D reload and the next playable turn are accepted. The ordinary player entry now resumes either T130 or T131.

## Play the current x64 client

On this PC, launch the prepared C++/D3D11 client with:

```powershell
& 'E:/civ5-overnight-20261120/successor-live/player-human-t130-19-01/Play-T130.ps1'
```

Choose **Single Player → Load Game**, select a save, click **Load Game**, then **Continue**. The profile contains the M-key game **Augustus Caesar_0130 BC-0750** and its next turn **Augustus Caesar_0131 BC-0725**. This is an ordinary `--play-3d` session on a dedicated writable player profile, with the original menus and an 8 GiB process limit. Its source, prepared data and saves are separate from the verification runs. Private CL30 R1 saves still belong with the R1 core.

The qualified client source is `bd59c26`, the C5z driver is `dbd7648` and the [CL30 R2 core source](https://github.com/L1TTL3H0rSE/civ5-overhaul/commit/7228ebb5845428439947f15e6e6ca652564237a8) built the verified local package. Actual user-data preparation and the player entry are recorded in `successor-live/player-human-t130-19-01/independent-entry-review-v3.json` under `E:/civ5-overnight-20261120`.

The accepted C5z run used the original menu twice. It loaded T128, answered diplomacy and production, selected an eligible unit, moved by right click, fortified, reached T130 and saved through SaveMenu. A fresh 3D process loaded that named save and displayed **Turn 130, 750 BC**. The two complete observations matched all 399,278 bytes (SHA256 `9f53a9b0f13f6efee1b7a6f83bc1f7835ede00d435d1912a2141375764b3bbf3`). Both exited through GameMenu. Independent acceptance and the actual SaveMenu and world frames are in `successor-live/canonical19-02/independent-canonical-review.json` and `successor-live/canonical19-02/previews`. The own terrain is low-detail; resource icons obscure much of it at the default zoom. The SaveMenu still displays question-mark metadata icons.

The ordinary launcher also opened the newly saved **T131, 725 BC** in a fresh process. The final session issued no gameplay command, exited through GameMenu and left both manual saves intact. All three native observations matched the prior T131 final state byte for byte (399,205 bytes). Independent acceptance and retained evidence are in `successor-live/player-reload-t131-19-01/independent-reload-review.json`. The largest measured process peak across the two ordinary player sessions was 7,426,625,536 bytes (6.92 GiB).

## November 20 published baseline

**On main at `206294a`, the player can load Rome T128 in 3D, answer diplomacy, choose Archer in Rome, move by right click, fortify, advance to T130 and make a manual save.** In a fresh process, select that same save in the original Load Game menu in ordinary mode. The restored observation matched all 399,797 bytes of the final observation from the 3D process. The fresh session displayed the T130 world and exited normally with the private profile intact.

- **Save:** `Augustus Caesar_0130 BC-0750` in `D:/civ5-remote-20261101/local-c5z-integrated-20261120-02/private-saves`. The checkpoint hash is `bcb7ddaf97e2d6ad8a38436aec8c50726e8ecf2e8f3205c97665b3683629bca6`. The common observation hash is `d77972862d45863b5aa4f41b09a53f0f21b03d74e611b14fb9a6f43a38337d9c`.
- **Playable 3D:** zooming preserved selection of the Rome banner and warrior 1758 at (67,31). At fixed zoom, the terrain and three unit anchors moved left by 30.66 pixels in a horizontal pan and the Rome banner moved left by 31 pixels. A click on (59,40), occupied by a hidden Spearman in the core, disclosed only fog. The map uses the client's own low-detail patterned surfaces and faceted hills.
- **Verification:** the qualified x64 executable has SHA256 `afb73dfda3bfa9acd7f62de32191af982c8c58ecf2308d326c8a2ad1afbeec3d`. The qualified client and the published source share commit `206294a`. The required machine checks completed with their documented inherited M1/M2 and SV limits. The host, stand, bench, play, VP patch and contract checks are recorded in `E:/civ5-overnight-20261120/publication-checks-206294a`.
- **Evidence:** the Save Game and fresh T130 world frames and the full before/after observations are identified in `E:/civ5-overnight-20261120/integration-move-key-03/cross-mode-reload-independent-review.json`. In the same directory, `integrated-play-and-visual-review.json` covers object selection and visibility, and `constant-pan-independent-review.json` binds the fixed-zoom pan frames. Original inputs and unsuccessful runs were preserved.

## November 20 baseline failures

1. **Same-mode 3D reload.** The core loaded the exact T130 checkpoint. Before the world appeared the 3D client crashed with `0xC0000005`. Its peak reached the full 8 GiB per-process limit while Windows still had over 17 GiB of commit headroom. The specific failing allocation is unknown. Local branch `codex/overnight-b14-reload-memory-20261120` at `49ed652` preserves the startup trace on disk and releases completed call payloads earlier. Next run: qualify that source through the existing manifest at `D:/civ5-remote-20261101/overnight-b14-reload-memory-qualification-20261120-01/manifest.json`, then check a real 3D manual reload, comparable memory samples and full observation equality under the existing limit.
2. **M then left click.** Pressing M on the published build reaches an unavailable `UI.CanDoInterfaceMode` provider. Right click worked during the accepted route. Local branch `codex/overnight-b14-move-eligibility-20261120` at `51e0688` connects the original UI to native eligibility and the adjacent move command. Next run: qualify the source, select a movable unit, press M, click one legal adjacent tile and verify the core order and destination. Test cancellation and refusal as well.

At the end of the November 20 window, both follow-ups had passed focused source review and compilation of the changed C++ translation units in isolation. Their receipts are in `E:/civ5-overnight-20261120/reload-memory-syntax-20261120-01` and `E:/civ5-overnight-20261120/move-eligibility-syntax-20261120-01`.

## November 22 continuation

Candidate 16 built and reached independent selftest acceptance. A reviewer import created two Python cache files in its pinned source tree. The supervisor blocked the next invocation before running a native phase. The files and original blocked report are preserved under `E:/civ5-overnight-20261120/reload-memory-checkpoint/candidate16-cache-contamination-20261122-214306`. Its executable has no live reload result.

The combined candidate `c3a7b24` on `codex/playable-continuation-20261122` includes both fixes on top of published `b8ed0b3`. Its fresh component qualification completed with the known M1, SV and M2 limits. See `E:/civ5-overnight-20261120/combined17-checkpoint/independent-final-qualification-review.json`.

In a fresh `--play-3d` client, the original menu loaded the isolated byte-identical T130 manual save. Continue opened the world with Rome, Antium and Cumae. The complete initial observation matched the saved game's final observation (399,797 bytes). The client exited normally with all private profile files unchanged. Peak private commit was 7,425,794,048 bytes (6.92 GiB), against the previous failing run's 8 GiB. The startup trace archive exists. At its compaction boundary, measured private memory fell from 4,296 to 3,861 MiB. The native frame shows the client's low-detail terrain and banners. See `E:/civ5-overnight-20261120/final17-live-prep/runner-handoff.json`. The M shortcut and a full new playthrough on this executable are next.

Independent review accepted this same-mode reload, including evidence for the own 3D projection in the rendered world. Its source is published on [codex/playable-continuation-20261122](https://github.com/L1TTL3H0rSE/civ5-overhaul/commit/c3a7b24758f0e06db7db2fecc55d23b8d1745cee). See `E:/civ5-overnight-20261120/final17-live-prep/independent-same-mode-reload-review.json`.

A second session loaded T128, answered diplomacy, ordered Archer in Rome, moved warrior 1002 from (68,32) to (68,31) by right click and fortified both warriors on T129. M on warrior 1758 resolved to action 278. A left click on its legal target (66,31) went through selection and issued no move. The original mode-enter callback reported missing `UI.SendPathfinderUpdate`. In the shared core, synchronizing an unchanged mode also invoked the imperative setter that toggles MOVE_TO back to selection. Before T130 the instrumented session raised `bad allocation` at 8 GiB. Its observer requested the full native legal-action list twice per poll. The default game path omits those polls. Preserve `final17-live-prep/c5z-full-01`; use a fresh run to verify the input fix, bounded observer and full save cycle.

Candidate 18 (`3316947`) includes the idempotent input snapshot, native adjacent path preview and shared legal-action observation. Its CL30 R2 package preserves the R1 game DLL and save code. The new core DLL changes the producer identity embedded in private C5RT saves. Start the new cycle from the original T128 import, make a new manual save, reload it through the original menu, then test M and cancellation on a private copy of that same-package save. Keep the accepted R1 save with its qualified R1 client. The source and package checks are recorded in `E:/civ5-overnight-20261120/combined18-checkpoint`. Gameplay acceptance on R2 is pending.

The R2 native probe on T129 confirmed a visible adjacent path for warrior 1002 from (68,32) to (69,32), refused hidden and outside targets, and preserved the complete observation. Replaying the input snapshot produced no mode change. An explicit repeat cancelled MOVE. The exact tested probe is commit `3167d5d`. See `combined18-checkpoint/independent-native-pathfinder-review.json`. The full candidate 18 client selftest then caught an incorrect assumption about Lua lookup in a native-enabled context. Its failed receipt is preserved. Scope the corrected negative case to the actual baseline lookup and invocation before repeating client qualification.

### November 23 playable run

Candidate 19 (`bd59c26`) corrected the native-enabled Lua test and incorporated the exact tested T129 probe. The qualified executable SHA256 is `a66f10120d6e2ae3afa0859380511496513bacd7ab60e8163ebd639a17757c26`. Component acceptance, including the inherited M1, M2 and strategic-view limits, is in `E:/civ5-overnight-20261120/combined19-checkpoint/independent-final-qualification-review.json`.

In an original-menu 3D session on this executable, Rome chose Archer on T129. Warrior 1002 entered movement mode with M, cancelled with a second M, then moved from (68,32) to (68,31) with M and a left click. Warrior 1758 moved to the vacated (68,32) by right click. Both fortified. After Cumae chose Archer, the player saved the settled T130 state through SaveMenu and exited through GameMenu. The new manual checkpoint is 4,170,741 bytes in `E:/civ5-overnight-20261120/successor-live/human-t128-19-01/private-saves`. The independently accepted commands and save are in `human-t128-19-01/independent-gameplay-review.json`. No isolated hover-only visual was captured.

The fresh 3D process loaded that exact human checkpoint through Load Game. Its full initial observation matched the producer's final 399,278 bytes (SHA256 `b6b92b753a9d63abc545cc7e5b3f291f4f2a5f4c5b4ee845ccccdbc84787ac20`). The HUD showed Turn 130, 750 BC, with the Pathfinder selected. The process exited normally with the cloned profile unchanged. The result and the settled frame are in `successor-live/human-t130-reload-19-01`. This is a different save from the C5z driver's game above.

The first stock C5z pass hit the Cumae banner while trying to select unit 1628 by its projected tile centre. The corrected driver (`dbd7648`) selects the unit through its visible original UnitPanel ribbon button and still requires the core to confirm the selected unit and its orders. The production executable and the 19 admission conditions are shared by both attempts.

Through the ordinary player launcher, a fresh process loaded T130, executed one End Turn, saved **Augustus Caesar_0131 BC-0725** through SaveMenu, and exited through GameMenu. Its separate 4,173,696-byte manual save has SHA256 `a946f2469f5427898290c1f463f1eea77743412310a37745a4c6611b55c5d68a`. The original T130 checkpoint remains available. The first verification wrapper expected an `obs_initial` file which ordinary mode did not emit. The independent review compared all three real pre-command observations with T130 and all three post-command observations with T131. The latter matched all 399,205 bytes (SHA256 `8b150d1b2fe8c37e825b2b0d37cb5a9870b86dbdc468af7ef3f89d6de67ed2f2`). See `successor-live/player-forward-t131-19-01/independent-product-review.json`. This mode had no `CIV5_PLAY_STATE` observer.

## Replaying the November 20 baseline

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
