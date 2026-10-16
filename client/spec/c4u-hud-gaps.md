# C4u — ordered A5 HUD gaps

Status: **ANALYST SPECIFICATION; implementation and native parity NOT RUN.** 21 grouped gaps: 16 M2 surfaces/state obligations, 3 stage 3/C6, 2 stage 4/S-track. All 21 have source/presentation owners; stage 4 owners do not imply Lua draws a 3D scene. This is an implementable description without access to the game pixels.

Read [reference phases](c4u-reference-phases.md) first. The machine-readable companion [c4u-hud-gaps.json](c4u-hud-gaps.json) carries exact source paths/SHA-256 identities, capture/profile hashes, historical ledger and diagnostic measurements. Aliases below resolve in its `source_aliases`; manifest IDs/routes resolve in `context_catalog`. Existing contract families remain authoritative.

## Scope and corrected baseline

The final C4t evidence is **117/125**, not 119/125. C5f is 119/125: it gains NotificationPanel (16), RelationsPanel (71) and GameMenu (104), but loses CivilopediaScreen (1). Both have 19/21 selected addins completing. Hidden/deferred contexts and completed contexts must not be confused with visible controls. No client or engine was launched to refresh these historical counts.

| Snapshot | Remaining context | Recorded boundary |
|---|---|---|
| C4t | 7 CityBannerManager | chunk complete; callback GridToWorld: composed height unavailable |
| C4t | 16 NotificationPanel | chunk complete; callback UI.HasMadeProposal unavailable |
| C4t | 20 MPList | UI.ProposedDealExists unavailable |
| C4t | 35 Tutorial | TutorialEngine:543 GetTutorialLevel missing |
| C4t | 71 RelationsPanel | TXT_KEY_AT_WAR_WITH arity guard: one argument versus two |
| C4t | 104 GameMenu | Modding.AnyActivatedModsContainPropertyValue unavailable |
| C4t | 76 EndGameReplay | DEFERRED |
| C4t | 110 TouchControlsMenu | DEFERRED |
| C5f | 1 CivilopediaScreen | CL10 Unicode ToLower unqualified beyond resolved ASCII |
| C5f | 7 CityBannerManager | GridToWorld composed height unavailable |
| C5f | 20 MPList | Matchmaking.GetHostID: SP session provider unavailable |
| C5f | 35 Tutorial | chunk now completes; callback UI.HasAdvisorMessageBeenSeen unavailable |
| C5f | 76 EndGameReplay | DEFERRED |
| C5f | 110 TouchControlsMenu | DEFERRED |

Selected addin failures: 139 CameraView (composed height) and 149 YnaemInGame (`YnaemDefines` -> `Modding.GetInstalledMods`). InfoAddict (151), Squads (147) and VassalageOverview (146) are completed addins. IGE (152) is unselected/NOT RUN under decision103, not another selected failure.

The native game never idles at T128 in either A5 load. R1 is transient HUD, R1-prime automatically processes AI, and all six reference PNGs are R2 France discussion. A missing R2 modal in C4t is a phase coverage gap. Small icons below R2 major portraits are likely MinorStack city-state rows; their identity is inferred, and a separate notification list remains unmeasured. C4t already updates its clock. These corrections prevent building the wrong features.

## Geometry and acceptance discipline

`W,H` are logical UI units: A5=(1914,1051),scale 1,DPI96; P2=(1917,1060),scale 2,DPI144, physical 3834x2120. Rectangles use `[x,y,width,height]`; i is zero-based unless stated. At P2 apply layout at its logical dimensions, then scale once. Never resize/translate an A5 screenshot to turn it into a P2 oracle.

Geometry below comes from XML anchors, offsets, source stack/layout code and existing C2/C4q contracts. It is not reverse-fitted to pixels. Dynamic parent, measured text, instance membership, event dimensions and projection remain explicit inputs. Candidate formulas are not sealed native geometry: unresolved input means NOT READY. Include child adornments, alpha treatments, outlines and shadows, clipped by the actual tree.

Use the existing exact geometry/string/order rules and pixel tolerances without widening: interiors 2/255, only predeclared one-physical-pixel glyph-edge rim 16/255, per-label RMSE<=4/255. FHD A5 is measured evidence for content/presence and diagnostic morphology. Full HUD RGB still needs matched clock/hover/animation and an independent world-only plate or authorized HUD layer. Native P2 comparison is NOT RUN. No reference pixels may enter git or the client.

Priority puts phase correctness first, then the large civilization ribbon and city/unit art, then toolbar and typography. Dependencies constrain implementation; independent art work can be prepared while M3 provider gates are resolved. G03 has an R1 path independent of G02, but its R2 ownership must follow G02. Stage3/4 items are separate delivery tracks.

## Ordered inventory

| Order | Gap | Stage | Context / addin | Depends on |
|---|---|---|---|---|
| 1 | [G01 Resume into the actual R1 / R1-prime / R2 sequence](#g01) | M2 | 0, 11, 15 | — |
| 2 | [G02 First France decision: discussion panel, title, mood and Back](#g02) | M2 | leader application / scene | G01 |
| 3 | [G03 Right major-civilization ribbon, scores, trade indicators and scrollbar](#g03) | M2 | 16 | G01, G02 |
| 4 | [G04 Minor-civilization rows, city-state traits, allies and quest marks](#g04) | M2 | 16 | G03 |
| 5 | [G05 Notification event stack: restore delivery, establish actual membership](#g05) | M2 | 15, 16 | G03, G04 |
| 6 | [G06 City production portraits and the existing production progress layer](#g06) | M2 | 19 | — |
| 7 | [G07 Movement/status pips next to unit portraits](#g07) | M2 | 19 | — |
| 8 | [G08 Unit mission artwork behind the worker countdown](#g08) | M2 | 19 | G07 |
| 9 | [G09 City-ribbon text baselines, spacing and truncation](#g09) | M2 | 19 | G06 |
| 10 | [G10 InfoAddict graph in the upper-right action row](#g10) | M2 | 30, 16, 151, 182 | — |
| 11 | [G11 Squads action icon (the handshake-like native cell)](#g11) | M2 | 30, 16, 147 | — |
| 12 | [G12 Vassal Overview castle in the action row](#g12) | M2 | 30, 16, 146 | — |
| 13 | [G13 Action-row order, width and upper-right decoration](#g13) | M2 | 30, 16, 133, 142 | G10, G11, G12 |
| 14 | [G14 Native glyph pages, top-panel spacing and common HUD typography](#g14) | M2 | 103, 19, 16, 15 | G09, G13 |
| 15 | [G15 Live clock: preserve existing behavior and synchronize comparison state](#g15) | M2 | 103 | G14 |
| 16 | [G16 InfoAddict companion button on the France discussion screen](#g16) | M2 | 151, 182 | G02, G10 |
| 17 | [G17 Minimap texture content](#g17) | stage-3 | 14 | — |
| 18 | [G18 World-attached 2D labels, unit/city flags, resources and yields](#g18) | stage-3 | 2, 4, 5, 6, 7, 8, 139 | G17 |
| 19 | [G19 World hover tooltip and picking state](#g19) | stage-3 | 3, 12, 8 | G18 |
| 20 | [G20 3D world behind the HUD](#g20) | stage-4 | 0, 8 | G17, G18 |
| 21 | [G21 Animated France leader scene behind the discussion](#g21) | stage-4 | leader application / scene | G02 |

<a id="g01"></a>

## G01. Resume into the actual R1 / R1-prime / R2 sequence

**M2 · phases R1, R1-prime, R2 · dependency: none.**

**Observed:** R1 has NEXT TURN. Without an End Turn click, early-2 has PLEASE WAIT / Processing Turn For Player 2 and early-3 has Morocco; R2 is the first France decision. The static C4t HUD never demonstrates this sequence.

**Completion / cause:** 11 and 15 completed in C4t and C5f. C5f delivered ten AI callbacks and completed TurnProcessing/MPTurnPanel/NotificationPanel callbacks, but TopPanel/TechPanel hit Player.IsObserver in ai_progress. First answer and five-action M3 acceptance remained 0/2 and 0/5. KNOWN acceptance/state mismatch; exact automatic post-load resume mechanism remains UNKNOWN. CL8 demonstrated a pending sequence after an explicit end_turn request, which is not proof of A5 automatic resume.

**Source owners:** `action_lua`, `action_xml`, `turn_lua`, `turn_xml`. Controls: `EndTurnButton`, `EndTurnText`, `TurnProcessing/Anim`, `TurnProcessingGrid`, `TurnProcessingTitle`.

**Call chain:**

- action_lua: Listeners.OnEndTurnDirty (637), OnActivePlayerTurnEnd (641), Actions.SetEndTurnDirty / SetEndTurnWaiting
- turn_lua: OnAITurnStart (25), OnPlayerTurnStart (110), OnAlphaAnim (122)

**Providers:** `Events.ActivePlayerTurnEnd`; `Events.AIProcessingStartedForPlayer`; `Events.ActivePlayerTurnStart`; `Game.IsProcessingMessages`; `Player.IsTurnActive`; `Player.GetEndTurnBlockingType`; `PreGame.IsMultiplayerGame`; `Player.IsHuman`; `Team.IsHasMet`; `Player.GetCivilizationType`.

**Data/art:** GameInfo.Civilizations.ShortDescription / IconAtlas; CivIconHookup; existing end-turn and turn-processing frame art; CL8 ai_progress and pending_lua; CL10 pending permission window; C5e legal-command mapping.

**Localization:** TXT_KEY_NEXT_TURN; TXT_KEY_PLEASE_WAIT; TXT_KEY_PROCESSING_TURN_FOR; TXT_KEY_PROCESSING_TURN_FOR_UNMET_PLAYER

**Geometry, UI units:**

- Let W,H be logical client size. EndTurnButton: R,B offset(16,200), size(320,36) => [W-336,H-236,320,36]; centered adornment(324,40). Label TwCenMT24 SoftShadow offset(0,-2).
- TurnProcessing full-screen Anim owns centered-bottom Grid size(312,32), offset(0,10) => [(W-312)/2,H-42,312,32], padding(8,8); include 256x64 trim, civ icon and animated alpha outside the core rectangle.
- FHD EndTurn=[1578,815,320,36]. P2 logical=[1581,824,320,36]; physical values are multiplied by 2, not resized from FHD.

**Acceptance:**

- Observe the first available R1 frame and preserve its boundary; do not delay AI to manufacture an idle T128 reference.
- Without gameplay input, report R1-prime labels, active AI identity and transition to pending speaker9/state12. End-turn must not accept a new turn command while processing or pending.
- FHD label/geometry can be compared with early-1/2/3; the processing-animation phase and exact duration require synchronized state before RGB acceptance. Later P2 uses the same logical formulas and recorded event sequence.

**UNKNOWN / proposed measurement:** UNKNOWN: callback-to-frame boundaries and automatic-resume trigger. A future authorized read-only event/phase trace must include sequence, payload types, load-complete and first-present timestamps. C4u performs no run; do not infer these from PNG timestamps.


<a id="g02"></a>

## G02. First France decision: discussion panel, title, mood and Back

**M2 · phases R2 · dependency: G01.**

**Observed:** All six reference PNGs show Napoleon, FRIENDLY, the friendship message about the Netherlands, and one Back choice. C4t is a HUD frame, so its absent discussion is a phase coverage gap, not a claim that the HUD should always show a modal. The full visible title is Napoleon the Mighty of France; the recorded speech says that friendship with the Netherlands is an example to all and invites cooperation (C5e supplies the exact message/localization contract).

**Completion / cause:** LeaderHeadRoot/DiscussionDialog are application leader contexts outside the 125-context InGame denominator. C5f fails before a qualified first decision at InfoTooltipInclude:4482 GetOpinionTable during pending; M3 answers remain 0/2. KNOWN C5f provider/permission barrier. Completing 119 InGame contexts cannot certify leader rendering or response dispatch.

**Source owners:** `root_lua`, `root_xml`, `discussion_lua`, `discussion_xml`, `eui`, `leader_title`, `mood_helper`. Controls: `LeaderHeadRoot`, `DiscussionDialog/Stack`, `BackButton`, `LeaderSpeechFrame`, `LeaderSpeechBorderFrame`, `TitleText`, `MoodText`, `LeaderSpeech`, `ThemSymbolShadow`, `LeaderPanel`, `Button1..Button11`.

**Call chain:**

- root_lua: LeaderMessageHandler (52), UpdateDisplay (382), OnShowHide (485)
- discussion_lua: LeaderMessageHandler (37), speech measurement (265 onward), OnBack (783), OnShowHide (801)
- leader_title: GameplayUtilities.GetLocalizedLeaderTitle (13); mood_helper: GetMoodInfo (4464), GetOpinionTable call (4482)

**Providers:** `Events.AILeaderMessage`; `Game.GetActivePlayer`; `Game.GetActiveTeam`; `Player.GetOpinionTable (via InfoTooltipInclude:4482)`; `Locale.ConvertTextKey`; `UI.RequestLeaveLeader`; `UI.SetLeaderHeadRootUp`; `UIManager.QueuePopup`; `UIManager.DequeuePopup`; `PreGame.GetLeaderName`; `PreGame.GetCivilizationShortDescription`; `Player.GetID`; `Player.GetNickName`; `Player.GetLeaderType`; `Player.GetCivilizationType`; `Player.GetDominantPolicyBranchForTitle`; `Game.IsNetworkMultiPlayer`; `Player.IsHuman`; `Player.GetApproachTowardsUsGuess`; `Team.IsAtWar`; `Player.IsAlive`; `Player.IsDenouncingPlayer`; `Player.WasResurrectedThisTurnBy`.

**Data/art:** C5e speaker9/state12 BLANK_DISCUSSION; pending message and player/civilization identity; GameInfo.Leaders / Civilizations; CivIconHookup; GridBlackIndent8 / Grid9Frame styles; CL8 pending_lua message and legal request; CL10 permission-qualified pending reads.

**Localization:** TXT_KEY_BACK_BUTTON; localized France/Napoleon title and FRIENDLY approach; resolve native message keys including TXT_KEY_CIV_NETHERLANDS_SHORT_DESC; TXT_KEY_DIPLO_MAJOR_CIV_DIPLO_STATE_FRIENDLY; GameInfo.PolicyBranchTypes.Title or TXT_KEY_LEADER_OF_CIV; GameInfo.Leaders.Description and Civilizations.ShortDescription

**Geometry, UI units:**

- Discussion Stack C,B offset(0,10), growth Top, padding 10. BackButton128x24; centered Grid9Frame132x28. With only Back and speech visible, Back top-left=[(W-128)/2,H-44].
- Speech frame width 650 centered; border654. LeaderSpeech L,T offset(32,32), wrap 480, LeadingOffset=-8, TwCenMT20. measured text height t => border height=t+48, frame height=t+44. Stack placement: frame top y=H-10-(24+10)-(frameHeight+10).
- TitleText L,T(32,8), MoodText R,T(10,8), TwCenMT22 SoftShadow. Include civ trim64 at frame(-30,-16). Do not replace the measured font height with the XML initial120.

**Acceptance:**

- For pending (speaker9,state12), show the localized recorded speech, Napoleon title and FRIENDLY, with only Back enabled; all eleven state-specific extra buttons remain hidden.
- Back follows C5e: UI.RequestLeaveLeader, no FromUIDiploEvent; exact recorded request is `1 2 128 diplomacy 0 -1 diplomacy_choice 9 0 -`. (9,12) means speaker/state, never screen coordinates or answer12.
- Compare the 2D panel and reparented ribbon with FHD R2; leader animation/compositing is separately gated. Later P2 must retain wrapping and derive geometry from glyph pages and logical size. No answer is sent by this analyst.
- At R2 the normal TopPanel, city/unit ribbons, action row, EndTurnButton and minimap are hidden by the leader presentation. Keep CivPanel and the admitted InfoAddict companion visible; do not superimpose the entire R1 HUD on the leader screen.

**UNKNOWN / proposed measurement:** UNKNOWN: native internal popup queue/visibility at each capture. Source priority/ownership and C5e are the implementation contract; obtain a permitted control/event trace to qualify exact transitions. R2 pixels alone do not certify Back execution.


<a id="g03"></a>

## G03. Right major-civilization ribbon, scores, trade indicators and scrollbar

**M2 · phases R1, R1-prime, R2 · dependency: G01, G02.**

**Observed:** Native R1 has a long right ribbon, clipped after twelve full major portraits and part of the next. R2 retains the ribbon over the leader scene, showing fourteen major portraits with descending visible scores 342,309,280,271,267,262,259,251,241,238,235,232,208,193. C4t has no ribbon. Gold, trade/resource icons, relationship marks and a scroll rail are visible.

**Completion / cause:** C4t context16 chunk completes but SequenceGameInitComplete callback stops at UI.HasMadeProposal, C4-NATIVEUI-10. C5f context16 completes; this is one of the gains from 117 to 119, not a remaining-context item there. KNOWN C4t callback barrier at UI.HasMadeProposal (near end of UpdateCivListNow). UNKNOWN whether this alone explains every absent row: instances may already have been built before the error. If still missing after the C5f provider fix, inspect busy/visibility/options/met gates, parent ownership, stack sizing and draw records.

**Source owners:** `np_lua`, `np_xml`, `eui`. Controls: `CivPanel`, `CivScrollPanel`, `CivStack`, `MajorStack`, `LeaderButtonInstance/Button`, `Portrait`, `CivIconBG`, `CivIcon`, `Score`, `Gold`, `TheirTradeItems`, `OurTradeItems`, `Diplomacy`, `Connection`, `ActiveTurn`, `NotYourTurn`.

**Call chain:**

- np_lua: SequenceGameInitComplete listener (10), ProcessStackSizes (345), SortStack/SortMajorStack (779/790), UpdateCivListNow (1393), OnSetActivePlayer (1666), Civ List Init loop inside SequenceGameInitComplete (1685), OnOptionsChanged (1751), leader-parent handlers (1886 onward)
- eui: IconLookup (577), IconHookup (595), CivIconHookup

**Providers:** `Modding.OpenUserData / GetValue(CivRibbon)`; `Game.GetActivePlayer`; `Players / Teams`; `Player.IsEverAlive`; `Player.IsPotentiallyAlive`; `Player.IsAlive`; `Team.IsHasMet`; `Player.GetScore`; `Team.GetScore`; `Player.GetGold`; `Player.CalculateGoldRate`; `Player.GetNumResourceAvailable`; `Game.GetResourceUsageType`; `UI.GetScratchDeal`; `Deal.IsPossibleToTradeItem`; `UI.HasMadeProposal`; `UI.ProposedDealExists`; `IsGameCoreBusy`; `UIManager.GetScreenSizeVal`; `Control.ChangeParent`.

**Data/art:** GameInfo.Leaders PortraitIndex/IconAtlas; Civilizations, Resources.IconString; IconTextureAtlases; 64 px leader portraits, 32 px civ badges, 64x64FrameButtons, FontIcons, scrollbar style; deal/trade/resource state; CL6 HUD providers / selection; CL8 qualified player reads and ai_progress; CL10 UI proposal providers and pending-read scope; C4-NATIVEUI-10 and C4-HANDLES-05.

**Localization:** leader/civilization descriptions and source tooltip keys; rich-text resource/trade icon tokens; visible scores are provider numbers, not Localization keys

**Geometry, UI units:**

- Source CivPanel R,T offset(0,30); Lua replaces normal top offset with 28+DiploCornerStack.height (=73 for one 45 px row), plus chat height when open. Leader mode sets top offset 0.
- CivScrollPanel R,T offset(18,0), initial120x60, vertical autoscroll; ProcessStackSizes recomputes available height and either reparents CivStack into this clip or into CivPanel. Normal height budget subtracts OuterStack.offsetY, civ top offset and BigStack.height; leader mode uses full H and zero small-notification height.
- MajorStack Bottom padding=-4. Button R,T64x64 offset(-4,0); portrait64. With scroll panel active, row control x=W-78, y=B+60*i, B=73 normal or0 leader. This is a source-derived candidate; resolve actual runtime parent/stack widths before sealing regions.
- CivIconBG32 at button center offset(18,18), CivIcon24. Left-growing text stacks R,C offset(60,-10)/(60,10), padding 4, font TwCenMT16 Stroke. Include all leftward text/icon extents and the 18 px scrollbar, not just portrait rectangles.

**Acceptance:**

- At matched R1 show met/alive major rows with native portraits, badges, score order and conditional gold/trade/resource indicators. Match the R2 fourteen visible score strings and carry the same CivPanel into the active leader parent.
- Build rows from providers and source sort, never from the observed score list. Sort team score descending, player score descending, then player ID ascending (the third comparator component is -playerID); preserve source comparator semantics.
- Check correct clip height, scrollbar visibility, arrow/thumb placement and no row overlap. A5 certifies one scroll position only; later P2 must recompute available H and preserve control sizes rather than scale an FHD screenshot.

**UNKNOWN / proposed measurement:** UNKNOWN: exact visible player IDs, table values, proposal return, EUI option values and scrollbar position from PNG alone. Future authorized native snapshot should record these with a typed row tree. Implementer can immediately inspect its own per-row providers, listener success, parent/clip and resolved texture/UV receipts.


<a id="g04"></a>

## G04. Minor-civilization rows, city-state traits, allies and quest marks

**M2 · phases R2, R1 · dependency: G03.**

**Observed:** Below the fourteen large R2 portraits are six fully visible small rows and a partial lower row, with trait/quest/ally symbols. Their dimensions and position strongly associate them with CityStateInstance/MinorStack. A5 called this area notifications; exact native control identity is inferred from source and geometry, not measured by a control trace.

**Completion / cause:** Context16 has the C4t failure and C5f completion described in G03. This is not an unexecuted independent addin. KNOWN shared initialization risk. UNKNOWN typed minor row membership and downstream cause after C5f. Do not manufacture notification events to imitate these rows.

**Source owners:** `np_lua`, `np_xml`, `cs_helper`, `eui`. Controls: `MinorStack`, `CityStateInstance/Button`, `Portrait`, `StatusIcon`, `Ally`, `Quests`, `Spy`.

**Call chain:**

- np_lua: Civ List Init loop inside SequenceGameInitComplete (1685), UpdateCivListNow minor branch (1393 onward), SortMinorStack (794)
- cs_helper: UpdateCityStateStatusIconBG and GetActiveQuestText helper path

**Providers:** `Player.IsMinorCiv`; `Player.GetMinorCivType`; `Player.GetAlly`; `Player.GetMinorCivFriendshipWithMajor`; `Player.IsProtectingMinor`; `Player.CanMajorWithdrawProtection`; `Team.IsHasMet`; `Map.PlotDistance`; `minor quest/status getters used by CityStateStatusHelper`.

**Data/art:** GameInfo.MinorCivilizations / MinorCivTraits trait icons; CityStateMeterBlack32.dds; civilization ally atlas; FontIcons quest symbols; source minor friendship/status colors; Same context16 lifecycle and CL6/CL8/CL10 read gates as G03.

**Localization:** minor-civilization descriptions, city-state status and quest keys resolved by CityStateStatusHelper; icon tags in quest text

**Geometry, UI units:**

- MinorStack grows Bottom with padding 0 below MajorStack. CityStateInstance Button32x32, status/trait32, ally badge26/32; left-growing quest/spy stack anchored R,C offset(32,0).
- Use preceding major stack measured height and the minor sort to derive each y. For fourteen 64 px major rows at step60, their stack height is 844 before minor children/parent padding; do not use 14 as a general count. Apply the actual CivScrollPanel clip from G03.
- Minor sort: friendship descending, capital distance ascending (negative distance stored as second component, missing capitals use negative infinity), then player ID ascending. Preserve provider values rather than screenshot order constants.

**Acceptance:**

- Render each minor row from alive/met/minor state with the correct trait, friendship treatment, ally and quest marks; keep 32 px scale distinct from 64 px major portraits.
- Use R2 for visible row silhouette/spacing and clipping; identify IDs with typed state before exact per-row content acceptance. Later P2 checks the same tree at H1060, so the bottom crop may legitimately differ.

**UNKNOWN / proposed measurement:** UNKNOWN: whether every small R2 item belongs to MinorStack and the identities/quest payloads. Proposal: read-only native control/instance trace plus minor-state snapshot; preserve separate G05 until that trace settles notification membership.


<a id="g05"></a>

## G05. Notification event stack: restore delivery, establish actual membership

**M2 · phases R1, R1-prime, R2 · dependency: G03, G04.**

**Observed:** C4t lacks the right-side stack reported by A5. The readily visible small R2 icons may instead be G04. Therefore a missing typed notification list is PROVISIONAL, not a proven number of missing notifications. This entry preserves the requested stack audit without equating city-state icons and notification events.

**Completion / cause:** Context16 callback fails in C4t, completes in C5f. Context15 completes in both. No incomplete-addin evidence assigns this stack to InfoAddict, CameraView or YnAEMP. UNKNOWN whether notifications are absent, lost on replay, bundled, hidden by leader mode, or simply not present in this native phase. C4t failure is a risk, not proof of nonempty notification payloads.

**Source owners:** `np_lua`, `np_xml`. Controls: `OuterStack`, `BigStack`, `SmallScrollPanel`, `SmallStack`, `notification-specific instance Button/Image/Count`.

**Call chain:**

- np_lua: ProcessStackSizes (345), SetupNotification (412), Events.NotificationAdded anonymous listener (613), RemoveNotificationID (671), OnSetActivePlayer (1666)

**Providers:** `UI.RebroadcastNotifications`; `Events.NotificationAdded`; `Events.NotificationRemoved`; `UI.ActivateNotification`; `UI.RemoveNotification`; `UI.GetUnitPortraitIcon`; `GameInfo notification payload lookup`.

**Data/art:** Native notification ID/type/tooltip/summary/game-data/extra-data/player payloads (seven event values); source type-to-template and texture table; notification DDS and relevant unit/civ/resource atlases; CL6 selection notification measurements; CL8 event delivery ordering; C4-NATIVEUI-10.

**Localization:** source notification tooltip/summary keys and bundled-count labels; do not replace event text with guessed screenshot labels

**Geometry, UI units:**

- OuterStack R,B offset(0,240), grows Top; BigStack grows Left. SmallScrollPanel width 80; SmallStack R,B offset(-6,0), grows Top padding=-8. Common small instance80x80; large action instances88 with 128 px adornments. Actual template and stack membership are event-dependent.
- ProcessStackSizes arbitrates small notification and civ ribbon heights and treats leader mode separately. Derive all child rectangles from selected templates, clipping and current count; do not reserve the entire lower-right quadrant as an expected notification rectangle.

**Acceptance:**

- Replay native notifications once in event order, preserving ID removal/bundling and source templates; prove no duplicate rebroadcast and correct removal.
- For A5 visual comparison first classify each lower-right item as G04 or G05. Without a typed native payload list this item stays UNKNOWN, not PASS and not a forced visible stack.
- Later P2 must retain all actual notification adornments in the sealed HUD membership and handle shorter/longer available space without overlap.

**UNKNOWN / proposed measurement:** UNKNOWN: notification count/types, IDs, replay timing, exact R2 visibility. Future authorized typed notification/control trace must settle these before an implementer can claim parity. Do not advance the turn to create demonstration notifications.


<a id="g06"></a>

## G06. City production portraits and the existing production progress layer

**M2 · phases R1, R1-prime · dependency: none.**

**Observed:** Three native city ribbon discs contain distinct production artwork. C4t shows green gears. Yet its last-frame controls already bind BuildIcon to WonderAtlas512 (Rome), UnitPortraitsAncientMedieval512 (Antium), and VPBuildingAtlas2_064 (Cumae), all alpha 1 and 64x64. This disproves a blanket missing production-provider diagnosis.

**Completion / cause:** Context19 completes in both C4t and C5f. C4t draw/control evidence records BuildIcon rectangles[-7,70,64,64],[-7,126,64,64],[-7,182,64,64]. C4s had136 PASS,0 FAIL,5 NOT RUN; its qualified AlphaMeter branch is distinct from still-unqualified radial Meter. KNOWN binding-versus-pixels discrepancy. UNKNOWN whether texture resource/atlas reconstruction, UV, child order, clipping or alpha composition loses the portraits; do not introduce fake portraits or change production values.

**Source owners:** `up_lua`, `up_xml`, `eui`. Controls: `CityPanel`, `CityStack`, `CityInstance/Button`, `BuildIcon`, `BuildMeter`, `GrowthMeter`.

**Call chain:**

- up_lua: UpdateCity (335), CreateCity (2231), UpdateCities (2128), UpdateOptions (2266)
- eui: IconLookup (577), IconHookup (595)

**Providers:** `City.GetOrderFromQueue`; `UI.GetUnitPortraitIcon`; `City.GetProduction`; `City.GetProductionNeeded`; `City.GetOverflowProduction`; `City.GetFeatureProduction`; `City.GetProductionTurnsLeft`; `Modding.OpenUserData`.

**Data/art:** OrderTypes and GameInfo.Units/Buildings/Projects/Processes PortraitIndex/IconAtlas; IconTextureAtlases at64; WonderAtlas512.dds, UnitPortraitsAncientMedieval512.dds, VPBuildingAtlas2_064.dds; 64x64CityWorker parent and 64x64FrameButtonsDown meter; CL6 HUD city providers; CL8 scoped reads; C4s AlphaAnim / AlphaMeter and C2-TEXTURE-02 logical offsets.

**Localization:** city names and localized production tooltips; portraits are atlas-selected, not localized

**Geometry, UI units:**

- CityPanel L,T offset(0,70); CityStack Bottom padding=-8. CityButton64x64 offset(-7,0) => [-7,70+56*i,64,64]. BuildIcon centered64; clip at client x0, preserving negative source placement.
- BuildMeter64 overlays BuildIcon using source texture. q=1-max(0,storedProduction/neededProduction) when needed>0; source stored total includes overflow/feature production. C4t recorded p=0 and q=0.29523810744285583 / 0.8058252334594727 / 0.2631579041481018 (secondary heights19/52/17). Preserve these as receipt observations, not replacement model constants.
- GrowthMeter is hidden by source in this layout; do not enable it to explain a green disc. Texture offsets are logical atlas texels and are not multiplied by UI scale.

**Acceptance:**

- Show the distinct native production art in all three rows while retaining correct overlaid progress treatment and clipping. Cross-check order/item, portrait/atlas, resolved asset hash, logical extent/UV and submitted draw order for each row.
- At FHD compare source-derived row silhouettes and artwork with early-1. Later P2 preserves64 logical units /128 physical pixels and uses the proper glyph/texture path, not a resized FHD composite.
- Keep production-provider results and C4s numeric/alpha vectors unchanged; missing texture must remain an explicit failure rather than fallback gear acceptance.

**UNKNOWN / proposed measurement:** UNKNOWN: C4t actual GPU texture residency/UV/draw order and VPBuildingAtlas2_064 payload identity in the supplied asset catalog. Proposal: implementer-owned resource and draw receipts, with a DATA asset-index entry for the missing atlas; no original-game rerun is required to diagnose that boundary.


<a id="g07"></a>

## G07. Movement/status pips next to unit portraits

**M2 · phases R1, R1-prime · dependency: none.**

**Observed:** Native unit portraits have red status pips in R1; three appear cyan/blue by early-3. C4t has no visible pips, although all four MovementPip controls are present with texture MarcPips.dds, alpha 1 and 32 px rectangles. Color is phase-dependent.

**Completion / cause:** Context19 completes in both snapshots. C4t recorded pip rectangles[39,970,32,32],[39,914,32,32],[39,858,32,32],[39,802,32,32] at logical H1060. KNOWN existing-control versus visible-art discrepancy; missing control creation is not established. UNKNOWN texture decode/UV/layer cause; movement-provider correctness must be checked at the same R1/R1-prime phase.

**Source owners:** `up_lua`, `up_xml`, `eui`. Controls: `UnitPanel`, `UnitStack`, `UnitInstance/Button`, `MovementPip`.

**Call chain:**

- up_lua: updateSmallUnitIcons (422), UpdateUnit (484), UpdateDisplayNow (1988), CreateUnit (2217)

**Providers:** `Unit.MovesLeft`; `Unit.MaxMoves`; `Unit.IsCombatUnit`; `Unit.IsOutOfAttacks`; `UI.GetHeadSelectedUnit`; `UI.GetHeadSelectedCity`.

**Data/art:** MarcPips.dds logical 32 px cells; indexed/packed BGRA8 reconstruction; C2-TEXTURE-02; CL6 selected-unit state and CL8 phase-scoped unit queries.

**Localization:** No independent visible string in this item; retain source icon/state selection.

**Geometry, UI units:**

- When no selected unit/city, UpdateDisplayNow sets UnitPanel bottom offset 35. UnitStack grows Top padding=-8. Bottom-first unit row i has UnitButton[-7,H-91-56*i,64,64].
- MovementPip32x32 centered at offset(30,-15) => [39,H-90-56*i,32,32]. XML cells: full movement offset(0,0), partial(0,32), none(0,64), combat out-of-attacks(0,96).
- At FHD bottom-first pip y=961,905,849,793. The12 diagnostic ROI hashes in this document derive from these formulas; they are not sealed region masks or proof of control identity.

**Acceptance:**

- Render actual MarcPips artwork beside all visible units. Verify MovesLeft/MaxMoves and attack availability select the source cell at each captured phase; never hardcode red or blue from one PNG.
- Match FHD size/offset with early frames and later P2 at scale 2. Keep pips inside the declared unit-ribbon region including their rightward protrusion; exact RGB remains subject to composition/animation gates.

**UNKNOWN / proposed measurement:** UNKNOWN: native per-unit IDs/moves and C4t resolved texture extent/UV. Record typed values and resource/draw receipts; native phase trace is a later authorized measurement. The physical DDS header116x16 is packed storage, not a direct32 px-cell atlas extent.


<a id="g08"></a>

## G08. Unit mission artwork behind the worker countdown

**M2 · phases R1, R1-prime · dependency: G07.**

**Observed:** Native shows a mission emblem with green countdown3. C4t shows the 3 without its expected underlying artwork; its control receipt already assigns UnitActions360.dds to Mission.

**Completion / cause:** Context19 completes. C4t Mission rectangle[33,877,45,45] and MissionText[49,891,13,17] exist; the absence is not proof that the mission provider returned no item. UNKNOWN asset decode/UV/order/alpha failure after a recorded texture binding, similar to G06/G07. Build-turn text alone does not certify the art branch.

**Source owners:** `up_lua`, `up_xml`, `eui`. Controls: `UnitInstance/Mission`, `MissionText`.

**Call chain:**

- up_lua: getUnitBuildProgressData (415), updateSmallUnitIcons (422)

**Providers:** `Unit.GetBuildType`; `Plot.GetBuildTurnsLeft`; `Plot.GetBuildProgress`; `Plot.GetBuildTime`; `Unit.IsEmbarked`; `Unit.IsAutomated`; `Unit.IsWork`; `Unit.IsTrade`; `Unit.IsEverFortifyable`; `Unit.GetActivityType`.

**Data/art:** GameInfo.Builds / Missions / Automates IconIndex/IconAtlas; UnitActions360.dds logical 45 px cells; FontIcons as selected by source; C2 texture and C4s draw rules.

**Localization:** localized build/mission tooltips; countdown3 is a provider-derived string

**Geometry, UI units:**

- Mission45x45 centered on UnitButton with offset(30,10) => [33,buttonY+20,45,45]. MissionText centered, TwCenMT24 Stroke, green; its width/height come from text metrics.
- Retain source conditionals for embark, automation and activity; only the actual matching branch may show a mission icon/countdown.

**Acceptance:**

- At matched phase draw the correct 45 px emblem and countdown3 as one source-owned instance, with no bare-number fallback accepted as parity.
- Check original atlas index/offset/size and all mapped alternative branches with existing contracts; P2 doubles the resolved logical geometry.

**UNKNOWN / proposed measurement:** UNKNOWN: exact native build identity and C4t submitted mission draw. Capture typed build/plot progress and asset receipt; do not infer a build name solely from the small portrait.


<a id="g09"></a>

## G09. City-ribbon text baselines, spacing and truncation

**M2 · phases R1, R1-prime · dependency: G06.**

**Observed:** Native city values occupy two clearly separated rows with readable city names; C4t labels crowd together beside the gear, with a substantially smaller vertical separation. This is visible despite equal core HUD numbers. Happiness/resource-demand marks beside the population/growth row are part of CityQuests, not independent notifications; preserve the visible smileys and the Antium resource mark.

**Completion / cause:** Context19 completed; no remaining-context or failed-addin receipt explains this. C4t text controls exist. UNKNOWN exact first faulty metric. Candidate boundaries are font glyph/line-box measurement, child anchor/stack dimensions and rich-text inline icon advance; a missing gameplay provider is not established.

**Source owners:** `up_lua`, `up_xml`, `eui`. Controls: `CityInstance/Population`, `CityGrowth`, `CityQuests`, `BuildGrowth`, `BorderGrowth`, `Name`, `CityFocus`, `CityIsCapital`, `CityIsConnected`, `CityIsIndustrialConnected`, `CityIsBlockaded`.

**Call chain:**

- up_lua: UpdateCity (335), UpdateCities (2128)

**Providers:** `City.GetPopulation`; `City.GetFoodTurnsLeft`; `City.GetProductionTurnsLeft`; `City.GetJONSCultureStoredTimes100`; `City.GetJONSCultureThreshold`; `City.GetName`; `Locale.ConvertTextKey`; `Control.CalculateSize / ReprocessAnchoring`; `City.GetYieldRateTimes100`; `City.GetFoodTimes100`; `City.IsForcedAvoidGrowth`; `City.GetWeLoveTheKingDayCounter`; `City.GetResourceDemanded`; `City.GetFocusType`.

**Data/art:** TwCenMT24/18/20/16/14 glyph pages; C2 text and C4q negative-padding/stack rules; source rich-text growth/culture symbols.

**Localization:** city names Rome/Antium/Cumae and source growth/production labels

**Geometry, UI units:**

- CityButton center y=rowY+32. Top left-growing-to-right text stack is L,C offset(60,-10); lower stack L,C offset(60,10), padding 6. Their anchor centers are20 logical units apart before text line-box alignment.
- Population TwCenMT24 Stroke; CityGrowth18; Quests inherits20; BuildGrowth20; BorderGrowth16; Name14 with TruncateWidth120. Compute widths from glyph metrics and rich-text icons, not estimated pixel spaces.
- Apply C4q stack extent and anchor recalculation including child offsets; do not translate the entire city ribbon to hide a line-height error.

**Acceptance:**

- At FHD match each city name/value string, source 20-unit row-center separation and no overlapping glyph bounds; preserve clipping at x0 and exact name truncation policy.
- At P2 use the native scale 2 page/metric rules; a visually similar substituted font or manual per-city offset fails.

**UNKNOWN / proposed measurement:** UNKNOWN: native text-control bounds/baselines at this phase. Proposed later control-tree readback; now the implementer can compare its measured glyph advances/line heights against C2/C4q and source fonts.


<a id="g10"></a>

## G10. InfoAddict graph in the upper-right action row

**M2 · phases R1, R1-prime · dependency: none.**

**Observed:** Native has a graph icon between Events and Military; C4t has no graph cell.

**Completion / cause:** InfoAddictInit is among 19 completed selected addins, not CameraView/YnAEMP failures. Hooks is a loaded child context outside125; its listener timing is a separate condition. DiploCorner30 completes; NotificationPanel (16) differs between C4t and C5f. UNKNOWN registration/refresh/table-identity/order or icon-rendering boundary. A completed addin is not proof that its late entry reached the final gathered table and child stack.

**Source owners:** `ia_init`, `ia_lua`, `ia_xml`, `ia_text`, `dc_lua`, `np_lua`, `np_xml`, `dc_xml`. Controls: `DiploCornerStack`, `DiploCornerButton instance/Button`.

**Call chain:**

- ia_init: LoadNewContext InfoAddictDataManager / InfoAddictScreen / InfoAddictHooks
- ia_lua: OnAdditionalInformationDropdownGatherEntries (21), refresh emission (27)
- dc_lua: RefreshAdditionalInformationEntries (25)
- np_lua: AdditionalInformationDropdownGatherEntries handler (1784 onward)

**Providers:** `Context.LoadNewContext`; `LuaEvents.AdditionalInformationDropdownGatherEntries`; `LuaEvents.RequestRefreshAdditionalInformationDropdownEntries`; `Locale.ConvertTextKey`; `Context.BuildInstanceForControl; Control.SortChildren / SetText`.

**Data/art:** InfoAddict v22 addin151 and Hooks (182); DC45_InfoAddict.dds45x180 state strip; mutable gathered entry table; C4o Boolean text and C4q sorting contracts.

**Localization:** TXT_KEY_INFOADDICT_MAIN_TITLE -> Info Addict

**Geometry, UI units:**

- The shared dynamic button is 45x45, in DiploCornerStack R,T growthLeft padding 0. Row y=29 from Stack offset 30 plus Container offset-1. For n=11 and left-to-right index i=0..10: [W-45*(11-i),29,45,45]. Info Addict is i4 => x=W-315.
- Use the DDS state strip through the existing button sampler; no extra text width when source SetText(false) chooses an icon.

**Acceptance:**

- Exactly one Info Addict graph entry appears at the source-sorted position and its callback opens the addin screen; no duplicate after repeated refresh.
- Compare45 px footprint/order with early-1; later P2 uses90 physical pixels. Verify tooltip key resolves to Info Addict and icon branch selects DC45_InfoAddict.

**UNKNOWN / proposed measurement:** UNKNOWN final gather contents and refresh order in C4t. Log listener registration, entry-table identity/contents before and after each listener, localized label, selected texture and final children; do not patch a hardcoded graph button into client code.


<a id="g11"></a>

## G11. Squads action icon (the handshake-like native cell)

**M2 · phases R1, R1-prime · dependency: none.**

**Observed:** Native shows a clasped-hands/handshake-like icon after Notification Log and before the castle. Source texture/label mapping identifies the intended entry as Squads for VP, not an invented diplomacy handshake feature. C4t omits it.

**Completion / cause:** Addin147 completes among 19. Its own panel being hidden until opened does not authorize hiding its action-row entry. UNKNOWN the same late-listener/table/refresh or icon-draw boundary as G10. No evidence places Squads among the two non-completing addins.

**Source owners:** `squads_lua`, `squads_xml`, `squads_text`, `dc_lua`, `np_lua`, `np_xml`, `dc_xml`. Controls: `DiploCornerStack`, `DiploCornerButton instance/Button`.

**Call chain:**

- squads_lua: OnDiploCornerPopup (1042), OnAdditionalInformationDropdownGatherEntries (1047), refresh emission (1052)
- np_lua: predefined texture map / gather handler (1784 onward)

**Providers:** `LuaEvents.AdditionalInformationDropdownGatherEntries`; `LuaEvents.RequestRefreshAdditionalInformationDropdownEntries`; `Locale.ConvertTextKey`; `Context.SetHide`.

**Data/art:** Squads for VP addin147; SquadsIcon.dds45x180; source entry callback and gathered-table identity.

**Localization:** TXT_KEY_SQUADS_TITLE -> Squads for VP

**Geometry, UI units:**

- Shared45x45 dynamic cell. At eleven-entry native ordering, left-to-right i7 => [W-180,29,45,45]. Use source stack/sort, not an absolute pixel override.

**Acceptance:**

- Show one SquadsIcon cell with Squads for VP tooltip and original popup callback in the observed interval; preserve source icon hover/pressed sampling.
- FHD matches early-1 ordering and size; P2 derives90 px physical cell from the same source. No squad order is required or authorized for visual validation.

**UNKNOWN / proposed measurement:** UNKNOWN native clicked/hovered states, which A5 did not exercise. Table and draw receipts can diagnose normal-state absence; interactive behavior needs a separately authorized non-gameplay popup check.


<a id="g12"></a>

## G12. Vassal Overview castle in the action row

**M2 · phases R1, R1-prime · dependency: none.**

**Observed:** Native has a castle before Victory Progress; C4t omits it. The two source label keys resolve to the same English string, so a key-name mismatch alone is not a proved cause.

**Completion / cause:** Addin146 completes among 19. Static DiploCorner/VassalButton is intentionally hidden by CheckVassalageStarted with false source state; it is not the dynamic castle entry to force visible. UNKNOWN option value/gather table or texture-render boundary. Follow the dynamic addin path and inspect Game.IsOption; do not unhide the separate static control.

**Source owners:** `vassal_lua`, `vassal_xml`, `vp_text`, `eui_text`, `dc_lua`, `np_lua`, `np_xml`, `dc_xml`. Controls: `DiploCornerStack`, `DiploCornerButton instance/Button`, `DiploCorner/VassalButton (distinct static control)`.

**Call chain:**

- vassal_lua: initial gather listener / Game.IsOption gate (first32 lines)
- dc_lua: CheckVassalageStarted (589)
- np_lua: predefined map for localized Vassal Overview

**Providers:** `Game.IsOption(GAMEOPTION_ENABLE_VASSALAGE)`; `LuaEvents.AdditionalInformationDropdownGatherEntries`; `LuaEvents.RequestRefreshAdditionalInformationDropdownEntries`; `Locale.ConvertTextKey`; `Events.SerialEventGameMessagePopup`.

**Data/art:** VassalageOverview addin146; DC45_VassalOverview.dds45x180; ButtonPopupTypes.BUTTONPOPUP_MODDER_11.

**Localization:** TXT_KEY_VO -> Vassal Overview; TXT_KEY_C4DF_VASSAL_OVERVIEW -> Vassal Overview

**Geometry, UI units:**

- Shared45x45 dynamic cell. Native left-to-right i8 => [W-135,29,45,45]. Both label keys must resolve before the texture map lookup.

**Acceptance:**

- When the native source option admits the entry, show one castle with Vassal Overview tooltip and MODDER_11 callback, without duplicating the hidden static button.
- Check FHD normal state and position against early-1; P2 repeats source-derived geometry and normal/hover/pressed state-strip rules.

**UNKNOWN / proposed measurement:** UNKNOWN C4t Game.IsOption return and final localized gather item. Record these and the selected DDS; A5 does not certify all Vassal Overview interactions.


<a id="g13"></a>

## G13. Action-row order, width and upper-right decoration

**M2 · phases R1, R1-prime · dependency: G10, G11, G12.**

**Observed:** Native has eleven normal action cells in that left-to-right label order. C4t has eight, with Diplomacy Overview misplaced at the left instead of third. Missing cells and ordering make the native row extend135 logical units farther left before viewport-size adjustment.

**Completion / cause:** 30/133/142 complete;16 fails in C4t but completes in C5f. Extra-entry addins complete. There is no evidence that a missing CameraView or YnAEMP panel owns these icons. KNOWN missing three entries and wrong order. UNKNOWN whether sort semantics, table enumeration or refresh timing produces the order defect. Textless buttons must retain tooltip sort keys.

**Source owners:** `dc_lua`, `dc_xml`, `np_lua`, `np_xml`. Controls: `DiploCorner/Stack`, `Container`, `DiploCornerStack`, `DiploCornerButton`, `CornerAnchor`, `CornerAnchor_Espionage`.

**Call chain:**

- dc_lua: RefreshAdditionalInformationEntries (25), SortAdditionalInformationDropdownEntries (83)
- np_lua: additional-information gather, texture lookup and SortChildren (1784..1835)

**Providers:** `LuaEvents.AdditionalInformationDropdownGatherEntries`; `LuaEvents.AdditionalInformationDropdownSortEntries`; `Locale.Compare`; `Control.SortChildren`; `Control.GetToolTipString`; `Control.SetText`; `Control.SetTexture`.

**Data/art:** DC45_Corporations, DC45_Demographics, DC45_DiplomacyOverview, DC45_EventsOverview, DC45_InfoAddict, DC45_MilitaryOverview, DC45_NotificationLog, SquadsIcon, DC45_VassalOverview, DC45_VictoryProgress, DC45_WorldCongress (.dds); TopRight020.dds / conditional TopRight020_Esp.dds; Button state strip, C4q left-growing stack and sorting rules.

**Localization:** resolved labels Corporations; Demographics; Diplomacy Overview; Events Overview; Info Addict; Military Overview; Notification Log; Squads for VP; Vassal Overview; Victory Progress; World Congress

**Geometry, UI units:**

- Row shared parent Stack R,T offset(0,30), child Container10x1 offset(0,-1), DiploCornerStack growthLeft padding 0. Eleven cells total495 logical units: FHD x1419..1914, y29..74; P2 logical x1422..1917.
- Source sorts child ToolTipString descending while growthLeft reverses displayed order. Resolve labels before sorting; do not sort DDS names or manifest IDs.
- CornerAnchor512x128 anchored R,T and transparent source containers/decorations are separate members; include actual art extents, not an opaque512x128 block.

**Acceptance:**

- Final gathered child count 11 for the A5 state, exact source tooltip ordering,45 px cells, matching trim and no duplicate refresh entries. No static hand-maintained eleven-icon toolbar.
- At FHD compare early-1 normal-state silhouette and sequence; at P2 compare derived geometry at W1917. Preserve actual source option gates if later native evidence changes count.

**UNKNOWN / proposed measurement:** UNKNOWN source-matching C4t comparator result and refresh sequencing. Log sort input/output with stable child identities and resolved labels; C4q existing tie/hidden-child contracts remain binding.


<a id="g14"></a>

## G14. Native glyph pages, top-panel spacing and common HUD typography

**M2 · phases R1, R1-prime, R2 · dependency: G09, G13.**

**Observed:** The main top-panel numbers agree exactly between A5 and C4t: science+16 (small7), culture+12 (36), faith+16 (30), gold+14 /62, happiness96% (27/14), golden-age290, supply3/13, badge187, tourism+0, resources2/0/2, trade0/1, T128/800 BC. Glyph size, spacing, shadows and inline icon placement differ. Stored culture481/faith725 are not native visible assertions.

**Completion / cause:** TopPanel (103) completes at initial T128 in both baselines; C5f later ai_progress callback refuses Player.IsObserver. Equal numeric strings do not prove the font renderer or every lifecycle callback. KNOWN typography/spacing difference; precise attribution among glyph page selection, scale/DPI path, rich-text metrics and stack placement is UNKNOWN. Preserve correct values rather than adjusting providers to visually align labels.

**Source owners:** `top_lua`, `top_xml`, `up_xml`, `np_xml`, `action_xml`, `discussion_xml`, `styles`. Controls: `TopPanelInfoStack`, `TopPanelDiploStack`, `SciencePerTurn`, `CultureString`, `FaithString`, `GoldPerTurn`, `HappinessString`, `GoldenAgeString`, `UnitSupplyString`, `CurrentDate`, `CurrentTurn`, `all visible Label/TextButton rich-text children`.

**Call chain:**

- top_lua: UpdateTopPanelNow (413), UpdateTopPanel (3105), SetActivePlayer (3124), OnAIPlayerChanged (3180)
- source label SetText calls plus C2 glyph/inline-icon layout

**Providers:** `Locale.ConvertTextKey`; `Game.GetGameTurn`; `Game.GetTurnString`; `Player science/culture/faith/gold/happiness/resource/supply getters used by UpdateTopPanelNow`; `Player.IsObserver during ai_progress`.

**Data/art:** TwCenMT14/16/18/20/22/24 .ggxml metrics and native glyph pages, stroke/shadow variants; FontIcons, FontIconsExpansion2 and DLC07 icon tables; existing m2-hud-assets/formats identities; CL6 localization and HUD provider values; CL8/CL10 per-phase read permission; C2 font/layout and C4q stack contracts.

**Localization:** native en_US keys used by TopPanel and Game.GetTurnString; same rich-text token parsing and small-number fonts

**Geometry, UI units:**

- TopPanelInfoStack L,T offset(4,6), growthRight padding 0; TopPanelDiploStack R,T offset(0,6), growthLeft padding 10. Each source child width uses actual glyph/icon metrics and its own offsets, including6 px-wide separator boxes and 30 px top treatment.
- FHD is scale 1 with the game own1x glyph pages. P2 is logical 1917x1060, scale 2/DPI144; choose pages/metrics via the existing native font contract. Do not scale a FHD PNG or substitute a system typeface.
- For all source-owned text, include glyph interiors, outline/shadow extents and declared edge rim in the region union; global line-box changes must also preserve G02/G09/G13 geometry.

**Acceptance:**

- Retain every above visible number, sign, percent, color token and localized turn/date. Match exact source geometry and glyph selection before comparing RGB.
- Use m2-hud-contract tolerances unchanged: interiors 2/255, predeclared one-physical-pixel glyph-edge rim 16/255 and per-label RMSE<=4/255; no blur, translation search, resampling or substituted font.
- A5 supports FHD morphology/string diagnosis, not a native P2 PASS. Later P2 needs independently captured native glyph/layout evidence and composite gate closure.

**UNKNOWN / proposed measurement:** UNKNOWN actual native glyph page bindings, label bounds and subpixel positions. Proposal: authorized font/control readback at scale 1 and later P2; implementer can first emit its chosen page hash, glyph IDs/advances and label layout receipts.


<a id="g15"></a>

## G15. Live clock: preserve existing behavior and synchronize comparison state

**M2 · phases R1, R1-prime · dependency: G14.**

**Observed:** Native shows a wall clock. C4t already had CurrentTime and its recorded frames changed14:31 to 14:32 (191 changed pixels). Therefore live clock is NOT an absent feature. Different capture wall times prevent identical clock pixels.

**Completion / cause:** Context103 completes initially; C4t repeated-frame evidence establishes an update across a minute. No new runtime claim is made by C4u. KNOWN state synchronization/acceptance gap, not missing clock implementation. UNKNOWN phase-aligned native/client clock inputs and formatting environment.

**Source owners:** `top_lua`, `top_xml`. Controls: `TopPanelDiploStack/CurrentTime`, `ClockOptionsPanel`.

**Call chain:**

- top_lua: UpdateOptions (3109), per-update os_date / CurrentTime.SetText (3152..3156), clock-format handlers (3218 onward)

**Providers:** `os.date`; `Modding.OpenUserData / Clock option`; `Context.SetUpdate`; `Control.SetText`.

**Data/art:** TwCenMT16 inherited font; local wall-clock/time-zone and EUI Clock format state.

**Localization:** clock format selected by EUI source options, not game-turn text

**Geometry, UI units:**

- CurrentTime is a TextButton in TopPanelDiploStack R,T offset(0,6), growthLeft padding 10; inherits TwCenMT16. Its width is measured from the actual formatted time, so it changes stack positions of adjacent children.
- Do not assign a fixed width from the 14:31 sample or mask its rectangle. Include stroke/shadow and real measured advance under G14.

**Acceptance:**

- Keep clock enabled and updating using source format. Record clock value, format, time zone and frame UTC in both comparison profiles.
- Compare matching declared clock state only through an approved measurement procedure; otherwise report clock region NOT SYNCHRONIZED and overall RGB parity unresolved. No freezing native time or deleting clock pixels.
- Later P2 must demonstrate repeated frames around a permitted natural clock transition, with source layout still valid.

**UNKNOWN / proposed measurement:** UNKNOWN exact cross-process time alignment at A5 capture. Future authorized capture can record wall-clock format/state alongside timestamps; C4u does not change system time, game settings or clock options.


<a id="g16"></a>

## G16. InfoAddict companion button on the France discussion screen

**M2 · phases R2 · dependency: G02, G10.**

**Observed:** Native R2 has a Check InfoAddict button at the lower right near the discussion controls. C4t is R1-only and cannot demonstrate the companion; it must survive dynamic parent/leader lifecycle when R2 is implemented. Native R2 minor-row quest marks cross the right portion of this button. Preserve source parent/z-order; do not silently redesign that native overlap. A5 does not certify which overlapping control wins hit testing.

**Completion / cause:** InfoAddictInit (151) completes; Hooks (182) is a child outside125. C5f leader barrier prevents treating addin completion as proof of R2 companion placement. UNKNOWN whether MoveIAButtons finds a live DiscussionDialog parent at LoadScreenClose and whether the child remains visible through popup changes. Reuse source ownership instead of creating a second ad-hoc leader button.

**Source owners:** `ia_init`, `ia_lua`, `ia_xml`, `ia_text`, `styles`. Controls: `IAB_DiscussionDialog`.

**Call chain:**

- ia_lua: MoveIAButtons (47), Events.LoadScreenClose registration, OnInfoAddict (35)

**Providers:** `Events.LoadScreenClose`; `Context.LookUpControl`; `Control.ChangeParent`; `Context.SetHide`.

**Data/art:** InfoAddictHooks companion context; FrameButton200 from Assets/UI/Styles.xml:1149, size 200x32; TwCenMT14; C4-HANDLES-05 parent/lifetime rules.

**Localization:** TXT_KEY_INFOADDICT_CHECK_INFOADDICT

**Geometry, UI units:**

- IAB_DiscussionDialog Style FrameButton200, R,B offset(40,40), font 14 => [W-240,H-72,200,32]. FHD=[1674,979,200,32]; P2 logical=[1677,988,200,32]. TextOffset from style(0,-2).

**Acceptance:**

- At R2 one correctly localized companion button occupies the source-derived bounds, with original InfoAddict popup callback; it does not overlap the speech panel or steal Back completion.
- Reparenting preserves identity, callbacks and clipping through entering/leaving leader mode. FHD proves normal-state appearance; later P2 checks geometry and a separately authorized popup-only interaction.
- Record native-style overlap with the minor ribbon as a separate hit-testing UNKNOWN; the speech-panel non-overlap requirement does not authorize moving this button away from its source anchor.

**UNKNOWN / proposed measurement:** UNKNOWN native callback result/hover and C5f parent-resolution timing. Inspect implementer-owned LoadScreenClose delivery, lookup result and parent tree; no automatic game input is authorized.


<a id="g17"></a>

## G17. Minimap texture content

**stage-3 · phases R1, R1-prime · dependency: none.**

**Observed:** Native contains an actual map texture in the lower-right frame. C4t has the frame and controls but black content. This is stage 3 C6 content, not a missing static HUD atlas.

**Completion / cause:** MiniMapPanel (14) completes in both snapshots. Completion does not establish a valid runtime texture broadcast or renderable handle. KNOWN absent dynamic content; UNKNOWN whether the immediate client boundary is missing broadcast, invalid handle, upload, resize or sampler. Requires C6 data/render pipeline.

**Source owners:** `minimap_lua`, `minimap_xml`. Controls: `MiniMapGrid`, `MiniMapGrid/Box/Minimap`.

**Call chain:**

- minimap_lua: OnMinimapInfo (87), OnMinimapClick (96), OnStrategicView (103), OnStrategicViewStateChanged (110), UpdateOptionsPanel (302)

**Providers:** `Events.MinimapTextureBroadcastEvent`; `UI.RequestMinimapBroadcast`; `Control.SetTextureHandle`; `Control.SetSizeVal`; `Events.MinimapClickedEvent`; `UI.SetYieldVisibleMode`; `UI.SetResourceVisibleMode`.

**Data/art:** Runtime-generated minimap texture handle, width/height, map/fog/reveal/territory state; C6 strategic raster/texture delivery. No static DDS is the minimap content.; Existing frame/button DDS remain M2 HUD, not a reason to omit their RGB comparison.

**Localization:** source map-options, strategic-view, resource/yield tooltip keys

**Geometry, UI units:**

- MiniMapGrid R,B size 355x276 offset(-8,-39) => [W-347,H-237,355,276]. Child Box L,T offset(18,43),320x190; Minimap centered320x190 => [W-329,H-194,320,190] before runtime broadcast resize.
- FHD default content=[1585,857,320,190]; P2 logical=[1588,866,320,190]. OnMinimapInfo may replace dimensions, so use event dimensions and center anchoring before sealing. Outer grid adornments and separate45 px buttons stay in HUD membership.

**Acceptance:**

- C6 delivers a live texture with source event dimensions, correct reveal/territory/water/land content and orientation. Match A5 visible map structure under the same map/phase/camera; black texture does not pass.
- At P2 render from map data at declared profile, not from a screenshot or copied native minimap. HUD frame acceptance is separate from stage 3 texture-content acceptance.

**UNKNOWN / proposed measurement:** UNKNOWN native handle, dynamic dimensions and minimap projection/color/fog state from A5. Future authorized minimap event/state trace plus C6 evidence must establish these. Never promote a screenshot crop to a shipped texture.


<a id="g18"></a>

## G18. World-attached 2D labels, unit/city flags, resources and yields

**stage-3 · phases R1, R1-prime · dependency: G17.**

**Observed:** Native world contains visible city labels/banners and unit/resource/yield treatments where source state admits them. C4t has no world-attached surface behind the HUD. These differences cannot be repaired by painting screen-fixed substitutes.

**Completion / cause:** CityBannerManager (7) chunk completes but callback fails on GridToWorld/MEASURE-C6H-HEIGHT in both snapshots. CameraView (139) is one of two non-completing selected addins for the same height reason. Other listed manager contexts complete, which does not certify projected pixels. YnAEMP149 separately fails Modding.GetInstalledMods via YnaemDefines; no direct A5 HUD icon belongs to it. KNOWN composed-height blocker for city banners/camera. UNKNOWN full loaded scene membership and downstream projection/render readiness for otherwise completed managers.

**Source owners:** `yield_lua`, `yield_xml`, `resources_lua`, `resources_xml`, `anchors_lua`, `anchors_xml`, `flags_lua`, `flags_xml`, `banner_lua`, `banner_xml`, `world_lua`, `world_xml`. Controls: `YieldIconManager instances`, `ResourceIcon/Anchor/ResourceIcon`, `GenericWorldAnchor instances`, `UnitFlagManager flag instances`, `CityBannerManager city instances`, `WorldView`.

**Call chain:**

- banner_lua: RefreshCityBannersNow (969), GridToWorld call (998), RefreshCityBannerAtPlot (1548)
- flags_lua: CreateNewFlag (598), UpdatePlotFlags (257), UpdateFlagType (515), UpdateFlagHealth (564)
- resources_lua: BuildResource (46), OnResourceAdded (72)
- anchors_lua: OnGenericWorldAnchor (20)
- yield_lua: event-created yield instances

**Providers:** `GridToWorld`; `WorldAnchor.SetWorldPosition`; `UI.GetUnitFlagIcon`; `Map.GetPlot`; `Player.Cities / Units`; `Events.SerialEventCityCreated`; `Events.SerialEventUnitCreated`; `Events.RequestYieldDisplay`; `plot visibility/reveal/yield/resource providers`; `camera/world-to-screen projection`.

**Data/art:** C6h composed height / C6i camera projection; city and unit state; fog visibility; civilization/flag/health/garrison/production and resource/yield icon atlases; existing m2 world-owned exclusions; XML literal art includes UnitFlagBase.dds, UnitFlagShine.dds, UnitFlagMask.dds, UnitFlagAtlasWhite.dds, CityBannerButtonBase.dds, CityBannerBackground.dds and its side/highlight pieces, GarrisonFrame.dds/GarrisonFrameOther.dds, Resources512.dds, NaturalWonders256.dds, Promotions512.dds; source runtime atlases remain data-dependent..

**Localization:** city names, source banner status text and unit/resource descriptions; native world labels must use same font rules as HUD

**Geometry, UI units:**

- These are world-owned controls: instance anchors use map/grid coordinates -> composed world height -> camera projection -> screen. Their XML child offsets/sizes remain logical UI units after that anchor; no screen-pixel bounding box can replace the projection.
- Read relevant XML instance templates and C6h/C6i contracts; preserve fog/occlusion, garrison attachments and clipping. A5 contains no typed camera/projection or per-instance anchor receipt, so exact screen rectangles are UNKNOWN, NOT READY for sealing.
- ResourceIcon/Anchor/ResourceIcon: centered64x64, Resources512.dds. Yield AnchorInstance/Anchor has Scaling=True, DepthAdjust=-25; ImageInstance/Image starts128x128 with Linear sampler and is subsequently laid out by source yield code.
- UnitFlag/Anchor/Container64x64 centered on projected anchor; Button40x40; FlagShadow/FlagBase/FlagHighlight64x64; UnitIcon32x32 center offset(1,-1) relative to UnitIconShadow. HealthBar2x32 offset(52,16) is source-hidden until state admits it.
- TeamCityBanner/Anchor/CityBannerButton160x48 centered; source banner base140x64, background111x32, side caps32x32, GarrisonFrame64x64 offset(-42,-40). OtherCityBanner button160x52 offset(0,-8), GarrisonFrame offset(-42,-37). Dynamic NameStack and visibility still require source state.
- GenericWorldAnchor NaturalWonder/Icon64x64 centered offset(0,40); SettlerReccomendation/Icon64x64; WorkerReccomendation/Icon45x45. Names retain the original Reccomendation spelling. These templates are not assertions that A5 enables every recommendation.

**Acceptance:**

- C6 supplies the same loaded map/camera and projected anchors. Match observed labels/icons only after typed entity IDs, visibility and heights are qualified; do not force every source template visible.
- At FHD compare source-instance identity, source sizes and projected location; later P2 recomputes projection from its viewport and scales UI attachments, with no translation search.
- Keep these world-owned pixels outside M2 HUD regions by existing ownership rules, not by post-hoc error masking; still report stage 3 gap coverage.

**UNKNOWN / proposed measurement:** UNKNOWN exact native entity list/camera/height and whether each resource/yield mode is enabled. Proposed future authorized scene/control snapshot. C4g private UI notes are unavailable at the supplied archive path; existing public native-surface and C6 contracts are the bounded source, not fresh binary measurements.


<a id="g19"></a>

## G19. World hover tooltip and picking state

**stage-3 · phases R1-prime · dependency: G18.**

**Observed:** Early-2 and early-3 show a Coast tooltip with food yield2. OS pointer was recorded outside the client; this does not establish that the engine internal hover/picking state is empty. C4t has no corresponding world tooltip in the supplied frame.

**Completion / cause:** PlotHelpManager (3) and PlotHelpText (12) are not remaining contexts. Installed PlotHelpText.xml is only an XML declaration (no element), intentionally empty as data; the actual EUI HexDetails template is in PlotHelpManager.xml. Do not build a guessed duplicate tooltip from the empty file. UNKNOWN native retained hover hex and timer. The absent client world/picking prevents comparison, but it is not proof that tooltip layout alone is defective.

**Source owners:** `plot_lua`, `plot_xml`, `plot_empty_xml`, `world_lua`, `world_xml`. Controls: `HexDetails`, `HexDetails/Grid`, `HexDetails/Grid/Text`.

**Call chain:**

- plot_lua: ShowPlotTips (138), ResetTimer (1151), ResetAll (1163), UpdateOptions (1175), update handler (1195..1225)

**Providers:** `UI.GetMouseOverHex`; `UIManager.GetMouseDelta`; `Map.GetPlot`; `Events.WorldMouseOver`; `Events.CameraViewChanged`; `OptionsManager.GetTooltip1Seconds`; `OptionsManager.GetTooltip2Seconds`; `plot terrain/yield/reveal getters`.

**Data/art:** World picking and retained mouse-over hex; GridBlack8; source tooltip font/rich-text icons; same map/fog state; C4 input and C6 camera projection.

**Localization:** Coast terrain description and food yield icon/text through source plot help formatting

**Geometry, UI units:**

- HexDetails/Grid L,T offset(30,5), initial60x12, padding(8,8), GridBlack8; Text centered, wrap 500. Tooltip extent is recalculated from formatted text and glyph metrics; position follows the source tooltip/picking host, not the OS pointer record alone.
- Absolute rectangle is UNKNOWN until internal hover anchor, host placement/clamp and timer are recorded. Keep the source offset/padding/wrap contract, no pixel-derived fixed tooltip placement.

**Acceptance:**

- For the same internal hex/timer, produce the source Coast/yield2 content and native style; for genuinely empty hover state, hide it according to source.
- A5 cannot certify hover absence or interaction. Later FHD/P2 captures must record internal hex/timer plus cursor path and derive the tooltip rectangle before comparing.

**UNKNOWN / proposed measurement:** UNKNOWN tooltip source instance at runtime, retained pick, delay and clamp. Future authorized pointer/hover trace is required; do not move A6 pointer or run a new game session during this task.


<a id="g20"></a>

## G20. 3D world behind the HUD

**stage-4 · phases R1, R1-prime · dependency: G17, G18.**

**Observed:** Native R1 shows terrain, sea, fog, cities and units; C4t normal world is black. This dominates whole-frame difference but belongs to stage 4, not to a replacement static HUD background.

**Completion / cause:** InGame (0) / WorldView (8) completion only establishes UI execution. The125 denominator contains no proof of 3D renderer parity. CameraView (139) and banner7 height failures are connected dependencies, not the whole 3D implementation. KNOWN absent 3D world. A5 does not identify one Lua function that can be implemented to render it; treating WorldView completion as scene completion is a category error.

**Source owners:** `world_lua`, `world_xml`. Controls: `WorldView (input/presentation owner; not a 3D terrain mesh control)`, `world scene behind HUD`.

**Call chain:**

- world_lua: OnMouseMoveHex / UpdatePathFromSelectedUnitToMouse / InputHandler (source input routing only)

**Providers:** `scene/map/camera/fog and terrain rendering providers in S-track`; `UI.GetMouseOverHex and world interaction routing`; `C6h height / C6i camera boundaries`.

**Data/art:** S-track terrain/water/vegetation/cities/unit models, materials, lighting, animation and fog; no Lua XML control draws those meshes; Independent native world-only plate or authorized HUD layer remains required for translucent M2 RGB acceptance.

**Localization:** No independent visible string in this item; retain source icon/state selection.

**Geometry, UI units:**

- World scene occupies the client viewport [0,0,W,H] before UI compositing. 3D geometry is world-space and projected by camera; it is not authored in UI units beyond that viewport envelope.
- Exact camera and dynamic effects at R1 are UNKNOWN. Do not derive terrain meshes, projection or hidden pixels by tracing the screenshot.

**Acceptance:**

- Stage4/S-track implements scene rendering from owned installed data and qualified scene contracts. Compare identified landmarks/camera/state under a later dedicated visual criterion, including animated regions.
- For M2, keep the world-only-plate/HUD-layer composite gate open until separately authorized evidence exists. A black or screenshot background cannot establish native HUD RGB parity. P2 scene acceptance is NOT RUN.

**UNKNOWN / proposed measurement:** UNKNOWN native scene camera, effects/animation and compositor state. Future owner-authorized S-track measurement; C4u reads no executable/DLL/model binary and supplies no redistributed pixels.


<a id="g21"></a>

## G21. Animated France leader scene behind the discussion

**stage-4 · phases R2 · dependency: G02.**

**Observed:** Native R2 has animated Napoleon and the surrounding scene. Consecutive R2 full images change in1,134,870 pixels on load1 and 1,410,481 on load2 out of 2,011,614, independently recomputed. C4t has no R2 scene; these differences cannot establish HUD instability by themselves.

**Completion / cause:** Leader scene is outside125. C5f first-decision provider barrier blocks overlay acceptance; no C4t/C5f receipt certifies a native-equivalent 3D leader renderer. KNOWN missing scene capability relative to the native reference. UNKNOWN animation/camera and exact scene implementation boundary; root background image fallback is not a valid replacement.

**Source owners:** `root_lua`, `root_xml`, `discussion_lua`, `discussion_xml`. Controls: `LeaderHeadRoot presentation envelope`, `DiscussionDialog overlay`, `native leader scene (not an XML image substitute)`.

**Call chain:**

- root_lua: OnLeaderheadShow (727), OnLeaderheadPopupClosed (710), animate-in/out handlers (629 onward)
- discussion_lua: LeaderMessageHandler (37) supplies overlay state

**Providers:** `leader scene lifecycle / native rendering surface; Events.AILeaderMessage`; `UI.SetLeaderHeadRootUp`; `Events.LeavingLeaderViewMode`.

**Data/art:** S-track Napoleon model/material/scene/animation and camera; leader identity from pending state; source root background fallback is not a French 3D scene.

**Localization:** No independent visible string in this item; retain source icon/state selection.

**Geometry, UI units:**

- Scene fills [0,0,W,H] under the leader overlays. Discussion and reparented civ/InfoAddict controls retain their own logical geometry from G02/G03/G16.
- Animated actor bounds are not fixed UI rectangles. Capture a phase/state-qualified scene or independent overlay layer before an RGB criterion is meaningful.

**Acceptance:**

- Stage4 renders the correct leader identity and scene from installed data under a dedicated scene/animation contract. Keep2D discussion acceptance and legal Back dispatch distinct from 3D parity.
- Do not compare whole R2 frames as stable HUD samples or paste Napoleon pixels into a client texture. FHD documents scene presence; later P2 and animation matching remain NOT RUN.

**UNKNOWN / proposed measurement:** UNKNOWN native animation phase, rendered frame boundary, scene asset bindings and compositing plate. Future authorized S-track/overlay capture only; no new Astra run is authorized here.


## Source aliases and provenance

These are exact DATA source identities read through the analyst loader. Installed files were read-only. All overlapping source hashes match the C4a manifest. Source snippets are not copied into the deliverable; function/control names and declarations are analytical descriptions. Full SHA-256 values are in JSON.

| Alias | Source file | SHA-256 prefix |
|---|---|---|
| `np_lua` | `mods/(3a) VP - EUI Compatibility Files/LUA/NotificationPanel.lua` | `96f78abc85db9acd` |
| `np_xml` | `mods/(3a) VP - EUI Compatibility Files/LUA/NotificationPanel.xml` | `47e3eab4e7cbf79b` |
| `up_lua` | `mods/(3a) VP - EUI Compatibility Files/LUA/UnitPanel.lua` | `fbf8cab08e0a30c3` |
| `up_xml` | `mods/(3a) VP - EUI Compatibility Files/LUA/UnitPanel.xml` | `dec92e375dbbdbac` |
| `dc_lua` | `mods/(3a) VP - EUI Compatibility Files/LUA/DiploCorner.lua` | `4ad27e0410188305` |
| `dc_xml` | `mods/(3a) VP - EUI Compatibility Files/LUA/DiploCorner.xml` | `3da2a2e96a32ace6` |
| `eui` | `mods/(3a) VP - EUI Compatibility Files/LUA/EUI_core_library.lua` | `a 266b75bc6413a21` |
| `cs_helper` | `mods/(3a) VP - EUI Compatibility Files/LUA/CityStateStatusHelper.lua` | `72d8ce60f5ebf28b` |
| `top_lua` | `mods/(3a) VP - EUI Compatibility Files/ImprovedTopPanel/TopPanel.lua` | `1161b88fe32a3297` |
| `top_xml` | `mods/(3a) VP - EUI Compatibility Files/ImprovedTopPanel/TopPanel.xml` | `adcbbfe06c5788dd` |
| `action_lua` | `mods/(1) Community Patch/Core Files/Overrides/ActionInfoPanel.lua` | `f60c3de875f598ef` |
| `action_xml` | `game/Assets/DLC/Expansion2/UI/InGame/WorldView/ActionInfoPanel.xml` | `cbe379ec9de17676` |
| `turn_lua` | `game/Assets/UI/InGame/TurnProcessing.lua` | `0d6f1b277a53c570` |
| `turn_xml` | `game/Assets/UI/InGame/TurnProcessing.xml` | `27bef504263457d0` |
| `root_lua` | `mods/(3a) VP - EUI Compatibility Files/LUA/LeaderHeadRoot.lua` | `902088900558ce0a` |
| `root_xml` | `mods/(3a) VP - EUI Compatibility Files/LUA/LeaderHeadRoot.xml` | `00ce61099740820e` |
| `discussion_lua` | `mods/(2) Vox Populi/Core Files/Overrides/DiscussionDialog.lua` | `56179766d60d0bad` |
| `discussion_xml` | `mods/(2) Vox Populi/Core Files/Overrides/DiscussionDialog.xml` | `a 66418bb961700cf` |
| `ia_init` | `mods/InfoAddict (v 22)/Lua/InfoAddictInit.lua` | `1d59f0e2578aa6b3` |
| `ia_lua` | `mods/InfoAddict (v 22)/Lua/InfoAddictHooks.lua` | `58bd4b7be512e2ac` |
| `ia_xml` | `mods/InfoAddict (v 22)/XML/InfoAddictHooks.xml` | `826e20e80d9068fa` |
| `ia_text` | `mods/InfoAddict (v 22)/XML/InfoAddictText_EN.xml` | `f3bd6657e6ddf261` |
| `squads_lua` | `mods/(4a) Squads for VP/UI/Squads.lua` | `8f7727e55b3da57e` |
| `squads_xml` | `mods/(4a) Squads for VP/UI/Squads.xml` | `5667a4c8427b3a1b` |
| `squads_text` | `mods/(4a) Squads for VP/XML/Squads_EN_US.xml` | `654c4655641953aa` |
| `vassal_lua` | `mods/(2) Vox Populi/Core Files/New UI/VassalageOverview.lua` | `57705180d12928b1` |
| `vassal_xml` | `mods/(2) Vox Populi/Core Files/New UI/VassalageOverview.xml` | `b72f85bf18207848` |
| `vp_text` | `mods/(2) Vox Populi/Database Changes/Text/en_US/UI/NewUIText.xml` | `784d97ffc90e990a` |
| `eui_text` | `mods/(3a) VP - EUI Compatibility Files/EUI/EUI_text_en_us.xml` | `263f48c4ef80614e` |
| `minimap_lua` | `mods/(1) Community Patch/Core Files/Overrides/MiniMapPanel.lua` | `09707d3cb34e041e` |
| `minimap_xml` | `mods/(1) Community Patch/Core Files/Overrides/MiniMapPanel.xml` | `c1a79235ac5fd80e` |
| `plot_lua` | `mods/(3a) VP - EUI Compatibility Files/LUA/PlotHelpManager.lua` | `e2448609bd53b664` |
| `plot_xml` | `game/Assets/DLC/UI_bc1/PlotHelp/PlotHelpManager.xml` | `03e6a364005c2adf` |
| `plot_empty_xml` | `game/Assets/DLC/UI_bc1/PlotHelp/PlotHelpText.xml` | `86e0a4d4f900f574` |
| `banner_lua` | `mods/(3a) VP - EUI Compatibility Files/LUA/CityBannerManager.lua` | `27f983386914e27f` |
| `banner_xml` | `mods/(3a) VP - EUI Compatibility Files/LUA/CityBannerManager.xml` | `b35e3ae28ea9d77e` |
| `flags_lua` | `mods/(3a) VP - EUI Compatibility Files/LUA/UnitFlagManager.lua` | `49020c65243c0998` |
| `flags_xml` | `mods/(3a) VP - EUI Compatibility Files/LUA/UnitFlagManager.xml` | `34fff37c24ee3602` |
| `yield_lua` | `mods/(1) Community Patch/Core Files/Overrides/YieldIconManager.lua` | `68c9b086e7c5ec63` |
| `yield_xml` | `mods/(1) Community Patch/Core Files/Overrides/YieldIconManager.xml` | `03ee91889f3c3015` |
| `resources_lua` | `game/Assets/UI/InGame/ResourceIconManager.lua` | `9ff43e2530233d42` |
| `resources_xml` | `game/Assets/UI/InGame/ResourceIconManager.xml` | `dad7e077624b8de6` |
| `anchors_lua` | `game/Assets/DLC/Expansion2/UI/InGame/GenericWorldAnchor.lua` | `475c5c52e727795e` |
| `anchors_xml` | `game/Assets/UI/InGame/GenericWorldAnchor.xml` | `918a42d6197f158d` |
| `world_lua` | `mods/(2) Vox Populi/Core Files/Overrides/WorldView.lua` | `50f79d0f54445499` |
| `world_xml` | `mods/(1) Community Patch/Core Files/Overrides/WorldView.xml` | `f0effee99c7a2119` |
| `styles` | `game/Assets/UI/Styles.xml` | `99294277279db246` |
| `leader_title` | `game/Assets/Gameplay/Lua/GameplayUtilities.lua` | `5e817d6da6b5ebac` |
| `mood_helper` | `mods/(1) Community Patch/Core Files/Overrides/Includes/InfoTooltipInclude.lua` | `f06b1d81e1f0bb5e` |

Asset samples in JSON carry the pre-existing DATA catalog identity and format. MarcPips116x16 and UnitActions/UnitPortraits packed dimensions describe storage, not the logical atlas extent. C4u did not inspect DDS or other binary assets. `VPBuildingAtlas2_064.dds` binding is observed in C4t; its physical payload identity is UNKNOWN in the supplied catalog.

The private C4g analyst archive requested at `E:\civ5-moved\civ5-c4g\host\work\analysis\ui` is absent. Tracked C4g contract/native-surface exports were used for bounded provider names and rule IDs. No fresh reverse engineering is implied. CL6/CL8/CL10 evidence remains limited to its recorded phases/providers; a function name in this document does not assert that the provider is currently qualified.

## What this does not count as a new bug

- Three extra major differences in presentation are phase, viewport and capture method: R2 hides/reparents HUD by source; FHD1914x1051 is not P2 logical 1917x1060; side-by-side resized references are illustrations only.
- Top-panel numerical equality is a positive observed result, not whole-HUD PASS. C4t live clock is already present. Minimap frame is already present; content is stage 3.
- Native IGE is disabled and client IGE (152) excluded. No missing IGE icon issue. Hidden tutorial/MP/touch/replay contexts remain ledger obligations, not invented visible A5 panels.
- R2 small rows are associated with MinorStack by source/geometry; exact notification/control attribution remains UNKNOWN. Neither source completion nor a small icon count certifies notification payloads.
- R0 loading, phase timing and first-present uncertainty are covered in c4u-reference-phases.md; this file compares R1/R1-prime/R2 surfaces only.
- No modifications to source code, host tools, installed data or captures. All binary asset metadata comes from existing DATA catalogs; own installed-file loader read Lua/XML text only.

No native run, Computer Use, binary inspection, installed-file mutation, download, engine/client launch or pixel redistribution occurred. The only new runtime-like work here is parsing/hashing read-only text and images and evaluating source-derived diagnostic rectangles in analyst scratch.
