# Initialize treasury income history before using its last entry

`CvTreasury::ChangeGoldTimes100` and the negative-income branch of `DoGold` compare
history length with the game turn before either appending or updating `back()`.
At turn zero an empty vector has length zero, so the comparison is false and
`back()` writes before its allocation.

R4's Huge 43-AI fixture reaches this through city founding:
`CvCity::init -> CvPlayer::doInstantYield -> ChangeGoldTimes100(7000)`.
A hardware execution breakpoint observed game turn 0, equal begin/end pointers,
and the pending write at `begin - 4`. Cleanup later fails with `0xc0000374`
inside the treasury history vector destructor. The debugger resumes the original
instruction; it changes no game fields or engine code bytes.

The two-line fix in `host/vp_x64.patch` checks `empty()` before the existing
length comparison. The first income/upkeep entry is then appended, and subsequent
updates retain the existing behavior. Actual treasury balances are unchanged by
this guard, but the recorded turn-zero income becomes visible to `AverageIncome100`
and can affect its consumers. Repaired runs therefore have a separate DLL/rules
identity; old pins are retained and cross-build differences are reported.

Regression evidence belongs in `stand/evidence/r4-treasury-history.json` and the
R4 long-run evidence. The shipped official x86 DLL is not modified. Its teardown
failure is recorded separately; its exact corrupting instruction has not been traced.

This is a local upstream draft. Nothing has been submitted.
