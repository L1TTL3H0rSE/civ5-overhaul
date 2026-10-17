# C5i open questions (IMPLEMENTER 14a, CL13 bundle)

Bundle: `E:\civ5-bundles\cl13` (civ5core64 e80edbea…, CvGameCore_Expansion2 5acc5e02…,
r1_lua 6811db72…, civ5host64 2ccc4575…). CL14 had not appeared when this file was written.

## Q1. Refuse inside the response (engine boundary, unchanged from C5h Q9)

Re-measured on builds 01–03. The original Back (VP DiscussionDialog.lua:783) commits
`1 2 128 diplomacy 0 -1 diplomacy_choice 9 0 -`; DiscussionDialog 783/801, LeaderHeadRoot 485 and
the NotificationPanel ribbon refresh complete. The continuation stops on the Venice (16,4) offer.
The original Refuse (TradeLogic.lua:517) enters `pending_response` with
`1 3 128 diplomacy 0 -1 diplomacy_choice 16 0 -`; DiploTrade.lua:34 show(true) and Tutorial complete,
then LeaderHeadRoot.lua:485 → `LuaEvents.EUILeaderHeadRoot` → NotificationPanel.lua:1526 is refused
with "a staged ClearItems refuses reads of the uncleared scratch deal". No command is submitted.
The T128-leader-2 frame hash (f0ac048c…) equals C5h build-06. Admitting the staged-cleared view is
engine work (CL14). R129, the five actions and H130 are NOT RUN.

## Q1b. CL14: both answers, then the R129 mandatory choice (next boundary)

CL14 (`E:\civ5-bundles\cl14`, civ5core64 7bc2ce11…, civ5host64 09310030…, gamecore/r1_lua as CL13)
appeared at 23:57. On builds 07/08 the original Refuse commits `1 3 128 diplomacy 0 -1
diplomacy_choice 16 0 -` with every original callback complete (TradeLogic 517, DiploTrade 34, Tutorial,
LeaderHeadRoot 485, NotificationPanel): **2/2 decisions**. The UI then shows Venice's "Anything else?"
discussion panel while the continuation returns at T129 `human_active`, still pending (`m3_pending`),
with `decision_kind mandatory_choice`, `blocking_type 2` and legal `notification_activate 321..324`,
`unit_cycle`… The existing R129 stage assumes an idle human_active state; its UI refresh outside the
response is refused ("core calls cannot reenter an engine operation"). Next client work: answer the
production choice inside `pending_response` through the original notification → CityView → Library
(and decide whether the original Goodbye on the leftover leader panel belongs to the script). Actions
0/5, H130 NOT RUN.

## Q2. LuaEvents cross-context order (C2-EVENT-06)

`LuaEvents.X(...)` used to group listeners by context address (`std::map<Node*>`), so NotificationPanel's
AdditionalInformationDropdownGatherEntries listener read the shared table before the addins appended
their entries. C5i delivers in registration order across contexts. A5's 11-entry row is consistent with
this order (NotificationPanel registers last). Native order for LuaEvents with nested Add/Remove during
dispatch remains NOT VERIFIED.

## Q3. XML `ToolTip` attribute and GetToolTipString

A declared `ToolTip="TXT_KEY_…"` now initializes the control's tooltip string with its localized text,
so the source sort places the static DiploButton ("Diplomacy Overview") third, as in A5. C2-TOOLTIP-02
covers setters only. A key that needs format arguments (CityStateDiploPopup DenyInfluenceButton) keeps
its literal key and records `C5iToolTipLocalization: UNRESOLVED …` on the node instead of a diagnostic;
native behavior for an unformatted declared tooltip is NOT VERIFIED.

## Q4. Stack reflow on child text change (H06)

UnitPanel's city rows never call CalculateSize on the two inner stacks, yet A5 shows two separate rows.
C5i recalculates a parent Stack when a child Label's measured extent changes. Rows are now 20 units
apart (stack centers) with a 5-unit gap between label rows for Rome/Antium/Cumae (previously −10,
overlapping). The native trigger (dirty-on-child-change vs. a later layout pass) is NOT VERIFIED;
exact native control bounds remain a later measurement.

## Q5. OpenSaveData binding (C5h Q4, CL-C4G-DATABASE)

`Modding.OpenSaveData` binds a fresh working copy (`run/client-save-data.db`) of the core's
`Civ5SavedGameDatabase.db`, which the core writes from the loaded save beside its journal. Mods' SQL is
admitted on that copy only; the core's file and every other store stay read-only. InfoAddictHooks now
completes (Info Addict entry in the row and its "Check InfoAddict" button on the France and TradeLogic
screens, at A5's lower-right position), and all six `Events.ActivePlayerTurnEnd` listeners, including
Squads, complete in the AI frame. With Squads' store working, SquadNames.lua:120 replaces the original
QuickSave callback by a bare `UI.QuickSave()`, so the GameMenu stays up after Quick Save; the C7d driver
now continues from the open menu (`quick_menu_left_open`). Whether the original game also keeps it open
with this mod set is inferred from source, NOT VERIFIED. Writes do not flow back into a later core save (the core
re-embeds its own file), which is a known divergence from the original until an engine save-data
contract exists.

## Q6. Notifications at T128 (H04)

NotificationPanel registers NotificationAdded/Removed, calls `UI.RebroadcastNotifications` (line 1678,
returns), and the client issues one rebroadcast after lifecycle consumers; four native updates run.
The native callback cache is empty for player 0 and no `ui.AddNotification` rows arrive, so typed
membership at T128 is exactly empty, without duplicates or losses. Whether A5's lower-right items are
notifications stays UNKNOWN (no native typed list). The R129 production notification is the first
nonempty case and is behind Q1.

## Q7. Typography and clock (H08)

Not changed in C5i. CurrentTime shows the local wall clock (`HH:MM`, machine time zone RTZ) at frame
time; A5's 23:54 and ours are NOT SYNCHRONIZED. Glyph-page/advance receipts were not emitted.

## Q8. Visual differences from A5 (P2 previews vs A5 side-by-sides, qualitative)

Now equal in structure: the "Check InfoAddict" button (G16), 11 action-row cells in A5 order, the two-row city ribbon, ribbon portraits,
PLEASE WAIT, the France text and the TradeLogic screen. Still different: no world, minimap or leader
scene (stage 3/4), the clock, glyph metrics/stroke (H08), and A5 is scale-1 FHD.
