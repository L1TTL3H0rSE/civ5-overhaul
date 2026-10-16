# CL11 pending opinion composition audit

The proposed addition is exactly `Player.GetOpinionTable` on the current
pending leader's Player object, targeting the current human recipient, with
the native optional boolean debug argument. It is a separate `callback_reads`
entry, not a CL8 pure read or a CL10 cache read. No VP patch is added.

## Native composition

The audited source is the private, ordered-patch copy of open VP code:
`CvLuaPlayer.cpp:13749-16476`, `CvDiplomacyAI.cpp` and its header. The inventory
generator records 183 direct diplomacy methods and a conservative same-class
closure of 388 names / 389 definitions, with no unresolved names. Each body
has a source line and SHA-256. This inventory is a navigation aid, not an
automatic permission rule or exhaustive runtime branch coverage.

The native function constructs a local vector of `Opinion` values. It reads
the player, recipient, teams, diplomacy flags, debug/transparency options,
league and relationship state. Its branches compose special indicators,
human/debug views, AI teammate relations, or other-AI relations: friendship,
denouncements, embassies, borders, alliances, war and peace, vassalage,
religion/policies, trade/assistance, disputes, victories, league history,
spying, captured/liberated cities, broken promises and grievances. It appends
an approach hint, stable-sorts the local vector, adds colors/value labels and
returns a dense Lua string array. No persistent opinion recalculation is
called. Debug=true selects the human/debug branch; it does **not** exercise
the ordinary other-AI scenario callback composition.

External owners were checked as well as diplomacy members. The median city,
land and wonder calculations build and sort local vectors. Trade totals sum
stored route yields; current-deal receipt predicates iterate existing items,
without invoking deal valuation. League pressure iterates enacted resolution
data. Religion/team and backstabbing helpers query existing owners, teams and
diplomatic history. Player/trait/policy/flavor/espionage accessors and loaded
definition lookups read existing data. Localization creates strings and may
use its process-local text cache; it does not alter serialized game state.
The sole script-bearing composition is `GetDiploModifiers` below.

## Accumulators and optional registry

`CvDiplomacyAI::GetDiploModifiers` (49420 onward) calls
`GetScenarioModifier1/2/3`. Each seeds an integer with zero and synchronously
invokes `GetScenarioDiploModifier1/2/3(fromPlayer,toPlayer)` through
`CallAccumulator`. A nonzero result appends its respective
`TXT_KEY_SPECIFIC_DIPLO_STRING_1/2/3` opinion. No handler means zero.

When `EVENTS_DIPLO_MODIFIERS` is enabled, each non-null registry entry whose
FromCivilization/ToCivilization filters match calls
`GetDiploModifier(id,fromPlayer,toPlayer)`, again with an initial zero. A handled
nonzero value appends the entry's description, with arguments value, from
leader, from civilization, to leader and to civilization. The owner's copied
DB has this option disabled and an empty registry. A separately marked private
DB enables it and supplies one matching and two nonmatching entries; the
source DB/save remain unchanged. This exercises the actual compiled path.

## Callback boundary

The attached C4l event namespace still owns aggregation and callback-error
behavior. CL11 scopes `opinionRead` around the protected native call, restoring
it after a Lua error. Existing CL8 synchronous-hook read permissions remain,
except `Player.AddNotification` is refused within this new scope. Native
mutation/cache reads, recursive opinion reads and unrelated operations remain
refused. UI answers, leader-root/offer changes, scratch publication and
embedding reentry are explicitly refused here. This does not change their
ordinary idle or CL8 notification-hook meanings. AI-progress and mandatory
choice windows do not acquire the opinion permission.

The probe checks the full installed native inventory during a real opinion
callback, separate UI/embedding refusals, wrong speaker/target/debug arguments,
AI-progress refusals and original `OnClose` / `OnBack` response bodies through
T129. For each reading it compares complete unnormalized serialized snapshots
and the command sequence. Handler bookkeeping in the caller Lua runtime and
event journal is intentionally observable; zero game-state bytes does not
claim that arbitrary Lua callbacks have no side effects outside the engine.

Earlier attempts are retained: opinion-01 lacked a ctypes signature;
opinion-02 used debug=true and therefore did not reach scenario composition;
opinion-03 assumed the first scenario key was untranslated. That key actually
resolves to `Your lands belong to me.` The final test resolves keys using the
same loaded dictionary before checking composed strings. None of those failed
processes is counted as PASS.

The first optional-registry fixture (opinion-05) was refused during database
initialization: `CvBaseInfo::CacheResults` renders Description without arguments,
and its new parameterized text hit the existing missing-argument refusal. That
invocation failed without a finalized receipt and is not evidence of a loaded callback. The corrected marked
fixture uses a literal description; its nonzero value is checked through the
native opinion value label. The native five argument insertions are source
audited, but a new arbitrary parameterized Description during initial loading
remains unsupported; no formatter guard was weakened to accommodate the probe.

`opinion-04` passed with exit 0 in 243.79 s on the owner DB copy: ten complete
before/after pairs, zero bytes changed, 3340 callback-native/UI refusals,
18 embedding refusals and 44 AI-progress callbacks. Its exact harness is
retained beside the receipt. The later optional fixture also gives the third
scenario accumulator a nonzero value, in addition to the earlier zero case.

`opinion-06 --optional` passed with exit 0 in 245.63 s, ten zero-byte snapshot
pairs, the same 3340 callback refusals, 18 embedding refusals and 44 progress
callbacks, and no transport/progress errors. All three scenario values (9,
-13, 5 after aggregation) and the matching optional value (4) appear with
their native value-label signs. Both nonmatching registry entries are skipped.
The operation is **ADMITTED** for this explicitly guarded pending window.

Final self-review found that the explicit pending dispatcher and atomic response
ABI calls also needed rejection inside the new opinion scope. Both now refuse
before changing a queue or entering a response, and the callback probe supplies
a real no-op Lua function to each, checking the specific CL11 error. These are
additional guards on the new scope, not changes to ordinary pending dispatch.

The final bundle repeats the complete qualification: `opinion-final-default`
PASS in 244.56 s and `opinion-final-optional` PASS in 244.05 s, both exit 0.
Each has ten zero-byte raw pairs, 3340 native/UI callback refusals, **54**
embedding refusals (submit, dispatch and response), 44 progress callbacks and
no transport/progress errors. The final source manifest and regression ledger
refer to this rebuilt bundle; earlier qualification runs remain historical.
