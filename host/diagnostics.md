# Snapshot v2 diagnostics

`diagnostics.h` adds `diagnostics(ctx, luaState)` after the host's JSON helpers. The caller sets root
`version: 2` and includes the returned object as `diagnostics`. It observes state; it does not call RNG,
change rules, patch serialization or change GUIDs. Every wrapper acquired here is released.

The snapshot remains a projection. `diagnostics.coverage.observed` names collected fields;
`diagnostics.coverage.missing` maps unavailable paths to reasons. Unknown values are `null`, never
fabricated zeroes. An empty mission queue is `[]`, a known state. Teams are living teams; players are
ever-alive slots; both and units are sorted by ID. `player_options` uses the existing sequential
`PlayerOptionTypes` indices. Strategy fields preserve both Lua return values: grand strategy is
`[id, turns_since_set]`; economic/military strategies are `[active_ids, corresponding_active_turns]`.

Source references below are relative to `vp-src/`, inspected at source HEAD
`dcb33a654cd9e8efb038a0733b4025e19cbcd8ba`. Line numbers identify the inspected source, not an ABI
guarantee for other DLLs. DLL/build hashes in the run manifest remain the identity evidence.

## Human economy v1 (P2.1)

The additive `diagnostics.economy.version=1` covers living humans, in player/ID order.
`players` contains `id`, `blocking_type`, `known_techs`, `research`, and `cities`.
Research is `{id,type,progress100,cost}`; each city has `{id,owner,x,y,production,built_buildings}`,
with production `{kind,id,type,progress100,cost}`. Progress is hundredths; cost is whole points.
Idle is an observed `id=-1`, null type/progress/cost (production kind `none`), not a missing getter.
Unavailable getters and unsupported project/process production have explicit coverage gaps.

Sources: `CvLuaPlayer::{lGetCurrentResearch,lGetResearchProgressTimes100,lGetResearchCost,
lGetEndTurnBlockingType}`, `CvDllTeam::GetTechs`, and `CvLuaCity` production/GetNumBuilding getters.
Info type strings come from the matching `ICv*Info::GetType`; city identity is read through ICvCity.
No diagnostic setter, generator call, yield calculation or AI evaluation is used.
Blocking is VP's cached enum: the host refreshes `UpdateTestEndTurn` at startup/accepted action
boundaries, outside snapshots and rejected-command preflight. Automatic end-turn remains disabled.

This is not full city/economy coverage: yields, queue tails, AI city production, project/process
production, policy choices and UI policy-notification state are not projected. Building lists record
presence, not all building counters. Completion must be observed in known_techs/built_buildings;
it never permits a missing/malformed selection record. These fields stay compared, including idle nulls.
Full-versus-final-only observation and batch-versus-session controls are recorded in the P2.1 evidence.

## RNG inventory and limits

| Stream or mechanism | Observation and exact source |
|---|---|
| Gameplay `GameRng` / `CvGame::m_jonRand` | `CvDllGame.cpp:211-214` exposes it as `ICvRandom1`. `CvDllRandom.cpp:120-135` forwards `GetSeed` and const `Write`. `CvRandom.cpp:169-205` getters/serializer write seed64, calls32, resets32. `rng.sync.seed` is a decimal string to retain all 64 bits in JSON consumers. Counters require exactly 16 bytes and matching seed before/after; otherwise `null` plus missing coverage. |
| Map `PreGameRng` / `CvGame::m_mapRand` | Named in `CvGame.cpp:136`, initialized separately at `201`, used by `getMapRandNum` at `10066` and Lua `Map.Rand` at `Lua/CvLuaMap.cpp:363-369`; fractals use it at `Lua/CvLuaFractal.cpp:99,147,168`. Serialized before sync RNG at `CvGame.cpp:10947-10948`. No state getter exposed by the host's ICv/Lua interfaces: `rng.map = null`. No guessing byte offsets or searching for coincidental seed bytes. |
| UI `UiRng` / `CvGlobals::m_asyncRand` | Allocated at `CvGlobals.cpp:2920`; accessor at `3084`. `CvGame.cpp:10118-10123` delegates async draws to it. Not a `CvGame::Serialize` member; no public state getter: `rng.async = null`. Despite its name, consumers include `CvDealAI.cpp:6370` and `CvDiplomacyAI.cpp:41153,41174,41703`, so it is not declared irrelevant to conformance. |
| Context `GenericRngNN` pool | Created/accessed/destroyed in `CvDllContext.cpp:1021-1055`; `CvDllInterfaces.h:777-779` has lookup by issued ID but no enumeration. Snapshot neither creates generators nor probes unknown IDs: `rng.generic = null`. |
| Stateless derived RNG | `CvGame.cpp:10126-10174` derives results from pregame map seed, turn, per-call `CvSeeder`. `CvRandom.h:20-92` defines hash/mix operations. There is no advancing counter. Map seed is captured under `options.map_seed`, game turn at the snapshot root; per-call seed inputs require decision traces and are missing coverage. Equal sync seed cannot rule this mechanism out. |
| Lua runtime PRNG | `lua51` is an external runtime: this source tree supplies headers/import library, not its PRNG implementation. No state getter is available. `rng.lua_math = null`; the host scenario does not execute arbitrary mod Lua. This is not a claim that its implementation or client-side use was exhaustively audited. |

`CvRandom::get` (`CvRandom.cpp:94-142`) increments calls only when the requested range is at least two.
`reset` (`86-91`) clears calls; `reseed` (`151-166`) increments resets and leaves calls unchanged.
Thus the counters describe this implementation, not all attempted RNG API calls. Sync initialization
uses pregame seed modulo 52319761, map uses modulo 73637381 (`CvGame.cpp:201-202`); initial option seeds
are not current stream state. Loading with `GAMEOPTION_NEW_RANDOM_SEED` reseeds sync from `timeGetTime`
(`CvGame.cpp:11041-11047`). The snapshot observes the option, without changing its effect.

## Read-only semantic fields

* Options: database game option names and effective values, stored map/custom options, speed, start era,
  world size, game type, initial seeds. `CvPreGame.cpp:955-998` hash/enum getter only reads; the string
  overload at `920-951` can append a default after turn zero and is intentionally avoided. Stored
  option enumeration is read-only in `CvDllPreGame.cpp:210-250`. Enum IDs and database indices differ
  (`CvEnums.h:1273-1274`), so option lookup uses the same CRC32 as `FStringHash(name)` through
  `g_CRC32.Calc` (the host does not link the FStringHash constructor).
* AI: player leader/team/handicap, personality, observer status, research, selected strategies, unit AI type/activity and
  head mission. Strategy Lua wrappers: `Lua/CvLuaPlayer.cpp:19362-19380,19444-19480,19530-19566`.
  Their backing getters just read members/arrays: `CvGrandStrategyAI.cpp:1617-1637`,
  `CvEconomicAI.cpp:409-415,438-441`, `CvMilitaryAI.cpp:448-454,477-480`.
  Personality: `CvPlayer.cpp:34663-34666`; research queue: `CvTechClasses.cpp:1516-1531`;
  unit getters: `CvUnit.cpp:29902,32011`; mission wrapper: `CvDllUnit.cpp:180-184`.
* Teams: era, leader, met/war flags against every team ID, researched tech IDs. `CvDllTeam.cpp:119-138`
  forwards relationship getters; `159-185` reads techs. `GetTechs`' capacity decreases per database
  tech examined, so allocation uses total database tech count, not known-tech count.
* Map: `diagnostics.map.grid_size` is `[width, height]`; `team_ids` lists all living teams in ascending
  ID order. `plots` contains every plot in index order as `[index, freshwater, lake, coastal, revealed]`,
  where `revealed` is a boolean array in `team_ids` order. Plot index is zero-based (`y * width + x`).
  These are the cached water flags used by site evaluation, not recalculated geography. A getter
  failure makes `plots` null with missing coverage rather than substituting false or omitting plots.
  `diagnostics.debug_mode` and `ai.players[].observer` are direct getters; team observer has no
  ICv/Lua getter and remains explicitly missing under `diagnostics.team_observers`.

Water getter provenance matters: `Lua/CvLuaPlot.cpp:603-611` uses `BasicLuaMethod` for `IsLake` and
`IsFreshWater`; the wrapper calls the member with an argument read from Lua, without C++ defaults
(`CvGameCoreDLLUtil/include/CvLuaMethodWrapper.h:84-88`, `CvLuaArgTemplates.h:22-24`). Therefore the
projection explicitly calls `IsLake(true)` and `IsFreshWater(true)`. Omitting the argument supplies
false and would call `updateWaterFlags`. `IsCoastalLand()` hardcodes `(-1, true, false)` at
`Lua/CvLuaPlot.cpp:587-591`. Backing getters at `CvPlot.cpp:1101-1126` only read their caches with
these arguments. `IsRevealed(team, false)` reads the actual team bit (`Lua/CvLuaPlot.cpp:1959-1968`,
`CvPlot.h:647-651`) without debug visibility. Dimensions and count are reads at
`Lua/CvLuaMap.cpp:180-193`; debug/observer bindings are `Lua/CvLuaGame.cpp:1278-1280` and
`Lua/CvLuaPlayer.cpp:17628-17630`. No water-cache update or found-value evaluation is requested.

The water flags are deliberately not serialized (`CvPlot.h:977-980`) and start false
(`CvPlot.cpp:200-203`). This projection can expose differences before actions after load; it does not
repair them. It does not use `CalculateNatureYield`: the inspected Lua binding reads both yield and
player from argument 2 (`Lua/CvLuaPlot.cpp:1737-1742`), unlike the evaluator's C++ call.

`AI_foundValue` is deliberately **not** called: `Lua/CvLuaPlayer.cpp:11069-11072` forwards to
`CvPlayer::getPlotFoundValue`, which invokes lazy `updatePlotFoundValues` at `CvPlayer.cpp:51028-51036`.
Found-value caches, full tactical/operational state and flavor state remain missing coverage. A trace
at the actual AI decision can observe them without causing extra evaluation in the snapshot.

## Comparison boundary and checks

P2.4 adds `diagnostics.combat` version 1: the two supported promotion type/ID pairs, all living
units ordered by player/ID (`max_hp`, `experience100`, `level`, `promotion_ready`, `in_combat`,
owned promotion IDs), ordered `events` since process start, and nullable `last_event`. Root unit fields still supply position, movement
and accumulated damage. Lua bindings forward to existing getters; `IsPromotionReady` reads the
stored flag (`CvUnit.cpp:25514`), `IsInCombat` checks fighting/attacking (`16108`). Observation
never calls `CanPromote`, tests readiness, changes damage or draws RNG.

`last_event` contains sequence, turn, callback phase, attacker/defender kind/player/ID, plot,
ranged/advancement/retaliation flags, observed pre-hit damage, inflicted and computed final damage.
Pre-hit damage comes from each actual unit's `ICvUnit1::GetDamage` at the callback. P2.5 adds the
read-only Lua city `GetDamage` binding for city participants (older P2.4 artifacts contain null).
It is not reverse-calculated
from final damage. This distinguishes normal healing before the AI phase from intervening hits.
For a non-retaliated ranged attacker the callback's final-damage slot is zero even when the attacker
is already damaged; its observed pre-hit damage remains the state value. `CvDllCombatInfo`
forwards reads from the actual combat calculation before resolution. `combat.jsonl` preserves
all events, identical to the snapshot history; last_event alone cannot describe multiple combats in an AI turn. Actual
post-command unit state proves the result. The supported attack is a melee attack against a
visible combat defender, including ranged defenders. Death callback is presentation-only after
VP has committed lethal damage; delayed deletion remains VP-owned. Promotion readiness additionally
requires remaining attack availability (`CvUnit::testPromotionReady`,25568); the normal promotion
path can heal damage (`CvUnit::promote`,13757). Neither XP threshold nor unchanged HP is assumed.

P2.5 adds `diagnostics.city_health` version1: all living cities ordered by player/ID with
`damage` and `max_hp`, plus ordered `changes`. Damage uses the const `CvCity::getDamage` getter
(`CvCity.cpp:27842`, Lua binding5366); maximum uses `ICvCity1::GetMaxHitPoints`. Maximum health
includes population (`CvCity.cpp:34215-34228`), so normal growth and population-granting policies
can change it. No heal-rate or combat evaluation is invoked by observation.

`changes` and `city_damage.jsonl` record `GameplayCitySetDamage` arguments and independently read
`observed_damage`: sequence, game turn, player/city ID, old/new damage and current damage. The setter
invokes the callback before assigning `m_iDamage` (`27863-27886`). Other callers initialize graphics
(`1845`) or stop fires before destruction (`CvPlayer.cpp:11878`, `CvUnitCombat.cpp:2616`); a callback
alone is not proof of a write. Retained own-city checks require a consistent observed chain and actual
final health. This exposes the normal `CvCity::doTurn` healing (`2344-2376`) after the AI hit: in the
observed case0->38 at46,38->29 at47, then29->20->11->2. No subtraction is invented by the validator.
City combat uses the same callback record as unit combat; all four source callers subsequently run
`ResolveCombat` themselves. Capture/destruction and arbitrary graphics restoration are outside this
small scenario's verified city lifecycle. These are still full-world diagnostic fields.

P2.3 adds `diagnostics.work` version 1 for `BUILD_FARM`: exact build/improvement metadata and plots
owned by living human players or occupied by their units, ordered by index. Each plot has index/x/y,
owner, nullable improvement type and ID, pillage state, cached food/production/gold yields, current
build progress, and `build_time` entries `{player,value}` for each living human. Values are raw work
thresholds, not turns. `CvDllPlot` forwards to const getters (`GetBuildTime`115, `GetImprovementType`243,
`IsImprovementPillaged`248, `GetBuildProgress`295); the time formula reads existing modifiers at
`CvPlot.cpp:3358`, progress reads its array at12731. Lua `GetYield`1721 reads the cached yield.
No `CanBuild`, `CalculateYield`, lazy `GetBuildType`, RNG or mutation is called by the snapshot.
Missing metadata/getters are explicit coverage gaps. This remains a diagnostic projection, not a
fog-of-war-safe observation: human ownership/occupation bounds the work subset, not the whole snapshot.

In the observed Worker case, the starting action at turn20 adds90 work and spends remaining movement;
turn21 restores movement while progress remains90, then each following boundary advances90 until
actual Farm creation at27 (progress resets0, yield food2->3). Validators allow only the first restored
boundary with the same pending build mission; a later unchanged/regressed value fails. `CvUnit::build`
adds work then `finishMoves` (`CvUnit.cpp:13439-13475`). Completion is the actual unpillaged improvement,
never a zero progress value, empty mission, or threshold alone.
`CvGame.cpp:9101-9110` runs the queued AutoMission in the player's auto-move phase; its comment at9134
explicitly identifies queued missions as end-of-turn processing. The first restoration exception models
that observed phase boundary, not an arbitrary allowance to retry stalled work.

P2.2 adds `diagnostics.economy.players[].policies` version 1: `culture100`, whole-point `next_cost`,
`free`, owned `POLICY_*` types, and branches (`id`, `type`, nullable `opener`, `unlocked`). Branch metadata
is read from the matched `PolicyBranchTypes` SQL table; all dynamic fields use read-only Lua getters.
At VP `dcb33a6`, `GetJONSCultureTimes100`, `GetNextPolicyCost`, `GetNumFreePolicies`, `HasPolicy` and
`IsPolicyBranchUnlocked` read existing members/arrays (`Lua/CvLuaPlayer.cpp` bindings at 3735, 7484,
12952, 7466, 7390; cached policy cost in `CvPlayer.cpp:24308`). No availability getter, adoption hook,
RNG draw or culture/cost update is performed by observation. Missing getters produce null plus coverage
gaps. An ideology branch with no opener has a legitimate null metadata value; the current host action
does not support unlocking such a branch. This remains full-world debug data, not player-safe context.

`stand/snapdiff.py` compares all semantic fields, including RNG/AI/options. It retains only the three
previously documented raw-hash exclusions: `volatile.state_hash_game`, `volatile.state_hash_teams`,
`volatile.state_hash_players`. New keys inside `volatile` are compared. This is a retained limitation,
not normalization of those blocks or evidence that every ignored byte is harmless.

Prior byte traces are recorded in `host/REPORT.md`, "VP serialization findings": game trade includes
raw nested-vector data (`CvTradeClasses.h:263`, `CvTradeClasses.cpp:2402`); notification serializer reads
extra/player fields (`CvNotifications.cpp:26-45`) not initialized by `Clear` (`64-78`); team traces
located two varying bytes around fields serialized at `CvTeam.cpp:9245-9246`. The team observation
does not independently establish their precise origin. **The map hash remains compared**; the new
baseline's unexplained variation is not silently classified as noise.

`compare_required(actual, reference, paths)` checks exact dotted paths, `[index]`, or `[id=N]` selectors.
Missing/null required fields, nested nulls, and intersecting coverage gaps fail even if both inputs
contain the same absence. Raw noisy hashes cannot be required semantic fields. Matching snapshots
establish observed repeatability only; a matching independently obtained client reference is needed
for conformance. Never use a second headless output as that reference.

## Player observation v2 choices (R-B1-02)

Only `--observation-version 2` enables these additional reads; v1 bytes/getters are unchanged.
`GameInfoTypes` is registered from `GC.GetInfoTypes()` by `CvLuaGameInfo::pRegisterTypesInfo`;
its symbol/ID catalog is enumerated without querying a database. Each candidate is checked by
`CvLuaPlayer::lCanResearch` -> `CvPlayerTechs::CanResearch(id,false)`,
`CvLuaCity::lCanConstruct/lCanTrain` -> `canConstruct/canTrain(id,false,false,false,false)`,
`CanCreate(id,false,false)`, `CanMaintain(id,false)`,
`CvPlayerPolicies::CanUnlockPolicyBranch`, or `CanAdoptPolicy(id,false)`.
False eligibility is kept only in the debug audit. Null/missing getter results fail the observation.

`mandatory.research` uses own city count/current research and the presence of a legal technology.
`mandatory.production` uses each own non-puppet city's empty order queue, matching the production
notification expiry checks in `CvNotifications::IsNotificationExpired`. `mandatory.policy` reflects
`ENDTURN_BLOCKING_POLICY/FREE_POLICY`; `blocking_type` is the unmodified engine readiness getter,
including blockers for which no runtime action exists. No notification refresh, choice, grant,
database fallback or debug-snapshot projection is performed. The audit repeats these own-viewer
getter reads and records all candidate eligibility flags; it is independent filtering evidence,
not an independent engine implementation. Fake tests cover malformed, hidden and forged fields.

R-B1-03 adds `terminal`: native `ICvPlayer1::IsAlive`, every same-team member's `IsObserver`,
native `ICvGame1::GetGameState`, and Lua `Game.GetWinner/GetVictory` (direct `CvGame` getters).
The victory symbol is resolved through `ICvVictoryInfo1`. These engine facts are the explicit
reason; no defeat is inferred from capability, roster or economy. The terminal audit repeats
the reads and checks alive/observer/game state against private evidence. Nonliving and observer
v2 views suppress all map/contact/foreign projections; no team observer bypass reaches the client.

## Player observation v1 (P2.6)

`host/observation.h` writes a separate allowlisted projection for each explicitly requested viewer.
All fields are required; getter failure fails the observation. It never serializes a debug snapshot
and removes secrets afterward. The full debug channel remains the equivalence verifier's input.

Top level: `version`, `turn`, `viewer {player,team,can_issue_commands}`, `map {width,height}`,
`own {units,cities,economy}`, `contacts`, `plots`, `visible_units`, `visible_cities`.
Own units retain type, position, movement, damage/max HP, XP, level, promotion readiness and owned
promotion symbols. Own cities retain identity/position/name/population/HP. Economy reuses v1 with
exactly the selected viewer's row. Contacts contain only met non-observer player/team/war identities.
Foreign units retain owner, ID, type, position and HP; foreign cities retain owner, ID, position,
name, population and HP. Foreign private state is absent. Nullable owner means unidentified;
owner -1 means known unowned. Map dimensions are public setup data.

Only revealed plots are emitted. Their cached owner/improvement/route are paired with `visible`;
`current` is null under fog, otherwise contains plot type, terrain, feature, team-visible resource
and current improvement/route pillage flags. No fogged live terrain/resource, yields, total world
counts, or remembered foreign city state is inferred. Revealed terrain history and city memory
are intentionally outside this version.

Read-only sources at VP `dcb33a6`:

- `CvPlot.h:638/647`, `CvPlot.cpp:4673/4681`: revealed bit and current team visibility, debug false.
- `CvPlot.cpp:11711/11746`, `12501/12517`, `12559/12575`: cached team owner/improvement/route.
  The mutating `updateRevealedOwner` is never called.
- `CvPlot.cpp:7709`: resource getter checks team technology, but does not check plot visibility;
  the projection supplies that separate guard. Debug/observer bypasses are rejected first.
- `CvUnit.cpp:19415`, `CvUnit.h:1213`, `CvDllUnit.cpp:144`: invisibility and cargo checks, combined
  with plot visibility. The independent audit uses Lua `IsInvisible(team,false,1)`; its fourth
  argument is an integer (`CvLuaUnit.cpp:3875`), not a Lua boolean.
- `CvTeam.cpp:4065`: contact getter has observer-team bypasses. Both viewer and contact teams
  are checked against all member `IsObserver` getters (`updateTeamStatus:2961`).
- Own economy reuses the getter sources above with an explicit player selector. Existing native
  entity getters and pure city `GetDamage` supply visible identity/HP. No availability query,
  active-player switch, event hook, RNG draw or cache refresh occurs during observation.

Hidden-nationality visual ownership has an active-player-only Lua wrapper (`CvLuaUnit.cpp:5579`).
Instead of using it for the wrong viewer, this bounded new-game mode rejects databases with any
nonzero HiddenNationality or AlwaysHostile promotion; the pinned database has none. It does not
claim support for arbitrary saves, observer/debug worlds or such mods.

`observation_audit_<name>.json` version1 is full-world verification data: raw plot fields/resources,
and per-viewer revealed/visible/cached-owner/improvement/route/filtered-resource values plus every
living unit's invisibility. Lua visibility getters cross-check the native projection wrappers;
they share VP implementations, so this is independent rendering verification, not an independent
engine/reference. Stand checks exact presence/absence against this audit and actual live identities,
including disappearance into fog while still alive. AI own economy has source-backed getters and
identity checks, but no separate full AI economy projection; current research is cross-checked.

`tiny_observation_resources.lua` is a separate fixture derived from the hill map. It adds Iron
at(4,3), Wheat at(4,4), and initially unexplored Iron at(14,7). IDs0/6 and their reveal technologies
are checked against the copied pinned database. This tests a visible resource hidden by technology
without changing any rule or granting technology. It does not replace either prior map.

Run `python -m unittest stand.test_diagnostics -v`: twelve pure checks cover each RNG member, meaningful
AI/team/option changes, cached water flags and revelation, map identity, debug/observer state, exact
noise boundaries, missing coverage, and path selection.
The header passed clang-cl x86 syntax checking with current VP headers and the host build defines.
No game or host process was run by this agent; integration/runtime validation belongs to the lead run.
