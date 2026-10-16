# C4s — implementer handoff

**PARTIAL; ANALYST 14a. Implementers receive client/spec only.**
TextureBar's rectangular behavior, native sampling/shader and normal screen
UI blend are qualified. Conditional clipped smooth lookup is identified.
Owner resource/dispatch, GPU output precision and Meter radial raster remain open.
No game, engine, client renderer or M2 fixture was executed in C4s.

Use [contract](c4s-contract.md), [data](c4s-data.json),
[family index](c4s-families.json), [unresolved](c4s-unresolved.md) and
[provenance](c4s-provenance.md). No private analysis is needed by implementers.

## Expected outcome per row

| Row / source control | Expected implementation outcome | Remaining acceptance boundary |
|---|---|---|
| 19, BuildMeter at [-7,70,64,64] | Construct TextureBar's two same-resource pieces; retain both p/q and whether setters ran. For Down, after SetPercents(0,q), primary height=0; q>0 enables second piece at the control origin with height round(binary32(q*64)), source width64 and source height equal to that result. Shadow tint is White,99. | Actual q/history is absent from C4r's receipt. Select the real base/index pair and applicable native or clipped smooth path; verify final GPU pixels separately. |
| 19, BuildMeter at [-7,126,64,64] | Apply the same contract to this independent instance and its own source/core inputs. Do not reuse another city's q or cached crop. | Same gate; first percent zero does not justify skipping the control or declaring an empty success. |
| 19, BuildMeter at [-7,182,64,64] | Apply the same independent state and draw order. Ordinary children still traverse when the active extent is zero. | Same gate; do not infer three identical q values from three identical first percentages. |
| 19, XPMeter | Omitted Direction is Right. The initialized full source and subsequent horizontal crop are distinct states. Keep source percent calls and existing visibility. | Shared image pipeline gate when this control is actually reached/visible. No extra C4s owner frame is claimed. |
| 19, GrowthMeter / HealthMeter | Use Up: destination starts H-k, source starts TY-k. Ordinary Color does not tint these TextureBars; retain source Hidden state. Do not add H to the source origin to avoid negative UVs. | Effective negative-coordinate addressing must follow the qualified shader/profile. These hidden declarations are not new visible blockers inferred by C4s. |
| 19, WorkerProgressBar | Same Up crop, 46x45 control; retain WorkerMeter's measured logical dimensions and the source setter calls. | Shared resource/pipeline gate; no new worker activity was run. |
| 103, ten TopPanel Bars | Preserve C4q's two colored Boxes and Up unfilled-height rounding. Bar defaults are separate from TextureBar. Keep all ten supplied rectangles and sibling alpha128/255. | C4r already closed these submissions; no additional context gain. Raw IGE overlap and general GPU pixel acceptance are unchanged. |
| 28, ResearchMeter | Preserve Meter's independent p/q, white/default ShadowAlpha0.5, primary Color, split-half geometry and radial state. Authored ShadowColor is ignored. | C4-WIDGETS-15 / MEASURE-C4S-METER; no new complete radial shader contract. |
| 13, EndTurnTimeMeter and EndTurnTimeMeter_TurnEnded | Preserve each selected resource, 100x100 Size and independent state. HasShadow enables same-primary-RGB shadow with ShadowAlpha0.5 unless explicitly overridden. ShadowColor="0,0,0,100" does not make it black. | Same radial gate. No multiplayer timer or engine run occurred. |
| Other selected M2-context progress declarations | Dispatch by native tag: Bar, TextureBar or Meter. Apply the class defaults/rules while preserving original declarations, routes and Lua calculations. | 74 declarations across 22 XML files are an inventory, not 74 live-control or raster passes. |

For the three BuildMeters, when q=0.5 the expected second destination is
64x32 and its UV extent is (1,0.125) for either measured 64x256 candidate pair.
When q=1 it is 64x64 with UV extent (1,0.25). If no percent setter ran after
initialization, both pieces still have full 64x256 source windows in 64x64
destinations despite p=q=0. If SetPercents(0,0) ran, the second is disabled and
the primary is degenerate. These cases must remain distinguishable.

## Implementation and validation order

1. Add the TextureBar state machine and submitted source/destination windows,
   including resize-without-replay and separate second-piece enable state.
2. Feed the pieces to the image pipeline in second/primary/children order.
   Apply rules18-22: native point/wrap or the identified clipped smooth path,
   tint/branch-alpha shader arithmetic, then RGB source-alpha and additive-alpha
   screen-pass blending. Preserve C4q Bar geometry and its color-only shader.
3. Execute the new control vectors in the implementer's own harness. The
   provided validator checks documents, references and group coverage only.
4. In a separately authorized implementation run, record every BuildMeter's
   setter history, p/q, resolved resource identity/logical extent, clip and
   submitted pieces. Keep a precise remaining pipeline diagnostic where needed.
5. Use the later original-client observations specified in the unresolved
   ledger for pixel qualification. Do not turn this static handoff into an
   authorization to launch the game under the analyst task.

Validated delivery: **3 computational families, 34 rules (30 resolved,
4 UNKNOWN), 141 vectors**. Each resolved rule has at least three vectors;
families contain 96 TextureBar, 30 Bar and 15 inventory/Meter vectors. All
12 suites and all 12 self-tests passed. All **147 inherited vector files /
4,853 vectors** remain byte-identical. These are schema/reference checks,
plus manual boundary/source checks, not native or client-renderer conformance.

Retained C4r baseline stays **116/125**, remaining IDs
**7,16,19,20,35,71,76,104,110**. C4s changes no ledger, fixture, provider,
pin, executable, launcher, mod, database, save, main branch or CL9 host code.
No push/merge. There is no justified 117/125 or 119/125 claim from this work.
