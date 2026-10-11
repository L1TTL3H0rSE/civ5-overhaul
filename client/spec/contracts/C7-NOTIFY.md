# C7-NOTIFY — native notification lifetime across turns and generations

ANALYST C7a under 14a; computational family. C7b consumes this specification only.
Additive to C2/C4/C5 and C6; their contracts and vectors remain unchanged.
Source aliases and raw SHA-256 identities: `../c7a-source-identities.json`.
Line numbers use its normalized newline convention. CORPUS names a specific
installed candidate or open engine source; Q-SOURCE retains runtime precedence.
DATA / project requirement is normative client/test policy, not native evidence.
BINARY identifies a bounded static area, not observed execution or timing.
UNKNOWN rows have no passing vectors and refer to `../c7a-unresolved.md`.
Each resolved row is one rule group, with at least three distinct stimuli.
Vectors are synthetic expectations; validation is schema/reference coverage,
not Lua, UI, engine, gameplay or original-reference acceptance.

| Rule | Class | Evidence | Required observable behavior |
|---|---|---|---|
| C7-NOTIFY-01 | CORPUS | VP.Notifications:199-223 | EndOfTurnCleanup ignores dismissed entries. For a live end-turn-expiring entry, waitExtraTurn=true is cleared without dismissal on that cleanup; otherwise native nonuser Dismiss is invoked. A nonexpiring entry remains. The UI does not run its own unconditional end-turn deletion. |
| C7-NOTIFY-02 | CORPUS | VP.Notifications:2005-2029,2085-2090 | Required policy/free-tech/production and other listed mandatory choice types do not expire merely at end turn. CITY_TILE end-turn expiration is the negation of MOD_UI_CITY_EXPANSION; other conditions still belong to the native per-type expiration predicate. End-turn lifetime is distinct from MayUserDismiss. |
| C7-NOTIFY-03 | CORPUS | VP.Notifications:152-197; CL3.README:367-373 | Native Update checks expiry before rebroadcast. For a nonexpired entry needing broadcast to the active player, broadcast if not hotseat OR that player is turn-active; then clear needsBroadcast. Rebroadcast alone marks native state and emits no immediate Add; CL4 update scheduling must follow it. |
| C7-NOTIFY-04 | CORPUS | EUI.Notify:1666-1678,1846-1848,1881-1882 | EUI OnSetActivePlayer clears its existing UI ID indexes and requests rebroadcast; it also runs during initialization. ActivePlayerTurnStart updates the civilization list rather than clearing every notification. Preserve C5-NOTIFY native IDs/bundles and source duplicate handling across ordinary turns. |
| C7-NOTIFY-05 | DATA | m4-ten-turns-contract.md:Reload restoration (project requirement); CL3.README:349-378 | Notification identity is core-generation plus native player/lookup ID. Dispose old generation caches/subscriptions, install new consumers before draining load callbacks, request native rebroadcast/update, and deliver copied scalar payloads. Do not suppress a new generation ID because an old generation used the same integer, or replay old informational popups. |
| C7-NOTIFY-06 | UNKNOWN | Q-NOTIFY; Q-POPUP | Native-to-Lua exact schedule, actual ten-turn lookup/bundle trace and audited activation/dismissal commands remain open. A CL4 cache getter is not permission to call mutating UI notification methods; source sparse-table Ctrl behavior remains inherited C5, not repaired here. |
