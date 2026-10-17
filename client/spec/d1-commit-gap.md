# D1 — the system commit charge that belongs to no process

Track D1 (diagnostic, analyst), measured 17 Oct 2026 21:29–23:36.

- **Machine:** the owner's, 32 GiB RAM.
- **Pagefiles:** C:\pagefile.sys 1 GiB fixed; Z:\pagefile.sys system-managed, at 16 880 MB.
- **Boot:** 15 Oct 21:26.
- **Constraints:** no elevation, no installs, no downloads.
- **Scripts:** `client/tools/d1/`.
- **Raw logs (outside git):** `E:\civ5-d1-20261017\d1\`:
  - `samples.jsonl`: 30 s series.
  - `snap0.json`: first full snapshot.
  - `exp\*.jsonl`: experiments.
  - `named0.jsonl`: named-section scan.

## Verdict: not ours (high confidence)

The gap is **shared commit**: pagefile-backed Section objects. Almost all of them are held by `runSW.exe`.

**What runSW.exe is:**
- The LocalSystem service **`RunSwUSB`**, binary `C:\Windows\runSW.exe`.
- Version info: product "runSW Application", 1, 1006, 202, 2018; file dated 19 Aug 2019.
- It is the USB-mode switcher from the Realtek driver package for the **TP-Link Wireless MU-MIMO USB Adapter**.
- That adapter's PnP status is currently *Error*.

**How it leaks:**
- About every **2.27 s** it calls `CreateToolhelp32Snapshot`; the binary imports it together with `Process32First/Next`.
- It never closes the returned handle.
- A Toolhelp process snapshot is a SEC_COMMIT pagefile-backed section of about 568 B per running process: 248 KiB with ~440 processes.
- The section is charged to system commit until its last handle closes. It is never charged to any process's private bytes, which is why the gap belongs to no process.

**Size of the leak:**
- Rate: ~1 630 handles/h × ~210 KiB ≈ **330–390 MB/h, ~8–9 GB/day**.
- The rate is independent of our activity.
- At 23:36 runSW held 81 454 Section handles. Shared commit was 16 363 MB; the tracker-style gap was 18 053 MB.

The **physical** cost is small. The pages were written once, unmapped, and now sit compressed in the Memory Compression store (working set 2.65 GB). The pagefile is unused and available memory stays high. The cost is almost purely commit, which is the symptom measured on 17 Oct.

Our binaries create no pagefile-backed sections (source audit, section 4). In six differential experiments no commit outlived our processes (section 3).

**Our one indirect contribution:** every live process makes each leaked snapshot 568 B larger. 100 extra processes (Claude/python/compilers) add about 57 KiB per leak, roughly +90 MB/h. That only enlarges the leak; it does not cause it.

## 1. Decomposition without elevation (`commit_snapshot.py`)

Sources:
- `NtQuerySystemInformation(SystemPerformanceInformation)`. On this build the struct is 376 bytes long and carries the 24H2 tail: `SharedCommittedPages`, `MdlPagesAllocated`, `PfnDatabaseCommittedPages`, `SystemPageTableCommittedPages`, `ContiguousPagesAllocated`.
- `SystemProcessInformation`, using PagefileUsage for all 428–440 processes, including Secure System, Registry and Memory Compression.
- `SystemExtendedHandleInformation`, which is readable by a standard user. Object addresses are zeroed for non-admins; type indexes are present.
- psapi `GetPerformanceInfo`, as a cross-check: same commit value.

The section type index is learned by creating one page-sized section and finding it in the table. It is 49.

Snapshot at 21:36:45, in MB:

| part | MB |
|---|---|
| committed (perf class = psapi) | 47 142 |
| Σ process private (PagefileUsage, all processes) | 27 519 |
| paged + nonpaged pool | 2 269 |
| **tracker-style gap** (commit − private − pools) | **17 354** |
| shared commit (pagefile-backed sections) | 15 667 |
| MDL pages allocated (drivers) | 462 |
| PFN database commit | 387 |
| system page tables commit | 77 |
| contiguous allocations | ~0 |
| **unexplained residual** (kernel stacks, driver images, etc.) | **~760** |

The residual stayed at 752–774 MB for the whole run. Page tables, MDL and PFN are constant. **The entire growth of the gap is growth of shared commit.**

**Section handles.** There are 83 5xx Section handles system-wide:
- `runSW.exe` (pid 5444, session 0, started 15 Oct 21:27:16 by services.exe): **78 214**.
- Next: csrss 290, csrss 259, chrome 215, dwm 190.
- runSW's virtual size is only 36 MB, so the sections are **not mapped**; they are held only by handle.
- 15 667 MB / 78 214 handles = **205 KiB per handle**.

**Sizing the other holders.** For processes a standard user may open with PROCESS_DUP_HANDLE, `commit_snapshot.py --sections` duplicates each Section handle with SECTION_QUERY only and sums the SEC_COMMIT, non-file sizes.

- Largest holders: claude.exe 104 MB, client.exe (C5i/CL14's, alive) 76 MB, Steam 71/74 MB, chrome 58/54 MB.
- Processes with a SEC_COMMIT size total about 1 GB.
- The 2 TiB "sections" in PowerToys/pwsh are SEC_RESERVE and are excluded.
- runSW cannot be opened (LocalSystem), so its section sizes come from correlation, below.

**Named sections.** `named_sections.py` scanned \BaseNamedObjects and \Sessions\1\BaseNamedObjects: 191 named sections, 65 MB sized. The runSW sections are unnamed.

## 2. Attribution to runSW: four independent checks

1. **Mechanism, measured in our own process** (`toolhelp_probe.py`). `CreateToolhelp32Snapshot(TH32CS_SNAPPROCESS)` with 440 processes returns a handle of type 49 (Section), SEC_COMMIT (attr 0x8000000), 248 KiB. Holding 50 of them raised shared commit by 12–13 MB (0.24–0.26 MB each). Closing them returned it exactly.
2. **Leak cadence.** In 90 s, runSW's handle count rose by +1 on 40 events, 2.0–2.4 s apart, never falling. That is 1 629–1 631 handles/h over 1.7 h. 48 h of uptime at that rate predicts ~78 000 handles; it held 78 214.
3. **Regression** (`analyze.py`, 238 samples, 21:36–23:35, 1.98 h).
   - Shared commit rose 682 MB while runSW gained 3 228 handles.
   - Least-squares slope: **213.7 KiB per handle**. Residual SD is 32.5 MB, from other processes' sections coming and going.
   - Over the same period the tracker-style gap rose 674 MB (17 365 → 18 039) and the unexplained residual went 760 → 750.
4. **Historical fit.** The previous boot ran 5 Oct 13:08 → 11 Oct 01:11. By the night of 10 Oct that is ~130 h × 1 630 × ~0.2 MB ≈ **42–50 GB**. The 10 Oct observation was "~48 GB outside any process"; a reboot cleared it, as a service restart would.

The 17 Oct tracker rows (`commit_gap.jsonl`, Fable's tracker, one row at 21:29: gap 17 310 MB) agree with this series. Fable's own figures were 15 GB at 14:40 and 17.4 GB at 19:40, i.e. +480 MB/h. The difference from 330–390 MB/h is the other processes' section churn that shows up in the regression residual.

## 3. Differential experiments on our binaries

`exp.py` runs each repeat only when no other client.exe, civ5host64.exe or compiler is alive. Before each launch it:
- logs the memory gate: free commit, and free commit + (49152 − Z: AllocatedBaseSize), plus available physical;
- takes a 60 s settled baseline, samples peak commit every 2 s during the run, then takes a 60 s settled after-window.

Notes on the columns:
- **Δ gap** includes the runSW drift over the ~2.5 min window (+28–46 handles ≈ +6–10 MB).
- **corrected Δ** = Δ shared commit − Δ runSW handles × 248 KiB.
- **Δ committed** is polluted by the concurrent sessions starting and stopping processes, so it is not used.

| run | what | exit | time s | peak commit over baseline MB | Δ gap MB (3 reps) | corrected Δ shared MB (3 reps) |
|---|---|---|---|---|---|---|
| E1 | `client.exe --self-test` (no core) | 0,0,0 | 0.8–1.0 | 28–72 | +12, +5, +6 | +2, +2, 0 |
| E2 | M1 P2 frame, `--physical 3834x2120 --m1 --screenshot` (D3D11 readback, 32.5 MB PNG) | 2,2,2 ¹ | 17.5–18.6 | 1 217–1 300 | +12, +9, +20 | −2, −1, +4 |
| E3 | standalone `civ5host64.exe --mode load` of the owner save copy (sha 613bc25e…) ² | 0,0,0 (`pass`) | 38.2–39.0 | 403–504 | +12, +8, +13 | +1, −3, 0 |
| E4 | in-process core load inside the client (C7d accept) | NOT RUN ³ | | | | |
| E5 | D3D11 probe, clean release, 120 frames | 0,0,0 | 0.5 | 88–267 ⁴ | +5, +6, 0 | 0, +1, 0 |
| E6a | probe TerminateProcess'd from outside while holding everything | 0,0,0 | 0.6–0.7 | 25–88 ⁴ | +2, +5, +5 | −2, −2, 0 |
| E6b | probe `ExitProcess(0)` without releasing | 0,0,0 | 0.5–0.6 | 37–63 ⁴ | +8, +9, +10 | +2, 0, +3 |
| E6c | probe `TerminateProcess(self)` without releasing | 0,0,0 | 0.5–0.6 | ≤ 2 ⁴ | +9, +12, +10 | 0, +1, 0 |

Notes:

1. **E2 exit 2:** the run renders and writes the PNG. The non-zero exit is the client's MISSING report for `Assets/DLC/UI_4K/Fonts/*.dds`, which are absent in this install.
2. **E3 inputs:**
   - binaries: CL13 bundle copies;
   - core inputs: `modded.db`, `localization.db` and `probe-mods.json`, copied from the CL11 client runtime;
   - environment: `CIV5_R1_JOURNAL_PERSISTENT=1`;
   - recipe: `client/tools/d1/e3_host.ps1`.
3. **E4 not run:** a C7d/C5h accept run needs `c5h_prepare.py`, which only runs in `civ5-c5h` on branch `codex/C5h`, plus a 1 GB core copy, inside the 4 h budget.
   - Passive coverage instead: the C5i/CL14 sessions ran client.exe/civ5host64.exe (including in-process core loads) almost continuously during the 1.7 h series.
   - Their starts and exits changed shared commit only by their live sections. client.exe holds ~76–80 MB, which drops at exit (21:37:51 → 21:38:21: −82 MB).
   - The unexplained residual did not grow.
4. **Probe peaks** are under-sampled: the run (~0.6 s) is shorter than the 2 s peak watcher. Negative or near-zero peaks mean a concurrent session's process exited during the run.

**Result:** no run of ours leaves commit behind. A clean exit, ExitProcess, an external TerminateProcess and a self-TerminateProcess all return D3D11 device, swap-chain and staging commit to zero. **The GPU driver keeps nothing past process exit.**

## 4. Source audit (client/src, client/tools, host/** except host/work/analysis, stand/**)

**Sections and shared memory.**
- There is no `CreateFileMapping*`, `OpenFileMapping`, `MapViewOfFile`, `NtCreateSection`, python `mmap` or `multiprocessing.shared_memory` in scope. The only exceptions are D1's own one-page, closed probe sections.
- **R1 journal** (`host/r1_journal.cpp:45-55`): with `CIV5_R1_JOURNAL_PERSISTENT=1` it is an ordinary, non-inheritable appended file handle, not a mapping.
- **C5e input:** `PostMessageW` to our own window (`client/src/m3_input.cpp:43`, `m4_input.cpp:142`, `sv_interaction.cpp:118`).
- **Client ↔ core:** in-process (`LoadLibraryExW`, `client/src/m2.cpp:115`).
- **Client ↔ host:** a stdio pipe plus `DuplicateHandle` into the host's own process (`host/host.cpp:2244`, closed at :2257).

**Memory APIs.** No `VirtualAlloc(MEM_COMMIT)` of large regions, `VirtualLock`, AWE or large pages in scope.

**D3D11.**
- `render.cpp:120-142`: one swap chain, one buffer, DISCARD, on a window that stays hidden in capture runs.
- `~Renderer` (`render.cpp:235-257`) releases everything after `ClearState`.
- Per screenshot (`render.cpp:352-371`) a 3834×2120 staging texture is created, mapped, unmapped and released.
- Small in-process leak: if `Map` fails at `render.cpp:363`, `staging` and `back` are not released. It dies with the process; not a cause.
- No shared handles (`CreateSharedHandle`/`GetSharedHandle`/`MISC_SHARED`), and no D3D12.

**Child processes.**
- C++ uses only `_popen`/`system` for PowerShell probes, and the journal handle is non-inheritable.
- Python uses `subprocess`.
- Forced kills of our own processes (`stand/run.py:1218` taskkill /T /F; `proc.kill()` in tests) free everything; E6a shows that.
- Lingering-process risks (not leaks): an orphaned client.exe if its Python driver dies; a driver thread left suspended if `host/cl12_probe/hold_client_driver.py` is killed mid-hold. Both are live processes and would show in Σ private, not in the gap.

## 5. What the owner should do (elevated, once)

**Decisive test and fix.** From an elevated prompt:
```
sc.exe stop RunSwUSB
```
- The service exits and its ~80 000 handles close.
- **Expected:** committed drops by ≈ the current shared commit minus ~1 GB, which is **~15–16 GB** now.
- Verify without elevation: `python -I client/tools/d1/commit_snapshot.py`. `perf.shared_commit` should fall to ~1 GB.

Then, if the TP-Link USB adapter is not used (it shows *Error*):
```
sc.exe config RunSwUSB start= disabled
```
If the adapter is used, replace the 2019 Realtek package with a current one. RunSwUSB only switches the adapter out of its CD-ROM mode.

If commit does **not** drop after the stop, this attribution is wrong. Re-run `commit_snapshot.py` and `analyze.py` and report.

**RAMMap (optional, weaker).**
- RAMMap shows physical pages, not commit. Most of these pages are compressed, so they appear under *Process Private* of the **Memory Compression** process (Processes tab; ~2.6 GB).
- They do not appear as 15 GB in any Use Counts row.
- In Use Counts, read **Shareable** (Total, Active, Standby, Modified) and **Process Private**.
  - If Shareable Total is far below shared commit while Memory Compression is large, that confirms written-then-unmapped pagefile-backed pages: the Toolhelp pattern.
  - A large **Driver Locked** or **Nonpaged Pool** would point to a driver. Here that is excluded: MDL is 462 MB and pools are 2.3 GB, both flat.
- Sysinternals `handle.exe -s -p runSW.exe` (if already present) would show the Section count directly. The non-elevated equivalent is already in `samples.jsonl` (`top_sec`).

**What a reboot proves.** A reboot restarts the service with zero handles, so it clears the gap (as on 11 Oct) **and proves nothing about the cause**: the leak restarts at ~8–9 GB/day. Stopping only the RunSwUSB service, with everything else left running, is the proof.

## 6. Limits

- runSW's section sizes are not directly readable without elevation. They are inferred from:
  - the slope (213.7 KiB/handle);
  - the Toolhelp mechanism measured in our process (248 KiB at 440 processes; the size scales with process count);
  - the 205 KiB/handle average since boot.
- E4 was not run as a controlled experiment; it is covered passively only (section 3).
- The experiment Δs carry ±10 MB of noise from other processes' sections.
- The commit increase from any experiment never exceeded 1.3 GB, and every experiment released it.
