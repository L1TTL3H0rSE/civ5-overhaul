# CL31 checkpoint after the 29 October 2026 power loss
## Current integration checkpoint, 30 October 2026

The owner requested merging the existing C5z and CL31 changes into main. This is
source integration, not full CL31 acceptance. Build03 and its header checks pass;
its prefix03 stopped at T143 with the actual SocialPolicyPopup error described
below. The nil-lookup fix passed independent source review and the actual Lua
harness tests. Prefix04 reached T135, then was interrupted at the owner request;
its T143/T160/save/reload and state41 remain unverified. Evidence:
`E:/civ5-cl31-20261021/work/prefix04-owner-stop-20261030.json`, SHA256
`2a50c672b87c8542c30a43f28cf57fa8cc88011ab9bbf26059980691a7d274dd`.

The historical build02 T160 persistence result below remains qualified for those
bytes. Its old popup census did not prove successful T143 consumer execution.
QUIRKS entries from this branch are now Q-108 through Q-111; main's existing
Q-100 through Q-107 retain their meanings. Historical receipt filenames are unchanged.

This is an incomplete implementation checkpoint. The accepted milestone is the
build02 prefix through T160, its save, and a fresh process reload. State41,
T189, the remaining popup labs, replay77, and the final CL31 package remain open.
No final pipeline status has been written.

## Retained evidence

All paths below are under `E:\civ5-cl31-20261021\work` unless stated otherwise.

- `recovery-20261029-after-powerloss.json` is the separate integrity receipt;
  SHA256 `c58f453427a1f38b5fe20f1a1acaef32d64f2f4d39a2fac8b483206f21f0f34b`.
  It checks the frozen binaries, pre-recovery source WIP, accepted raw states,
  save/mods, eighteen journals, restart input copies, and retained archive.
- `state31-20261029-prefix02` completed on frozen bundle
  `E:\civ5-cl31-20261021\host-out\dev-cl31-20261029`.
  Its `civ5core64.dll` producer SHA256 is
  `de899be9e55fcbaa6776498c6751c3eb5faa0bc60abeb235544016bcb47b28e0`.
  Raw T160, post-save, row-47 post-load step, and fresh reload each contain
  53,009,783 bytes with SHA256
  `08d245aed06ca78708438d1fa557c9c1c5c9ab69ce07fc94f17d03d8e1e4d0c0`.
  This matches the retained CL30 state30-05 saved raw state; it is not a private
  cross-producer import or an independent original-client oracle.
- `state31-20261029-prefix02\saves\T160.c5rt` has SHA256
  `a9c74adcadac9275c915fb459dbf704366fcc4f11a972d6c1cd0ddad17cabfd1`;
  its `mods.json` has SHA256
  `71f906bc84bba9414f2a978214ea061081e2d3f8c6872925b2a52663d15c0184`.
  The reload observation SHA256 is
  `bec5ab87f4e793dd6077bce0d4f1fc3682e233dcb4640a078b8cad0d76089ca6`.
  The copied restart save, metadata, and journals in
  `inputs\state31-20261029-prefix02-T160` match the originals.
- Parent acceptance is recorded separately in
  `E:\civ5-astra-resume-20261029\cl31-prefix02-root-review.json`.
- `state31-20261029-prefix02\derived-state-steps.zip` retains 94 derived
  snapshots. Archive SHA256 is
  `ff9bc7bf96db2b25f851bf922104c94965740fd81c3a59998e0f1c77c1a8468a`.
  Every decompressed member was checked before the approved pre-crash removal;
  recovery rechecked the unchanged archive hash and directory against
  `derived-state-steps-retention.json`. Named T160/save/reload evidence and
  CityView command snapshots 45 through 49 remain raw.

## Interrupted run

`state31-20261029-first41` was launched on build02 from the accepted same-producer
T160 input. The last confirmed turn is T164. The last valid disk gate is
2026-10-29 14:54:16.107919 MSK; the former native process was PID 12200.
The run has no final `run.json`. Its `m4.json` contains 2,384,365 NUL bytes;
the original damaged files were left unchanged. State41 and T189 are **NOT RUN**.

The launch was:

```text
C:\Python313\python.exe -B host\cl31_probe\state20.py --name state31-20261029-first41 --chains --resume E:\civ5-cl31-20261021\work\state31-20261029-prefix02\saves\T160.c5rt --resume-mods E:\civ5-cl31-20261021\work\state31-20261029-prefix02\mods.json --m4 11
```

Older state31-04 used an incomplete state41 consumer and stopped at T180;
state31-05 was interrupted after T170. Neither is full CL31 acceptance.

## Source checkpoint and next validation

The state41 probe loads complete installed TradeLogic, including its CancelButton
callback and synchronous visibility handlers. No-op replacements of DoDemandState,
DoClearTable, and ResetDisplay are removed. Five rollback cases record their
specific intended error, trace, request list, pending speaker, scratch, and raw
state. They run only after healthy full setup; they remain unqualified until the
real positive refusal also succeeds. The evidence then requires the same speaker
in state13 and a separate explicit terminal answer. No current run proves this.

Popup acceptance now requires a loaded intended consumer and a successful native
chain; missing consumers and capped listener errors cannot turn into PASS.
Q-108's mutation exemption (Q-100 in the original CL31 branch) is restricted to `BUTTONPOPUP_MODDER_7`, the loaded
`CityEventPopup` consumer, and its own current `Player.AddNotification` native
chain. Other popups, foreign listeners, and historical calls do not qualify;
this still does not attribute every changed state byte to that notification.
GenericPopup remains a known missing framework for the city-fate layout.
The evidence exporter retains setup, responses, negative cases, and continuation
details, and refuses to overwrite the repository summary with more than 1 MiB.

Fresh reload starts only after the saving engine closes. Private producer
identity remains enforced. Build03 currently contains a prepared copy only;
the accepted header commit is separate (`9d70edf`, from main `79df8ed`). A future
build03 must rebuild `save.cpp` via `save.obj`, then the core and final link.
Any changed producer needs its own qualified input; the build02 save is not
declared compatible with build03.

The source review follow-up also adds state41 alongside state4 to the existing
`Deal.SetFromPlayer` / `Deal.SetToPlayer` preparation admission. The installed
`(3a) VP - EUI Compatibility Files/LUA/TradeLogic.lua` includes state41 at line285
and calls both setters at lines296-297; its SHA256 is
`14389393c00472dbef3e6d9173fee195772cecbcad6c9bd9a56d17d45bda3a28`.
This change retains the inactive-response requirement, exact argument count,
integer argument, current UI scratch receiver, recipient for From, and speaker
for To. Operation metadata lists both states. It has not been built or tested
natively. Future build03 must qualify its own prefix through T160 and save/reload
before the full state41 handler, five refusal cases, state13 transition, and
separate terminal answer. Replaying build02 only to rediscover this source guard
is unnecessary; its accepted T160 evidence remains unchanged.

The source-only checks and exact source hashes are in
`checkpoint-source-20261029.json`. The native visibility unit is opt-in with
`CIV5_CL31_NATIVE=1` and `CIV5_CL31_BUNDLE`; it was not rerun after the power loss.
Earlier mandatory unit/schema/patch results are retained under
`mandatory-20261029`; they predate the final source-only corrections.
The follow-up Q100/parties source pins and checks are recorded separately in
`source-review-q100-parties-20261029.json`; they add no runtime acceptance.
Native/build restart requires parent coordination. No native run, build, archive
creation, or deletion was performed during this recovery checkpoint.

## 30 October: build03 prefix and GameInfoTypes prerequisite

Build03 completed on frozen `f5aa89c`; core SHA256 is
`8d46820a77a63a3a33224d77916545b7256cbdb47f7a6a9e554833dbc590b962`.
Its own `state31-20261030-prefix03` reached the accepted T140 raw hash above,
retained as `core/state_step_36.bin`, then stopped at T143. The process exited 0,
but `run.json` is FAIL and `m4.json` is STOPPED. T160/save/reload were not run.
The unchanged terminal evidence is pinned by `prefix03-terminal-20261030.json`
(SHA256 `78c75fc318fee773c9ad60f2c727f98cf447a3d8cb71b0ec69d076d63ef8fb0a`).

T143 SocialPolicyPopup performed 21 native calls, no native refusals, then
reported `SerialEventGameMessagePopup: table index is nil`. Delivery left raw
state unchanged. Prefix02 had the same error and hashes, but its earlier census
incorrectly reported PASS. The current consumer failure remains enforced.

Static localization found that installed SocialPolicyPopup.lua:355 reads
`GameInfoTypes[policyBranchInfo.EraPrereq]`; the pinned database's branch 0 has
NULL EraPrereq. The harness previously attempted `rawset` with that nil key.
The narrow fix returns ordinary nil before consulting or caching the provider.
No original consumer, native guard, popup verdict, or build03 byte was changed.

The focused Lua-only test executes the complete actual harness and verifies no
provider/cache access for nil, cached valid IDs including zero, and unchanged
missing-type behavior. It fails on the frozen pre-fix harness and passes after
the guard; the existing visibility test also passes. Neither core DLL was loaded.
Receipt: `gameinfotypes-nil-lua-test-20261030.json`. This proves the lookup fix,
not the complete T143 consumer: the retained runtime error lacks a full stack,
and a separately admitted prefix04 must validate T143 and its own T160/save/reload.
