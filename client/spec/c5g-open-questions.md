# C5g measured integration boundaries

IMPLEMENTER under decision 14a, recovered and SHA-256 verified CL11 bundle.
Only supplied contracts, permitted source and own runtime evidence are used.

## Slice 1: first original callback

CL11 closes the C5f `GetOpinionTable` stop. The original DiscussionDialog next
fails at line 260 because `PopupPriority.LeaderDiscuss` is absent from the
client environment. C5e seals LeaderHead/LeaderDiscuss/LeaderTrade as 63/64/65;
the next client slice supplies those values. No partial screen was answered.
The baseline remains **0/2 decisions, 0/5 actions**.

M1 707/707, self-test, three exact P2 menu hashes and SV 915/22/131 are retained.
M2 is 119/125: Civilopedia (1) completes on CL11; GameMenu (104) refuses the
new task's private root because the inherited client is pinned to C7d's root.
C7d persistence acceptance on this baseline is NOT RUN. Isolation of the new
explicit C5g root must preserve all existing containment/publication guards.

## Reference and visual boundaries

A5's first M3 decision is the France dialog after the transient T128 HUD and
automatic AI remainder. The baseline failed-frame still shows the normal HUD,
without speech or Back. The right ribbon is present but has empty portraits
and colored rectangles. World/minimap are black; city production shows green
gears and cramped labels. A5's HUD and France side-by-sides were read in place
and visually inspected. No native P2 pixel parity or 3D leader is claimed.

The callback still contains `TXT_KEY_CIV_NETHERLANDS_SHORT_DESC`, whereas A5
shows “The Netherlands”. C5e requires preserving the native callback sentence;
no client-side substitution is introduced.

The recovered CL11 bundle has no `civ5host64.exe` at initial deployment.
Standalone R129/H130 parity is NOT RUN unless that exact bundle is supplied.
Full original-UI repeatability, remaining controls and live input refusals
remain NOT RUN until reached and separately recorded.

## Slice 2: complete event delivery is still blocked on CL11

Build `35b5cbb2bc254a9cdcb9066dfe554391ef9dacd79d056e1a26702c7933c3961a`
supplies the sealed 63/64/65 priorities and uses the owner's separate C5g
private-save root with the inherited path/publication guards. M2 is **120/125**;
the remaining IDs are 7, 20, 35, 76 and 110. M1/P2/self-test, SV outcomes and
all required contract suites are retained.

The real first `(9,12)` event reaches all five original subscribers. The
DiscussLeader and DiscussionDialog callbacks complete. Three other subscribers
fail; dispatch therefore stops and no partial delivery is answered:

| Subscriber | Observed failure | Required next qualification |
|---|---|---|
| DiploTrade / original TradeLogic | line 401, `g_Deal:ClearItems()`, native `LuaTypes.Deal.ClearItems` entry, CL8 pending refusal | Engine-owned callback effect at state 12. CL11 only stages this operation inside the state-4 response transaction. No client no-op, skipped listener or substitute deal is permitted. |
| LeaderHeadRoot | line 191, local `GetMoodInfo` is nil; captured from `EUI.GetMoodInfo` at line 20 | Source/environment handoff. The sealed CP InfoTooltipInclude defines global `GetMoodInfo`; this Root uses `EUI.GetMoodInfo`. Current client has no EUI_context instance. This is not proof of a wrong native VFS winner or a bug in the original game. Do not alter frozen winners or invent an alias. |
| NotificationPanel | line 1403, active player's `GetEspionageSpies()`, native `LuaTypes.Player.GetEspionageSpies` entry, CL8 pending refusal | Engine-owned pending read/effect qualification for the original right-ribbon refresh. |

The public `host/core/README.md` explicitly refuses direct ClearItems outside
the state-4 response transaction. The supplied CL11 opinion callback admission
does not cover this net-new callback effect. Implementer 14a does not extend
that native permission set. Both decisions, all five actions and H130 remain
unreached; Escape/stale/duplicate/wrong-speaker **live** acceptance is NOT RUN.
Existing pure input/transaction self-tests are not substituted for that result.

The failed-dispatch frame already contains the original bottom-center France
panel, Napoleon's title, FRIENDLY and Back. Its speech preserves the native
Netherlands localization key. The ordinary HUD remains drawn behind it in this
build, unlike A5 R2. The flat backdrop and original foreground context need a
separate application-view draw boundary; no 3D leader scene is planned here.

Further client trace isolates the Root helper's missing initialization:
`EUI_utilities.lua:9` obtains the parent InGame context, but its `GetID()` at
line 10 returns an empty string. The original conditional therefore includes a
local core library instead of loading EUI_context. C4-LOAD / C2-ENV-08 and
`m2-hud-contract.md` describe this conditional. The next client slice declares
the application root as ID InGame; it neither prepopulates UI_bc1 nor aliases
GetMoodInfo. Original EUI_context/EUI_tooltip_library must execute and publish
the shared table themselves. Its measured outcome is recorded separately.
