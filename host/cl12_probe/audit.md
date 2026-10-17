# CL12 open-source qualification

This audit uses the selected original Lua text, the open VP source, retained A5/C5e/C5g evidence and our native runs. No original executable or Firaxis DLL is opened. Runtime receipts, exact file hashes and raw snapshot pairs belong to `host/work/cl12`; the final bounded index is `stand/evidence/cl12-state12.json`.

## State-12 scratch clear

The C5e-selected EUI `TradeLogic.lua`, `LeaderMessageHandler`, enters its **not in trade mode** branch for state 12. It calls `g_Deal:ClearItems()` and hides its context if visible. It neither accepts nor rejects an offer in this branch. `g_Deal` was obtained from `UI.GetScratchDeal()`.

`CvLuaDeal` binds `ClearItems` directly to `CvDeal::ClearItems`. The body empties `m_TradedItems`, resets final/start turn, duration, gift, both value caches, peace-treaty type and surrendering/demanding/requesting players. From/to participants survive. This is a mutation of a UI scratch object, not a pure read.

`CvGameDeals::CreateDeal` allocates the scratch object in `m_Deals`. `CvGameDeals::Serialize` visits only `m_ProposedDeals`, `m_CurrentDeals`, and `m_HistoricalDeals`; it does not visit `m_Deals` or the scratch allocation counter. The host's published scratch adapter retains that same allocated object and copies incoming offered deals into it. Clearing this object does not clear a proposed/current/historical deal. The expected serialized effect is therefore zero bytes; raw pairs and standalone replay must establish the measured result separately.

Admission is limited to the returned diplomacy window with state 12, the actual current UI scratch receiver and no extra arguments, outside `pending_response`. State 4 retains CL8's staged clear inside the response transaction; it still requires the matching `DoTradeScreenClosed(true)` refusal. No progress, synchronous hook or mandatory-choice permission is added.

## Espionage table composition

`CvLuaPlayer::lGetEspionageSpies` reads the player's `m_aSpyList` in index order, skips `SPY_STATE_TERMINATED`, and returns a dense Lua array. `AgentID` remains the original zero-based spy index, so it is not necessarily array index minus one after a terminated spy. Rows contain city coordinates, stored name, rank/state text keys, turns/percent complete, current/maximum network points, points per turn, movement-blocked turns, focus, surveillance, diplomat/vassal/passive flags. `RevealCityScreen` exists only when the coordinates resolve to a city.

The call closure is observational:

- `GetSpyName`, rank/state/focus/vassal getters read stored values; the name getter does not assign a name.
- Turns and percent read city espionage amount/rate/goal or the election counter. Network-point getters read city espionage counters. City/plot lookups do not advance a spy.
- `CalcNetworkPointsPerTurn` reads rank/trait bonuses, culture influence, known-tech counts, policies, religion beliefs, counterspy state and city security. Its tooltip sink is null; `BuildProdModHelpText` therefore does not format or append tooltip text.
- Culture influence derives from stored influence/lifetime culture and constants. Religion points sum eligible belief values; eligibility reads religion/city/ownership data and does not dispatch Lua hooks. City security reads stored modifiers, population, route counts, counterspy focus and cached happiness delta.
- Surveillance checks state and city goal; diplomat and movement-blocked queries read stored flags/counters. No `SetSpyState`, assignment, progression, RNG or callback is invoked by this read closure.

Admission is a `callback_reads` entry for `Player.GetEspionageSpies`, with exactly the current message recipient as receiver and no extra arguments. The unmodified T128 fixture has no spies, so its empty-table measurement alone does not exercise populated composition. A separately marked espionage fixture and its standalone replay are reported separately; neither changes the owner's save.

## Newly reached NotificationPanel continuation

The first unchanged-client CL12 run completed four subscribers, then exposed `Team.GetNumMembers` at NotificationPanel line 1425. The same executable's completed idle `UpdateCivListNow` invocation supplies the actual continuation inventory; it is not used as permission by itself. `civ-list-reads.json` lists 23 additional calls, and `civ_list.lua` measures the native scalar/object-ID projection in both returned decisions against the standalone host.

The 22 native methods read team membership/score/treaty flags, capital pointers, cached happiness, stored diplomatic approach, minor friendship/alliance/protection/marriage/quest fields, resource metadata, and map distance. Team score sums the already-admitted player score getter. Displayed quests scan stored quest rows and handled flags; quest data reads the stored primary data. Global/personal quest classification is a fixed enum switch. Proxy-war checks inspect current alive/met/war/ally flags and capitals. None of these bodies updates an AI/cache or invokes a GameEvent.

The 23rd call, `UI.HasMadeProposal`, scans `m_ProposedDeals` through the existing native `ICvGameDeals1` adapter. Its new window is only returned diplomacy, outside a response transaction, for the current recipient. `UI.ProposedDealExists` keeps its existing idle-only behavior. The UI proposal query has its own raw snapshot pair and standalone native read; the 22-method batch has a separate pair and full value comparison.

These additions are exposed only in `callback_reads`; they are not added to progress/hook/mandatory lists. In particular, `CanMajorWithdrawProtection` is **not admitted**: it was not reached in this owner fixture and can call `GAMEEVENT_PlayerCanRevoke`. A future protected-minor branch needs its own callback qualification. No permission is inferred merely from a Get/Is prefix.

## State-4 scratch participants

After all five state-12 subscribers completed and the original Back submitted `diplomacy_choice 9 0`, the unchanged client reached `(16,4)`. `TradeLogic.lua:296-297` and its `OnShowHide` call `SetFromPlayer(g_iUs)` / `SetToPlayer(g_iThem)` on the same UI scratch deal. `CvDealClasses.cpp:229-242` directly assigns only the two participant fields. As with the state-12 clear, this scratch object is outside serialized proposed/current/historical deals.

The new callback effects are limited to state 4, the exact published scratch receiver, recipient for From and speaker for To, and execution outside a pending response transaction. Different players, receivers, arity, other states and response execution remain refused. This does not admit trade edits, finalize a proposal or alter CL11's staged state-4 ClearItems/Refuse transaction. A separate `parties` raw pair and standalone replay measure this initialization.

The next unchanged-client stop was `UI.IsAIRequestingConcessions` at TradeLogic's button/display logic. CL12 adds that zero-argument Boolean read to the already-invoked engine UI installer. It returns `Cl4UserInterface::IsAIRequestingConcessions()`, the existing stored state written by the native `SetAIRequestingConcessions` callback, not a constant false provider. `CvDealAI::DoTradeScreenClosed` resets that state and the separate demand flag. No setter is exposed. The read is admitted at idle and returned diplomacy only, outside response/hook/progress execution; it has a separate `callback_reads` entry, raw pair and standalone value comparison. Other missing client providers retain their existing failures.

## Tutorial callback reads

The next nested state-4 callback was original `TutorialEngine.CanQueueTutorial` from DiploTrade's show callback. Its three native reads are also callback-only: `Game.GetTutorialLevel` returns the explicitly configured CL9 engine setting; `Game.IsStaticTutorialActive` reads `m_bStaticTutorialActive`; `Game.IsPaused` compares the stored pause-player ID with `NO_PLAYER`. They do not queue a tutorial themselves or write native state. The probe configures the retained private UserSettings input before load, records its hash, and compares all three values plus a raw pair in each pending state with standalone `--tutorial-settings-copy`. An unconfigured tutorial getter keeps the inherited explicit failure rather than receiving a fabricated setting.

## Nested message arguments

The open `CvDiplomacyAI::GetDiploStringForMessage` passes civilization/leader keys to optional `Localization::String` parameters. `CvGame::GetDiploResponse` inserts those Strings into the selected response. Our `char*` argument path already looked up nested keys; the implicit `String(key)` overload preserved the raw token. CL12 resolves an uncomposed, form-free `TXT_KEY_` token at that overload. Composed Strings, explicit grammatical forms and ordinary sentences retain their previous paths. Missing keys retain the existing lookup fallback.

The new vector family specifies comparison of this native String path with installed `Locale.ConvertTextKey`, including the C5e response `TXT_KEY_HUMAN_DOF_SO_AI_DOF_4` plus `TXT_KEY_CIV_NETHERLANDS_SHORT_DESC`. Five library-only vectors pass with the expected **The Netherlands**, consistent with retained A5. The integrated comparison is NOT RUN: the frozen package retains the CL11 gamecore because the 8192 MiB link gate was unavailable. Its delivered message still contains the raw key. This does not claim qualification of all closed formatter grammar.

## Post-turn scheduling and HUD source path

`CvPlayer::setTurnActive(false)` calls `AutoSave(false,true)` for the first alive single-player human **before** changing that player's active/end-turn/auto-move flags. These fields are serialized. On native frames, `CvGame::update` calls `updateMoves` and `CheckPlayerTurnDeactivate`; an already-ended player whose automoves are complete is deactivated and the next sequential player becomes active. AI diplomacy can then block `CvGame::update` until the original response is supplied.

The existing host turn driver also issues `CONTROL_ENDTURN` when its adapter's fresh `turnComplete` flag is false. The CL12 lab can omit this button path and pump only the same native frames. Equality with the ordinary driver must be measured; source inspection alone does not establish an automatic-load contract.

The frame-only control retains `UpdateTestEndTurn` as well as `Update`. The open
`updateTestEndTurn` body updates blocking/UI state and can send turn completion
when automatic-turn options permit it. In the measured control it sends none:
both attached and standalone traces contain **zero** `engine.sendTurnComplete`
calls, versus one in each ordinary run. The matching serialized boundaries thus
do not depend on an unrecorded End Turn button or automatic completion message.
The direct turn-flag laboratory export is not in the retained CL11 gamecore and
is NOT RUN; the continuation conclusion uses source ordering and these measured
frames/state/event comparisons, not a claim that those individual flags were read.

The source emits `DLLUI->PublishActivePlayerTurnEnd` while deactivating the human. Our event journal retains this actual native occurrence. The selected `ActionInfoPanel.lua` subscribes `Listeners.OnActivePlayerTurnEnd`, which invokes `Actions.SetEndTurnWaiting`; its single-player text is `TXT_KEY_PLEASE_WAIT`. Its normal dirty handler also chooses waiting when `Players[Game.GetActivePlayer()]:IsTurnActive()` is false. C5h must preserve these native event/state semantics; injecting a synthetic end-turn event or merely changing the label is not equivalent.

Retained A5 establishes transient T128/NEXT TURN, then PLEASE WAIT/AI processing without an End Turn input, then France state 12. It establishes neither the original executable's internal scheduler implementation nor any response after France. CL12's implementation-path conclusion is bounded to the open native source and standalone measurements.
