# Restore the selected world's estimated city count after loading

The owner's copied Europe Giant T128 game crashes during the B1 end_turn at T136
in `CvReligionAI::ScoreBeliefForPlayer`: `GetEstimatedNumCities()` is zero.
The active WorldSize is Huge/5 and its current Worlds row says 132. A native
getter probe confirms that the loaded `CvWorldInfo` retains its constructor zero;
the field is absent from the reader/writer stream. `CreateCustomWorldSize` only
changes dimensions/player counts, so the selected template supplies this rule.

Restore this one nonserialized rule from the current database after reading
either WorldInfo layout. Preserve the saved custom dimensions and all serialized
values. Do not change the belief scoring formula, clamp its divisor, or change
the legacy save layout. The read-only Lua getter makes the actual loaded value
observable in the host's private diagnostic profile.

This adapts a category2 rule-cache dependency that the fresh headless loader did
not establish. It does not prove that the original client follows the same load
lifecycle or crashes. Database attachment is required, as for other PreGame rule
lookups. Original-client execution and the pre-versioning reader are NOT RUN.
Native before/after, continuation and reload evidence is in
`stand/evidence/r11-owner-game.json`. Apply the single patch after the original
15 x64 patches and R11's Great Diplomat patch. This is a local draft, not sent.
