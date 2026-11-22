# Own playable map controls

This is a bounded own-client feature in the existing private PLAY session.
It does not qualify or replace the full binary C4-SETTINGS-03/04 contract.
The published cl30-r1 core, VP rules, saves and original Lua remain unchanged.

## Display preferences

PLAY supports boolean GridOn, ResourceOn and YieldOn as client display preferences.
The original Lua checkbox and UI toggle providers remain the event producers.
Game.HandleAction must recognize only actual loaded YIELDS and RESOURCE_ALL Controls
rows after the real CanHandleAction predicate, before mission dispatch. Resolve
ControlType from GameInfoActions; action IDs are not Controls IDs. Validate each
control against its loaded modifier metadata (including Ctrl+R) before the unchanged
mission-only modifier refusal. Grid uses the original Lua G/checkbox/UI provider;
no Grid action or ID is invented. Unknown controls retain their refusals.

In own Play3D, GridOn changes the rendered revealed-cell edge bands and ResourceOn
shows/hides instances owned by the original ResourceIconManager. Its population
uses only current visible, revealed, team/technology-qualified snapshot resources.
Unreadable or hidden resources lose draw/input eligibility immediately; original
destroy callbacks requiring core reads are deferred until readable/revealed.
See [play3d.md](play3d.md) for projection and deferred-removal scope.

In a map-capable PLAY profile (play=true, m2=true, explicit private saves root),
a loaded CommitGameOptions may service this own-client subset only when the full
pre-copy qualified game-option key union matches in type/value except these three
booleans. The exact opaque GetTurnNotifySmtpPassword field stays outside this
client display operation, as in the existing credential provider boundary: do not
read, copy or persist its value. Do not exclude unknown fields by name pattern.
Missing or malformed values and every other dirty game option must be refused
before persistence. AutoUIAssets-derived SmallUIAssets must not introduce an
unapplied change. This is not evidence of native active-player option equality
or application. The general loaded options-apply bridge remains unsupported.
Record the distinct client display scope; never report core_options_applied or
send a core command for this display-only operation.

Preserve the optional commit flag's existing Lua arity/truth conversion. A true
flag applies the client values but skips disk writes. Otherwise atomically persist
only the three booleans beneath the explicit private saves root, separate from
save entries and frozen UserSettings.ini. Reuse m4Root/m4Path and existing atomic
metadata publication; retain all path/reparse checks. A failed write must surface
as failure and must not claim persistence. Bound and validate the stored record.
At map-capable PLAY host construction only, fill missing cached entries for the five known
current-derived booleans GridOn, ResourceOn, YieldOn, ShowTradeOn and HideTouchHelp,
requiring boolean current values. Cold c3c/MainMenu hosts stay unchanged and do
not invent map fields or load this map preference record.
Retain existing cached values and any dirty
difference. This repairs the prepared profile omission without a blanket sync.
If a persisted record exists, refuse any pre-existing current/cache difference
in those three map flags before loading it; do not erase a dirty map value.
Unrelated dirty fields stay intact and continue to block a later commit.
Then load the dedicated persisted three-flag record into current/cache before
original map UI initialization in
each PLAY process/generation using that same private root. Other runs and original
user files must remain untouched. Do not add a generic settings subsystem.

## Checks

The loaded `INTERFACEMODE_MOVE_TO` action enters its matching InterfaceModes row
after native CanHandleAction. The action must have no mission, command, control
or automate category, so that real predicate reaches the SDK selected-unit
CanDoInterfaceMode path. It uses the existing SetInterfaceMode transition,
including repeated-mode cancellation, with SelectAll/SelectType false and no
confirmation. The key alone submits no movement command.

In the explicit private PLAY profile only, UI.CanDoInterfaceMode resolves that
unique pure loaded action and returns its real CanHandleAction result. The owned
adapter admits the current VP dot call and the checked UI colon receiver; this
does not widen the generic cold C4-NATIVEUI-14 stack contract or other modes.
The original WorldView target handler keeps its normal predicate/mission order.
Its complete PUSH_MISSION/MOVE_TO tuple reaches the existing guarded CL3 `move`
envelope only for unmodified flags0 input, an owned live selected unit and a
currently visible empty noncity target with an actual adjacent move offer.
Queued, grouped, attack, city, occupied and long-path variants are not admitted.
No attached mutating Lua or raw DLL fallback is used. Verify M plus an adjacent
legal tile in the live client; synthetic mode/provider tests alone do not accept movement.

Exercise real Lua toggle and checkbox order, actual action routing and native
predicate refusal, Lua boolean/arity handling, all three fields, pre-copy refusal
of unrelated/unknown/missing/type-invalid fields, auto-assets refusal, failed-write
reporting, skip-write, and a fresh host/process reading the persisted values.
Retain city transient yield overlays and unchanged fortify behavior. Existing
C4 diagnostic vectors must remain unchanged; source tests alone do not prove the
live map toggles, persistence or zero callback errors. Review those in a fresh
native run together with pan, projection, picking and the full playable cycle.
