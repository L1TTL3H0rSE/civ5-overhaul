# Bounded client idle-audit acceptance

Preparation only: no native/compiler/GPU run was performed by this implementer.
Use the root-qualified current client/core/data/toolchain and the existing remote
supervisor/resource gates. Do not reuse or overwrite accepted runtime output.

## Two explicit profile options

Both are optional **boolean** fields of `profile.core`, default false. Missing or
false `ui_idle_audit_deferred` does not resolve/call the new setter. True requires
its actual export and successful call before load; success is recorded in
`m2-core.json.ui_idle_audit_deferred_before_load`. Any other JSON type refuses.

For an explicitly cloned/re-pinned test profile, set:

```json
{"core":{"ui_idle_audit_deferred":true,"ui_idle_audit_query_observation":true}}
```

This is an overlay, not a complete runnable profile. Root retains/re-pins every
existing source, bundle, save, registry, height and surface identity. Paired
default observation uses the same profile with only `ui_idle_audit_deferred=false`.
No installed profile, normal owner-play default, core source or core driver is changed.

`m2-effects.json.c4l_query_observation` contains bounded in-memory rows for exactly
PlayerCanEverResearch, PlayerCanResearch, PlayerCanMaintain, CityCanMaintain,
PlayerCanTrain, CityCanTrain, PlayerCanConstruct, CityCanConstruct, CanHavePromotion.
It records raw shared-bus census (including absent/zero), Add/Remove/RemoveAll
post-state, actual dispatch arguments, listener entry/return/error and order,
callback pointer/source/context/environment, actual TestAll/TestAny boolean use,
and final handled/aggregate. Pointer identities are process-local; compare source,
context and actual order across runs, not addresses. An unevaluated boolean is
marked rather than claimed to have participated after short-circuit aggregation.

Census boundaries: providers bound before contexts, contexts initialized, before/
after initial pump, each of three idle frames, and before/after focus (also error).
Weak collection is observed at later census/dispatch; no extra callback references
are retained. The original weak-table `lua_next` dispatch and aggregation stay
intact; no handler is replayed. No per-query synchronous file write is added.

Hard limits: 524,288 rows; 256 detailed listeners per census; 16 arguments per
query; 1,024 bytes per scalar string/debug source. Counts remain actual where
detail truncates; `overflow=true` and/or row truncation means incomplete evidence,
never zero listeners or PASS. The normal existing effects diagnostics write the
buffer. A paired real M2 run still owns terrain/focus/anchor/height/render acceptance;
this instrumentation and a cold test do not establish full-client equivalence.

The connected DEFAULT run reached all three idle frames but exhausted the former
65,536-row cap before the command: 32,826 actual dispatches, 65,536 retained rows
(32,723 dispatch/aggregate pairs plus 90 census rows), and 215 missing row attempts.
The larger finite cap allows headroom for the connected pair and subsequent normal
focus run; completeness still requires no overflow in each actual run.

## Cold check using the existing executable

The existing `--self-test` calls `c4lQueryObservationSelfTest` in
`vectors_c4l_events.cpp`. It exercises actual Lua shared/local count distinction,
false and numeric-zero returns, protected non-string error without `__tostring`,
actual callback count/order/context, Remove/RemoveAll/weak collection, nil on an
empty bus, stack balance, acceptance of the final available row without overflow,
and continued real dispatch after observation overflow.
Default-off absence is checked first. Existing C4l vectors remain unchanged.
Run the required cold/C4l regression suites remotely after source review.

## Separate connected rejection executable

`c4l_idle_live_test.cpp` follows the existing `c6y_live_lua_test.cpp` TU-substitution
pattern. It replaces only `c6FocusCheck` in its own compiled M2 translation unit,
after real contexts/initialization and three rendered idle frames. It does not
insert a command into the production executable. The usual client offer-only
preflight intentionally refuses invalid tuples; this explicit negative test uses
the public core ABI with an actual offered production/train envelope, changing
only its coordinate, as in the existing CL3 rejection control. The normal
`command_inflight` guard is held during the synchronous submit.

Build recipe, from the candidate's completed `client/out/build.json`:

1. Verify all candidate source/header and object hashes against that manifest.
   Compile the test TU using a copy of `objects.c6_world.argv`, replacing its final
   source and `/Fo` arguments with this test source and a new private `harness.obj`.
   Preserve `objects.c6_world.include` as INCLUDE and the existing compiler gates.
2. Take the recorded link argv, remove its `.obj` arguments and `/OUT:` argument;
   append `/OUT:<fresh>/c4l-idle-live.exe`, every verified build object **except
   main and m2**, then the new harness object. This avoids duplicate M2/main
   definitions; the tool source includes the candidate `m2.cpp` itself.
3. Stage the identical pinned `r1_lua.dll` beside the executable. Use the same
   private profile/data/runtime mapping and supervisor as the actual M2 fixture.
   Do not invoke the historical `c6y_check.py` runner unchanged: it has old paths.

Exact CLI (six positional arguments):

```
c4l-idle-live.exe PROFILE INSTALL MODS SAVE FRESH_CORE_OUTPUT QUALIFIED_SURFACE_DIRECTORY
```

The test sets only the existing `--m2 --m2-resume --c6-focus-check
--c6-surface-snapshot` route and uses the qualified 1914x1051/scale1 surface.
Run the identical CLI twice with separately pinned profiles/fresh output roots:
`ui_idle_audit_query_observation=true` in both, explicit `ui_idle_audit_deferred=false`
for DEFAULT and `true` for the candidate. The report retains that actual boolean,
checks the recorded successful preload setter path against it, and uses the same
phase label in both modes. There are no extra snapshot APIs or query calls in
either branch. It requires connected C4l, three actual frames,
complete post-idle census, actual human-active T129/player0/next-ID4, and an
actual offered production/train command. No other fixture is silently substituted.

Both branches verify pre_command_4 artifacts absent before submission and the
actual rejected/ID4/coordinates-mismatch outcome. The candidate additionally
requires fresh pre4 artifacts, full pre4/post4 snapshot projection equality with
only the same three documented volatile hash exclusions as stand/snapdiff.py,
and byte-exact pre4/post4 player observation. DEFAULT instead requires all pre4
artifacts still absent after the rejection; it retains actual step4 snapshot,
observation and audit files without claiming an independent pre-query checkpoint.
Both branches require unchanged actual `commands.jsonl`; exactly one
matching request/reply journal row; live observation equality; legal offers equal
except the expected consumed ID rebased in their wire requests; no new Lua/UI
failure; complete non-overflowed listener evidence. All raw state responses and
snapshot/audit identities are retained in `c4l-idle-connected.json` and core output.

After proof, the test unwinds through existing M2 diagnostics and LuaHost/Core
ownership. It marks PASS only after `m2-core.json.close_success`, source-save
immutability, and a completed proof. The normal focus routine and further world/
height ticks are never run after next-ID changes. `focus-error` census denotes
this test-only unwind slot, not a failed real focus; the separate test report
states its scope. Review the supervisor exit receipt, M2 close/teardown/effects
and all recorded artifacts; a JSON PASS alone does not admit a run.

A **paired outcome gate is mandatory for client acceptance**: root independently
compares actual DEFAULT step4 against candidate step4 using the full structural
comparator with only the existing three volatile hash exclusions, byte-exact
step4 observation, raw live legal/observation and offered/request/reply journals,
and actual listener return/error/effects. Separately retain candidate pre4==step4.
Pin both plans, source/core/input identities and the chosen request; reject an
unexpected default result. A per-run PASS only qualifies that run's checks/close,
not this independent pair gate. DEFAULT post4 is a delivered rejection outcome,
not an oracle for hidden state immediately before queries; later queries could
converge differing earlier state, and the snapshot remains a projection. Do not
substitute step3 or the last idle snapshot: those precede parts of the actual UI
and fixture read phases.

This connected negative pair is additional to the separate normal paired M2
3D/visual acceptance. Nonempty actual listener lists require comparing their real
return/error/effects at affected boundaries. Captured input-only GameEvents parity
or the earlier core-only result cannot replace that check.
