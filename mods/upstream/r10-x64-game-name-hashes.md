# Preserve 32-bit name hashes in the x64 port

The original save format writes the name hashes in `CvGame::m_aszGreatPeopleBorn`, `m_aszDestroyedCities` and `m_AdvisorMessagesViewed` as 32-bit values. They were declared with `size_t`, which made both FNV arithmetic and stored elements 64-bit in the port. Use `uint32` for the hash accumulator, return type and three containers. Keep string indices as `size_t`.

The owner's turn-47 copy (SHA256 `cec9196a706c45a37e419ab25ee714bdf4eb99a0a4672ee2b96777eb23a9ec59`) contains one great-person hash: count at raw offset 5469, hash `0xac8d470b` at 5473. The old x64 reader consumed 8 bytes and started `m_mapRand` at 5481 instead of 5477. The replay vector at 5509 consequently moved to 5513; its message text was eventually read as an array length, ending in `FDataStream::Read.short_read [39866909,4,1]`.

After the fix, both an instrumented and an ordinary x64 host load the unchanged input with exit 0 and consume all 39,866,910 bytes. The CvGame block ends at 183942; supporting data ends at EOF. Player observations pass the separate audit. No original-client x86 execution is claimed: the game process blocks that gate. This is a category-2 dependency on the original wire representation, corrected in our port, not a VP x86 defect.

Patch: `host/vp_x64_game_name_hashes.patch`, after the V3 and R10 common patches. Runtime saves bind the exact host and DLL identities; old runtime saves are not silently reinterpreted with the corrected DLL. No user save, installed DLL or refusal reason is modified. Restoring turn-47 import does not restore the B4 second-settler recipe's required turn-20..40 coverage.
