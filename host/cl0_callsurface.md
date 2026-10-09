# CL0 measurement patch

`vp_callsurface.patch` is **measurement-only**, outside the nine production patches and
their apply order. Never add it to an install recipe. The owner requested a separately
installed measurement DLL for Astra, followed by restoration by Fable.

Source: `civ5-vp-cl0`, branch `codex/CL0-vp`, V2 `fc377593` plus the unchanged
`vp_unit_name_lifetime.patch`. Apply the latter first; no x86 port was necessary. Then:

For a clean V2+lifetime source tree, check/apply using the absolute patch path; for the
already patched CL0 tree, run only the build command:

```powershell
$measurementPatch = (Resolve-Path host/vp_callsurface.patch).Path
git -C ../civ5-vp-cl0 apply --check $measurementPatch
# git -C ../civ5-vp-cl0 apply $measurementPatch  # only on the clean prerequisite tree
python host/vp_state_build.py --source ../civ5-vp-cl0 --toolchain ../civ5/toolchain --out host/work/cl0/build-r2
```

The CL0 source tree is already patched. Do not reapply to it or touch `civ5-vp-v1`.
The recipe is the local LLVM19 x86 Release recipe, with the existing four-job cap.
Build output is copied to `host/out/cl0/CvGameCore_Expansion2.dll`; all inputs and its
SHA256 are bound by `host/work/cl0/build-manifest.json` and the evidence receipt.

## What is counted

- **1,104 C++ interface method definitions**, including overloads, in `CvDll*.cpp`.
  The source audit matches `DLLCALL` declarations against definitions. Its sole orphan
  declaration, `CvDllPreGame::smtpHost`, has neither implementation nor public ICv slot;
  it is explicitly excluded. Signatures distinguish overloads.
- **3,471 Lua binding names**, including the Method tables and nine explicit closures
  (Fractal and iterator auxiliaries). One central `CL0_LUA` macro/template forwards the
  original function pointer, unchanged arguments/results and closure upvalues. No Lua
  implementation function was hand-instrumented. Catalog entries behind inactive
  preprocessor branches may remain zero; zero also means a binding was never invoked.
- **One export**, `DllGetGameContext`, matching the `.def` file.
- **406 C++ helper definitions**, separately labelled `cpp_helper`, so constructors,
  destructors, reference counting and internal helpers do not inflate the ICv count.

Every row has cumulative count and first/last observed game turns; uncalled entries have
count 0 and turns -1. `cpp`/`export` additionally report **external_count** and its turn
range: the machine caller return address is outside this gamecore's mapped extent.
`count` includes internal calls. Wrappers and the export are noinline and disable tail
calls, preventing a forwarded internal call from inheriting the outside return address.
The DLL queries only its own mapping bounds; it neither inspects nor hooks exe code.
External means another module in this process, including the client's supporting DLLs.
Lua counts include map generation and gameplay scripts as well as UI scripts; they do
not identify individual Lua contexts. First/last turn use `CvPreGame::gameTurn()`, including
turn 0 before loading. No game getter, RNG, command, or serialized field is changed.

Counters are aligned 64-bit atomics; no counter lock can survive a terminated thread into
`DllMain`. A report is a per-counter snapshot, not an atomic snapshot of all game threads.
An overlapping report produces an explicit debug error and missing snapshot, which fails
acceptance. Runtime logging uses the existing `LOGFILEMGR` with `kDontTimeStamp`.

## Allocations and reports

Global scalar/array new/delete (including nothrow), the direct malloc/free pair in
`CvTechClasses.cpp`, and the interface-wrapper private heap are separate families.
New/delete retain the VC90 CRT heap and new-handler retry; byte counts use `_msize` or
`HeapSize`, not headers prepended to allocations. A successful private `HeapDestroy`
accounts for its remaining tracked live volume as one bulk release. Placement new,
aligned FireWorks allocations and calls wholly inside imported libraries are not intercepted.
The existing `/FORCE:MULTIPLE` recipe intentionally selects these module-level new/delete
definitions ahead of FireWorks/CRT duplicates; actual nonzero counters verify selection.

Live/peak/allocated/freed bytes and allocation/free/failure/bulk-release counts are reported.
**Cross-module allocations/frees can drift live bytes in either direction.** Shutdown is
before CRT static destruction; residual live bytes are not a leak finding. This is allocation
call-site volume, not all gamecore-owned memory or an attribution of MEM_PRIVATE to the DLL.
The fixed catalog/counter arrays and report IO add measurement overhead; recorded elapsed
milliseconds include that overhead. No RPC timing or uninstrumented-client speed is measured.

The global turn transition writes a JSON/text pair after `incrementGameTurn`; DLL detach
writes a shutdown pair after singleton cleanup. The next absolute game turn and relative
`turn_end_sequence` identify completed rounds. Build ID: **cl0-fc377593-20261009-r2**.
Names: `<build-id>-pid-<pid>-snapshot-<sequence>-turn-<turn>-<turn_end|shutdown>.json/.txt`.
Game location: My Games Civilization 5 `Logs`, the same manager as `CustomMods.log`.
Host location: directly in the run's `--out` directory. Keep every report, not only the last.

## Reverse direction and acceptance

`python -m host.cl0_inventory --source ../civ5-vp-cl0 --out host/work/cl0/reverse-surface.json`
lists DLL→exe declarations beside actual `host.cpp` implementations and existing policy noops:
**static upper bound / already implemented**, not dynamic call counts. The current interfaces
have 432 declarations (110 implemented, 47 policy noops, 275 unsupported); the deprecated
UI has another 148. Inherited identity methods and the argument object's virtual destructor
are separate. DatabaseUtility/NetMessageHandler are returned by the DLL, so are counted in
the forward surface; this source has no ICvLocalizationUtility vtable. Imported libraries
remain a separate boundary, with P3.4 as historical context.

Run `python -m unittest host.test_client_memmap host.test_cl0_probe -v`. Native qualification
uses `host.cl0_probe`: two V2 and two instrumented fresh processes on the unchanged city
fixture, all nine PATHS at all checkpoints and complete gameplay journals compared exactly.
A separate ten-turn fixture run captures the headless surface. Shared x86 mutex + wildcard
process inventory + `stand.pipeline.engines_running` gate every launch; nothing is killed.

The client list minus the headless list gives the **observed additional surface** for those
two workloads. It is not the complete client specification. Original-client memory, UI,
callback reentrancy, marshalling, pointer ownership, other saves/modes, and IPC feasibility
remain NOT RUN. Follow `host/work/pipeline/CL0/game-session.md` for the separate Astra task.
