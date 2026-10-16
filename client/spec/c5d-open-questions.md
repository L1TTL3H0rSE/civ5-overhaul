# C5d implementation gaps and measured limits

IMPLEMENTER under 14a. This file records client integration measurements only.
No host analysis or Firaxis executable inspection was used. Original game/mod
Lua and XML remain unchanged; DATA is selected by the client's loaders.

## C5D-LOCALE-ARG — CL8 missing argument terminates the process

**Measured, engine boundary.** The verified final CL8 bundle exits 78 during
original RelationsPanel initialization. Its selected
`CityStateStatusHelper.lua:541` calls
`Locale.ConvertTextKey("TXT_KEY_AT_WAR_WITH", "Monaco")`. The copied localization
database contains `[COLOR_NEGATIVE_TEXT]At war with {1_enemy} (Warscore:
{2_Num})[ENDCOLOR]`. CL8 reports
`unsupported: Localization::String::toUTF8.argument "2_Num"`.

Retained attempts: `client/out/m2-cl8-bind` and `client/out/m2-cl8-leader`.
The latter records the exact native entry in `m2-core-calls.jsonl`, sequence
190357. The client now raises a visible Lua error before this exact known-fatal
call on the pinned CL8 hash. This is containment, not a successful localization
result. There is no replacement text, omitted argument or invented warscore.
RelationsPanel was already outside the inherited 106 complete contexts.

## C5D-MEMORY — initial ledger retains duplicate database payloads

The `cl8-locale-guard` run reached its renderer with about 10.65 GB of private
process memory and waited at the mandatory 6144 MiB shader-compile gate (first
sample: 3474.625 MiB free). The client preserves the run and checks every 60 s.
Its summary contains 386,526,562 bytes; the full trace accounts for about 309 MiB
of successful DBIterator rows and 45 MiB of GameInfoTable rows alone.

Windows Update interrupted that attempt; it is **NOT RUN**, with 72 recorded
60-second waits. Its artifacts remain preserved. The r2 launch built and ran the
revision that retains complete payloads in the flushed trace and only their
sequence/location metadata in the in-memory summary. Renderer initialization
precedes core load, with both shader and core-load gates enforced. `r2-base`
completed M2 at 109/125; `r2-locale` completed at 110/125. A sampled private
process allocation was 3.20 GB (a sample, not a measured peak).

## C5D-PREGAME-PENDING — original leader callback cannot finish on CL8

**Measured engine dependency, repeated in r3.** `r3-base-m3` and `r3-dump`
on client `130e1138...` reproduce the `r2-locale-m3` stop. Both loaded all four
selected original leader chunks and dispatched the first native `(speaker=9, state=12)` event.
The original DiscussionDialog callback reached
`game/Assets/Gameplay/Lua/GameplayUtilities.lua:24`, where
`GetLocalizedLeaderTitle` calls `PreGame.GetLeaderName(playerID)`. CL8 returned
`core calls cannot reenter an engine operation`; pending dispatch returned -1.
The event is consumed, but its native decision remains unanswered. No answer
command, button click or continuation was sent. The captured failure frame has
no visible leader panel. This is not a working leader screen.

The r3 driver records `foreground_at_start=false` and reaches native dispatch;
it targets only its own HWND. The old foreground requirement is no longer the
blocker. First-pending observations and snapshots match between the two r3
runs byte-for-byte. This is prefix repeatability, not a completed M3 script.

The published CL8 contract explicitly admits only the new `PreGame.IsVictory`
read during pending; earlier PreGame reads remain idle-only. A native provider
permission/contract extension is needed before the unchanged original callback
can complete. No cached replacement name, source edit or partial-handler click
is used. The same helper later calls `PreGame.GetCivilizationShortDescription`;
that next call is source-derived, not dynamically reached.

## C5D-TRADE-VALUATION — possible next original TradeLogic boundary

The selected original TradeLogic calls `Player.GetTotalValueToMeNormal` while
constructing its offer UI. CL8 explicitly refuses this cache-writing getter
during pending. This is a **source-derived potential blocker**, not a measured
second-dialogue failure: the client has not answered the first decision.

## C5D-NOTIFICATION-RATIO — zero-height scroll geometry is unqualified

NotificationPanel row 16 reaches `SmallScrollPanel:GetRatio()` with observed
viewport/internal extent `[80, 0]`. The qualified C2 scroll rule requires
positive geometry; it supplies no invented ratio for this zero-height case.
Notification selection through the original rendered row remains unmeasured.

## Continuing C5b gaps

- **C5B-RESUME-UI:** native pending dispatch and original-handler transaction
  wired, with separate leader contexts selected and hash checked against C5e.
  The first original callback fails at C5D-PREGAME-PENDING. **0/2 answers and
  0/5 human actions**; full rendered execution is not qualified. The driver no
  longer steals desktop foreground focus and targets only its own visible HWND.
- **C5B-HOOKS:** existing C4l GameEvents namespace connected to CL8 before
  contexts; DiploCorner row 30 now completes. Idle M2 explicitly disconnects
  before Lua close. At the blocked pending stop CL8 refuses explicit disconnect;
  its documented attached Lua-close hook is the fallback, and core close succeeds.
  Synchronous human-gameplay hook delivery remains **NOT RUN**.
- **C5B-AI-PROGRESS:** original registered AI handlers execute on CL8's budgeted
  callback coroutine. Native errors remain copied events and do not supply UI values.
  Ten callbacks in each fresh r3 M3 run fail at original `TurnProcessing.lua:27`:
  `PreGame.IsMultiplayerGame()` is idle-only. The native turn still reaches the
  first diplomacy stop; **zero AI UI frames**. Complete progress UI is blocked
  on a native permission/contract extension, not a client-side substitute.
- **C5B-CITY-SELECT:** CL8 native city-selection provider installed before
  contexts. Original R129 notification/CityView route pending measurement.
- **C5B-HUD-NUMBERS:** native Locale installed; original TopPanel still owns
  formatting and calculations. **T128 numeric update PASS**, repeated in `r3-base`: science
  +16, gold +14/62, happiness 96% (27/14), culture +12, faith +16, supply 3/13,
  date 800 BC. Its callbacks complete, and native locale checks pass 85/85.
  First-key Lua checked-string conversion and native Lookup/control-setter
  forwarding complete the C4o route; no client number formatter was added.
  Upper-strip overlap remains; post-turn HUD is **NOT RUN**. IGE's
  missing native database caption remains a CL9 dependency; no hardcoded caption.
- **C5B-PENDING-SNAPSHOT:** CL8 attributes its prior 23-byte delta to the
  Demographics might cache. **Exact first-pending byte exception PASS in r3**:
  the completed `r3-dump` state has the same 50,350,267-byte length, exactly the
  23 CL8 offsets, and no other changed bytes against the sealed baseline. The
  whole client dump matches the sealed CL8 military-cache reproduction. The
  snapshot differs only at `volatile.state_hash_players` (`1f2288e10c769211`
  vs `12e2f2aab57b597d`); observations match byte-for-byte. The checker is
  `client/tools/c5d_snapshot_check.py`, with report in
  `client/out/c5d-r3/pending-byte-final.json`. It requires successful native
  close before reading: an earlier comparison overlapped the writer and is
  explicitly unqualified. No normalization is enabled. R129/H130 parity and
  the complete original-control script remain **NOT RUN**.

## Relaunch r3 storage and deferred work

All new runs and 1917×1060 previews are under the worktree's
`client/out/c5d-r3` on C:. The requested old preview path is an existing D:
junction, so it is preserved and receives no new files. This follows the r3
addendum. The old standalone attempt has an unfinished RUNNING receipt and
counts as NOT RUN. Fresh `r3-canonical-b` and `r3-canonical-c` complete the
standalone CL5 wire script and separate-host replay, with exact repeated
R129/H130 snapshots/observations and four gameplay journals through H130.
Those results do not qualify the blocked client UI. Remaining C4o receiver
work (stage 9) is not attempted while the required original-dialogue, action
and parity slices remain blocked.

Original real-game reference remains **NOT RUN** (elevated Steam; game launch
prohibited). Full turn, repeatability and parity are not inferred from schema
checks, CL8's own probe, or an isolated read-only provider check.
