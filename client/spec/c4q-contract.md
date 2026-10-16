# C4q — remaining M2 client contracts

ANALYST under mandate 14a. Implementers receive `client/spec` only. This is a
bounded behavioral handoff, not an implementation or an original-client run.
Baseline: main `b04da6c`, C4p M2 **115/125**; this count is unchanged.
The five requested causes now have contracts. Row 103 overlap cause is **FOUND**;
whole-HUD pixel acceptance and the independent IGE placement remain open.

The source/data identities, numerical examples and explicit scenario inputs are
in [c4q-data.json](c4q-data.json). Read them with the existing C4j VFS selection,
C4o source profile and C7c tail, not as a new activation profile. Source line
numbers normalize CRCRLF/CRLF/CR to LF. Binary evidence is identified by area
names only. Private exports are deliberately absent from this handoff.

## Row 103 — TopPanel

**BINARY UI-C4Q-STACK-ATTACH/FLOW/EXTENT/ANCHOR/DRAW.** On attachment, an inside
Stack child loses its anchor along the growth axis: horizontal children use
Left, vertical children Top. The perpendicular anchor and authored offsets
survive. Left growth traverses the existing child list from the right-hand
flow origin; it does not reverse that list or assign every child the same
right anchor. Indexed resource insertion still follows C2-INSTANCE-13/14.

For finite, unwrapped layout, hidden children and children with either size
dimension zero do not advance or contribute. Outside children do not advance
the flow or contribute to Stack control size. The advance uses signed local
offsets; the extent union uses size plus absolute authored offsets. Padding is
part of each advance. In the offset-free case Right/Bottom have n−1 gaps;
Left/Top retain n gaps in the zero-origin extent union. Full formulas and edge
vectors belong to [c4q-stack](contracts/c4q-stack.md). Do not use an unconditional
sum of child widths or reverse the serialized children.

**BINARY UI-C4Q-TEXTBUTTON-SIZE; DATA GGXML.** Initialized TextButton:SetText
copies measured text width/height to the control and reanchors. Base/Stroke
font padding expands glyph sampling, not text advance or stack spacing.
TwCenMT16 baseline is 12, TwCenMT14 is 10, TwCenMT20 is 13. C2-TEXT and
C4-RICHTEXT supply the bitmap/icon rules. Fresh calculations match all 20
retained TopPanel text sizes exactly. Therefore increasing font padding or
shrinking the text is not justified by this receipt.

**DATA calculation, not a native frame:** for the explicitly frozen 1917×1060
logical scenario, MenuButton becomes `[1879,0,28,28]`, Civilopedia
`[1841,0,28,28]`, CurrentDate `[1734,6,48,12]`, CurrentTurn `[1664,6,60,12]`.
C4p instead placed Menu at `[1228,6,28,28]` and advanced these items rightward.
The supplied source offsets give stack sizes 611×62 and 611×58, and both bar
widths 626. These numbers require the listed text, visibility, resource order
and runtime offsets; they are not constants for other saves or resolutions.
Some authored negative offsets deliberately overlap control rectangles.

**BINARY UI-C4Q-BAR-PIECES/DRAW; inherited UI-BAR-PERCENT.** A Bar owns ordinary
colored Box pieces. Up growth quantizes the unfilled height, places foreground
below it, and draws it with FGColor. BGColor enables the background piece;
these ten source Bars have no BGColor. A `*BarShadow` is an earlier sibling
with alpha 128, followed by the foreground sibling with alpha 255, then the
source's decorative Boxes. No texture, invented crop image or shader shadow
is needed for these Bars. Geometry/draw-command qualification does not settle
GPU edge coverage, blend precision or original screenshot pixels.

**CORPUS + DATA independent collision:** IGE_Window.xml:123 fixes its own
TextButton 340 logical units from the right. The pinned database lacks
TXT_KEY_IGE_IGE, yielding the retained 142×13 raw-key caption at x=1435.
The source translation would measure 81×13 at x=1496. Both rectangles intersect
the supplied resource-image rectangles even under the corrected Stack rules.
Do not hide/reposition IGE or add localization rows under this contract.
MEASURE-C4Q-HUD must distinguish source-authored overlap from client divergence.

## Row 16 — NotificationPanel

**BINARY UI-C4Q-SCROLL-ZERO/CHROME/VALUE.** CalculateInternalSize starts each
content extent at its nonnegative viewport extent. Stored ratio is V/C when
C is nonzero, otherwise V. Thus V=0,C=0 produces **0**, as does V=0,C>0.
Automatic chrome hides for ratio 0 or ratio at least 1, and shows for a ratio
strictly between 0 and 1. With automatic chrome disabled, recalculation changes
the scroll-disabled state rather than overriding explicit chrome visibility.

Finite normalized values clamp to [0,1]. Translation is floor((V−C)×value),
so empty zero geometry translates by zero for every finite value. Recalculation
reapplies the stored value; it does not reset it. Later positive geometry
recomputes ratio and translation. NotificationPanel.lua:395–401 consequently
takes its `ratio < 1` branch and sets X offset 18 at ratio zero, even though
automatic chrome is hidden. Do not substitute ratio one or a positive height.
Wheel/arrow step arithmetic at zero and nonfinite inputs remain unqualified.

## Row 19 — UnitPanel Blank.dds

**BINARY UI-C4Q-TEXTURE-COMPANION/FALLBACK; DATA current corpus.** The texture
manager parses the BC tile marker and requests `stem-index.extension` through
the ordinary named-file VFS. This is a second independent lookup, not a
same-source restriction. Apply C4j's selected mounts/imports and eligible
package ordering to each request. Cache hits return the retained resource.

If the companion is absent or cannot produce a texture handle, the manager
accepts the already loaded base DDS: logical dimensions become the base DDS
dimensions, the companion handle aliases the base handle, and paired mode
remains false. The BC marker itself is retained. A valid companion instead
selects paired mode and dimensions index-size × tile-size. Base-file failure
is a different path: diagnostic plus the manager's fallback resource, whose
pixels are not qualified here.

The selected CP Blank.dds is 132 bytes, 1×1 RGBA8 with zero alpha and BC001.
A fresh loose-file and **147 FPK table** scan found no Blank-index.dds and no
table parse failures. The source is accepted at logical 1×1 by the missing-index
path. This qualifies an exception to C2-TEXTURE-06's paired-texture precondition;
do not remove the marker, fabricate an index, pick another blank or modify data.

## Row 20 — MPList Network reads

**BINARY UI-C4Q-NET-MEMBERSHIP/SP-START/PING/HOTJOIN; CORPUS-public interface
declarations.** IsPlayerConnected returns membership in the session's connection
map. Missing backend, session or member returns one boolean false. An AI slot,
IsHuman, IsAlive or the active-player flag is not a membership test.

Successful ordinary single-player startup creates the native backend and
session. Its local-member selection explicitly chooses player 0 when gameType
is GAME_SINGLE_PLAYER. The member is inserted before successful startup returns.
For this stable, non-hotseat, non-network profile: **player 0 true; other absent
members false; GetPingTime −1; IsPlayerHotJoining false**. A no-session profile
has false for every connection query. The ping transport only supplies real
latency in its network transport mode; local mode returns −1 even for member 0.
Hot-join is membership in either pending/joining collection, both empty in this
profile. Do not return false for player 0 merely because the game is single-player.

MPList.lua reads exactly these three Network functions. Its CanShowPlayer test
also includes a separate human/non-observer branch; preserve the original Lua.
NotificationPanel's turn-slice telemetry is inventoried as a separate dynamic
scope, not supplied with invented all-zero tables.

## Row 71 — RelationsPanel localization arguments

**CORPUS CityStateStatusHelper.lua:25,541; DATA localization.db; BINARY
UI-LOCALE-MISSING-ARGUMENT/FORM-OUTPUT, rechecked retained C4o native exports.**
`L` is Locale.ConvertTextKey. The exact call has key TXT_KEY_AT_WAR_WITH and
one additional string, the comma-separated enemy names. The en_US loaded row
contains `{1_enemy}` and `{2_Num}`. `Num` is a descriptive suffix, not an
instruction to infer a numeric value. The retained C5d invocation supplies
`"Monaco"` and no second argument.

Native missing-argument evaluation emits a diagnostic, fails the entire form,
and returns **one empty UTF-8 string**, length zero. It does not preserve the
prefix, invent warscore zero or return the key. The DLL identity matches the
retained static analysis. C5d's current CL8 safety guard is an implementation
boundary, not native semantics: only a later safe host receipt can authorize
removing that guard. Do not re-run the known exit-78 path as part of C4q.

## Acceptance boundary

New families and vectors use isolated `--suite c4q`; every inherited vector
file remains byte-identical. Validator PASS means schema, coverage and
references, not UI execution. See [handoff](c4q-handoff.md),
[unresolved measurements](c4q-unresolved.md) and [provenance](c4q-provenance.md).
No engine/game/DLL was run, no native pixels captured, no fixtures/pins or
reference bundles changed, and no M2 row was reclassified by this analyst task.
