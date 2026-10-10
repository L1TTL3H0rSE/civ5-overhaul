# C3b independent C++ / Win32 / D3D11 client

**First visible unchanged MainMenu frame achieved; overall M1 remains PARTIAL.**
The own client displays the original industrial background, Brave New World
logo, seven menu buttons and version `1.0.3.279` at 3840×2160 / scale 2.
FrontEnd.lua and MainMenu.lua complete top-level execution. The shown MainMenu
handler stops at the uncontracted `PreGame.LoadPreGameSettings`; 26 of 45 eager
contexts still fail. All **202 diagnostics** remain in the capture, including
hidden screens. This is an implementation result under declared synthetic
provider inputs, not original-client reference acceptance.

C++/D3D11 remains the working spike under decision 35. `client-bevy/` was not
extended. See [C3b evidence](../stand/evidence/c3b-m1.json),
[report](../host/REPORT.md), [ordered contract handoff](spec/m1-main-menu-contract.md)
and [remaining analyst scope](spec/c2b-unresolved.md).

## Build and prepare inputs

### C3c cold profile

`python client/tools/c3c_profile.py` retains the C3b mount declarations and
freezes `client/out/c3c-profile.json` (`C3c-cold-menu-profile-1`). The separately
named `C3c-debug-snapshot-runtime-fixture-v1` is **owner parity NOT VERIFIED**.
`database`, `localization`, and `history` identify hash-checked immutable DATA
copies under `client/out/data`; `data_reads` retains all original source hashes.
`settings.UserSettings` contains the bounded INI inputs, `advanced_settings`
the five history tables, and `file_availability` the declared map-file checks.
`pregame_bounds` and `initial_pregame` describe the open-VP computational fixture,
including all 64 slots; they do not identify the installed DLL's runtime state.

`provider_state.committed_options` and `cached_options` are separate objects.
Getter names without `_Cached` are their keys. INI fields retain their types and
units; missing fields fail preparation. The fixture sets fullscreen index **2**
in its complete ordered three-mode `mode_list`; the owner's persisted **146**
is retained only in `provenance.persisted_FSResID`. `desktop` comes from current
GetSystemMetrics, separately from modes/client size. AA/leader/GPU capabilities,
cache equality and absent SMTP credential are explicitly named fixture inputs.
Owner credential presence remains UNKNOWN; no secret is serialized. Native
mode/cache/DLL/live-FrontEnd captures remain the C2c measurement gates.

Run from the repository root in PowerShell:

```powershell
python client/build.py
client/out/client.exe --self-test
python client/tools/m1_profile.py --inputs client/m1-inputs.json
```

Builds offline with the existing LLVM 19 / VC9 / SDK 7.0 toolchain, installed
AMD64 VC90 CRT, system D3D11 and `d3dcompiler_47.dll`. Defaults use sibling
`civ5/toolchain`, our own `civ5-r10/host/out/x64/r1_lua.{lib,dll}` and VP Lua51
headers. No Firaxis binary is opened, linked or loaded. Override existing local
paths with `--toolchain`, `--lua-dir`, `--lua-include`; no download is needed.

Before **each compiler/linker invocation**, the builder queries free system
commit using the task's PowerShell CIM expression. Below 6144 MB it records a
60-second wait and retries without killing processes. The renderer applies the
same gate before each runtime shader compile. Logs are in
`client/out/memory-gates.jsonl`; this run recorded 180 checks, minimum
13084.14 MB, **zero waits**. `build.json` records commands, exits and hashes.

[Input declarations](m1-inputs.json) identify eligible descriptors/order,
Expansion1/2 skin chain, base FPKs, override flags, active mod records, map
roots, graphics modes/capability and absent-session network state. They are
explicit implementation assumptions, not owner-session measurements. The
profile builder derives DATA identities through our loaders and writes
`client/out/c3b-profile.json`. Use `--install` / `--mods` on the profile builder
for different input roots, and pass those same roots to the client.

The current profile registers 23 eligible descriptors and six UI/import mounts;
Assets contains 2156 indexed entries. Expansion FPKs belong to their DLC mounts.
UI lookup uses normalized basenames, including packed entry names, and reverse
priority traversal. Includes preserve reverse mount traversal and each supplied
index order without cross-mount deduplication. Mod imports require matching
Activated and ImportIntoVFS state; cached last-game Enabled flags do not mount
mods. Source winners and within-mount order remain MEASURE-C2B-LOAD.

The builder copies the mod database and three named user stores beneath
`client/out/data` / `client/out/userdata`. Existing copies are retained and their
hashes recorded. `Modding.OpenUserData` writes only to a guarded path under
`client/out`; it never opens My Games for writing. This M1 run created/wrote no
store values; original and copied database hashes remained unchanged.

## Capture M1

```powershell
client/out/client.exe --install "Z:\SteamLibrary\steamapps\common\Sid Meier's Civilization V" --mods "C:\Users\Maks\Documents\My Games\Sid Meier's Civilization 5\MODS" --profile client/out/c3b-profile.json --m1 --screenshot client/out/m1.png --dump-tree client/out/m1-tree.json --dump-providers client/out/m1-providers.json
python client/tools/m1_report.py
```

Screenshot mode provides no hover/click stimulus, saves the exact backbuffer and
exits. Exit **2** means output with explicit unresolved behavior; exit 1 is fatal.
Exit 0 would still mean rendered, not reference-verified. Without `--screenshot`,
the own window runs until closed. This command never launches the game/engine.

- `m1.png`: actual first frame with background, logo, central frame, seven
  buttons and version. No debug band replaces or obscures the menu.
- `m1-tree.json`: logical/physical rects, visibility, ownership, chrome,
  initialization, top-level Lua failure flags and selected context sources.
- `m1-providers.json` / `m1-calls.json`: every observed call with arguments,
  result/arity or diagnostic; member-lookup failures and show/hide callbacks.
- `m1-provider-state.json` / `m1-provider-effects.json`: declared/current state,
  activation request, cursor state and event/store/backend effects.
- `m1-missing.json`: all 202 diagnostics; failed eager contexts remain included.
- `m1-lua.json`: all 115 paired/include attempts with source hashes and completion.
- `m1-mounts.json`: ordered eligible mounts, root index, assumptions, complete
  IncludeFileList, selected companions/hashes and all source reads, including
  same-source font/texture index DDS companions.
- `m1-assets.json`, `m1-include-list.json`, `m1-unresolved-includes.json`:
  read identities, actual enumeration and unresolved include candidates.
- `m1-profile.json`: measured client pixels/device, shader compiler and clock.
- `m1-comparison.json`: reproducible individual comparison of all 27 C3 labels,
  new labels, failed eager contexts, visible controls and artifact hashes.

## Verification

```powershell
python client/tools/run_vectors.py
client/out/client.exe --loader-tests --install "Z:\SteamLibrary\steamapps\common\Sid Meier's Civilization V" --mods "C:\Users\Maks\Documents\My Games\Sid Meier's Civilization 5\MODS" --profile client/out/c3b-profile.json > client/out/loader-results.json
python -m unittest discover -s client/tools -p 'test_*.py'
python client/tools/contract_vectors.py --self-test
python client/tools/contract_vectors.py
```

**291 PASS / 0 FAIL in all 21 families**, including
`C2-TIME.promotions-expired` after unchanged MainMenu.lua completes. Expected
values remain exclusively in Python; the executable receives only family,
IDs and input stimuli. Missing results and failures are never skipped.
`--family` is a diagnostic subset and overwrites the summary; use a full run for
acceptance of this bounded corpus. Results are in `client/out/vectors/summary.json`.

The ENV fallback vector explicitly asks for supplied core providers. Its small,
nonempty isolated fixture is declared in the Python stimulus and runs the real
EUI include files; it is never installed into M1. Instance vectors run the real
InstanceManager pooling code with original template DATA. Initialization and
programmatic check/slider/text changes do not invoke input/persistence handlers.

Native loader checks: **728 PASS** (147 packages, 441 entry digests, 117 DDS
headers, 12 ggxml, 11 reconstructed tile digests). Pixel decode is independently
**104 PASS / 13 UNSUPPORTED**; header PASS does not imply display support.
C1 tile digests retain C1's zero-transparent convention; rendering uses C2's
ordinary tile-zero sampling. **38 Python tests PASS**; schema checks cover
21 families/291 vectors and 26 rejection cases but are not behavior tests.

Additional own-provider probes returned 10 actual installed listings and 29
map records, idle download table and zero install results. Nonempty CanEnableMod
and an unsupplied valid-map preview report UNKNOWN. A malformed disposable
store returns zero results plus its SQL diagnostic. These probes do not claim
that blocked eager M1 callers ran or establish original failure semantics.

## Remaining boundary

All 45 eager contexts are attempted: 19 paired completions / 26 failures;
70 include attempts: 13 complete / 57 failed. Totals are 32 completed / 83 failed
chunks, versus C3's 30 / 65. Includes now reach the real EUI core 20 times and
stop at `Map.GetPlot`; the deeper errors explain the increased cascade counts.
Diagnostics fell from 575 to 202. The full 27-label table is in the evidence.

Next analyst contracts concern OptionsManager cached values, PreGame settings
and civilization slots, Game/Map exposure with DB/GameInfo/GameDefines data,
LuaEvents mod-browser producer semantics, and the missing VPUI description key.
DB/GameInfo data calls are not yet reached in M1. The MainMenu shown callback
fails before posting RestoreUI; later navigation is NOT RUN. No empty database
or removed Game table bypasses these branches.

Plain-space wrapping is implemented. Twenty-two missing localization arguments,
one non-ASCII wrap and one XML inline-markup case remain, along with
ContentSwitch's inline SetText markup and eight obscure EditBox cases.
Interactive typing/IME, check/slider/dropdown payloads, ScrollAnim pixels,
degenerate scroll geometry, cold DLC reload order, live online state and
cross-context MapModData identity remain the documented UNKNOWN measurements.

Straight-alpha blending, glyph composition, raster edges/sampling and QPC
seconds are own-client candidates pending the reference gates. No Astra session,
reference screenshot/pixel comparison, interactive acceptance, game/engine run,
installation, download, push or merge was performed. IMPLEMENTER role boundary
14a was respected: no private analyst artifacts, `.env`, Firaxis EXE/DLL or
protected input changes. Final review was a combined implementer/Ponytail
self-review, not independent acceptance.
