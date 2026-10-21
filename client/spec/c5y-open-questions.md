# C5y open questions (one-command launch, client/tools/play.py)

Client requests — client/src was not edited in C5y (C5x works there); play.py uses the existing flags.

- **Q1 — private-save root (client).** `privateRoot()` (client/src/m4_save.cpp) accepts only built-in task roots chosen
  by `CIV5_C5x` variables; `m4Root`/`m4Path` refuse any other root. An owner root such as `E:\civ5-play\saves` is
  therefore impossible. play.py uses the root the client takes with no task variable, `E:\civ5-c7d-20261016\saves`
  (C7d's storage was removed after its merge; the directory now holds only play saves). Request: take the root from
  the profile's `private_saves.root` (or `CIV5_PRIVATE_SAVES`) when it is a real directory on a fixed drive.
- **Q2 — no idle play loop (client).** Every load path is a scripted run: `--m4 fresh` opens the original LoadMenu,
  selects, loads, reaches the world under the HUD, writes its frames and exits (`--m2 --m2-resume --m3` drives the M3/M4
  script). There is no mode that stays in the world and hands mouse/keyboard to the owner. Request: `--play` = after the
  load, pump window messages into the original handlers (as m4Input does for its own clicks) until the window closes.
- **Q3 — frames are always written (client).** m4Input writes `m4-frame-*.png` (3834×2120) at every step; there is no
  flag to switch frame capture off for the game mode. Request: a no-capture switch (keep the checkpoints).
- **Q4 — save choice (client).** `--m4 fresh` selects the newest private *manual* save (m4_reload.cpp `frontList`);
  generation 0 of the other scenarios loads `imports/AutoSave_Post_0128 BC-0800.Civ5Save` by a fixed name. So play.py
  has no "pick this save" argument; the first launch on an empty root seeds one manual save from the owner save copy
  through the original GameMenu → SaveMenu (`--m4 save`). Request: LoadMenu selection by name / an import path.
- **Q5 — main menu.** The game mode starts at the original LoadMenu (inside a SinglePlayerScreen context), not at the
  front-end MainMenu; MainMenu → Single Player → Load Game is not wired to a load in the client.
- **Q6 — memory cap.** play.py passes `CIV5_CLIENT_MEMORY_CAP_MB` (default 8192, `--memory-cap-mb`). That variable is
  read by the client only from C5w (branch codex/C5w, not merged at f93f38d); on main's client it has no effect yet.
