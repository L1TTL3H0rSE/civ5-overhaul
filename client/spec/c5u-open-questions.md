# C5u open questions (client track, Claude Code, Opus 5.5, 20 Oct 2026)

Engine requests are marked **CL-запрос** (the engine session greps for it; this file's mtime is the signal).

## Q1. C5t Q5 answered: the T134 TechTree stop was the client's (no engine request)

- **Census** (run d01/d02, cl24, `techCensus` in client/src/m3_input.cpp): TechTree's own locals are read through its
  CloseButton handler's upvalue chain (CloseTechTree → InitActivePlayerData → RefreshDisplay → RefreshDisplayOfSpecificTech)
  and compared per tech with the same reads through `Players[Game.GetActivePlayer()]`.
  - `g_activePlayer` is the active player (rawequal, id 0, team 0); `g_scienceEnabled` true; `gk_mode` true;
    `g_stealingTechTargetPlayer` nil; `GetNumFreeTechs` 0; `GetCurrentResearch` −1; popup type 11 (CHOOSETECH).
  - 82 techs: 14 HasTech, 3 CanResearch (Optics 12, Construction 15, Iron Working 20), 65 CanEverResearch only.
    The tree's reads equal the active-player reads for every tech.
  - **68 TechButtons carry the left-click callback** (3 available + 65 shift-clickable unavailable), as the Lua
    branch (TechTree.lua:329/335) prescribes. CL24's probe counted 82 because it counts after load-time registration
    plus its armed full refresh; the client's count matches RefreshDisplayOfSpecificTech exactly.
- **Cause:** `m2Ownership` (client/src/m2_draw.cpp) did not list `techtree.xml` as screen-HUD. The opened TechTree
  was therefore never drawn (`m2DrawIncluded` false; the T134 frame shows no tree) and `find()` rejected its clickable
  buttons as "ownership unresolved". The 12-entry rejection list was filled by the drawn-order researched buttons
  ("no click callback"), which hid the real reason in C5t.
- **Fix:** `techtree.xml` and `eventchoicepopupcity.xml` (the T139 chooser, same omission) are screen-HUD owned.
