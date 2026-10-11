# Supply both arguments for other teams' allies in peace notifications

`CvTeam::makePeace` builds `TXT_KEY_OTHER_PLAYER_ALLIES` for a third-party
recipient with only the ally list. The native string requires `{1_Civ}` and
`{2_Str}`. The owner's deterministic T139 continuation reaches this at T160;
the strict adapter records the missing `2_Str` and stops. The pre-relaunch trace
is retained under `host/work/r12/organic-2/core/calls.jsonl`; that interrupted run
is NOT RUN for qualification. Fresh resumed continuations exercise the corrected
T160 path, with host/core results recorded in the final evidence.

Supply the relevant team's existing name before each ally list, matching the
declaration-of-war notification in the same file. A recipient belonging to that
team still gets the one-argument `TXT_KEY_YOUR_ALLIES`. Neither diplomacy,
peace terms, allies, RNG nor the missing-argument guard changes.

Apply `host/vp_peace_notification.patch` after the unchanged R11 baseline
(17 x64 / 11 x86 patches). `host/check_v3_patches.py --r12` checks both orders
on fresh source copies; its x86 check does not run an engine. Native execution
and repeatability are recorded separately in `stand/evidence/r12-owner-game.json`.
This is local PR text; no upstream message was sent.
