# C2 UI contracts — analyst handoff

Owner mandate 14a, 10 October 2026. **ANALYST** output. C3 receives
`client/spec` only. These documents describe observable behavior; they do not
contain native implementation material. No game, engine or launcher was run.

The target is the unchanged FrontEnd/main menu on this owner's installation,
3840 × 2160 physical client pixels, launcher scale 2, English, mouse input.
An options/mods/setup context matters here if its construction or callback
affects that menu. Its interior is not an additional M1 rendering target.

Read [the M1 acceptance contract](../m1-main-menu-contract.md), then the fifteen
`C2-*.md` contracts and matching JSON files in `../contract-vectors/`.
[Unresolved questions](../c2-unresolved.md) are requirements for measurements,
not permission to invent original-client behavior. A vector PASS is distinct
from visual M1 PASS, and a schema check is neither of those.

## Evidence and rule interpretation

Each numbered table row is one **rule group**. Counts in C2 status count these
groups, not all API entries or all possible input values. A resolved group is
bounded by its stated preconditions. Unmentioned invalid inputs remain outside
the resolved contract. No claim of full UI-framework conformance is made.

| Class | Meaning |
|---|---|
| CORPUS | Observable constraint in an identified XML/Lua/source file, with a line; not proof that the original client selected that variant. |
| DATA | Measured file field, database row, DDS header or font metric; not a captured rendered result. |
| BINARY | Behavior derived by static reading of the named client UI area. This is not a runtime observation. Confidence is recorded on every binary vector. |
| UNKNOWN | An unresolved behavior and a proposed later measurement. It cannot be a passing expected result. |

Sources use C0's `root-id:relative/path:line` convention. Root locations and
original-byte hashes are in `corpus-manifest.json`. CRCRLF and CRLF count as
one newline, as in C0. Additional aliases: `game:` is the installation root,
`user:` is the owner's Civ5 user-data root, and `repo:` is this checkout.
`user:cache/Localization-Merged.db` means the read-only cached localization
snapshot, not a newly initialized database. Source selection is separately
qualified in C2-LOAD and the M1 manifest.

Binary area IDs are descriptive identifiers listed in `c2-provenance.md`.
Contracts reference no analysis artifacts. All numeric results can be
implemented from these rules and the owner's named assets alone.

## Vector convention

JSON schema version 1 uses `family`, `profile`, and `vectors`. Each vector has
`id`, `rules`, `provenance`, `evidence`, `assets`, `input`, and `expected`.
`confidence` is required for BINARY and is `high` or `medium`. `input.viewport`
is physical client size; `input.scale` is the launcher's scale. An explicit
`parent_size` is a logical rectangle size. All rectangles are `[x,y,w,h]` in
logical units unless their key ends in `_physical`. Origins are upper-left.

`input.operations` is an ordered description of API calls or test-driver
stimuli; it is not implementation code. Each vector starts a fresh isolated
fixture: empty event/popup queues, no callbacks, and visible initialized
contexts unless the input supplies initial visibility or an explicit
`initialize` operation. XML fragments are constructed and initialized before
operations; `parent_size` supplies their containing rectangle. Named contexts
are fixture instances, not an instruction to run every original menu Lua
body or call game services. `assets` identifies real M1 source/resource names;
the synthetic dimensions, text and payloads in `input` control this unit test.
Load the listed font/color/stylesheet resources needed by the fragment before
constructing it; `empty_registry=true` instead starts the registry empty and
registers only the fragment's definitions. An unqualified Lua call uses the
fixture's named context environment. Control references in a trace use
`{"control":"ID"}` to identify the same fixture handle without native addresses.
The separate M1 acceptance test does load the unchanged original XML/Lua.

`initialized_tree` lists children in declaration order; unspecified roots
start at logical (0,0). Callback names identify functions: repeated `H` means
the same function, including for Add/Remove identity. A callback appends its
name and supplied arguments to `trace`, performs any supplied `handler_actions`,
then returns nil unless a return value is specified. `handlers`,
`input_handlers`, `update_handlers` and `shutdown_handlers` install their
corresponding callbacks before the operations. `paired_lua_actions` run during
initialization, before the initial show/hide callback. `trace_show_hide`
installs a callback on each fixture context that traces its context name and
arguments. Setup itself is not traced unless initialization is the stimulus.

Test-driver operations have these meanings; their scheduling is an input,
not a claim about the real application's frame loop:

| Stimulus or fixture field | Meaning |
|---|---|
| `initialize`, `destroy` | Initialize the supplied context, or perform normal context shutdown/cleanup. |
| `tick(root, delta)` | Invoke one root update traversal with exactly the supplied delta. |
| `dispatch_pending_event` | Dispatch one queued SystemUpdateUI payload; do not synthesize a frame/update tick. |
| `mark` | Append the supplied marker to the trace. |
| `message` | Route the supplied message/wParam/lParam tuple through the context input path. |
| `mouse_move`, `left_down`, `left_up` | Supply the indicated logical pointer coordinates to the ordinary button path. Physical-to-logical conversion is tested separately in SCALE. |
| `include_file_list` | Supply the mounted include candidates in exactly this order. These vectors observe file execution requests; each selected file is represented by a trace-only chunk, not its original provider-calling Lua body. |
| `assign_global`, `read_global` | Set/read a named global in the target context's Lua environment. |
| `type`, `getmetatable` | Resolve the supplied global/member name, such as `os.date` or `math`, then apply the Lua operation to that value, not to the name string. |
| `read_constants` | Resolve the supplied namespace and member names and return their values. |
| `release_local_reference`, `collectgarbage` | Drop the driver's strong reference, then request normal Lua collection; a registered callback must remain retained. |
| `mounted_lookup_key` | Observe the normalized lookup key from C2-LOAD; this does not choose a winning mounted source. |
| `read_named_color`, `read_palette` | Query the fixture's initially empty color registry after registering its supplied definitions. |
| `DisplayDLCButtons` with `utc_date` | Invoke that original MainMenu Lua function with its date query supplied by the fixture. |

`child_positions` are computed positions relative to the stack's content
origin; they are not the child's declared `GetOffset` values. Rectangles are
relative to an explicit containing parent, except the M1 screen rectangles,
whose origin is the logical client screen. Expected traces and named result
fields define the observation to record; no implicit screenshot is required.

Only fields present in `expected` are asserted. Numbers in units or normalized
colors use absolute tolerance 0.000001, integers/order/strings exact. Raster
comparison uses the separate M1 rules. Empty arrays mean no observation;
`null` denotes Lua nil only where explicitly stated. Unknown measurements
are outside executable vector files so a runner cannot mistake them for PASS.

An implementation must satisfy every known vector and report unsupported
rules individually. It must not treat the absence of vectors for an UNKNOWN
as successful compatibility. The optional validator checks document schema
and cross-references only; it does not run a renderer or emulate the client.

## C2c provider-frontier extension

C3c receives `client/spec` only. In addition to the 21 existing families,
read [C2-PREGAME-menu](C2-PREGAME-menu.md),
[C2-OPTIONS-menu](C2-OPTIONS-menu.md),
[C2-GAMECORE-exposure](C2-GAMECORE-exposure.md) and [C2-DB](C2-DB.md), plus
the appended C2c rules in EVENT, TEXT and EDIT. Earlier rules remain intact;
the appendices identify the subsets of previous UNKNOWNs they resolve.

The new provider fixtures distinguish declared inputs from native-observed
state. A nil Game namespace in the ordinary FrontEnd is a meaningful exposure
result; it is not a collection of stub gameplay functions. SQLite data,
pre-game settings, committed/cached options, desktop metrics and native mode
enumeration are separate profile inputs. `returns: []` means zero Lua results;
`returns: [null]` means one nil. Driver state snapshots and traces assert only
the named fields. Fixture operations describe observations or public calls,
not native implementation logic. C2c provenance and remaining measurements
are recorded in `../c2c-provenance.md` and `../c2c-unresolved.md`.

C2c vectors add these explicit driver conventions. `provider_state`,
`settings`, `committed_options`, `file_availability` and named SQLite snapshots
are fixture inputs, not instructions to modify installed data. Unlisted slot
fields use the declared profile's reset defaults; a sparse slot override does
not shrink the slot array. `state_subset` asserts only the listed fields.
`call_results` contains one result-array per observed call; `null` is one Lua
nil when contained in that array. Angle-bracket result labels such as
`<iterator>`, `<binder>`, `<civilizations-proxy>` and `<callback-name>` identify
function/userdata/callback objects, not literal strings. Identity is asserted
only where the expected fields explicitly request it.

`iterator_next` / `consume_iterator` use the last selected iterator;
`bind_query` calls the retained CreateQuery binder. An intervening row-index
observation does not change the selected iterator. `index`, `length` and
`assign_row_field` are ordinary Lua observations/assignment on the named
proxy or last row. `execute_unchanged_include` requests the named existing
Lua source; `LoadDefaults` and `EUI.ResetCache` invoke its public functions.
`resolve_inline_icon` observes the token's data-resolved glyph run without
asserting a raster or baseline. Color component observations unpack the
corpus Color representation and do not prescribe a different vector type.


## C2d cold-menu frontier

The C3e implementer receives `client/spec` only. Read new C2-AUDIO-menu
and C2-TOOLTIP and the C2d appendices in LOCALE, ENV, INSTANCE and LOAD.
The GAMECORE-exposure appendix reviews the three C3c color failures and
retains their expectations. C2d provenance and remaining measurements are
in `../c2d-provenance.md` and `../c2d-unresolved.md`. Native area names are
evidence identifiers only; no private analysis artifact is an input.


C2d vectors add the following isolated-driver conventions. All 390 older
expected objects and inputs remain unchanged. The three reviewed GAMECORE
vectors have added evidence/rule references only; no expectation was relaxed.

- `language_tables`, selected language types and resource/database hashes
  are explicit fixture inputs. Dense JSON arrays map to one-based Lua arrays;
  object keys describe returned fields, not a new JSON API. New language data
  use the separately identified C2d snapshot; earlier snapshots are preserved.
- `persisted_volumes` supplies only the four whitelisted User Settings fields
  in an isolated in-memory provider fixture. An omitted field takes the
  contracted default. `settled_knob_gains` overrides initialized local gains
  to distinguish a knob value from parent-multiplied mixer gain. No vector
  authorizes writing a real INI or playing sound.
- `fixture.basic_controls` names already constructed isolated controls;
  register them before consumer XML when `basic_controls_registered` is true.
  Parse a supplied ToolTipType XML declaration after that bootstrap and before
  observations. `initialize fixture` observes this completed initialization;
  it does not parse a second copy. `cold_target:null` means no hovered tooltip
  target. New callback labels denote actual retained Lua functions, not strings.
- `fixture.output_tables` creates the named caller-owned Lua tables. Resolve
  these names and control/parent names in operation arguments to their objects.
  `out.Name` names the handle in output table out. `output_keys` asserts the
  exact key set (order irrelevant); `output_has_controls` asserts a subset of
  keys with control handles. Listed state/value objects assert only their
  named fields. Tooltip state observations do not prescribe native layouts.
- `existing_direct_children` supplies ordered isolated children before the
  instance operation. A `hidden:` label denotes a hidden existing child;
  `anonymous:` denotes a child without an XML ID, still identified by the
  driver's observation label. `new_root_label(s)` labels fresh root identities
  in creation order. `direct_child_order` includes all direct children and
  asserts exact order. A foreign context/template tests receiving-context
  ownership without changing the original template source.
- `fixture_chunks` contains synthetic Lua test chunks for include failure
  observation. Their names belong only to the fixture include list. They are
  not installed files or replacements for original EUI. Lua statements here
  are authored stimuli, not native pseudocode. Failure preserves earlier Lua
  side effects. The real EUI chains still require separate closure execution.

`additional_controls_created` counts creations during the stated calls,
excluding fixture setup; `type_roots_created` counts declared type roots at
the stated initialization stage. Native control identity assertions do not
assert Lua wrapper rawequal. For the C2d EUI Color vector, the native globals
come from normal provider bootstrap, not an injected boolean; the existing
C2c database/slot fixture is retained and only the actual Color call is added.
The test does not load a game. All fixture operations are own-client tests
for C3e; C2d validates their schema/references only.

## C2e rendering addenda and vector convention

C2e addresses exactly the nine C3d rendering questions. Its six contract
addenda, source-qualified landmarks and C3f order are linked from
`../m1-main-menu-contract.md`; provenance/remaining gates are in
`../c2e-provenance.md` and `../c2e-unresolved.md`. The comparison profile is
P2, physical 3834×2120 at scale 2, logical 1917×1060. The default/vector
profile remains physical 3840×2160, logical 1920×1080.

`CORPUS-public` identifies public primary documentation with URL and section;
it establishes the stated API/reference behavior, not a captured game state.
Schema 1 additionally permits an optional nonempty string-array `changelog`
on a family document. Six such entries record C2e's additions/corrections;
all 481 earlier input/expected objects remain unchanged. There are now 650
vectors in 27 families. TEXTURE is explicitly a computational family with
the same minimum of ten vectors. Validator/self-test success is schema and
reference checking only.

C2e isolated stimuli use these conventions:

- `case=clip_support` starts at the supplied receiver and already positioned
  child rectangle. `caller_dispatch=generic` means the receiver itself is
  reached through an ordinary container's clipped child dispatcher, allowing
  receiver NoClip to take effect. `ordinary` supplies no inherited clip.
  Aggregate bounds enclose the supplied child and receiver. Scroll cases use
  supplied absolute, already positioned child rectangles and scroll origin.
  `child_path_clip=null` means no UI shader clip; the physical viewport still
  bounds visibility. `visible_rect=null` means empty geometric support.
  No vector claims that every point of an alpha texture is visible or fixes
  an integer scissor conversion. Degenerate inputs are excluded.
- `menu_geometry` supplies selected-source fields and six visible children;
  the complete fixture queries all seven button rectangles and six separators.
  Original MainMenu.lua determines real visibility in M1, separately.
  BaseGame XML's path/hash is explicit DATA beyond the frozen 399-candidate
  manifest; listed `assets` are supporting font/style/Lua/resource anchors.
  The synthetic dimensions control these isolated tests; the original XML
  remains unchanged on disk.
- `gridbutton_caption` supplies the measured label size from TEXT rules.
  Numeric TextOffset components exercise the caption setter, not decimal
  XML-pair syntax. Caption origin/absolute baseline are pre-glyph-padding
  logical observations. The wider-than-button case tests anchor rounding.
- `image_extent` uses `StretchMode=null` for omission and the string `None`
  for explicit None. TextureSize is intentionally ignored. Source extent
  outside the texture tests geometry, not an invented native address mode.
- `bc1_reference_decode` uses a stipulated eight-byte block, independent of
  A4b. The named D3D11 public UNORM8/truncate profile is a reference decoder;
  `native_gpu_exact=false` is part of every expectation. Do not substitute
  D3D9's illustrative rounded interpolation for that named profile.
- `screen_and_sample` stipulates a D3D11 single-sample render target with
  viewport origin zero and the existing launcher transform. Physical sample
  centers and logical sample positions are explicitly named. It does not
  assert the native game's unrecorded viewport/scissor state.
- `smooth_lookup_math` supplies four tap colors in order 00,10,11,01 at the
  lookup input. It checks clamp, weights and alpha-weighted lookup before
  output/blend; `arithmetic_abs_tolerance` overrides the general numeric
  tolerance for that isolated arithmetic only. It does not relax M1's pixel
  tolerance, assert GPU bitwise equality, or select a hardware sampler.
- `skin_set_filter` tests eligibility with stipulated set/platform criteria;
  surviving IDs stay in supplied registration order. Subsequent priority and
  override lookup remain LOAD's separate rules. `draw_order` starts visible
  ordinary receivers with the listed children and an optional built-in
  caption; it records primitive submission, not depth/blend results.
