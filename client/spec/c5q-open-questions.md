# C5q open questions (IMPLEMENTER 14a, Claude Code, 19 October 2026)

Client track: M4 from T133 through the original UI, save/reload at the last reached turn, repeat equality,
the M3 audit on cl20. Measurements are in `stand/evidence/c5q-m4.json`; C5o's questions stay in
`client/spec/c5o-open-questions.md`.

## Q1. M4 stop on cl19 at T133: Venice's reply to the T131 answer stays at the head of the CL8 leader FIFO (engine; CL20)

dev01 (build 72330ad0) and dev02 (build 89444f63), both cl19, both stop on the same state:

- T130 production `UNIT_ARCHER` (first CityView item) → End Turn → T131.
- T131 End Turn → Venice (16) state 28 "renew our Declaration of Friendship?" → DiscussionDialog Button1 →
  `diplomacy_choice 16 1` ok (diplomacy.jsonl: choice 1, friendship 0/0 → 1/1, reply "Fantastic.") → T132.
- T132 pathfinder Fortify, worker Sleep → End Turn → T133.
- T133 End Turn → returned diplomacy from player 14, **state 13** (`BLANK_DISCUSSION_MEAN_HUMAN`, text
  `TXT_KEY_HUMAN_DOFED_ENEMY_1` "I recommend that you not get too close with Venice…"), offered
  `diplomacy_choice 14 1` and `14 2`.

The contract has a control for it. CONTRACT.md (R11 block) says: "State13 (`BLANK_DISCUSSION_MEAN_HUMAN`)
supports explicit button1, Sorry". The installed DiscussionDialog `OnButton1` → `OnBack(true)` sends no
diplomatic event, and Button1 stages `diplomacy_choice 14 1`. Build 89444f63 maps state 13 → DiscussionDialog
Button1. dev01 stopped here only because the state had no mapping yet.

What stops dev02: the leader message never reaches DiscussionDialog. `civ5core_lua_dispatch_pending` returns
-1 with "queued leader event is not the current pending decision" (host/core/lua_bridge_pending.cpp:371).
So Button1 is never rendered (`C5B-CONTROL … discussiondialog.xml Button1 … 0 matches`), and no command is staged.

Cause, measured in dev02's run/calls.jsonl:
- While the T131 answer was being processed (`civ5core_lua_pending_response`), the AI's reply
  `TXT_KEY_GENERIC_HUMAN_RESPONSE_PLEASED_6` "Fantastic." was followed by one
  `engine.GameplayDiplomacyAILeaderMessage` call (calls.jsonl line 401680 summary).
- `Cl4Engine::GameplayDiplomacyAILeaderMessage` (lua_bridge_engine.h:58) pushes every leader message while the
  pending surface is installed. Only `civ5core_lua_dispatch_pending` pops them, and only while a returned
  decision is suspended.
- The reply belongs to an answer that has already completed, so it is never dispatched. At T133 it is still the
  FIFO head, ahead of (14, 13). The refusal follows.

In the original game, DiscussionDialog shows that reply, and the leader screen closes through its own control.
The client cannot pop, skip or answer the stale entry: there is no export for it, and doing so would be a
synthetic step.

**Request (CL20 or later):** deliver the in-response AI reply leader message to the attached Lua when the response
returns (the original `Events.AILeaderMessage` path), or retire it when the answered decision completes, so that the
next returned decision's message is the head. The load path already clears the FIFO (private_services.cpp:223).

First state without a dispatchable control (cl19): T133, DiscussionDialog, state 13, installed handler
`OnButton1` → `OnBack(true)`, command `diplomacy_choice 14 1`. M4 on cl19: 3/10 turns (T130 → T133).
