# B1 interactive episodes (R3)

The existing deterministic B1 agent now uses `civ5-runtime session --interactive` with
`--observe-players 0,1 --observation-version 2`. The caller submits one command only after the
previous acknowledged observation has passed Rust's guards and the stand's separate fog audit.
The host/DLL run on the same guarded x86 path; no direct Python-to-host transport is used.

H1 reuses `Transport`, `dispatch`, `wire_command` and the journal format from `run_episode.py`.
The shared schema also describes existing attack/promote actions; B1's decision rules are unchanged.
`stand/play/check_scripted.py` supplies an explicit x64 profile to this runner for the ten-turn
reference, then compares the human client's scripted stdin journal byte for byte. The human client
checks only the Rust player reply/sidecar; the bench retains its separate full-state audit.

```
python -m unittest stand.bench.test_bench stand.test_choices -v
python stand/bench/run_episode.py r3-1 --turns 30 --commands-per-turn 12
python stand/bench/run_episode.py r3-2 --turns 30 --commands-per-turn 12
```

An existing output directory is refused. `stand.run.prepare_run` supplies the same private
SQLite/fixture copies and provenance as fixed scenarios. Only the input hashes, seed and greeting
setup of `tiny_map_policy_completion_plot_init.json` are reused; its action list is not executed.
Private plot-init DLL: `C:/Dev/_Personal/_Mods/civ5-vp-runtime/clang-output/Release/CvGameCore_Expansion2.dll`.
Before every engine start the controller waits for `CivilizationV*.exe`, `civ5host.exe` and
`civ5-runtime.exe` to disappear; `civ5host64.exe` is allowed. It never launches or stops the game.

The agent receives exactly the full valid player observation and constant command schemas on
stdin. The owner clarification in mandate section 8 permits met contacts and visible foreign
entities, including their IDs and coordinates. Every nested object has an exact key/type allowlist
checked before the agent process starts. The process uses an empty temporary directory, isolated
Python imports and a minimal environment; no debug/DB/audit paths or contents are sent. This is
a data-delivery boundary, not a sandbox for malicious Python. Only the controller's verifier reads
debug snapshots/audits and the promotion metadata used by the existing fog audit.

The B1 rules remain: found with the first observed Settler, explore currently visible adjacent
land using the same frontier/coordinate ranking, skip when there is no candidate, end turn only
with no unresolved mandatory choice. V2 supplies actual legal research/building/unit/branch choices:
choose the lexicographically first research or building, fall back to a legal unit if no building
is available, and open the first legal branch when policy is mandatory. A required decision with
no supported action ends `stuck`; no choice comes from DB rows, fixtures or debug snapshots.
Individual policy/project/process options can be reported by v2 but their actions remain outside
the existing bounded runtime. Any host refusal ends the episode; no retry or replacement action.
The interactive transport itself supports continuing after a verified host refusal.

`environment.json` records exact inputs, sources, binary hashes and N/K. Each `steps.jsonl` row
records the complete observation file/hash, actual agent input hash, response, submitted command,
structured host disposition, and next observation file/hash. Full agent input bytes are retained
in `agent-inputs/`. Measured timings live separately in `latency.jsonl` so repeated step journals
can be byte-compared. `result.json` records turns, commands, refusals by actual protocol reason,
terminal engine state, explicit episode end reason, session teardown and observation audit status.
The end reason `turn_limit` is a controller limit, not an engine victory. `can_issue_commands=false`
alone never means defeat. A runtime guard failure is an error, not a completed episode.

The initial B1 blocked evidence remains in `stand/evidence/b1-bench.json`; R3 results belong in
`stand/evidence/r3-interactive.json`. No scenario pins or host fixtures are rewritten.

## B2 live model

The B2 qualification uses a branch-built x64 host, real Rust observations and a local HTTP fake.
The 1 MiB new-file limit applies to additions to git; ignored builds, private DBs and episode artifacts
are required. No real models were called. See the measured results below and `stand/evidence/b2-live.json`.

`llm_agent.py` adds one provider through the same guarded Rust interactive session. Python stdlib
only: `urllib`, JSON and the existing runner/renderer. B1's decisions and observation allowlist are
unchanged. The default B2 host is this checkout's `host/out/x64-final-trace/civ5host64.exe`;
`--host <x64 executable>` overrides it, with DLL/dependencies beside that executable. The pinned
tiny_map setup, private DB copies, seed, Rust guards and independent observation audit remain in use.
The session deadline is four hours, including model latency. No original game or x86 engine is needed.

Owner commands (fresh episode names; **real models NOT RUN by the implementation agent**):

```powershell
python stand/bench/run_episode.py b2-haiku --agent llm --model claude-haiku-5-5 --effort medium --turns 30 --max-usd 2
python stand/bench/run_episode.py b2-sonnet --agent llm --model claude-sonnet-5-5 --effort medium --turns 30 --max-usd 2
python stand/bench/run_episode.py b2-opus --agent llm --model claude-opus-5-5 --effort low --turns 30 --max-usd 2
```

The owner supplies `CLAUDE_API_KEY`, then `ANTHROPIC_API_KEY` as fallback. If neither is set, the
runner reads `CLAUDE_API_KEY=value` from `--env-file <path>` (default repo-root `.env`). Blank/comment
lines and other variable names are ignored; matching single/double quotes are accepted, with no
shell expansion. The file and its path/content/hash are excluded from evidence. No `.env` file was
read during qualification: precedence/parser tests use mocked in-memory text, HTTP tests use a
generated canary in the process environment. Replay never reads a key or an environment file.

Each HTTP call runs Python `-I` in an empty temporary directory, with B1's minimal Windows environment
plus only `CLAUDE_API_KEY`. The key is only an HTTP header; it is absent from argv, bodies, hashes,
logs and evidence. Runtime/host children do not inherit either key variable. Credentials reflected
by a faulty server are discarded before logging or hashing. HTTP ignores proxies, refuses redirects,
uses normal TLS verification, and only permits `https://api.anthropic.com` or a loopback
`--api-base http://127.0.0.1:<port>` fake. This is B1's trusted-code data-delivery isolation,
not an OS sandbox against malicious Python. The model receives no tools or filesystem access.

The prompt consists of the fixed boundary rules and `agent.COMMANDS`, then H1's exact `view.render`
output with `Names()` (literal symbols, no localization DB), followed by the previous submitted command
and its structured ack/refusal. Rendering validates the unchanged exact observation allowlist first.
The ASCII map uses H1's current selection-centered window; all own units/cities and legal choice lists,
met players and visible foreign entities are still listed. Missing economy/growth/order fields remain
explicitly unavailable. History retains at most four model decision steps including the current step;
re-asks also occupy a step. No snapshot, audit, DB, fixture content or controller diagnostics enter it.

The Messages request uses `max_tokens: 2048`, default temperature, optional `output_config.effort`
(`low|medium|high|xhigh|max`), and top-level `cache_control: {"type":"ephemeral"}` (5-minute cache).
Effort is omitted when unset. API references fetched on 2026-10-09:
[Messages](https://platform.claude.com/docs/en/api/messages/create),
[effort](https://platform.claude.com/docs/en/build-with-claude/effort),
[automatic caching](https://platform.claude.com/docs/en/build-with-claude/prompt-caching),
[pricing](https://platform.claude.com/docs/en/about-claude/pricing).
The `/api/messages` index exceeded the documentation fetch size limit; its create endpoint was fetched.

Exactly one JSON object `{"command": {...}, "why": "up to 200 characters"}` is accepted. Duplicate keys,
extra fields, wrong types, unknown commands/own IDs, out-of-list choices, unsupported promotions,
nonvisible attack targets and mandatory `end_turn` are locally invalid. An invalid answer is counted,
recorded, and re-asked once with its validation error; a second invalid answer ends `stuck`. No automatic
game choice is substituted. Host refusals are fed back, and the next different command may proceed;
three consecutive host refusals end `refused`. Repeating a refused command against the identical
observation is locally invalid and never dispatched. The default cap is 12 dispatched commands per
turn (including refusals), adjustable with `--commands-per-turn`. Other engine/Rust errors end `error`;
current H1/R3 boundary limitations still apply and no guards are weakened.

Before generation, the same system/messages go through
[count_tokens](https://platform.claude.com/docs/en/api/messages/count_tokens). A count above 100,000
ends `prompt_limit`, without generation. Budget preflight reserves the counted input at the cache-write
rate plus all 2048 possible output tokens. If cumulative reported USD plus this reserve would exceed
`--max-usd`, it ends `budget`, so it may stop with money left even when a cache hit would have fitted.
Actual costs use Decimal arithmetic and the four separate usage buckets in `models.json`; cache read
and cache write tokens are not charged again as ordinary input. Invalid answers also cost money.
Any reported usage above the preflight budget/prompt limit is accounted and stops before command dispatch.
Transport failures or missing usage end `api_error` and set `usage_complete=false`: charges for a reply
never received cannot be measured locally. HTTP 429/529 get at most five attempts with 1/2/4/8-second
backoff; other HTTP failures stop immediately. No provider/model fallback occurs.

`llm/` retains exact request bytes and full raw HTTP response bodies, statuses and measured latency,
including count preflights and retries. `config.json` pins prices, model, effort, limits and system-prompt
hash. Each `steps.jsonl` row includes the observed file/hash, exact message-body SHA256, full model text,
parsed command (also for invalid choices), submitted wire command or null, actual host disposition,
next observation hash, usage, USD and HTTP latency. Failed/local decisions are rows too. Latency is the
sum of count and Messages round trips including backoff, excluding Python startup, host time and auditing.
`result.json` adds model/effort, steps/invalid/refusals, usage/total USD, mean/max latency and final score
`turn/cities/total_pop/known_techs/own_units` from the final validated player observation only. Score is
a vector, not a guessed hidden game score. Exit 0 means the requested turn limit was reached; other
explicit endings return 2 and retain their artifacts. `acceptance_30_turns` cannot pass on a 3-turn test.

Replay re-executes the fresh x64 game and audits every boundary, without HTTP calls. Supply the same
model/effort/turns/budget as the recorded run. It regenerates and compares exact request bodies,
checks source/binary/input hashes, consumes recorded replies/timings, and compares each newly computed
journal row byte for byte. Final score/end reason/counters/cost/latency must also match. Missing or
extra records and any divergence fail loudly with exit 2. Replay timings describe the recorded calls;
they do not claim new provider performance.

```powershell
python stand/bench/run_episode.py b2-haiku-replay --agent llm --model claude-haiku-5-5 --effort medium --turns 30 --max-usd 2 --replay stand/bench/b2-haiku
python stand/bench/compare.py stand/bench/b2-haiku stand/bench/b2-sonnet stand/bench/b2-opus
python -m unittest stand.bench.test_llm stand.bench.test_bench stand.play.test_play stand.test_choices -v
```

The comparison is a one-screen table of model/effort, turns, steps, invalid/refusals, end reason, USD,
latency and score vector. Compare equal runtime/rules/input identities and limits. The owner's round
is Haiku medium, Sonnet medium and Opus low. Fable is NOT RUN and is excluded from these commands.

`test_llm_native` is a separate opt-in unittest using the rebuilt local x64 profile and the stdlib fake
HTTP server. It records a 3-turn B1 baseline, converts those decisions to canned Claude responses,
injects one malformed answer, one illegal choice, one real host refusal and a 429, then requires a
byte-identical offline replay and budget stop. It scans every written episode file for the canary key.
The synthetic runtime used by the fast unit tests does not qualify the real engine.

```powershell
$env:CIV5_B2_NATIVE_TESTS='1'
python -m unittest stand.bench.test_llm_native -v
Remove-Item Env:CIV5_B2_NATIVE_TESTS
```

Build with `host/build_x64.py --vp <isolated patched source tree> --jobs 2` using the existing read-only
toolchain and cached Lua archive (no downloads). The existing R2/final-trace patches must be present,
including `vp_x64_save_counts.patch`; no new VP patch is needed. Publish that build's exe, gameplay/Lua/
SQLite DLLs, zlib dependency and build manifest to this checkout's `host/out/x64-final-trace/`.
See `stand/evidence/b2-live.json` for what was actually run, source/build hashes and limits.

The separate ten-turn check invokes the public CLI for B1, `--agent llm --api-base <loopback>`,
and offline replay. Fake replies use the real B1 decisions; each request is checked against the H1
renderer of the corresponding real player observation. Replay runs with the server closed and both
key variables absent. It requires byte-identical journals, equal B1 observations/actions and clean
player-observation audits; all three episode directories are scanned for the generated canary key.

```powershell
python stand/bench/check_llm_native.py --name b2-native-10
```

Use a fresh `--name` to repeat. Evidence is `host/work/b2/<name>.json`; CLI logs and the full per-step
real-renderer/prompt/reply measurements are retained. Offline token estimates use
`ceil(UTF-8 bytes / 4)` for each text block, with the actual K=4 history. All prompt tokens are priced
at cache-write rate, with no assumed cache hits; ten-turn totals are multiplied by three. These are
measurements of real engine text with an explicit token proxy, not Claude tokenizer counts. Provider
framing, thinking, actual cache usage and a model's longer replies remain unmeasured. The max-output
scenario uses 2048 output tokens per decision; neither scenario guarantees 30 turns within $2.

### B2 measured qualification (iteration 2)

**DONE for fake-server qualification.** Branch build + native unittest PASS; real engine ten-turn
fake/replay PASS (63 commands, no refusals, SHA256 `aaef5e786a86af86ed07d908bcf3b0b789a11a58382f273392b2f40d096f10e7`).
All seven qualification sessions pass the actual player-observation audit and canary scan; 49 pure tests PASS.
The native fault test separately exercises two invalid responses, 429, a real host refusal and budget.
Real models remain NOT RUN. Real provider spend is $0.

| Model | Owner effort | USD / 30 turns, short B1 replies | USD / 30 turns, 2048 output/step | Real run |
|---|---|---:|---:|---|
| claude-haiku-5-5 | medium | $0.067603 | $0.258616 | NOT RUN |
| claude-sonnet-5-5 | medium | $1.352062 | $5.172322 | NOT RUN |
| claude-opus-5-5 | low | $2.704125 | $10.344645 | NOT RUN |

Measured ten-turn trajectory: 63 decisions; 30-turn proxy totals are
520,641 input tokens charged at cache-write rate and
5,046 output tokens. Each row in evidence retains real renderer,
full K=4 prompt and scripted reply UTF-8 sizes plus `ceil(bytes/4)` estimates. No cache hits are assumed.
Actual Claude tokenization, protocol framing, thinking, output length, cache use and model decision count
remain unmeasured. The 2048-output scenario is a sensitivity calculation, not a hard cost ceiling.
