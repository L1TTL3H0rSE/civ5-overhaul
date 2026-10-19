# C6k — reading the original game's memory dumps (ANALYST, mandate 14a; decision 139)

**Run 2, 19 Oct.** Inputs are read-only. No game was launched, nothing was patched, and no
dump bytes, images, addresses or decompilation are in git. Private notes, scripts and images
are kept on E: only.

## What the dumps are

| Item | Value |
|---|---|
| Dumps | A6 r5c `idle-1` (2,976,301,356 B, sha256 196b9e0b…) and `idle-2` (2,977,609,132 B, taken 80 s later); full memory + handle data + thread info |
| Streams present | 0, 3 (threads), 4 (modules), 7 (system info), 9 (Memory64List: 4,057 ranges, 2,970,664,960 B in idle-1), 12, 13, 15, 17, 21, 22. **No MemoryInfoList**, so page protections are not recorded |
| Phase | Turn 129, 775 BC, after loading m2ref-T128-613bc25e.Civ5Save; France "Back", Venice "Refuse"; CHOOSE PRODUCTION pending; idle with no further input |
| Exe | CivilizationV_DX11.exe sha256 5676bbd7…, loaded at a non-preferred base (relocated from the preferred 0x400000 image; 143,327 HIGHLOW relocations) |
| VP DLL | CvGameCore_Expansion2.dll from the Community Patch mod folder (module list) |

## How the image was extracted

The MDMP streams were parsed in Python over an mmap of the dump (module list, Memory64List).
All 25,881 pages of the exe image are present in the dump. Each relocation site was converted
back to the preferred base, and the result was compared page by page with the file's section
images:

| Section | Pages | Pages differing (memory vs file) |
|---|---|---|
| .text | 1,493 | **0** |
| .rdata | 446 | 1 |
| .data | 22,023 | 10,897 (runtime state) |
| .shader | 1,709 | 0 |
| .rsrc | 58 | 1 |
| .reloc, .version, BINKCONS | 149 / 1 / 1 | 0 |

**Protected pages decrypted: 0.** The code in memory is byte-identical to the file. The
"protected stubs" that C6h, C6j and C5p recorded are not encrypted bodies. They are 39
thiscall stubs (*push ecx; mov eax, provider; call eax; pop ecx; jmp eax*), each with its own
provider, and each provider computes its jump target at run time. The dump contains no stored
target and no decrypted copy. To recover a target, the protection's own run-time
computation would have to be reproduced. That computation is part of the copy protection, so
reproducing it is a CEG bypass, which is out of bounds. It was not done (see c6k-placement.md).
For the analysis here the Ghidra project was the C6j project of the same exe hash (copied),
because .text is identical. The memory image was only used for data.

## Rows and their method

| Row | Class | Method |
|---|---|---|
| Height raster (10880×7808, 16×16 blocks) | MEASURED | Raster object read through the unprotected world tail and height read (C6-WORLDZ-08/13) from the dump; identical in both dumps (block entries and tables hashed) |
| Plot-centre z, 19,588 plots | MEASURED (raster) + BINARY (index arithmetic) | c6k-height-table.json |
| Basis matrix, sx, sy, sz, ox, oy | MEASURED | Live transform object, the one the world tail reads |
| Placement stage H6 | UNKNOWN | Boundary: CEG-computed call target (c6k-placement.md) |
| Camera, queues | NOT DELIVERED in C6k | The referenced c6k-camera.md and c6k-queues.md are absent at de0fe35; no result is implied |

The memory gate was respected for every JVM start (C6j runner: free commit room ≥ 6144 MB,
free physical minus heap ≥ 4096 MB, heap 2560 MB). No gate waits.

C6l intake (19 October): the measured table now has a dedicated `--suite c6k`
acceptance check and a [contract-only implementer handoff](c6k-height-handoff.md).
The prepared research input opens the former H6 target boundary; see
[c6l-intake.md](c6l-intake.md). H6 semantics are still UNKNOWN.
