# CL9 launch reconciliation

Launch: `b88bc50683a601226fb407d3012445c2474c7676`, `codex/CL9`.
This list precedes implementation. It reconciles all 18 `ABI_gap` rows in
`client/spec/m4-command-map.json` against the merged contracts and code. Existing
qualification is historical evidence, not a CL9 final-bundle regression PASS.

| Row | Already supplied | CL9 scope / remaining boundary |
|---|---|---|
| M4-C17 | CL5 notification_activate / notification_dismiss; CL4 native callback cache | Qualify reached mandatory producers; client activation/lifecycle stays C7b. |
| M4-G01 | CL5 research_choice: queue, free count, stolen player, shift, clear | D3 original Network.SendResearch interception and pending reads. |
| M4-G02 | CL5 ideology_choice / ideology_switch; ordinary policy / policy_branch | D3 separate original messages; tenet is policy, never ideology_choice. |
| M4-G03 | CL5 pantheon / reformation / religion_found / religion_enhance | D3 exact belief domains, city coordinates and original answer calls. |
| M4-G04 | CL5 production_push/pop/swap; CL7 unit/building purchase | D3 blocking CityView; project purchase is separate C7c gap. |
| M4-G05 | CL7 tile_purchase and worked_tile | Existing native boundary; pending read/producer coverage only where reached. |
| M4-G06 | CL7 explicitly leaves free/faith great-person rewards open | D3 add shared validated verbs, counters, spawn preflight and original messages. |
| M4-G07 | CL5 city_event_choice with owned city/event/choice | D3 intercept original City.DoCityEventChoice separately from player events. |
| M4-G08 | CL5 league_vote_enact/repeal/abstain; existing proposals | D3 each vote sends one command; a UI commit is a non-atomic sequence. Rename remains outside this scope. |
| M4-G09 | CL8 explicit pending diplomacy reads and original answer transaction | Preserve CL8; D3 adds a distinct mandatory-choice allowlist. Full diplomacy population is not inherited PASS. |
| M4-G10 | R12/CL5/CL8 bounded states 0,4,12,13,28,30,41 | Other demands / human-initiated diplomacy remain CL10, no source-independent Back. |
| M4-G11 | CL5 native unit_cycle, link/unlink and bounded group move | General omitted-clear/multi-selection still unqualified; CL10 outside mandatory-choice scope. |
| M4-G12 | CL5 automate / automation_stop / mission_cancel(_all) | Existing commands, regress through final bundle as budget permits. |
| M4-G13 | CL5 native timer readback; CL6 separate popup count and native semaphore | D3 only explicit pending UI helpers; enabled owner timer is not an observed occurrence. |
| M4-G14 | CL5 owner-thread interactive continuation, no human-wait deadline | Closed for measured states; preserve guards and resume contract. |
| M4-G15 | CL3/4 copied native callbacks; C5c/C7c payload/ack contracts | D3 qualify producers and pending acknowledgements independently of choices. |
| M4-G16 | CL5 ui_state / turn_timer and exact v2; CL7 player_state | D4 metadata, fresh-generation teardown/reload and exact continuation; D3 reached readback. |
| M4-G17 | CL7 trade_route / trade_home | Existing commands; final regressions as budget permits. |

## C7c engine groups

| Group | Delivery allocation |
|---|---|
| CL-C4O-CASE | D4 save-menu formatter dependency; retain as CL10 if exact old Unicode tables cannot be qualified without downloads. Never substitute OS/current Unicode case. |
| CL-C7C-SESSION | D4 truthful loaded/header metadata; unprovided map-preview/capabilities explicitly unavailable. |
| CL-C7C-READBACK | D3 explicit pending reads, D4 persistence projection. |
| CL-C7C-POPUP-PRODUCERS | D3 payload/identity/acknowledgement qualification; D4 native autosave request delivery. |
| CL-C7C-GREAT-PERSON | D3 audited free and faith chooser commands. |
| CL-C7C-CAPTURE | D3 existing CL7 routes; OCC disband / legacy minor liberation only if reachable and qualified, otherwise named CL10. |
| CL-C7C-PRODUCTION | D3 ordinary blocking production; project purchase only if reachable and qualified, otherwise named CL10. |
| CL-C7C-ENDGAME | D3 typed producer / extended-game only if reachable and qualified, otherwise named CL10. |
| CL-C4O-TOURISM | D3 exact City.GetYieldRateTooltip(6) read on matching bundle; no inherited float-vector substitute. |

Every kind lacking a reachable organic or explicitly marked copied-session
occurrence remains NOT RUN by name. Original UI rendering is client work.
