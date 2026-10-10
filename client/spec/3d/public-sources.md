# Sources read for S1a

Accessed 2026-10-10 UTC. These are documentary references, not dependencies or
permissions to copy source code. No reader repository was cloned, downloaded
as an archive, built, imported or executed. Public pages were read before DATA
analysis and before the bounded executable areas. Mutable branch URLs describe
what was consulted on that date; the installed input hashes and normative
rules/vectors, not future upstream changes, freeze this handoff.

| ID | Primary public source | Section used and limit |
|---|---|---|
| PUB-GR2-LAYOUT | [OpenGR2 format wiki](https://github.com/arves100/opengr2/wiki/File-Format-documentation), [structures.h](https://github.com/arves100/opengr2/blob/master/libopengrn/structures.h) | File structure, section descriptors, references, relocations, marshalling. Its generic in-memory declarations are not the selected file's disk ABI. |
| PUB-GR2-TYPES | [OpenGR2 typeinfo.h](https://github.com/arves100/opengr2/blob/master/libopengrn/typeinfo.h), [LSLib Format.cs](https://github.com/Norbyte/lslib/blob/master/LSLib/Granny/GR2/Format.cs) | Member kinds, pointer widths and transform layout. Kind 6 is not supported by this scene profile. |
| PUB-OODLE1 | [OpenGR2 oodle1.c](https://github.com/arves100/opengr2/blob/master/libopengrn/oodle1.c), [nwn2mdk gr2_decompress.cpp](https://github.com/Arbos/nwn2mdk/blob/master/nwn2mdk-lib/gr2_decompress.cpp) | Arithmetic stream, adaptive alphabets, literal/back-reference tokens and three phase descriptors. The latter's decoder, weighwindow and dictionary sections were cross-read; no source code was copied. |
| PUB-GR2-READER | [LSLib Reader.cs](https://github.com/Norbyte/lslib/blob/master/LSLib/Granny/GR2/Reader.cs) | Descriptor-driven object traversal and relocation context. Not an oracle for Civ5 runtime behavior. |
| PUB-CURVE-8 | [LSLib D4nK16uC15u.cs](https://github.com/Norbyte/lslib/blob/master/LSLib/Granny/Model/CurveData/D4nK16uC15u.cs) | Knot count, quaternion component selectors, affine reconstruction and omitted component. |
| PUB-CURVE-9 | [LSLib D4nK8uC7u.cs](https://github.com/Norbyte/lslib/blob/master/LSLib/Granny/Model/CurveData/D4nK8uC7u.cs) | Corresponding byte-packed quaternion representation. |
| PUB-CURVE-18 | [LSLib D3I1K8uC8u.cs](https://github.com/Norbyte/lslib/blob/master/LSLib/Granny/Model/CurveData/D3I1K8uC8u.cs), [AnimationCurveData.cs](https://github.com/Norbyte/lslib/blob/master/LSLib/Granny/Model/CurveData/AnimationCurveData.cs) | Shared scalar control, three affine channels, truncated scale reconstruction. |
| PUB-SPLINE | [Heroes Gr2Converter.cpp](https://github.com/alanjg/Heroes/blob/master/Gr2Converter/Gr2Converter.cpp) | GetKnotClamped / EvalCurve / control indexing. Its comparison with a Granny library was not executed here and is not Civ5 evidence. |
| PUB-GRANNY | [RAD Granny history](https://www.radgametools.com/granny/history.html) | B-spline animation context only, not a file-format specification. |
| PUB-GSD | [Nexus Buddy author discussion](https://forums.civfanatics.com/threads/nexus-buddy-2-granny-editor-for-civ-5.496855/page-25) | Lead that Civ5 package models depend on a string database. The actual dictionary/hash rule below was measured from DATA. |
| PUB-BC | [Microsoft block compression](https://learn.microsoft.com/en-us/windows/win32/direct3d10/d3d10-graphics-programming-guide-resources-block-compression) | BC3/DXT5 container and GPU decoding context; reuse C1 and C2-TEXTURE where already contracted. |

The local authorized VP source snapshot is **CORPUS**, not binary evidence:
revision `dcb33a654cd9e8efb038a0733b4025e19cbcd8ba` in the owner's read-only
`vp-src`. `CvWorldBuilderMap/include/CvWorldBuilderMap.h`, `PlotMapData` and
`GetPlotIndex`/`GetPlotData` (lines 60–125 and 456–505), and
`CvGameCoreDLL_Expansion2/CvWorldBuilderMapLoader.cpp`, plot conversion
(lines 1058–1144), define the base plot record and row order. No VP code enters
this handoff.

Bounded static areas of the installed DX11 executable:

| Area ID | Observed scope | Claim boundary |
|---|---|---|
| S1-GRANNY-LINK | Import inventory, embedded Granny source/assertion names, direct code references to spline and codec routines | Granny code is present inside the EXE; no separate Granny DLL was found in the installed tree. Two import names were not printable, so the import-name list alone is not the proof. |
| S1-GRANNY-CODEC | Type-2 wrapper, dictionary initialization and token dispatch | Three descriptor phases, continuous entropy state, literal/back-reference structure corroborate the public format. No native decoding was executed. |
| S1-GRANNY-SPLINE | Degree/dimension dispatch and degree-2 three/four-component evaluators, including normalized variants | Interior quadratic component interpolation and optional vector normalization. Boundary wrapping, curve selection in the idle runtime and exact native floating-point results remain unobserved. |
| S1-GRANNY-STRINGS | Generic Granny string-database traversal and file-info access | Generic indexed string-table traversal exists. It does not prove Civ5's hash lookup or collision policy; the selected-file hash mapping is DATA. |

Executable SHA-256:
`5676bbd768f03f5a3b35bacbd9bddb1aa2e1610ed7bf47da14edc15d685c27bf`.
Ghidra 11.0.3, static headless only, private project, Java heap limit 3 GiB.
No original game process, Granny runtime, SDK library, engine or renderer was
launched. No leaked SDK source was used.
