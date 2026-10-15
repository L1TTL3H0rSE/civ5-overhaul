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

The next source revision retains those complete payloads in the already-flushed
live trace and keeps only their sequence/location metadata in the in-memory
summary. Renderer initialization also precedes the core load and context census,
with both shader and core-load gates still enforced. This revision remains
**NOT RUN** until the active run releases the sole native slot and all gates pass.

## Continuing C5b gaps

- **C5B-RESUME-UI:** native pending dispatch and original-handler transaction
  wired, with separate leader contexts selected and hash checked against C5e.
  Full rendered execution is still being measured.
- **C5B-HOOKS:** existing C4l GameEvents namespace connected to CL8 before
  contexts; synchronous gameplay effects and final M2 ledger pending measurement.
- **C5B-AI-PROGRESS:** original registered AI handlers execute on CL8's budgeted
  callback coroutine. Native errors remain copied events and do not supply UI values.
  End-to-end original TurnProcessing execution pending measurement.
- **C5B-CITY-SELECT:** CL8 native city-selection provider installed before
  contexts. Original R129 notification/CityView route pending measurement.
- **C5B-HUD-NUMBERS:** native Locale installed; original TopPanel still owns
  formatting and calculations. Rendered numbers pending measurement. IGE's
  missing native database caption remains a CL9 dependency; no hardcoded caption.
- **C5B-PENDING-SNAPSHOT:** CL8 attributes its prior 23-byte delta to the
  Demographics might cache. C5d must compare actual bytes/offsets before accepting
  any hash difference. No normalization is enabled.

Original real-game reference remains **NOT RUN** (elevated Steam; game launch
prohibited). Full turn, repeatability and parity are not inferred from schema
checks, CL8's own probe, or an isolated read-only provider check.
