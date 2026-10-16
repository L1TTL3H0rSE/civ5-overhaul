# C4-QNETWORK — single-player MPList reads

ANALYST 14a. Ordinary successful GAME_SINGLE_PLAYER local startup, no teardown or injected network transitions; valid integral player IDs.

See [C4q contract](../c4q-contract.md) and [data](../c4q-data.json).
Every numerical result is a contract expectation, not an original-client run.

| Rule | Class | Evidence | Required observable behavior |
|---|---|---|---|
| C4-QNETWORK-01 | BINARY | UI-C4Q-NET-MEMBERSHIP | IsPlayerConnected reads the session connection-member map and returns one boolean. Missing backend, missing session or absent member yields false. A present member yields true. Player human/alive/observer flags do not replace this lookup. |
| C4-QNETWORK-02 | BINARY | UI-C4Q-NET-SP-START; UI-C4Q-NET-MEMBERSHIP; ICvPreGame1.gameType; GameTypes.GAME_SINGLE_PLAYER | Successful ordinary mode-0 single-player startup creates a backend/session and adds local member 0 before returning. Local member selection explicitly chooses 0 for GAME_SINGLE_PLAYER. In the stable single-local-member profile, player 0 returns true and all other absent IDs false. Before session creation or after teardown all absent IDs return false. This rule does not cover hotseat/network/save-transition membership. |
| C4-QNETWORK-03 | BINARY | UI-C4Q-NET-PING | GetPingTime returns one integer -1 when no backend/member/transport is available, and also for the examined local transport mode even when member 0 exists. Real latency is supplied only through the separate network transport branch. Do not convert local -1 to zero milliseconds. |
| C4-QNETWORK-04 | BINARY | UI-C4Q-NET-HOTJOIN; UI-C4Q-NET-SP-START | IsPlayerHotJoining returns one boolean: membership in either pending or joining collection. Constructor/reset empties both. In the stable ordinary SP profile with neither collection populated the result is false for every valid ID; connected membership alone does not imply hot-join. |
| C4-QNETWORK-05 | CORPUS | MPList.lua:34,86,193,248; NotificationPanel.lua:1215-1233,1382,1448 | MPList reads IsPlayerConnected, GetPingTime and IsPlayerHotJoining. Its visibility predicate is connected OR (human AND not observer); preserve this independent source fallback. NotificationPanel additionally reads local/player turn-slice tables; those dynamic tables are not specified as zero-filled SP stubs. |
| C4-QNETWORK-06 | UNKNOWN | MEASURE-C4Q-NETWORK | Capture these three reads for local 0, AI, observer and absent IDs before/after ordinary save load, without injecting connection state. Hotseat, live joining, nonintegral/invalid Lua inputs and NotificationPanel turn-slice telemetry need separate bounded evidence. No general Network facade is qualified. |
