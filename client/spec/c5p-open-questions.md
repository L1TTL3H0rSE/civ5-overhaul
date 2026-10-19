# C5p open questions (analyst, turn/event flow)

Rows and evidence: `c5p-event-producers.md`. Everything below is either an UNKNOWN row with its static boundary or
an instruction to the implementer (C5n) / engine (CL18) derived from a BINARY row.

## C6o continuation, 19 October 2026

[c6o-ui-scheduling.md](c6o-ui-scheduling.md) now identifies the gameplay consumer,
local all-queue pump priority and pending-dirty merge boundaries. Its 41 supplied
vectors qualify those rules only. Full frame placement, eligibility flags and
AI-phase busy values remain open. The Q1/Q2 text below records the earlier
C5p/CL18 boundary and interim policy; it is not evidence that the newly identified
helpers are still unknown. Follow-up engine questions are in
[c6o-open-questions.md](c6o-open-questions.md).

## Q1. Complete frame policy (C5P-QUEUE-02) — UNKNOWN

[c6q-event-routing.md](c6q-event-routing.md) corrects the old single-queue
description: checked AI-status routes use intermediate, while checked native
ActivePlayerTurnStart and UI-thread ScoreDirty use gameplay. Normal gameplay
delivery selects a suffix; intermediate swaps buffers and delivers once under
its reentry lock. Stored order is qualified per admitted batch, not globally.
The identified local pump calls gameplay, intermediate, then serial. Its
supplied cross-queue examples do not establish one pump per application frame,
complete gameplay record lifetime, or busy values inside AI callbacks.

[c6r-root-order.md](c6r-root-order.md) now identifies an enclosing root
entry with an earlier distinct queue, a later busy observation gating gameplay,
intermediate/serial calls and a separate state/helper gate. This is a projection
of selected actions and direct calls; it does not establish consumer delivery,
nested callback behavior, frame frequency or a generic ContextPtr update rule.
Its admission differs from the separate C6q local pump.

**Client policy:** retain the existing CL stream/flush order as explicitly
interim where the enclosing path is unresolved. Carry the C6q route correction
and the CL requests in [c6o-open-questions.md](c6o-open-questions.md) into the
next engineering brief; do not infer a complete scheduler from event names.

## Q2. setDirty from a non-UI thread (C5P-DIRTY-04) — UNKNOWN

During the AI round the core thread's setDirty calls land in a pending bit set (and never post ScoreDirty). Where that
set is merged into the live set was not found. **For CL18:** if the engine can tell, record the calling thread/phase
on ui.setDirty records. **Client:** treat AI-round setDirty as dirtying the live set before the first post-resume
flush; this is an interim, not BINARY.

## Q3. Load ordering of GameplaySetActivePlayer (C5P-LOAD-02) — UNKNOWN

Payload and multiplicity are BINARY (one `(active, -1)`, queued before every SetupGraphical unit/city event). The
world-view initializer is reached by virtual dispatch only; its position against SequenceGameInitComplete,
LoadScreenClose and context shows is not established. No native producer of LoadScreenClose exists (Lua-origin);
none was found for SequenceGameInitComplete. **Keep CL16's order** (after context creation, before the initial
rebroadcast) — it does not contradict the binary.

## Q4. PlayerTurnStatus TURN_STEP (C5P-TURN-06) — UNKNOWN name

Status 2 posts a third record type whose Lua name was not bound (AIProcessingStepChanged by adjacency only). Do not
deliver it under a guessed name; log it.

## Q5. SpecificCityInfoDirty third field (C5P-DIRTY-06) — UNKNOWN

Owner and city id are posted; where eUpdateType lands was not visible in the decompiled body.

## Q6. Popup Choice1..3 (C5P-POPUP-03) — UNKNOWN content

Neither AddPopup path writes them. Installed type-16 consumers do not read them; deliver empty strings.

## Q7. Auto-cycle gate predicate (C5-SELECT-08) — UNKNOWN

One of the six auto-cycle gates is an event-queue predicate whose meaning was not resolved. The other five gates
and the DLL call are BINARY (C5P-SELECT-02).

## Instructions derived from BINARY rows (for C5n / CL18)

- **C5m Q8 (T129 idle, no head unit):** the original reaches a head unit through `setCycleSelectionCounter(1)` →
  first unblocked interface update → `CvGame::UpdateSelectionList` (DLL). The client needs an engine entry for
  UpdateSelectionList (CL18) and must call it once on the first update after the counter record where none of the
  gates holds (focus, city screen, diplo/popup, PLACE_UNIT, city selection). No UnitSelectionChanged comes from the
  exe for that selection; UnitPanel emits its own pair (C5-SELECT-05).
- **C5m Q5 (TopPanel T129):** SerialEventGameDataDirty is the Lua transport of GameData_DIRTY_BIT (11), posted at
  the flush after `ui.setDirty(11,true)`.
- **CL17 updateCityScreen:** no direct event; deliver SerialEventCityScreenDirty at the flush (bit 21) with the
  companion dirties, and drop it if CityInfo (18) is dirty in the same flush (deliver CityInfoDirty instead).
- **CL17 popup type 16:** Data4 = iFlags, Data5 = 0, Priority = 10000.
- **C5m Q7 (`UI.GetLastSelectedUnit` inside the Library response):** not resolved by this area.
