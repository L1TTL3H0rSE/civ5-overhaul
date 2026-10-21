# C5x — open questions

Implementer 14a (Claude Code, Opus 5.5), branch codex/C5x, 21 October 2026. Runs and journals: E:\civ5-c5x-20261021
(kept/<run>), evidence stand/evidence/c5x-memory.json. CL requests are marked «CL-запрос» (CL30 reads this file by hash).

## Q1 — LA1 client gaps left open (engine routes needed)

«CL-запрос». `UI.OnHumanDemand(player)`, `UI.DoWhatDoesAIWant()`, `UI.DoWhatWillAIGive()` (LeaderHeadRoot «Demand»,
DiploTrade via TradeLogic) need the deal AI of the engine (`ICvDealAI1::DoHumanDemand`, `DoEqualizeDealWithHuman` on a
human-initiated deal). The core exposes the deal AI today only as the answers of a pending AI offer
(`UI.DoProposeDeal` / `UI.DoEqualizeDealWithHuman`, host/core/lua_bridge_pending.cpp, CONTRACT row 78). The client has
no route to call; nothing is stubbed. Request: a shared command (or an admitted Lua native in the leader window) for
(a) the human's demand to an AI with the current scratch deal, (b) «what does the AI want» / «what will the AI give»
equalisation of the scratch deal, each with its reply and the deal state after it.

## Q2 — `UI.OnHumanOpenedTradeScreen` (analyst, not CL)

LeaderHeadRoot «Trade» calls `Players[ai]:DoTradeScreenOpened()` then `UI.OnHumanOpenedTradeScreen(ai)`. What the exe
does next (which leader-head state, which `Events.*` opens DiploTrade for a human-initiated trade) is not in the
contract; LA1 calls it «purely client» but names no event. Not implemented (no guessing). Needs a contract row.

## Q3 — exe tables without values

`GameViewTypes`, `EndGameTypes`, `NetKicked` stay nil as the brief says (requested from Astra; not guessed).

## Q4 — LA1 audit tool and loop-defined Keys

host/lua_audit/constants.py `client_constants` reads only literal `c["T"]["K"] =` forms, so the letters, digits, F- and
NUMPAD keys the client defines in loops (ui.cpp `constants()`) are still reported as nil. After C5x all 38 LA1 keys are
defined (VK_SHIFT/VK_CONTROL added; the others since C5v); PopupPriority is now loaded from c7c-popup-data.json (a JSON
form the tool does not read either). The tool is host/ — not changed here.

## Q5 — the T138 stop (answered, client)

c01 (cl27, the C5w exe path) stopped at T138 exactly as C5w b07: the CityView production click in Rome's returned
CHOOSEPRODUCTION staged `production_push 0 4 UNIT_ARCHER` **and** `UI.SelectCity 2655` (CONTRACT row 60: EUI
CityView.lua:1178–1190 selects the next own city with an empty queue; CL26 appends it to `choice_commands`). The
client's one-command check counted both. Fixed in the client: one production_push plus one ok `UI.SelectCity` follow-up
(recorded as `row60_city_select`); the selected city's CityView is then answered in place (`row60CityView`). No CL request.

## Q6 — informational splashes now appear (answered, client)

With the full c7c PopupPriority table, `UIManager:QueuePopup(ContextPtr, PopupPriority.TechAward)` no longer fails on
nil, so TechAwardPopup (T134 in the owner game) is queued as in the original and covers the NotificationPanel (c02 stop).
Its context (and the other row-83 splashes) had no draw ownership (m2_draw.cpp, "ownership unresolved": not drawn, but
still hit-tested). Both fixed in the client: the splash contexts are screen-hud; the M4 driver closes the queue head with
its original ContinueButton/CloseButton (no command).

## Q7 — access violation on the failure path (open)

c02 ended with exit 0xC0000005 after the T134 control stop (status written first); C5w b06 did the same after its T128
stop. The crash is after the BLOCKED/STOPPED report is saved, in the shutdown/diagnostics path; not analysed.
