# C4g — provenance, coverage and scope receipt

**ANALYST under decision 14a. C4h receives client/spec only.** Worktree `C:\Dev\_Personal\_Mods\civ5-c4g`, branch `codex/C4g`, launch main `1e40793` with C4f. Start 2026-10-11 08:06:10 UTC; the final pipeline status records completion time and four local commit IDs.

## Evidence order and inputs

Read C4f open questions and the main C4f Next frontier, C4e contract/unresolved and adjacent targets, C4c contract, C0 catalog/entry parts, all existing C2/C4 families/addenda, C4f M2 evidence, and the requested mandate/brief sections before static work. Installed corpus/data and public VP interfaces precede executable analysis. Current branch and launch state were checked; the main checkout is read-only apart from the explicitly requested final C4g pipeline status.

[m2-ui-surface-sources.json](m2-ui-surface-sources.json) preserves 435 M2 identities: 251 Lua, 168 XML, 15 C++ and one header. All selected bytes matched C4e SHA256 identities. The embedded InitLuaFramework adds 88 virtual Lua calls under its existing C++ identity. 622 supplemental Lua declarations have their own hashed witness part and do not change the denominator or active include winners.

The reused C0 lexer was supplemented by an independent parenthesized-call token pass, then crossed with exact namespace names, native inheritance, context XML/instance bindings, Lua declarations and public-core registrations. Computed calls and unresolved receivers retain proposals. Reused/shadowed instance bindings remain candidates even if their possible native method is unique. XML comments were masked for the inline-expression audit: nine parenthesized String attributes, zero inline Lua call attributes in 168 XML sources.

[c4g-analysis-receipts.json](c4g-analysis-receipts.json) contains current input hashes, area fingerprints, registrar counts and gates. Source identities and evidence-set fingerprints are reproducibility aids, not execution or correctness proofs.

| Input | Bytes | SHA256 |
|---|---:|---|
| CivilizationV_DX11.exe | 16982584 | `5676bbd768f03f5a3b35bacbd9bddb1aa2e1610ed7bf47da14edc15d685c27bf` |
| civ5-plan.md (own launch checkout) | 373402 | `301f964bbf6c60786b24db65f67d385b6c5c3c537a5c5900d4b8427983f6d460` |
| c4f-open-questions.md (own launch checkout) | 6096 | `61502ed5da046643ab935cc52456b9a5f59037aaf63b77254ce175b031af7f15` |
| c4e-contract.md (own launch checkout) | 13376 | `e6cdd2d33e4dd754fc58f0ecf20edf26cbb0930f06e6d6de97dec37d4681f4f5` |
| c4e-unresolved.md (own launch checkout) | 7424 | `0713bd47e157b9383930f2b7d666e5f3488edc26d10801146b414cf31ed9238a` |
| c4c-contract.md (own launch checkout) | 14124 | `8a837d40f020756a68aea2eebb2fd3368b18bcb578b10a84ef27a5538b8b238a` |
| ui-api-catalog.md (own launch checkout) | 5259 | `ffc8e7eb2b38f9628269eed3f3865d9cd375a1a3ea734ac09785188bd9723b23` |
| c4e-source-index.json (own launch checkout) | 312465 | `6c82f0b610854a2b438934a3f8ef16896cd6d40fef0b987059c1539237fe9252` |
| c4f-m2.json (own launch checkout) | 905115 | `c0167f9ac59a572d06a6eb89d1f1469a82fd42674c9de382a095bf88ff88c2c1` |
| impl-status.md (read-only main/public source) | 1039281 | `666ba021b9f9f2c8092e497e683eaa7cf178ab8084c14d72348827d41438b5d8` |
| CvDllInterfaces.h (read-only main/public source) | 90250 | `a105eac271c461f0093e2755b58a9091280d4b67703ce88bbdc5311028672afd` |
| ICvDLLUserInterface.h (read-only main/public source) | 21501 | `408deadf65c2dcc93b01b6b8f2f3cbf295d2145da46aaf9269c641a611856c58` |
| CvEnums.h (read-only main/public source) | 108480 | `3dbc2fd222fd7f3f8435058305774ab0eef23cfc1deb617f231f9f24bc1cf239` |

## Static analysis by area

Used installed Ghidra 11.0.3 PUBLIC with Microsoft Java 17, installed LLVM static PE inspection and Python. Copied the existing Ghidra project into the ignored own analysis area; other projects and tool installations remained read-only. The executable was parsed as data only. Ghidra ran headless with MAXMEM=3G, no target execution and bounded area scripts.

The inventory contains 1,458 effective native/runtime/protocol entries across 63 receiver/namespace areas. It includes 318 typed descriptor rows, 256 native event objects (257 registration rows), 193 Options names (194 rows), 72 runtime-forwarded members, six dynamic protocol slots and five returned callable protocols. ArtInfo/_ArtInfoListener are separately catalogued injected data. Full per-area counts are in c4g-contract and the manifest.

The raw closure discovery pass found 3,404 closure call sites: 3,389 nearby-name candidates and 15 dynamic/imported cases. Nearby strings were never treated as accepted names by themselves. RET-bounded registrars, descriptor tables, parent links and named returned-object areas determine exports. The 15 cases resolve to descriptor/global/control binding loops; two database imports; closure/iterator carriers; and UserData, SaveData, DB and Modding returned query protocols. Raw counts do not equal exposed names because events register per-object methods and listeners.

| Registrar area | Decoded rows | Mapped rows | Unmapped within qualified boundary |
|---|---:|---:|---:|
| UI | 207 | 207 | 0 |
| OptionsManager | 194 | 194 | 0 |
| PreGame | 104 | 104 | 0 |
| Network | 79 | 79 | 0 |
| Modding | 63 | 63 | 0 |
| Locale | 32 | 32 | 0 |
| Matchmaking | 29 | 29 | 0 |
| Steam | 13 | 13 | 0 |
| Events-graphics | 25 | 25 | 0 |
| Events-game | 186 | 186 | 0 |
| Events-app | 46 | 46 | 0 |
| Path | 11 | 11 | 0 |
| Environment | 15 | 15 | 0 |
| ContentManager | 6 | 6 | 0 |
| MemTracker | 6 | 6 | 0 |
| Profiler | 5 | 5 | 0 |
| Automation | 6 | 6 | 0 |
| ContextInclude | 2 | 2 | 0 |

Additional typed descriptors, globals, returned-object tables and dynamic factories complete the area inventory. UI-C4G-REGISTRY-<AREA> identifies registration evidence, independently of the behavioral provenance in each entry. UI-C4G-DATABASE-IMPORTS identifies imported database exports. A missing runtime debug name is not filled from a guessed fixed EXE table.

| Behavioral area group | Qualified boundary |
|---|---|
| UI-C4G controls, types, binding and control bodies | Checked adapters, exposure inheritance, embedded identity, text/size/vector overloads, child release/reparent, callback retention and slot clearing, replay return quirks |
| UI-C4G animation/remaining areas | Concrete Slide/Scroll/Flip virtual application, pause/easing/branch reset, finite scalar and vector behavior |
| UI-C4G UI-SERVICE / INPUT-MANAGER / MODAL / NAMED-CONTEXT / GLOBAL-LOOKUP / CONTEXT-LOOKUP | Full UI member table, public service mapping, selection boundary, state/dirty/counter transitions, input state and path lookup |
| UI-C4G EVENT-PAYLOAD / EVENT-BRIDGES and event method/listener/delivery/stack areas | All fixed factories, operations, native delivery builders, Lua producer readers and error/rejection paths |
| UI-C4G OPTIONS-FIELDS / OPTIONS-APPLY / PREGAME / NETWORK / MATCHMAKING / STEAM / MODDING / RETURNED-OBJECTS | Complete namespace tables, checked arguments/return shapes, cache/commit effects, 92 single-member public PreGame links and retained object/query protocols |
| UI-C4G LOCALE and RUNTIME-* | Scalar Unicode/string domains, selected runtime exports, custom ipairs/count/fill/clamp/print |
| UI-C4G WORLD-ADAPTERS / YIELD-VISIBILITY / UNIT-ICON / ARTINFO and render/audio areas | Coordinate result shape and C6 boundary, request-versus-option effects, Unit userdata/owner art route, shared art data and framework registration signal |

Existing C2/C4/C4e evidence is reused explicitly through rule references. C4e registration/control work and earlier C2 environment bodies were read-only inputs, not new C4g execution. Public interface slot reasoning included inherited base methods and virtual methods without DLLCALL; no slot indices or native locations are exported.

Qualification checks caught misleading decompiler boundaries, lost calling-convention arguments and nested delivery builders. Such cases were checked against bounded raw static instructions before acceptance or left UNKNOWN. Failed/MISSING/REBOUNDARY decompilation is not a PASS. Two erroneous oversized disassembly outputs (an end argument supplied where size was expected) were retained privately and excluded from accepted evidence fingerprints; they did not supply public rules. No deletion or process killing was used.

Every new rule has CORPUS, CORPUS-public, DATA, BINARY area or UNKNOWN/proposal provenance. Public files contain no binary addresses, layouts, disassembly or decompiled implementation. Rules are independently written observable behavior; no pseudocode block is used.

Public JSON generation and final checks ran with explicit UTF-8 after an initial Windows default-codec failure. The public manifest was regenerated and verified before commit. Narrow client/spec attributes preserve LF bytes for hashed surface parts on future Windows checkouts. This changes no existing vector file.

## Gates and scope

There were **39 Ghidra admissions and 0 waits**. Minimum observed free commit was 17808.7 MiB (required 6144), minimum admission disk free 39.7 GiB (required 10). Public manifest generation also has a disk receipt. Gate measurements used the mandated PowerShell commit/disk expressions. All admitted Ghidra runs used MAXMEM=3G. No monitor process was started or left running.

All working scripts, project copies, raw analysis and receipts stay in the ignored own host/work/analysis area. Tracked outputs are new client/spec files, the additive contract-vector family registration, and the expressly requested HANDOFF paragraph/host REPORT section. No client/src, client/out, other client/tools, host implementation, installed game/mod/save/launcher, fixture, pin, reference bundle, public VP source, main branch or other worktree was changed. No .env was read; no download, patch, CEG work, live-process read, game/engine launch, push or merge occurred.

## Verification and remaining limits

The final verification receipt records manifest part hashes/sizes and cross-links, unique source/site/native IDs, all original vector hashes, per-family qualified/UNKNOWN rule counts, new vector coverage and validator commands. All 82 existing vector JSON files are byte-for-byte retained: default 1332 originals, 3D 303 and SV 1068. C4g adds 433 vectors and nine families; default becomes 1765. Minimum new qualified-rule coverage is three; each new family has at least ten.

Schema/self-test/integrity PASS is not native execution, client implementation conformance or pixel acceptance. The last measured C4f context/addin results remain 77/125 and 0/22. Provider state, 3,984 receiver candidates, 7,666 UNKNOWN sites, explicit event/return domains and A6/Astra phase are retained in c4g-unresolved. The C4h target is conditional on those real providers and a fresh generation, not a guarantee from registration coverage.
