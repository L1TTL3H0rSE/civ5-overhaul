# C6l — analytical-track intake, 19 October 2026

**PARTIAL, ANALYST 14a.** Decision 145 assigns the analytical track to Astra;
Fable retains CL20 and C5q. This first slice verifies the supplied research input
and repairs the missing acceptance check for the C6k measured table. No engine
or client implementation is included.

## Research input

The owner-prepared research executable has 16,982,584 bytes and SHA256
`a4d263e29809c1ec3d59ab2dab842d6a011e63b3c6886f0d8aea5571899c44d3`.
The installed executable still has SHA256
`5676bbd768f03f5a3b35bacbd9bddb1aa2e1610ed7bf47da14edc15d685c27bf`.
The x86 image base and all eight section layouts agree. Of section contents,
only `.text` differs (1,682 bytes); this is not a claim of execution equivalence.

The earlier H6 entry can now be followed through the prepared provider to a
concrete target. The value calculated from the prepared provider agrees with
the owner's resolver JSON. Its first 256 target bytes equal the installed
executable. The same check succeeds for 39 distinct address providers. This
establishes availability for analysis, not the semantics of those functions.
Addresses, bytes, and the complete intake record remain private on E:.

H6 placement, rotation, ordering and seven-plot **generation** remain UNKNOWN.
Camera getters, event-queue drain order and selection predicates are the next
analytical work. No game or research executable was executed by this intake.

## C6k acceptance gap

At base `de0fe35`, `c6k-height-table.json` existed but `--suite c6k` was not an
accepted command. `contract-vectors/c6k-height.json`, `c6k-camera.md` and
`c6k-queues.md`, referenced by earlier notes, were absent. Their existence or
acceptance must not be inferred from those notes.

The added `c6k` suite checks the existing measured snapshot without modifying
its data. It pins the raw16, X, Y and computed Z digests; independently evaluates
the published binary32 arithmetic with Python's standard library; checks all
19,588 coordinates, seven named plots and three basis anchors; checks the
strictly increasing raw16-to-Z mapping over 65,536 inputs; and rejects twelve
corrupted-table cases. These are snapshot consistency checks, not new gameplay
vectors or proof of a terrain generator.

Private replay of the C6k extractor against both original idle dumps is recorded
in `E:\civ5-c6l-20261019\analysis\dump-verification.json`. The two dumps belong to
one load, 80 seconds apart. Equality is not evidence from two independent loads.

Implementers receive [the measured-height handoff](c6k-height-handoff.md), the
table and the public checker. Private analysis inputs are not implementation
inputs. No claim is made for another map, another state after terrain changes,
off-centre heights, picking, rendered water, camera or event ordering.
