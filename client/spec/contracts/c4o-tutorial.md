# C4-TUTORIALSERVICE — Loaded tutorial engine dependency

Computational family for adapter shape and source predicate only. These vectors never claim the missing loaded service is implemented or an actual owner level is known.

| Rule | Class | Evidence | Required observable behavior |
|---|---|---|---|
| C4-TUTORIALSERVICE-01 | CORPUS-public | vp-src/CvGameCoreDLL_Expansion2/Lua/CvLuaGame.cpp:1026-1029; vp-src/CvGameCoreDLLUtil/include/ICvDLLUtility.h:323 | Game.GetTutorialLevel has no arguments. CvLuaGame::lGetTutorialLevel calls gDLL->GetTutorialLevel, specifically virtual int ICvEngineUtility1::GetTutorialLevel(void), and pushes exactly one Lua integer. Forward the actual loaded engine result; cached menu options are not the provider. |
| C4-TUTORIALSERVICE-02 | CORPUS | game/Assets/Tutorial/lua/TutorialEngine.lua:543-555 | Tutorial availability first reads Game.GetTutorialLevel. If level<0 and not Game.IsStaticTutorialActive, return false before later checks. Otherwise multiplayer or hotseat returns false, then GAMEOPTION_NO_TUTORIAL returns false; else true. A missing first engine read cannot be bypassed by predicting a later false branch. |
| C4-TUTORIALSERVICE-03 | UNKNOWN | CL-C4O-TUTORIAL; MEASURE-C4O-TUTORIAL | CL6 contains the real no-argument call because it exits78 at engine.GetTutorialLevel. Engine owner must implement/qualify the loaded ICvEngineUtility1 service and its initialization from actual profile/session state, then rerun the exact include path. Do not fabricate -1/0 or claim a cached option is equivalent. |

All vectors are declarative analyst expectations. `contract_vectors.py` validates schema/references and per-rule coverage; UI/engine behavior is NOT RUN. See [C4o provenance](../c4o-provenance.md) and [unresolved proposals](../c4o-unresolved.md).
