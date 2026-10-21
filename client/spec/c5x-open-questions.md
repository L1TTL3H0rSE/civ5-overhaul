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
