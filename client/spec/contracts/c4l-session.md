# C4-SPSESSION — C4l explicit SP services and loaded PreGame

Computational family. ANALYST 14a. These are stateful provider contracts,
not permissions to substitute false merely because a method returns bool.

| Rule | Class | Evidence | Required observable behavior |
|---|---|---|---|
| C4-SPSESSION-01 | BINARY | UI-C4L-REMOTE-WAIT; UI-C4L-SESSION-RESET; setter assembly | UI.WaitingForRemotePlayers reads the session waiting flag. Session reset clears it. A wait request sets it only when requested=true, a session exists and session member count minus the excluded-member list length is greater than one; otherwise clear it. A stop request clears it. In an explicitly initialized ordinary SP session with at most one eligible participant, even a start request leaves false. AI/pregame slot count does not supply participant count. The excluded list's broader network lifecycle is rule 04. |
| C4-SPSESSION-02 | BINARY | UI-C4L-KICKED; UI-C4L-SESSION-RESET | Network.IsPlayerKicked integer-converts its player argument, then reads the corresponding session kicked flag only for indices 0..63; otherwise returns false, including negative indices. Reset clears all 64 flags. An SP profile with that reset and no kick transition returns false for valid players as an actual state fact. Do not manufacture historical kick state from Player.IsAlive or player-slot occupancy. |
| C4-SPSESSION-03 | CORPUS-public | CvDllInterfaces.h ICvPreGame1; CvPreGame.cpp isVictory; UI-C4L-PREGAME wrapper cross-check | PreGame.IsVictory queries the shared loaded PreGame victory vector through ICvPreGame1.isVictory. For qualified nonnegative indices below the supplied victory count return that indexed boolean; indices at or above count return false. Preserve false entries and loaded identity, not a new all-enabled UI default. Negative indices are outside this public implementation's safe bound. This does not close context 104's separate localization modifier. |
| C4-SPSESSION-04 | UNKNOWN | MEASURE-C4L-SESSION-PROFILE; CL-C4G-PREGAME | Record the real SP service initialization, eligible participant membership and reset/wait/kick transitions at load boundaries; qualify MP/disconnect/hotjoin separately. Export the actual loaded PreGame identity and victory vector through CL. Until profile/state are supplied, report unavailable instead of claiming the SP false branch or inferring victory settings from game options. |

The supplied SP state in vectors is a declared one-participant session.
The native session service and the engine's shared PreGame have different
ownership. No engine was run to obtain these vectors.


## C4q addendum

[C4q Network](c4q-network.md) adds connection-map, local transport ping and pending/joining membership reads for successful ordinary single-player startup. A native SP session can contain local member 0. Existing wait/kick rules and vectors remain unchanged; broader session transitions are still separate.
