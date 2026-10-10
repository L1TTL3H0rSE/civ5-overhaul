# C3 independent x64 client spike

**Status: PARTIAL. M1 is not achieved.** The own process builds offline, renders
the installed background and bitmap-font diagnostic overlay at 3840Г—2160,
and executes the unchanged selected XML/Lua. MainMenu stays hidden because
`UI.GetVersionInfo` and `UI.CheckForCommandLineInvitation` have no behavior or
default in the supplied contracts. These accesses raise Lua errors; no successful
provider response is invented. See [stack decision](DECISION-stack.md),
[C3 evidence](../stand/evidence/c3-m1-spike.json), and [report](../host/REPORT.md).

## Build

Run commands from the repository root in PowerShell:

```powershell
python client/build.py
client/out/client.exe --self-test
client/out/client.exe --probe --screenshot client/out/probe.png
```

Requires the existing LLVM 19 / VC9 / SDK 7.0 toolchain, the installed AMD64
VC90 CRT, and the system `d3dcompiler_47.dll`. No network/download path exists.
The build defaults to the sibling `civ5/toolchain` and the existing **our-host**
`civ5-r10/host/out/x64/r1_lua.{lib,dll}`; the VP Lua51 directory supplies headers.
Only the Lua DLL is copied into `client/out`; no gamecore is linked or loaded.
Paths can be changed without editing source:

```powershell
python client/build.py --toolchain C:/path/to/toolchain --lua-dir C:/path/to/our-host/x64 --lua-include C:/path/to/Lua51/include
```

`client/out/build.json` records commands, exits, elapsed time, source hashes and
executable/Lua hashes. Build products, logs, screenshots and game-derived output
remain ignored under `client/out`. The toolchain/Lua artifacts must remain
available locally; this task did not vendor or download them.

## Run M1

```powershell
client/out/client.exe --install "Z:\SteamLibrary\steamapps\common\Sid Meier's Civilization V" --mods "C:\Users\Maks\Documents\My Games\Sid Meier's Civilization 5\MODS" --m1 --screenshot client/out/m1.png --dump-tree client/out/m1-tree.json
```

The captured physical client is 3840Г—2160, logical 1920Г—1080, scale 2. Screenshot
mode supplies no hover/click stimulus and exits after capturing the backbuffer.
**Current exit code: 2**, meaning an output was produced with explicit missing
behavior. Exit 1 is a fatal failure. Exit 0 would still mean вЂњrendered, not
reference-verified.вЂќ Without `--screenshot`, the own window runs until closed.
Only this window receives our input routing. The game is never started.

Output:

- `m1.png`: actual backbuffer, currently the industrial background plus a red
  diagnostic band. There are **no menu buttons or Civ5 logo visible**.
- `m1-tree.json`: XML control IDs, logical/physical rects, visibility, active
  popup state, initialization/Lua-failure flags, requested textures, text, fonts and selected context sources.
- `m1-missing.json`: every observed unsupported behavior with context and reason.
- `m1-calls.json`, `m1-lua.json`: API calls and attempted/completed paired/include
  chunks. All 45 eager context instances are attempted; failures are retained.
- `m1-assets.json`, `m1-include-list.json`, `m1-unresolved-includes.json`:
  selected paths/hashes and the explicit candidate include snapshot.
- `m1-profile.json`: measured client pixels, device, shader compiler and clock.

The VFS uses C2's **conditional** M1 sources and visible texture identities,
with basename normalization. Identical-content aliases are interchangeable for
this snapshot; unresolved differing candidates fail. It does not use C1 rank
as native precedence. Source bytes matching the M1 manifest are hash-checked.
Native mounts/skin order and include enumeration remain MEASURE-LOAD. MODS is
an input root, not an automatically activated FrontEnd overlay. The read-only
English localization DB is found at `MODS/../cache/Localization-Merged.db` and
read through our SQLite loader using the system `winsqlite3.dll`.

## Test

```powershell
python client/tools/run_vectors.py
client/out/client.exe --loader-tests --install "Z:\SteamLibrary\steamapps\common\Sid Meier's Civilization V" --mods "C:\Users\Maks\Documents\My Games\Sid Meier's Civilization 5\MODS" > client/out/loader-results.json
python -m unittest discover -s client/tools -p 'test_*.py'
python client/tools/contract_vectors.py --self-test
python client/tools/contract_vectors.py
```

The runner evaluates **all 190 vectors**, prints PASS/FAIL for each and exits
nonzero on any failure/missing result. Expected values stay in Python: the
executable receives only IDs, family and stimuli. Native UI/Lua methods execute
the fixtures; include-order fixtures use in-memory instrumentation chunks,
not patched game scripts. Results are in `client/out/vectors/summary.json`.
`--family C2-TEXT` selects a diagnostic subset; it is not a full-suite result.

Current behavior result: **189 PASS / 1 FAIL**. The failure is
`C2-TIME.promotions-expired`: the unchanged MainMenu's promotion function is
not reached after its provider failure. It is not silently skipped. The C2
schema validator is a separate check and does not test UI behavior.

Native C1 checks: **147 FPK packages, 441 entry digests, 117 DDS headers,
12 ggxml records and 11 reconstructed tile-page digests PASS**. DDS pixel
decoding runs for 104/117 samples; 13 report UNSUPPORTED (numeric float/FIC or
unresolved masks). Header PASS does not make these displayable. Supported
base-level formats are A8, BGRA8, L8/L16, DXT1/3/5 and the derived D3DFMT_36
interpretation. Synthetic tests also check DXT blocks, truncated data, JSON/XML
rejection, duplicate XML attributes, font fallback, hashes and geometry.
The C1 tile digest explicitly uses C1's zero-transparent measurement convention;
runtime rendering uses C2's ordinary tile-zero sampling.

## Implemented boundary and limits

The core implements the bounded contracts for Context/Grid/Box/Image/Label/
Button/GridButton/TextButton/Stack/Container, basic ScrollPanel anchoring,
static final AlphaAnim/SlideAnim, context loading, palettes/styles, text metrics,
nine-slice drawing, lifecycle, mouse clicks, popup queue and update forwarding.
Lua contexts share one Lua 5.1 runtime with separate threads/environments and
Controls; library proxies reject writes. SystemUpdateUI has queued/immediate
dispatch and retained subscriptions. Unknown external APIs raise errors.
Game/Players/Map expose an explicitly absent-gamecore marker and reject access;
none was reached before the current earlier blockers, so M3 call coverage is
**NOT RUN**, not вЂњno gamecore APIs needed.вЂќ

The task's requested Instance factory cannot be completed from these contracts:
`ui-unknowns.md` still lists C2-INSTANCE's lookup, output-table and ownership
semantics as unresolved. CheckBox, Slider, PullDown/EditBox, scrolling internals,
EUI MapModData identity, content/Steam/mod/pre-game providers and inline text
markup likewise remain unsupported. Their hidden initialization is attempted
and errors are logged; hiding a screen does not count as implementing it.
Word-boundary wrapping beyond the specified unbroken-word cases fails explicitly.
LuaEvents/GameEvents producer semantics are not silently equated to system events.

Straight-alpha blending, glyph-layer composition, raster edges and sampling
are rendering candidates pending the C2 pixel gates. Our QPC seconds are the
client driver's explicit delta; original cadence/units are unverified. Animated
hover phases, IME, keyboard focus/capture, reentrant teardown and general VFS
mount changes are outside this spike. No reference screenshot/comparison,
game launch, engine run, installation, download, push or merge was performed.

Self-review only, using Ponytail; no independent acceptance. Further M1 work
needs analyst/owner-supplied public provider and Instance/bridge contracts,
followed by the separately authorized Astra reference capture.
