# C4l contract — remaining M2 UI boundaries

**ANALYST under decision 14a. Implementers receive `client/spec` only.**
This is a contract/data handoff from `codex/C4l`, based on main
`48ce06e329118a81682417c6c0c8a62407f0095b`. It does not implement or execute
the client, host, game or an engine. The population is exactly the 32 context
rows left incomplete in the final `stand/evidence/c4i-m2.json`, not a new
selection of convenient test contexts. C4i's 93/125 complete contexts and its
two failed C4-ARTREG vectors remain historical observations.

## Qualification and ownership

The authority is `civ5-plan.md` §0 decisions 21, 22/14a, 27, 83, 84,
§8bh/§8bi and the full §9a/§9b limits. Corpus/data were inspected before
static analysis, by API area. Installed game, nine owner mods, public VP
sources and the gameplay-loaded database were read only. C4j's
`vfs-winners.json` selects live Lua/XML; an available file alone is not a mount.
No save, fixture, reference bundle, pin or installed asset was changed.

Every normative rule in the new families has one provenance class: CORPUS,
CORPUS-public, DATA, BINARY with an area identifier, or UNKNOWN with a named
proposal. BINARY confidence is scoped to the inspected branch. DATA joins,
synthetic arithmetic and schema validation are not original-client execution.
Neither Ghidra nor REA was used dynamically. No executable-derived code,
addresses or disassembly is part of this handoff.

| Boundary | Owner and required connection |
|---|---|
| Rich text, glyph runs, metatables, BoxButton inheritance, ArtInfo projections | UI implementation, using the selected DATA profile and existing C2/C4 lifecycle |
| Cursor picking, strategic state, world anchors, actual viewport and camera | C6 renderer/input provider shared with the HUD; C6 diagnostic cameras retain that label |
| Dynamic GameEvents registration/aggregation | UI/runtime owns the adapter; real engine hooks synchronously enter that same retained runtime through `ICvEngineScriptSystem1` |
| Engine hook emission, arguments and gameplay consequences | **CL-C4G-GAMECORE-SURFACE / ICvEngineScriptSystem1**: `CallHook`, `CallTestAll`, `CallTestAny`, both `CallAccumulator` overloads, script-state lifetime and argument transport |
| Waiting/kicked state | Session service with explicit single-player initialization and participant state; not AI count or a guessed core getter |
| PreGame.IsVictory | **CL-C4G-PREGAME / shared loaded ICvPreGame1.isVictory**; the UI wrapper does not create a second PreGame registry |
| Locale formatting and native tooltip float arguments | Existing **CL-C4G-LOCALIZATION** and **CL6-LOCALIZATION-FLOAT**, for the concurrent CL work to supply and qualify |

## Rich text: the five C4i contexts

The normal bitmap TextControl parser is case-sensitive. It recognizes
`[NEWLINE]`, `ICON_` names, named/numeric COLOR forms, `[ENDCOLOR]` and
`[/COLOR]`. `[[` emits one literal opening bracket. A complete unrecognized
bracket token is consumed without a glyph: this includes `[TAB]`, `[STYLE]`,
`[STYLE=...]`, `[LINK=...]` and `[ENDLINK]` on this label path. STYLE XML/font
selection and hyperlink-specific controls remain separate APIs. There is no
tab stop or automatic link hit region created by these label tokens.

Missing icon mappings are also consumed without a glyph. The live VP
DeclareWarPopup XML contains `ICON_RES_ALUMINNUM`; the loaded mapping has
`ICON_RES_ALUMINUM`, and no double-N spelling. Preserve the owner's source.
Do not make missing tokens fatal or silently repair their spelling.

The [font DATA](c4l-font-icons.json) joins all **224** loaded IconFontMapping
rows through **four** IconFontTextures and the candidate GGXML glyphs, with
**zero missing glyphs**. It includes 244 named colors, exact metric extents,
texture names and file identities. The cold cache's smaller inventory is not
this profile. FontIcons_DLC_07 has a 44 by 22 metric texture; never assume every
atlas is 256 square. This is a reproducible candidate selection, not a native
resource-bind or final-pixel capture.

Mixed runs share one line pen. Color changes and adjacent text/icon runs do
not create arbitrary word breaks. Wrapping uses glyph advances and the native
word-fit/equality decisions; truncation is a different pass, keeps icons
atomic and uses three main-font period advances. Main-font baseline/line step
and the icon font's own glyph metrics both participate in placement. The new
rich-text family gives bounded, numerical cases rather than accepting every
old alignment diagnostic from one icon example.

This narrows **MEASURE-C4C-INLINE**: grammar, missing-token behavior, mixed
bitmap wrapping/truncation and supplied-metric placement are contracted.
Actual selected native resources, tint/state precedence, GPU pixels and
unqualified Unicode/malformed input stay in the measurement proposal. The
other parts of C4-GLYPHS-06 and MEASURE-C4C-TEXTBUTTON are not declared passed.

## C6 world delivery

RequestYieldDisplay delivers mode, radius and `{x,y,z}` with signed-16-bit
payload x/y and `z=-(x+y)`. Its delivery does **not** orient/convert those x/y
again. The selected CP listener uses them as grid coordinates. Outside mode 8
the native radius slot is an unspecified integer, but the selected listeners
do not inspect it. That unused slot must not block an otherwise qualified
mode-5/6/7 or empire request; no `radius=0` assertion is introduced.

`WorldMouseOver` carries a boolean only. Native view mouse update performs
picking, stores the two grid coordinates in the UI service, then posts the
mouse-over-hex event on a changed oriented hex. `UI.GetMouseOverHex()` reads
that service. In strategic view its geometric picker is C6-PICK. This hover
caller reads the winning coordinates even when the pick's acceptance boolean
is false; map-command consumers must still reject such a hit. An out-of-map
hover may consequently make `Map.GetPlot` return nil. Physical cursor
quantization and first-update timing remain A6-C6E-PICK observations.

GridToWorld, HexToWorld and SetHexPosition share the native grid/oriented-hex/
world bridge. The WorldAnchor strategic branch converts world XY through
C6-CAMERA-04 calibration, then uses the actual C6 pan/zoom/viewport. It ignores
world Z for strategic screen position, visits supplied wrap images, applies
anchor extents for culling and rounds ordinary UI positions to the nearest
integer with halves away from zero. Thus a grid-derived anchor followed by a
pure Z offset can be projected in C6 artwork space without inventing native
world metres or a terrain height. Its observable GridToWorld tuple is still
not qualified until the loaded basis/height provider is supplied.

The 3D branch instead uses world/view/projection/viewport matrices and terrain
height. This pass does not turn C6's orthographic formula into a 3D camera
contract. Likewise, loaded strategic mode is renderer state: the native
no-view `false` fallback is not applicable to C4i's loaded C6 view.

Water_SetFlowParameters stores the three supplied integer-derived values;
with no water resource it then returns without GPU work. C6 can explicitly
report its resource absent. This is distinct from an unknown renderer and
does not require a dummy water resource.

## GameEvents and the smaller boundaries

GameEvents is a dynamic named factory, separate from fixed Events and from
LuaEvents. Each event wrapper has its local callback array and participates
in the shared name's callback collection. Add/Count/Remove/RemoveAll and
Call/TestAll/TestAny/Accumulate/AccumulateINT have their own native semantics.
In particular, tests do not short-circuit; callback errors are reported and
skipped; no handlers yields one nil; float accumulation rounds after each
addition; native accumulators add to their incoming seed. Cross-wrapper
iteration order is not a promised context-name order.

The main-head host shim is not evidence of native equivalence: its two-return
Call, early test exits and accumulator seed replacement conflict with these
branches. The named CL dependency above requires a real synchronous bridge
and the same loaded Lua state. Merely making `PlayerDoTurn.Add` callable in a
client-local table cannot qualify contexts 16/30.

The remaining resolved boundaries are explicit SP wait/kick initialization,
BoxButton → ColorBoxButtonControl → ButtonControlBase inheritance, visible
control `CTypeName` metatables, no-era owner unit-art selection and the two
source-owned deferred activation paths. PreGame.IsVictory's loaded-vector
query is resolved, but context 104 also needs CL localization of a
whitespace-prefixed `upper` modifier. Deferred contexts stay unexecuted until
their real show request; their existing NOT RUN is not an initialization bug.

All-match include refresh appends a second application-index pass. A null
second index repeats the global enumeration; it does not mean an empty suffix.
The additional identity/ordering analysis below closes the ordinary owner
profile for Tutorial and GenericPopup. C4j's VFS opening rules are preserved.

## C4l addendum — secondary include-index identity

The successful active-mod rebuild stores the very same **Modding** index
that it registers in the ordinary mount list. It populates that index from
the active `Import = 1` query. Its second enumeration therefore repeats
imported Lua paths, even though the first pass already visited Modding.
Replacement removes the old same-key node and appends the new node; surviving
query positions settle the two same-bucket Lua groups in this DATA set.

[c4l-include-index.json](c4l-include-index.json) reproduces all **1,868** query
rows using SQLite **3.7.17**, verifies **1,820** existing file identities and
**48** missing rows, and gives all **260** ordered secondary Lua paths.
GenericPopup matches **21** paths in total. Tutorial_MainGame's
`TutorialInclude[%w_]+.lua` matches **Expansion2 then Expansion1**. Neither
pattern matches the secondary pass. The ordinary owner profile also has no
match for IntrigueHelper, RSD_Utils or Tutorial_1 through Tutorial_5; this does
not qualify explicitly mounted tutorial scenarios. Source selection is now
derived; actual chunk execution and native activation correlation remain
unmeasured. Areas: **UI-C4L-INCLUDE-IDENTITY / INSERT / ENUM**, plus independently
rechecked **DATA**. The old C4j UNKNOWN remains historical and is superseded
only for this stated profile.

## C4l addendum — Under Construction correction

DATA input and Lua output use different spellings. The landmark loader
recognizes **`UnderConstruction`** and gives it state key 2. The Lua exporter
publishes **`StateName = "Under Construction"`**. C4-RENDERAPI-15's spaced
output was right; C4j's C4-ARTREG expectation and derived artifact used the
input spelling for the output.

[c4l-art-labels.json](c4l-art-labels.json) supplies the additive correction:
**141** StateName values in the **56** Improvements rows, with the other five
registry hashes unchanged. Corrected Improvements canonical SHA256:
`1913db1df04007f090ebe018b097dc173905f797993bf336150e4ac5abd7338d`.
The original artifact and the input/expected bodies of both failed vectors
remain intact. Clearly headed addenda and vector changelog entries identify
their superseding C4l cases; they are not silently rewritten to pass.

## Deliverable and acceptance boundary

The source/data identity inventory is [c4l-sources.json](c4l-sources.json).
New lower-case `c4l-*` family files and vectors use an isolated `--suite c4l`.
The inherited suite inventories remain **1840 / 303 / 1068 / 191 / 200** for
default / 3d / sv / m4 / c5c. Each resolved group has at least three vectors;
each computational family has at least ten. UNKNOWN rules have proposals,
never passing vectors.

The final handoff enumerates all 32 contexts, expected next-implementation
outcomes and residual dependencies. A context counted as contract-covered
has its recorded cause addressed within the stated profile; this does not
count it as runtime complete. Remaining secondary diagnostics, source
activation, native camera/height, package mounts and CL providers must remain
visible. Implementers must execute the unchanged consumer contexts and actual
behavior adapters before making an M2 completion claim.
