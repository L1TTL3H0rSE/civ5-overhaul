# C5z — open questions (game mode, client/tools/play.py)

Implementer 14a (Claude Code, Opus 5.5), branch codex/C5z, 21 October 2026. Runs and journals: E:\civ5-c5z-20261021
(play/cl30, smoke-*.json). Evidence: stand/evidence/c5z-play.json. CL requests are marked «CL-запрос» (CL31 reads this file
by hash).

## Q1 — LA1 client gaps that need engine routes (repeated from C5x Q1)

«CL-запрос». `UI.OnHumanDemand(player)`, `UI.DoWhatDoesAIWant()`, `UI.DoWhatWillAIGive()` (LeaderHeadRoot «Demand»,
DiploTrade via TradeLogic) need the deal AI of the engine (`ICvDealAI1::DoHumanDemand`, `DoEqualizeDealWithHuman` on a
human-initiated deal). The core exposes the deal AI only as the answers of a pending AI offer (`UI.DoProposeDeal` /
`UI.DoEqualizeDealWithHuman`, CONTRACT row 78). Request: a shared command (or an admitted Lua native in the leader window)
for (a) the human's demand to an AI with the current scratch deal, (b) «what does the AI want» / «what will the AI give»
equalisation of the scratch deal, each with its reply and the deal state after it. In the game mode these buttons do
nothing visible today (the original handler's call is refused, nothing is stubbed).

## Q2 — `UI.OnHumanOpenedTradeScreen` (analyst, not CL; repeated from C5x Q2)

LeaderHeadRoot «Trade» calls `Players[ai]:DoTradeScreenOpened()` then `UI.OnHumanOpenedTradeScreen(ai)`. Which leader-head
state and which `Events.*` open DiploTrade for a human-initiated trade is not in the contract. Not implemented.

## Q3 — which leader control answers which returned diplomacy decision

«CL-запрос» (contract row, with the analyst). In the game mode an owner's click on a leader control inside a returned
diplomacy decision is staged as the M3 driver stages it: DiscussionDialog `ButtonK` → the offered `diplomacy_choice` with
y = K; `BackButton`/`CancelButton` → y = 0 (R6/CL8). Every other control (DiploTrade **ACCEPT** = `ProposeButton`, table
and pocket items, the Demand/Trade buttons) stages no answer, so the C5d gate refuses it and nothing happens. So the owner
can refuse an AI offer (T128: Venice's open-borders offer, REFUSE → continued) but cannot **accept** one. Request: for each
returned diplomacy state the offered requests name the control (or the answer value) the original UI sends — at least
DiploTrade Accept (state 4) and the DiscussionDialog buttons of states other than 12/13/28.

## Q4 — engine audit snapshots on every command and notification read

«CL-запрос». Each command and each `civ5core_ui_notifications` read makes the core write `snap_*.json` (~7 MB),
`observation_audit_*.json` (~5 MB) and `obs_*_p0.json` (~0.4 MB) (civ5core64.cpp `submitRequest` → `snapshot`): ~8 s per
read on this machine and ~340 MB of run journals per turn (T128 → T129). The game mode now avoids the notifications reads
(the player comes from the legal envelope, the cache read is skipped; QUIRKS Q-106), but every map move and every answer is
still a command with its snapshot (~3–8 s before the next input is taken). Request: a play profile of the core (an option
at open) that keeps the decision journal (`commands.jsonl`, `diplomacy.jsonl`, …) and the rejection check but writes the
full snapshot/observation audit only on demand (save, crash, a test run).

## Q5 — input during the AI turn

End Turn runs `civ5core_end_turn_interactive` inside the original Lua handler (as M3/M4); the window draws the original AI
progress through the CL8 progress callback, but mouse/keyboard messages are only taken after the call returns (9–30 s per
AI turn here). The original also blocks most input then; not changed.

## Q6 — loading an AutoSave_Post (imported .Civ5Save)

`--save PATH.Civ5Save` imports the file into the private imports folder and loads it at generation 0 (`civ5core_load_save`).
For the owner's T128 AutoSave_Post copy the human turn is active after the load (phase `human_active`, End Turn offered), so
no CL12 load-scheduler continuation is sent; the owner's End Turn starts the AI turn. Whether every Post-turn autosave of
the original loads human-active is not verified (one save).

## Q7 — C5x Q7 (0xC0000005 on reload / after a stop): cause and fix (answered, client)

The C5w memory journal's sampler thread (c5w_memory.cpp) read `gpu->videoMemory()` every 10 s through the Renderer pointer
given to `c5wMemoryStart`. `frontList` (the fresh-process LoadMenu) and every finished `runM2` destroy their Renderer while
the thread keeps the pointer, so the next sample read freed memory: reload01 (LoadMenu renderer freed, generation 0 still
building its UI — peak 355 MB, before m2-core.json), C5x c02 and C5w b06 (after the stop report, during shutdown). C5y's
fresh path passed because its client predated C5w. Fixed: the sampler reads the renderer under the journal's lock and
`~Renderer` detaches itself (`c5wMemoryDetach`). Measured: every game-mode run loads after a front end (MainMenu or LoadMenu
renderer freed first) and exits through the same shutdown path with no crash (play05–play0n, smoke passes).
