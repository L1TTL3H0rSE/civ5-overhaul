# C7c — M4 window contracts and the C4o M2 tail

**ANALYST under mandate decision 22 / 14a. Implementers receive `client/spec` only.**
Launch base: `e3c2b87d39cd430b8f4e641133ee3b10b6cdae5f`, branch `codex/C7c`.
This is static/source/DATA qualification. No game, engine, localization DLL,
original Lua runtime or client preview was executed. CL9 and C5d are concurrent;
their unmerged capabilities are not assumed. The launch checkout documents
CL5–CL7; the requested CL8 top sections were absent.

The contract covers four save/load contexts, twelve mandatory-choice contexts,
ten splash/turn contexts, four M2 rows and five supporting contexts. These are
conditional windows, not a prediction that all occur in H130→H140. M4's canonical
start, ten counted human returns, frozen M4-P1 policy, parity checks, private v2
format and exact reload remain [the existing M4 contract](m4-ten-turns-contract.md).

## Source and evidence boundary

[c7c-sources.json](c7c-sources.json) seals Lua and XML candidates independently,
selected C4j owner-nine-active winners, evaluated addin companions and recursive
include order. Original bytes have SHA-256 identities; cited lines normalize
CRCRLF/CRLF/CR to LF. This DATA reconstruction uses the C4j ordered mount/query
rules and C4l secondary Modding-index identity. It does not assert a new original
activation trace. GenericPopup includes all 21 matching paths, with no secondary
match. CityView's unmatched IntrigueHelper is in the inactive Beyond Earth branch.

The selected EUI **ProductionPopup is intentionally empty**; CityView handles
CHOOSEPRODUCTION. PuppetCityPopup is an included GenericPopup fragment without
its own XML. CP player/city event contexts use evaluated InGameUIAddin companions,
not a guessed global basename winner. DebugMode_Panel and RelationsPanel are
request labels; their concrete sources are DebugMode and DiploRelationships.

Every normative rule in the accompanying C7c families names CORPUS,
CORPUS-public, DATA, BINARY plus area ID, or UNKNOWN plus proposal. BINARY evidence
is behavior derived from the hash-bound target, never implementation source.
No address, native offset or decompiled code is supplied to implementers.

## Save, load and autosave

[c7c-save-providers.json](c7c-save-providers.json) gives argument conversion,
result count/shape, missing/error behavior and source sites for every reached
UI/Steam/Modding/PreGame call in the four contexts and their include closure,
plus the direct load entry and Path filename helper. Header fields are integral
Lua numbers or strings as listed; Lua 5.1 has no separate integer value type.
[c7c-windows.json](c7c-windows.json) supplies the UI state transitions.

SaveMenu validates **bytes**, not Unicode categories: empty/all ASCII spaces,
bytes below32 and its explicit punctuation list fail. It does not trim, reject
Windows device names or establish private-root containment. Enter in the edit
callback still invokes OnSave after updating the disabled button. Existing
nonempty names compare through Locale.ToUpper; the last matching row wins.
Explicit overwrite/delete confirmation is preserved. A native zero-result
save call, false CopyLastAutoSave result or closed menu does not prove persistence.

The native file-list wrapper returns N and writes keys **0…N−1** without clearing
old tail entries. It uses nonrecursive Windows enumeration order and excludes
directory/hidden/system entries. Both selected menus use ordinary `ipairs`.
Consequently a fresh one-file table has no row under that consumer. This static
adapter/source discrepancy is explicitly **Q-C7C-FILELIST**: later capture must
record raw keys, return count and visible rows before anyone claims original
UI acceptance or silently normalizes the provider to one-based indexing.

Header parsing with one argument is local. With a second argument present,
the examined native optional-Boolean helper reads argument **1**, so a path
string selects cloud even when argument2 is false. A failed parse returns zero
values. Local required-DLC rows have Version/Title/DescriptionKey; cloud DLC
rows omit DescriptionKey. Required-mod rows use ID; header ActivatedMods uses
ModID. Local modification time returns high32 then low32 FILETIME; comparison
is unsigned64. A save preview is civ/map art and metadata, not a screenshot.

LoadMenu's SP answer is **Events.PlayerChoseToLoadGame(path[,true])**, not a
direct UI.LoadSaveFile call. Invalid/mismatched headers and compatibility status
block Start. Status1 has an absent tooltip key in the source, so it can reach
a checked-localization error; no invented error key hides that gap. LoadScreen
suppresses popup delivery until its authorized completion/Continue path, then
emits LoadScreenClose, unpauses and releases suppression in source order.

Cloud has ten sparse slots and distinct absence/failure paths. Native APIs do
not establish a uniformly graceful no-Steam fallback. M4 uses its **PRIVATE**
v2 root. The own client must expose unsupported cloud capability honestly; no
owner save folder or Steam write is authorized by this contract. Preserve the
original cloud toggle/control flow as a conditional capability, not a fake
successful upload. Native `.Civ5Save` parsing is not the private v2 parser.

The existing [C7-AUTOSAVE](contracts/c5c-autosave.md) remains authoritative:

* Ordinary SP saves require enabled autosave, interval>0, no PBEM and
  absoluteTurn modulo interval=0. Initial takes its own branch.
* Names use AutoSave_Initial_, AutoSave_Post_ or AutoSave_, then the DLL's
  save-formatted calendar string and `.Civ5Save`; no leader or host-clock prefix.
* Ordinary retention deletes only currentTurn−interval×kept when positive,
  using the same phase prefix, **before** writing. It is not global mtime eviction.
* Initial rotation removes `0ldAutoSave*` from prev, copies current matches
  there under `0ld`+basename, deletes current matches, then writes Initial.
  These original steps are not atomic.
* SP Post requests occur at first-alive-player deactivation. The examined Pre
  request is network-only; neither implies a healthy human checkpoint.

The owner config still says interval2/keep20. M4-P1 continues to publish private
v2 autos after completed rounds2/4/6/8/10 from H130 and retain at most20 only
after successful publication. Log native request phase separately. Quicksave
uses the loaded QUICKSAVE define (examined candidates: QuickSave), not a new
leader/date naming policy. Failed private writes keep the previous checkpoint
and a visible error; native silent failure is not a client success contract.

## Unicode case and GameMenu row104

CL-C4O-CASE now has a bounded static expansion. Locale.ToUpper/ToLower construct
`{1: upper}` / `{1: lower}`, pass one string argument and render form1. The
argument can resolve a current-language text key before transformation. The
localization DLL converts UTF-8 through UTF-16 and applies its embedded ICU
full-string case mapping with the formatter's active locale, then returns UTF-8.
It is neither ASCII-only nor a Windows-current-locale operation, and it does
not normalize Unicode.

Qualified behavior includes Cyrillic/Ё, sharp-s and ligature expansions,
Greek final sigma context, supplementary Deseret letters, root dotted-I,
Turkish/Azeri and Lithuanian special casing. The old embedded table leaves
later Georgian Mtavruli and Cherokee-small codepoints unchanged; a modern
language runtime's default case function is not an identity-preserving substitute.
The C7c case vectors bound exact examples; malformed UTF-8/NUL, arbitrary locale
switching and every Unicode version difference remain a separate measurement.
CL9 still owns implementation and matching core formatter receipts.

## Mandatory choices and answer ownership

The window matrix gives payload fields, producer, selected providers, original
answer, `player_v1` tuple or named gap, Escape/Close semantics, priority and
semaphore/Shown/Processed ordering **per context**. The call inventories retain
source spelling, including local helpers; they do not infer runtime receiver
types from names. Current native legality and the shared audited command
boundary remain the authority. Close/Processed never resolves a pending choice.

Research/free/stolen research, exact production flags, policy/branch/tenet,
ideology, pantheon/reformation, founding/enhancement, player/city events and
Congress vote/abstain tuples map to documented CL5 commands. CL7 supplies unit/
building purchase and annex/puppet/raze/liberate. Free and faith great-person
answers, OCC disband, project purchase and extended-game continuation still
need named CL9 commands. Do not replace them with a nearby command or direct setter.
Congress vote entries are a sequence of audited commands, not an invented
atomic transaction; stop and refresh after a failed command.

The source differences are material: pantheon and reformation share one popup
but Data2 selects different belief lists; religion Return does nothing; the
faith great-person source has no Escape/Close handler; free-item eUtmost=68
differs from InGameUtmost=62. Production acknowledges before selecting CityView.
Capture needs all five extended integers, already covered by C5c transport.

## Splashes, turn progress and M2 tail

[c7c-popup-data.json](c7c-popup-data.json) supplies numeric priorities and the
ordinary end-game producer. Reuse C5c's descending unsigned context queue,
new-before-old equal priority, suppressed/duplicate native requests and
Type-specific acknowledgement. Source-local ordering does not prove a global
cross-channel frame order. EndGameShow is its own typed event and has no
SerialEventGameMessagePopup Shown/Processed handshake.

Wonder/era/discovery/GP/tech/golden-age/event cards and their zoom/fade controls
stay 2D. Optional map focus/FX uses the world provider; it is distinct from
closing a card. Leader movies, 3D world/city scenes and combat cinematics keep
their separate line. AI progress preserves unmet-player privacy and its fade
lifecycle; it does not advance or acknowledge the engine turn.

[c7c-tail.json](c7c-tail.json) contracts all four requested M2 rows: TextButton
SetText updates measured control bounds before stack layout; eligible Denmark
Pak supplies the color atlas; successful owner-mod art reload uses flags2 and
normal profile percentages (currently1.0/1.0); tourism passes float hundredths
to localization. Pixel acceptance, actual final art mode and CL9's exact tourism
rerun remain unclaimed. Other C4o runtime-only questions retain their proposals.

The isolated `--suite c7c` validates declarative vectors and provenance coverage.
It does not execute UI/engine behavior or certify the ten-turn scenario.
Read [C7c handoff](c7c-handoff.md), [unresolved proposals](c7c-unresolved.md) and
[provenance](c7c-provenance.md) before treating any bounded contract as accepted.
