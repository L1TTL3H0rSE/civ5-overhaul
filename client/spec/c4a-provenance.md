# C4a provenance, analysis limits and validation

**ANALYST under mandate 14a. C4b receives client/spec only.** Work started
2026-10-10 20:04:12 UTC in the isolated `civ5-c4a` worktree on `codex/C4a`,
from main launch HEAD `51eda9f8abe0a4571da5c4890596b8d4ce416cd5`. This is the
first M2 contract pass alongside C3f and CL2, with a five-hour ceiling.

## Evidence order and identities

The plan/HANDOFF, C1 inventories, M1 contract, existing 27 C2 families, CL1
evidence, owner data and open VP bindings were examined before new native
areas. `m2-evidence-inputs.json` records the plan, handoff, catalogs and all
seven CL1 JSON identities. The launch plan remains the mandate; no work on
M1 implementation or CL2 was made in this branch.

| Alias | Original read-only root / meaning |
|---|---|
| `game/` | `Z:/SteamLibrary/steamapps/common/Sid Meier's Civilization V/` |
| `mods/` | `C:/Users/Maks/Documents/My Games/Sid Meier's Civilization 5/MODS/` |
| `vp-src/` | `C:/Dev/_Personal/_Mods/civ5/vp-src/` |
| `repo/` | this worktree at the launch baseline, except explicitly new C4 files |
| `CL0/` | owner's `civ5` checkout, `host/work/pipeline/CL0/game-session/` |
| owner cache / user data | Civ5 user folder's `cache/` and `ModUserData/`; copied before SQLite inspection |

For a manifest path containing `::`, the left side identifies an FPK and
the right side its entry. The row SHA256 hashes entry payload bytes; the
container's own size/hash is in `m2-source-profile.json`. No extracted art
or game source is redistributed by these specifications.

`m2-source-profile.json` records save/cache/log hashes, nine mod descriptors,
package descriptors, FPK identities and EUI options. `m2-hud-assets.json`
records original-byte hashes and sizes for 2,657 identities (2,653 in the
static/atlas union, four deferred companion identities). `m2-contexts.json`
records companion candidate hashes per context. `m2-callsite-sources.json`
identifies 240 Lua sources with ledger sites plus 15 registration CPP files
and one header. The source scan parsed 260 Lua files; the extra 20 have no
retained provider/core/event site. Of the 260, 199 contain core-reference
candidates. `m2-boundary-source-identities.json` adds nine public interface,
wrapper, notification and registration source identities.

Source lines normalize CRCRLF, CRLF and CR to a single newline; SHA256 always
uses original bytes. An abbreviated source name in a rule is resolved through
its named context and the full manifest path, not by a new filename lookup.
An EUI TopPanel reference means the selected `(3a)` ImprovedTopPanel source;
NotificationPanel/UnitPanel mean `(3a)/LUA`; CP means `(1) Community Patch`.
Ambiguous companion/include candidates are retained explicitly.

| Protected input | Bytes | SHA256 |
|---|---:|---|
| T128 owner save | 1,842,543 | `613bc25e528579afc21fa44181edf2b6e74ef301cef72b426ccd04f2e04a2fff` |
| T139 diagnostic save | 1,983,032 | `020749c8b98913a56c646bc8bdae2745b22d425b9f9ae82f0245c36e040fa25e` |
| Civ5ModsDatabase.db | 1,286,144 | `2c955b0c34cb65d3fe8c3f16091d935697d4c2df37eec05c6429cb323dd71d44` |
| Civ5DebugDatabase.db | 8,223,744 | `0feb99dc6dd96975aa9d66f556ac7e7a02853ecc27ed38ec15f8dfac3f1fe65c` |
| Localization-Merged.db | 50,404,352 | `1d9a25c639a5a643e13162a069b6142d9f684ebc353a415621753f6afdcec549` |
| Enhanced User Interface Options-1.db | 3,072 | `5f5e021f9e9b583f34df0f369ecf6962108953d0e4362436964e24b6658f53cb` |
| CivilizationV_DX11.exe | 16,982,584 | `5676bbd768f03f5a3b35bacbd9bddb1aa2e1610ed7bf47da14edc15d685c27bf` |

Saves were hashed before use, copied to isolated analysis storage and parsed
only with the existing registry reader. SQLite inspection used immutable
read-only copies. The current Mods snapshot is **DATA**, not a live activation
trace: Enabled=9, Activated=0. CL0's active-mod enumeration is historical and
does not supply VFS import order. No `.env` was read.

## Rule classes and bounded native areas

There are seven new families and **73 numbered rule groups**: CORPUS **25**,
CORPUS-public **0**, DATA **5**, BINARY **29**, UNKNOWN **14**. The 59 non-UNKNOWN
groups are bounded findings, not complete resolved APIs. No new external
public source/download was needed. Every numbered rule names evidence or
a concrete proposal. No UNKNOWN rule has a passing vector.

Native evidence below comes from the identified original DX11 executable.
Area IDs are descriptive contracts, not entry locations. Public interface
names were used to interpret the DLL boundary; engine functions were not
mistaken for the open gamecore implementation.

| Area ID | Examined behavior / limit |
|---|---|
| UI-C4A-ENTRYPOINTS | activated mod entrypoint query and type/version join; no explicit ordering |
| UI-C4A-EVALUATED-PATH | matching ModFiles query, returned fields and missing-result arity |
| UI-C4A-SELECTION | head unit/city and unit ID wrappers; delayed-death filter and DLL push routes |
| UI-C4A-SCRATCH-DEAL | EXE scratch-deal retrieval and core object push |
| UI-C4A-VIEW | strategic-view predicate and render-mode query, absent view and wrong arity |
| UI-C4A-GAME-STATE | loaded-game flag and application-state query; distinct from Game.GetGameState |
| UI-C4A-INTERFACE-MODE | interface-mode scalar wrapper; underlying loaded value unmeasured |
| UI-C4A-CITY-SCREEN | city-screen boolean wrapper; actual phase value unmeasured |
| UI-C4A-CORE-BUSY | designated-thread/provider guard and wrong arity; busy predicate not fully resolved |
| UI-C4A-UNIT-ICONS | numeric unit-type portrait/flag fallback and missing row; owner/userdata routes incomplete |
| UI-C4A-STRATEGIC-LISTS | ordered localization-key arrays for overlays and icons |
| UI-C4A-MINIMAP-REQUEST | request adapter and metadata packaging; scheduling/lifetime incomplete |
| UI-C4A-MINIMAP-PAYLOAD | native callback and four-value Lua push, unsigned versus signed conversion |
| UI-C4A-INIT-EVENT | SequenceGameInitComplete registration, zero payload, local listener insertion, queued/immediate routes |
| UI-C4A-LOADSCREEN-EVENT | LoadScreenClose zero payload and queued/immediate routes; engine timing unknown |
| UI-C4A-NOTIFICATION-EVENT | seven-value native NotificationAdded delivery; Lua-origin emission error; producer population incomplete |
| UI-C4A-NOTIFICATION-BRIDGE | UI rebroadcast selects current player through public DLL interfaces; core owns later update |
| UI-C4A-PROGRESS-BINDINGS | percent adapter arities, native numeric conversion and float32 narrowing |
| UI-C4A-PROGRESS-XML | Bar/TextureBar direction parsing and state retention for unrecognized text |
| UI-C4A-PROGRESS-BAR | finite clamp, rounded foreground/background split; draw/setup association checked; full pixels unverified |
| UI-C4A-PROGRESS-TEXTUREBAR | finite clamp, percent geometry/crop placement and setter order; full sampling/shadow pixels unverified |
| UI-C4A-PROGRESS-METER | independent percent storage and first-percent update; radial shader/rendering not resolved |
| UI-C4A-TEXTBUTTON-XML | independent normal/transient color setup and font fallback; complete draw/input state machine unresolved |

This is **23 bounded areas**, not 23 fully implemented subsystems. Fourteen
targeted Ghidra passes produced 95 private function observations, including
rejected candidates and shared helpers; a fifteenth invocation checked only
project identity. The copied project's executable SHA256 exactly matched the
installation hash above (MD5 `e5ddc53cdff4356b5fbe2687f4a4640b`).

Negative results matter: generic scheduling references did not establish
the SequenceGameInitComplete engine producer or a total load sequence.
Initial candidate Bar draw/layout functions were merely helper/type paths;
later actual setup/draw paths established the foreground association. These
candidate names were not used as evidence of extra behavior. Waiting-player
and activation helper inspection did not resolve the entire loaded provider
or import-order frontier. No ordering was invented from these attempts.

## Tools, isolation and memory gate

Existing local Python readers/lexers, XML/data parsing, SQLite read-only
queries, SHA256 and PE/file inspection were reused. Ghidra **11.0.3 PUBLIC**
from the read-only `civ5-c2` tools installation ran headlessly on a **copy**
of the earlier C2f UI project inside this worktree. Java was Microsoft
OpenJDK **17.0.19**. Maximum heap was **3 GiB**, CPU limit 2, with own cache,
home and temporary directories. No Ghidra auto-analysis or target binary
execution was requested. All private artifacts stayed in ignored analysis
storage; no addresses, instruction listings or decompiled implementation
were transferred into `client/spec`.

The specified free-commit check preceded every Ghidra invocation. All 15
admissions exceeded **6,144 MiB**; the minimum was **6,393.17578125 MiB**.
There were **zero memory-gate waits**, no killed process and no monitor
process. No process expected to exceed 1 GiB was started outside that gate.
All analysis invocations completed. No game, engine, launcher, capture or
native acceptance run was performed; no CEG work or live-process memory
inspection was performed. No download, push or merge was performed.

## Source-analysis limitations

The graph is complete for the explicitly declared XML/addin candidates, not
for the unobserved native application lifecycle. Hidden/deferred declarations
are recorded separately from actual creation and final visibility. Inherited
hide and source-walk postorder are source facts. Neither is a native trace.

The asset envelope traverses conditional hidden contexts and literal callback
references, plus cached atlas/icon-font rows. Common-art ranking and duplicate
import/include selection remain qualified; runtime generated names and native
file opens are not proven covered. Header formats do not establish decoding,
residency, blending or GPU lifetime. New formats outside the measured envelope
remain a measurement gate rather than a claim that none can occur.

Callsite collection uses the existing lexical parser and file-level aliases,
not an executed Lua VM or interprocedural flow proof. A symbol registration
does not prove compile-time feature inclusion or first-frame use. The core
ledger retains methods and enum/member reads separately; receiver gaps can
include Lua/control false positives. The EXE/event ledgers retain callbacks
that may run only later. The phase labels make no runtime reachability claim.

CL1 is historical original-client evidence. Its 340 client-only native
entries are preserved with initial/session external counts, not relabelled
as 340 HUD requirements. Shared calls can matter. Its initial interval
includes automatic saved AI turns, and later samples include other screens,
orders and shutdown. No one-to-one C++/Lua/HUD attribution is inferred.

## Verification and delivery meaning

The required validator self-test passes: **34 synthetic family sets, 36
rejection cases**. Schema/reference validation passes: **34 families, 791
vectors**, consisting of the **707 unchanged originals plus 84 C4 vectors**.
Computational C4-PROGRESS has 23 and C4-TEXTBUTTON has 10; every provider
family has at least three. Original vector-file byte hashes were retained
for comparison. The permitted validator change only extends family/rule
registration and selects the correct profile asset manifest.

Final artifact checks verify JSON/reference indices, declared totals, file
size caps, original vectors, protected input identities and allowed paths.
All 2,657 asset identities were rehashed against the installation, as were
the callsite/boundary source records and both original saves plus their copies.
The largest new specification is 674,035 bytes, below 1 MiB.
These checks do not execute UI code. The four local delivery commits separate
the HUD contract/assets, families/vectors, core boundary/handoff and this
provenance/unresolved report. Exact final commit IDs are in the owner status;
the last commit cannot cite its own hash within its contents.

The first-pass result remains **PARTIAL for runtime conformance**: actual
visible/hidden counts, source winner trace, full engine event sequence,
first-frame call set and P2 reference pixels require the proposals in
`c4a-unresolved.md`. M2 scope membership is declared in advance; physical
geometry, target phase and independent translucent compositing remain gates.
No runtime PASS, repeat-load PASS, full compatibility or M2 acceptance is claimed.
