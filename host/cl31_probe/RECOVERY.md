# CL31 checkpoint after the 29 October 2026 power loss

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
Q-100's mutation exemption is restricted to `BUTTONPOPUP_MODDER_7`, the loaded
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
