# C5g measured integration boundaries

IMPLEMENTER under decision 14a, recovered and SHA-256 verified CL11 bundle.
Only supplied contracts, permitted source and own runtime evidence are used.

## Slice 1: first original callback

CL11 closes the C5f `GetOpinionTable` stop. The original DiscussionDialog next
fails at line 260 because `PopupPriority.LeaderDiscuss` is absent from the
client environment. C5e seals LeaderHead/LeaderDiscuss/LeaderTrade as 63/64/65;
the next client slice supplies those values. No partial screen was answered.
The baseline remains **0/2 decisions, 0/5 actions**.

M1 707/707, self-test, three exact P2 menu hashes and SV 915/22/131 are retained.
M2 is 119/125: Civilopedia (1) completes on CL11; GameMenu (104) refuses the
new task's private root because the inherited client is pinned to C7d's root.
C7d persistence acceptance on this baseline is NOT RUN. Isolation of the new
explicit C5g root must preserve all existing containment/publication guards.

## Reference and visual boundaries

A5's first M3 decision is the France dialog after the transient T128 HUD and
automatic AI remainder. The baseline failed-frame still shows the normal HUD,
without speech or Back. The right ribbon is present but has empty portraits
and colored rectangles. World/minimap are black; city production shows green
gears and cramped labels. A5's HUD and France side-by-sides were read in place
and visually inspected. No native P2 pixel parity or 3D leader is claimed.

The callback still contains `TXT_KEY_CIV_NETHERLANDS_SHORT_DESC`, whereas A5
shows “The Netherlands”. C5e requires preserving the native callback sentence;
no client-side substitution is introduced.

The recovered CL11 bundle has no `civ5host64.exe` at initial deployment.
Standalone R129/H130 parity is NOT RUN unless that exact bundle is supplied.
Full original-UI repeatability, remaining controls and live input refusals
remain NOT RUN until reached and separately recorded.

## Slice 2: complete event delivery is still blocked on CL11

Build `35b5cbb2bc254a9cdcb9066dfe554391ef9dacd79d056e1a26702c7933c3961a`
supplies the sealed 63/64/65 priorities and uses the owner's separate C5g
private-save root with the inherited path/publication guards. M2 is **120/125**;
the remaining IDs are 7, 20, 35, 76 and 110. M1/P2/self-test, SV outcomes and
all required contract suites are retained.

The real first `(9,12)` event reaches all five original subscribers. The
DiscussLeader and DiscussionDialog callbacks complete. Three other subscribers
fail; dispatch therefore stops and no partial delivery is answered:

| Subscriber | Observed failure | Required next qualification |
|---|---|---|
| DiploTrade / original TradeLogic | line 401, `g_Deal:ClearItems()`, native `LuaTypes.Deal.ClearItems` entry, CL8 pending refusal | Engine-owned callback effect at state 12. CL11 only stages this operation inside the state-4 response transaction. No client no-op, skipped listener or substitute deal is permitted. |
| LeaderHeadRoot | line 191, local `GetMoodInfo` is nil; captured from `EUI.GetMoodInfo` at line 20 | Source/environment handoff. The sealed CP InfoTooltipInclude defines global `GetMoodInfo`; this Root uses `EUI.GetMoodInfo`. Current client has no EUI_context instance. This is not proof of a wrong native VFS winner or a bug in the original game. Do not alter frozen winners or invent an alias. |
| NotificationPanel | line 1403, active player's `GetEspionageSpies()`, native `LuaTypes.Player.GetEspionageSpies` entry, CL8 pending refusal | Engine-owned pending read/effect qualification for the original right-ribbon refresh. |

The public `host/core/README.md` explicitly refuses direct ClearItems outside
the state-4 response transaction. The supplied CL11 opinion callback admission
does not cover this net-new callback effect. Implementer 14a does not extend
that native permission set. Both decisions, all five actions and H130 remain
unreached; Escape/stale/duplicate/wrong-speaker **live** acceptance is NOT RUN.
Existing pure input/transaction self-tests are not substituted for that result.

The failed-dispatch frame already contains the original bottom-center France
panel, Napoleon's title, FRIENDLY and Back. Its speech preserves the native
Netherlands localization key. The ordinary HUD remains drawn behind it in this
build, unlike A5 R2. The flat backdrop and original foreground context need a
separate application-view draw boundary; no 3D leader scene is planned here.

Further client trace isolates the Root helper's missing initialization:
`EUI_utilities.lua:9` obtains the parent InGame context, but its `GetID()` at
line 10 returns an empty string. The original conditional therefore includes a
local core library instead of loading EUI_context. C4-LOAD / C2-ENV-08 and
`m2-hud-contract.md` describe this conditional. The next client slice declares
the application root as ID InGame; it neither prepopulates UI_bc1 nor aliases
GetMoodInfo. Original EUI_context/EUI_tooltip_library must execute and publish
the shared table themselves. Its measured outcome is recorded separately.

## Slice 3: original shared EUI initialization and leader application view

Build `989675345e30921f06944d0b280e6f8068fb9125eb96f173c76181d558484bae`
declares the application root ID as InGame. The original EUI conditional now
loads exactly one `InGame/EUI_context`; all five selected chunks complete,
including EUI_tooltip_library. LeaderHeadRoot's original callback completes.
No helper alias or prepopulated EUI table is supplied by the client.

The active leader popup now replaces the ordinary HUD with a flat black
backdrop. Its unchanged DiscussionDialog contains Napoleon the Mighty of
France, FRIENDLY, the native sentence and the original Back. The right
CivPanel is reparented to DiscussionDialog at offsetY=0. No 3D leader scene
is rendered. This is a visible **failed-dispatch** frame, not an answered or
fully accepted decision. TradeLogic ClearItems and NotificationPanel
GetEspionageSpies remain refused. Both fresh runs stop before any input.

Against A5 R2 / C4u G02-G04, the title, mood, bottom-center speech and Back,
hidden normal HUD, and right ribbon have the correct broad placement. The
unresolved Netherlands key creates additional wrapping; civilization/leader
portraits are empty or show colored rectangles. The ribbon retains its prior
747-unit clip instead of the full leader height: its original refresh fails
at NotificationPanel:1403 before ProcessStackSizes at 1651. Do not call that
later source function separately or hardcode a full-height rectangle. The
InfoAddict companion is also absent; C4u G16 requires its original
LoadScreenClose/lookup/reparent lifecycle. A5 is scale 1 at 1914x1051; these
P2 previews cannot establish exact pixel parity.

AI callbacks now advance original update/animation handlers on CL8's same
bounded coroutine, including nested events. Ordinary errors are recorded and
rethrown; the coroutine override is restored even after budget failure.
Ten frames render. The first three captures show no processing banner;
the final tree contains the original `Processing Turn For France` title and
visible animation. Later frame capture is required to validate its pixels.
Original TopPanel/TechPanel IsObserver and session reads remain refused;
NotificationPanel update reaches GetEspionageSpies, and TopPanel update
refuses a reentrant client core query. No error is replaced with a value.

## Load-phase and repeatability limits

C4u's newly available phase handoff was consumed read-only. The inherited
production loader calls the supplied CL11 `end_turn_interactive` adapter
without a window input to reach the saved T128 AI remainder. That call is
recorded as one loader `end_turn` command, outside the two answers/five
actions. It is **not qualification of the original game's automatic-load
scheduler**. Native serial/update flush order is still UNKNOWN; raw streams
remain separate. The displayed NEXT TURN during processing is not accepted
as PLEASE WAIT, and no synthetic event is inserted to force that text.
The inherited IsGameCoreBusy idle-state input does not measure the original
engine's busy predicate in these new phases (C4-STATE-08).

The two build-3 pending snapshots are identical: zero changed bytes in
50,350,267 bytes, identical snapshot JSON and observation. Present gameplay
journals and commands match. `calls.jsonl` differs in original random tip
selection; `core_requests.jsonl` differs in PID. These diagnostic streams
are retained without normalization. This comparison ends at the **first
unanswered boundary**; it is not R129/H130 equality or a full-script repeat.
The offline whole-script comparator returns NOT RUN unless both scripts
record two original answers, five actions and H130.

## C7d regression found by the build-3 reload gate

Build 3's first save/menu generation passes, but reload generation 1 fails
before Continue. Its original LoadScreen chunk intentionally sets its own
`MapModData=nil` at line 1. C7d had mounted that front-end screen directly
under the previously unnamed InGame root. Giving InGame its correct ID
exposes the wrong parent: EUI_utilities enters the InGame singleton branch,
then indexes LoadScreen's nil MapModData at line 12. The later popup-suppression
assertion catches the failed chunk; it is not a permission or native-save
failure. Both native generations close, owner folder metadata is unchanged,
and the recovery menu is shown. Build 3 C7d acceptance is **FAIL**; later quick
reload and fresh-process acceptance on that build are NOT RUN.

The next build gives the front-end LoadScreen a client-owned LoadingView
presentation container, separate from the immediate InGame parent used by
the EUI singleton conditional. It preserves the original nil rebind, source
includes, Continue callback and all persistence guards. The application
also rejects a failed LoadScreen chunk before testing Continue. Full C7d
retesting must pass before this integration slice is accepted.

Build 4 exposed a second client defect in that new container: it had no
context owner, so the context-load ledger dereferenced a null owner before
executing LoadScreen. The process exited with `0xC0000005`; this is retained
as FAIL, with no successful-close claim. Build 5 supplies the real InGame
owner while preserving LoadingView as the immediate presentation parent.
Its fresh-process original LoadMenu/LoadScreen/Continue path passes and closes
normally. The selected build-3 checkpoint restores identical observation,
UI, HUD and its hash-bound present journal; only CurrentTime differs among
HUD controls. Full build-5 manual/quick/fresh acceptance is recorded separately.

## Processing animation endpoint

All ten build-4 AI frames were retained. None displayed the processing banner.
The original TurnProcessing.xml spells `Cycle="once"`; after a real frame
delta exceeds its duration the client treated that spelling as unsupported
and suppressed the branch. Build 5 recognizes exactly this source spelling
of the existing Once behavior. Its regression check verifies that the endpoint
stops at alpha 1 and leaves the child label drawable after a large delta.
This is not permission to force PLEASE WAIT or invent native processing events.

## Final build-5 qualification

Two final M3 runs stop at the same incomplete first dispatch: DiscussionDialog
and LeaderHeadRoot complete, while native ClearItems and GetEspionageSpies
are refused. Both runs close normally with **0/2 answers and 0/5 actions**.
Their pre-dispatch command-boundary state is identical across 50,350,267 bytes;
snapshot JSON, observation, commands and present gameplay journals match.
Three random-tip records and one PID record differ in the diagnostic journals.
No normalization was applied. R129/H130 equality and live Escape, duplicate,
stale and wrong-speaker answer refusal tests are **NOT RUN**.

Build 5 captures ten AI frames in each run. Frames 2-10 visibly show original
Processing Turn For labels; the button still says NEXT TURN. All 24 final
previews were inspected against the A5 side-by-sides. The France frame is
byte-identical between runs. Other frames include real clock differences;
there is no full visual-parity claim. The native Netherlands localization key,
empty portraits/badge, stale ribbon clip, absent InfoAddict companion and
black world/minimap remain visible gaps.

Final C7d acceptance passes all three manual/quick generations and a separate
fresh process loading the newly saved replacement checkpoint. Original
LoadMenu selection and LoadScreen Continue are recorded; every successful
generation closes. Observation/UI/HUD and the hash-bound present city-damage
journal match exactly; CurrentTime is the only HUD-control difference.
This preserves C7d's existing accepted scope. Played-round autosave, global
quickload hotkey, Unicode entry, adversarial path races, busy/pending save
refusals and corrupt/incompatible reload remain NOT RUN.

M1 stays 707/707 with self-test and exact P2; M2 is 120/125. All 1068 SV
outcomes are unchanged (915 PASS, 22 FAIL, 131 NOT RUN), and the required
contract suites plus m4 and their self-tests pass. These retained gates do
not qualify M3. Native ownership must resolve the two callback refusals
before the unchanged canonical script can proceed; no client substitute,
skipped subscriber or partial-dispatch answer is proposed.
