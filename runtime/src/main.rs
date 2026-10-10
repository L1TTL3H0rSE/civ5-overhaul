use serde::Deserialize;
use serde_json::{Value, json};
mod observation;
use std::{
    collections::{BTreeMap, BTreeSet},
    env, fs,
    io::{self, BufRead, BufReader, Read, Write},
    path::{Path, PathBuf},
    process::{Child, Command, Stdio},
    sync::{atomic::{AtomicBool, Ordering}, mpsc::{self, Receiver}},
    thread,
    time::{Duration, Instant},
};

type Result<T> = std::result::Result<T, String>;
static CANCELLED: AtomicBool = AtomicBool::new(false);
const MAX_RESPONSE: usize = 64 * 1024;
const MAX_FILE: u64 = 32 * 1024 * 1024;

#[cfg(windows)]
fn contain_process() -> Result<()> {
    use windows_sys::Win32::{
        Foundation::CloseHandle,
        System::{
            Console::{CTRL_BREAK_EVENT, CTRL_C_EVENT, SetConsoleCtrlHandler},
            JobObjects::{AssignProcessToJobObject, CreateJobObjectW, JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE,
                JOBOBJECT_EXTENDED_LIMIT_INFORMATION, JobObjectExtendedLimitInformation, SetInformationJobObject},
            Threading::GetCurrentProcess,
        },
    };
    unsafe extern "system" fn cancel(event: u32) -> i32 {
        if event == CTRL_C_EVENT || event == CTRL_BREAK_EVENT {
            CANCELLED.store(true, Ordering::SeqCst);
            1
        } else { 0 }
    }
    // Join before spawning: every child inherits the job, with no spawn/assignment race.
    // The kernel closes this intentionally retained handle at process exit or parent termination.
    unsafe {
        let job = CreateJobObjectW(std::ptr::null(), std::ptr::null());
        if job.is_null() { return Err(format!("create job: {}", io::Error::last_os_error())); }
        let mut limits: JOBOBJECT_EXTENDED_LIMIT_INFORMATION = std::mem::zeroed();
        limits.BasicLimitInformation.LimitFlags = JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE;
        if SetInformationJobObject(job, JobObjectExtendedLimitInformation,
            &limits as *const _ as _, std::mem::size_of_val(&limits) as u32) == 0
            || AssignProcessToJobObject(job, GetCurrentProcess()) == 0 {
            let error = io::Error::last_os_error();
            CloseHandle(job);
            return Err(format!("contain runtime: {error}"));
        }
        if SetConsoleCtrlHandler(Some(cancel), 1) == 0 {
            return Err(format!("install cancellation handler: {}", io::Error::last_os_error()));
        }
    }
    Ok(())
}

#[cfg(not(windows))]
fn contain_process() -> Result<()> {
    Err("this runtime requires Windows job containment".into())
}

struct OwnedChild(Child);
impl Drop for OwnedChild {
    fn drop(&mut self) {
        if !matches!(self.0.try_wait(), Ok(Some(_))) {
            let _ = self.0.kill();
        }
        let _ = self.0.wait();
    }
}

fn check_deadline(deadline: Instant) -> Result<()> {
    if CANCELLED.load(Ordering::SeqCst) { return Err("cancelled".into()); }
    if Instant::now() >= deadline { return Err("timeout: session deadline exceeded".into()); }
    Ok(())
}

fn read_file(path: &Path) -> Result<Vec<u8>> {
    let mut bytes = Vec::new();
    fs::File::open(path).and_then(|f| f.take(MAX_FILE + 1).read_to_end(&mut bytes))
        .map_err(|e| format!("{}: {e}", path.display()))?;
    if bytes.len() as u64 > MAX_FILE { return Err(format!("{}: oversized file", path.display())); }
    Ok(bytes)
}

fn read_json(path: &Path) -> Result<Value> {
    serde_json::from_slice(&read_file(path)?).map_err(|e| format!("{}: {e}", path.display()))
}

fn integer(value: &Value, key: &str) -> Result<i64> {
    value.get(key).and_then(Value::as_i64).ok_or_else(|| format!("missing/invalid integer {key}"))
}

#[derive(Debug)]
struct Action {
    line: String,
    id: u64,
    turn: i64,
    phase: String,
    player: i64,
    unit: i64,
    kind: String,
    x: i64,
    y: i64,
    symbol: String,
}

fn read_actions(path: &Path) -> Result<Vec<Action>> {
    let bytes = read_file(path)?;
    if bytes.is_empty() || !bytes.is_ascii() || !bytes.ends_with(b"\n") {
        return Err("actions must be nonempty ASCII with complete newline-terminated records".into());
    }
    let input = std::str::from_utf8(&bytes).map_err(|e| e.to_string())?;
    let mut actions = Vec::new();
    let mut names = checkpoint_names();
    let mut human_phase = false;
    for line in input.lines() {
        let action = parse_action(line, actions.len() as u64 + 1, human_phase, &mut names)?;
        human_phase |= action.phase == "human_active";
        if let Some(previous) = actions.last() {
            let previous: &Action = previous;
            if action.turn != previous.turn + i64::from(previous.kind == "end_turn") {
                return Err("action turn order is inconsistent".into());
            }
        }
        actions.push(action);
    }
    Ok(actions)
}

fn checkpoint_names() -> BTreeSet<String> {
    ["initial", "final", "loaded", "post_load", "after_command"].into_iter().map(String::from).collect()
}

fn parse_action(line: &str, expected_id: u64, human_phase: bool, names: &mut BTreeSet<String>) -> Result<Action> {
    let fields: Vec<_> = line.split_ascii_whitespace().collect();
    if fields.len() != 9 || line.len() + 2 > 1024 { return Err("invalid nine-token action line".into()); }
    let number = |i: usize| fields[i].parse::<i32>().map(i64::from).map_err(|_| "invalid action integer".to_string());
    let id = number(0)?;
    let action = Action { line: line.into(), id: id as u64, turn: number(1)?, phase: fields[2].into(),
        player: number(3)?, unit: number(4)?, kind: fields[5].into(), x: number(6)?, y: number(7)?,
        symbol: fields[8].into() };
    if id <= 0 || id as u64 != expected_id || action.turn < 0 || !(0..64).contains(&action.player)
        || !["initial", "human_active"].contains(&fields[2]) {
        return Err("invalid action sequence/turn/player/phase".into());
    }
    if action.phase == "initial" && (human_phase || action.kind != "checkpoint") {
        return Err("initial phase is only allowed for leading checkpoints".into());
    }
    match action.kind.as_str() {
        "event_choice" if action.unit == -1 && action.x >= 0 && action.y >= 0 && fields[8] == "-" => (),
        "league_enact" if action.unit == -1 && action.x >= 0 && action.y >= -1 && fields[8] == "-" => (),
        "league_repeal" if action.unit == -1 && action.x >= 0 && action.y == -1 && fields[8] == "-" => (),
        "move" if action.unit >= 0 && action.x >= 0 && action.y >= 0 && fields[8] == "-" => (),
        "skip" if action.unit >= 0 && action.x == -1 && action.y == -1 && fields[8] == "-" => (),
        "continue_mission" if action.unit >= 0 && action.x == -1 && action.y == -1 && fields[8] == "-" => (),
        "found" if action.unit >= 0 && action.x == -1 && action.y == -1 && fields[8] == "-" => (),
        "research" if action.unit == -1 && action.x == -1 && action.y == -1
            && valid_symbol(fields[8], "TECH_") => (),
        "policy" if action.unit == -1 && action.x == -1 && action.y == -1 && valid_symbol(fields[8], "POLICY_") => (),
        "project" | "process" if action.unit == -1 && action.x >= 0 && action.y >= 0 && valid_symbol(fields[8], if action.kind == "project" {"PROJECT_"} else {"PROCESS_"}) => (),
        "policy_branch" if action.unit == -1 && action.x == -1 && action.y == -1
            && valid_symbol(fields[8], "POLICY_BRANCH_") => (),
        "production" if action.unit == -1 && action.x >= 0 && action.y >= 0
            && valid_symbol(fields[8], "BUILDING_") => (),
        "train" if action.unit == -1 && action.x >= 0 && action.y >= 0
            && valid_symbol(fields[8], "UNIT_") => (),
        "build" if action.unit >= 0 && action.x >= 0 && action.y >= 0
            && fields[8] == "BUILD_FARM" => (),
        "attack" | "ranged_attack" if action.unit >= 0 && action.x >= 0 && action.y >= 0
            && attack_target(fields[8]).is_ok_and(|(player, _)| player != action.player) => (),
        "promotion" if action.unit >= 0 && action.x == -1 && action.y == -1 && valid_symbol(fields[8], "PROMOTION_") => (),
        "promote" if action.unit >= 0 && action.x == -1 && action.y == -1
            && supported_promotion(fields[8]) => (),
        "end_turn" if action.unit == -1 && action.x == -1 && action.y == -1 && fields[8] == "-" => (),
        "checkpoint" if action.unit == -1 && action.x == -1 && action.y == -1
            && !fields[8].is_empty() && fields[8].len() <= 48
            && fields[8].bytes().all(|b| b.is_ascii_lowercase() || b.is_ascii_digit() || b == b'_')
            && !fields[8].starts_with("step_") && names.insert(fields[8].into()) => (),
        _ => return Err(format!("invalid fields for action {}", action.id)),
    }
    Ok(action)
}

fn valid_symbol(value: &str, prefix: &str) -> bool {
    value.starts_with(prefix) && value.len() > prefix.len() && value.len() <= 96
        && value.bytes().all(|b| b.is_ascii_uppercase() || b.is_ascii_digit() || b == b'_')
}

fn supported_promotion(value: &str) -> bool {
    matches!(value, "PROMOTION_SHOCK_1" | "PROMOTION_DRILL_1")
}

fn attack_target(value: &str) -> Result<(i64, i64)> {
    let (player, unit) = value.split_once(':').ok_or("attack requires player:unit target")?;
    if player.is_empty() || unit.is_empty() || !player.bytes().chain(unit.bytes()).all(|b| b.is_ascii_digit()) {
        return Err("invalid attack target".into());
    }
    let player = player.parse::<i32>().map(i64::from).map_err(|_| "invalid target player")?;
    let unit = unit.parse::<i32>().map(i64::from).map_err(|_| "invalid target unit")?;
    if !(0..64).contains(&player) { return Err("invalid target player".into()); }
    Ok((player, unit))
}

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Response {
    version: u32,
    id: u64,
    status: String,
    pid: u32,
    turn: i64,
    active_player: i64,
    phase: String,
    snapshot: Option<String>,
    error: Option<String>,
}

struct State { data: Value, turn: i64, player: i64, phase: String, refusal: Option<String> }

// The live host always supplies this projection, even when its combat journals are empty.
// Optional, unobserved VP subsystems remain outside this minimum contract.
fn snapshot_shape(data: &Value) -> Result<()> {
    for key in ["version", "turn", "game_state", "active_player"] {
        integer(data, key)?;
    }
    if !data["players"].is_array() { return Err("missing/invalid players array".into()); }
    for key in ["map", "diagnostics", "diagnostics.rng", "diagnostics.rng.sync", "diagnostics.economy", "diagnostics.coverage",
                "diagnostics.combat", "diagnostics.city_health"] {
        let value = key.split('.').try_fold(data, |value, part| value.get(part));
        if !value.is_some_and(Value::is_object) { return Err(format!("missing/invalid {key} object")); }
    }
    for key in ["w", "h", "land", "owned"] {
        if integer(&data["map"], key).is_err() { return Err(format!("missing/invalid map.{key} integer")); }
    }
    if !data["map"]["plots_hash"].is_string() { return Err("missing/invalid map.plots_hash string".into()); }
    let sync = &data["diagnostics"]["rng"]["sync"];
    if !sync["seed"].as_str().is_some_and(|s| !s.is_empty() && s.bytes().all(|c| c.is_ascii_digit()) && s.parse::<u64>().is_ok()) {
        return Err("missing/invalid diagnostics.rng.sync.seed".into());
    }
    for key in ["call_count", "reset_count"] {
        if !sync[key].as_i64().is_some_and(|n| n >= 0) { return Err(format!("missing/invalid diagnostics.rng.sync.{key}")); }
    }
    let economy = &data["diagnostics"]["economy"];
    if economy["version"] != 1 || !economy["players"].as_array().is_some_and(|p| p.iter().all(Value::is_object)) {
        return Err("missing/invalid diagnostics.economy version/players".into());
    }
    let coverage = &data["diagnostics"]["coverage"];
    let observed = coverage["observed"].as_array().ok_or("missing/invalid diagnostics.coverage.observed")?;
    let missing = coverage["missing"].as_object().ok_or("missing/invalid diagnostics.coverage.missing")?;
    if observed.iter().any(|v| !v.as_str().is_some_and(|s| !s.is_empty()))
        || missing.iter().any(|(p, why)| p.is_empty() || !why.as_str().is_some_and(|s| !s.is_empty())) {
        return Err("invalid diagnostics.coverage entries".into());
    }
    for required in ["diagnostics.combat", "diagnostics.city_health", "diagnostics.rng.sync"] {
        if missing.keys().any(|path| path == required || path.starts_with(&format!("{required}."))
            || path.starts_with(&format!("{required}[")) || required.starts_with(&format!("{path}."))) {
            return Err(format!("unavailable {required} coverage"));
        }
    }
    // Unsupported project/process production can remain unobserved during movement-only sessions.
    // The economy action verifier, not this minimum combat contract, requires those fields.
    if missing.contains_key("diagnostics.economy") { return Err("unavailable diagnostics.economy coverage".into()); }
    for required in ["diagnostics.combat", "diagnostics.city_health"] {
        if !observed.iter().any(|path| path == required) { return Err(format!("missing {required} coverage observation")); }
    }
    Ok(())
}

fn first_difference(before: &Value, after: &Value, path: &str) -> Option<String> {
    if before == after { return None; }
    match (before, after) {
        (Value::Object(a), Value::Object(b)) => {
            for key in a.keys().chain(b.keys()).collect::<BTreeSet<_>>() {
                let child = format!("{path}.{key}");
                match (a.get(key), b.get(key)) {
                    (Some(a), Some(b)) => if let Some(diff) = first_difference(a, b, &child) { return Some(diff); },
                    _ => return Some(child),
                }
            }
        }
        (Value::Array(a), Value::Array(b)) => {
            for (i, (a, b)) in a.iter().zip(b).enumerate() {
                if let Some(diff) = first_difference(a, b, &format!("{path}[{i}]")) { return Some(diff); }
            }
            if a.len() != b.len() { return Some(format!("{path}[{}]", a.len().min(b.len()))); }
        }
        _ => return Some(path.into()),
    }
    None
}

fn unchanged_snapshot(before: &State, after: &State, operation: &str) -> Result<()> {
    // Envelope metadata, raw serialization hashes and volatile bytes are not game values.
    for key in ["version", "turn", "game_state", "active_player", "players", "map", "diagnostics"] {
        let a = before.data.get(key).ok_or_else(|| format!("{operation}: missing previous {key}"))?;
        let b = after.data.get(key).ok_or_else(|| format!("{operation}: missing {key}"))?;
        if let Some(path) = first_difference(a, b, key) { return Err(format!("{operation}: snapshot changed at {path}")); }
    }
    Ok(())
}

fn player(state: &State, id: i64) -> Result<&Value> {
    let players = state.data["players"].as_array().ok_or("missing players")?;
    let mut matches = players.iter().filter(|p| p["id"].as_i64() == Some(id));
    let found = matches.next().ok_or_else(|| format!("player {id} missing"))?;
    if matches.next().is_some() { return Err(format!("duplicate player {id}")); }
    Ok(found)
}

fn active_human(state: &State, id: i64) -> Result<()> {
    let p = player(state, id)?;
    if state.player != id || ["human", "alive", "turn_active"].iter().any(|key| p[key] != true) {
        return Err(format!("player {id} is not the active living human"));
    }
    Ok(())
}

fn unit(state: &State, player_id: i64, id: i64) -> Result<&Value> {
    let units = player(state, player_id)?["units"].as_array().ok_or("missing units")?;
    let mut matches = units.iter().filter(|u| u["id"].as_i64() == Some(id));
    let found = matches.next().ok_or_else(|| format!("unit {id} missing for player {player_id}"))?;
    if matches.next().is_some() { return Err(format!("duplicate unit {id}")); }
    for key in ["x", "y", "moves"] {
        if integer(found, key)? < 0 { return Err(format!("invalid unit {id} {key}")); }
    }
    Ok(found)
}

fn cities(state: &State, player_id: i64) -> Result<BTreeMap<i64, (i64, i64)>> {
    let mut result = BTreeMap::new();
    for city in player(state, player_id)?["cities"].as_array().ok_or("missing cities")? {
        let (id, x, y) = (integer(city, "id")?, integer(city, "x")?, integer(city, "y")?);
        if id < 0 || x < 0 || y < 0 || result.insert(id, (x, y)).is_some() {
            return Err("invalid/duplicate city identity".into());
        }
    }
    Ok(result)
}

fn economy(state: &State, player_id: i64) -> Result<&Value> {
    if let Some(missing) = state.data.pointer("/diagnostics/coverage/missing") {
        let gaps = missing.as_object().ok_or("invalid diagnostic coverage gaps")?;
        if gaps.keys().any(|path| path == "diagnostics.economy" || path.starts_with("diagnostics.economy.")) {
            return Err("economy has a declared coverage gap".into());
        }
    }
    let economy = &state.data["diagnostics"]["economy"];
    if integer(economy, "version")? != 1 { return Err("invalid economy version".into()); }
    let players = economy["players"].as_array().ok_or("missing economy players")?;
    let mut matches = players.iter().filter(|p| p["id"].as_i64() == Some(player_id));
    let found = matches.next().ok_or("missing player economy")?;
    if matches.next().is_some() { return Err("duplicate player economy".into()); }
    integer(found, "blocking_type")?;
    Ok(found)
}

fn economy_city(state: &State, player_id: i64, id: i64, xy: (i64, i64)) -> Result<&Value> {
    if cities(state, player_id)?.get(&id) != Some(&xy) { return Err("city identity changed".into()); }
    let cities = economy(state, player_id)?["cities"].as_array().ok_or("missing economy cities")?;
    let mut matches = cities.iter().filter(|c| c["id"].as_i64() == Some(id));
    let found = matches.next().ok_or("missing city economy")?;
    if matches.next().is_some() || integer(found, "owner")? != player_id
        || (integer(found, "x")?, integer(found, "y")?) != xy {
        return Err("city economy identity mismatch".into());
    }
    Ok(found)
}

fn contains_symbol(value: &Value, key: &str, symbol: &str) -> Result<bool> {
    let values = value[key].as_array().ok_or_else(|| format!("missing {key}"))?;
    let mut found = false;
    for item in values {
        let item = item.as_str().filter(|s| !s.is_empty()).ok_or_else(|| format!("invalid {key}"))?;
        found |= item == symbol;
    }
    Ok(found)
}

#[derive(Clone, PartialEq, Eq)]
struct PolicyBranch { kind: String, opener: Option<String>, unlocked: bool }

struct Policies {
    finishers: BTreeMap<String, BTreeSet<String>>,
    culture100: i64,
    next_cost: i64,
    free: i64,
    owned: BTreeSet<String>,
    branches: BTreeMap<i64, PolicyBranch>,
}

fn policies(state: &State, player_id: i64) -> Result<Policies> {
    let value = &economy(state, player_id)?["policies"];
    if integer(value, "version")? != 1 { return Err("invalid policies version".into()); }
    let mut result = Policies { culture100: integer(value, "culture100")?, next_cost: integer(value, "next_cost")?,
        free: integer(value, "free")?, owned: BTreeSet::new(), branches: BTreeMap::new(), finishers: BTreeMap::new() };
    if let Some(rows) = value.get("finishers") {
        for row in rows.as_array().ok_or("invalid policy finishers")? {
            let symbol = row["type"].as_str().filter(|s| valid_symbol(s, "POLICY_")).ok_or("invalid finisher type")?;
            let mut required = BTreeSet::new();
            for member in row["policies"].as_array().ok_or("missing finisher requirements")? {
                let name = member.as_str().filter(|s| valid_symbol(s, "POLICY_")).ok_or("invalid finisher member")?;
                if !required.insert(name.into()) { return Err("duplicate finisher member".into()); }
            }
            if result.finishers.insert(symbol.into(), required).is_some() { return Err("duplicate finisher type".into()); }
        }
    }
    if result.culture100 < 0 || result.next_cost < 0 || result.free < 0 { return Err("invalid policy budget".into()); }
    for symbol in value["owned"].as_array().ok_or("missing owned policies")? {
        let symbol = symbol.as_str().filter(|s| valid_symbol(s, "POLICY_")).ok_or("invalid owned policy")?;
        if !result.owned.insert(symbol.into()) { return Err("duplicate owned policy".into()); }
    }
    let mut types = BTreeSet::new();
    for branch in value["branches"].as_array().ok_or("missing policy branches")? {
        let id = integer(branch, "id")?;
        let kind = branch["type"].as_str().filter(|s| valid_symbol(s, "POLICY_BRANCH_")).ok_or("invalid policy branch type")?;
        let opener = match branch.get("opener").ok_or("missing policy branch opener")? {
            Value::Null => None,
            Value::String(symbol) if valid_symbol(symbol, "POLICY_") => Some(symbol.clone()),
            _ => return Err("invalid policy branch opener".into()),
        };
        let unlocked = branch["unlocked"].as_bool().ok_or("missing/invalid policy branch unlocked")?;
        if id < 0 || !types.insert(kind) || result.branches.insert(id,
            PolicyBranch { kind: kind.into(), opener, unlocked }).is_some() {
            return Err("invalid/duplicate policy branch identity".into());
        }
    }
    Ok(result)
}

fn policy_branch<'a>(policies: &'a Policies, symbol: &str) -> Result<&'a PolicyBranch> {
    let branch = policies.branches.values().find(|branch| branch.kind == symbol).ok_or("policy branch identity missing")?;
    if branch.unlocked { return Err("policy branch already unlocked".into()); }
    if policies.free == 0 && policies.culture100 / 100 < policies.next_cost {
        return Err("policy branch budget is insufficient".into());
    }
    Ok(branch)
}

fn check_policies(before: &Policies, after: &Policies, selected: Option<&str>) -> Result<()> {
    let mut expected_branches = before.branches.clone();
    let mut expected_owned = before.owned.clone();
    if let Some(symbol) = selected.filter(|s| s.starts_with("POLICY_BRANCH_")) {
        let branch = policy_branch(before, symbol)?;
        if let Some(opener) = &branch.opener { expected_owned.insert(opener.clone()); }
        expected_branches.values_mut().find(|branch| branch.kind == symbol).unwrap().unlocked = true;
    }
    if let Some(symbol) = selected.filter(|s| !s.starts_with("POLICY_BRANCH_")) {
        expected_owned.insert(symbol.into());
        for (finisher, required) in &before.finishers {
            if required.contains(symbol) && required.is_subset(&expected_owned) { expected_owned.insert(finisher.clone()); }
        }
    }
    if before.finishers != after.finishers { return Err("policy finisher metadata changed".into()); }
    if expected_branches != after.branches || expected_owned != after.owned {
        return Err("policy acknowledgment changed identity, lost ownership or lacks exact branch/opener effect".into());
    }
    Ok(())
}

fn progress(value: &Value, symbol: &str) -> Result<(i64, i64)> {
    if value["type"].as_str() != Some(symbol) { return Err(format!("selection does not match {symbol}")); }
    let (id, amount, cost) = (integer(value, "id")?, integer(value, "progress100")?, integer(value, "cost")?);
    if id < 0 || amount < 0 || cost <= 0 { return Err(format!("invalid progress/cost for {symbol}")); }
    Ok((id, amount))
}

fn validate_selection(value: &Value, production: bool) -> Result<()> {
    let keys = ["id", "type", "progress100", "cost"];
    if !value.as_object().is_some_and(|o| o.len() == keys.len() + usize::from(production)
        && keys.iter().all(|k| o.contains_key(*k)) && (!production || o.contains_key("kind"))) {
        return Err("selection requires complete research/production fields".into());
    }
    let id = integer(value, "id")?;
    if id == -1 {
        if ["type", "progress100", "cost"].iter().any(|k| value[*k] != Value::Null)
            || (production && value["kind"] != "none") {
            return Err("idle selection requires null type/progress100/cost and no production kind".into());
        }
    } else {
        let prefix = if !production { "TECH_" } else {
            match value["kind"].as_str() {
                Some("building") => "BUILDING_", Some("unit") => "UNIT_", Some("project") => "PROJECT_", Some("process") => "PROCESS_",
                _ => return Err("invalid active production kind".into()),
            }
        };
        let symbol = value["type"].as_str().filter(|s| valid_symbol(s, prefix)).ok_or("invalid selection type")?;
        progress(value, symbol)?;
    }
    Ok(())
}

fn research_progress(state: &State, player_id: i64, symbol: &str) -> Result<Option<(i64, i64)>> {
    let economy = economy(state, player_id)?;
    if contains_symbol(economy, "known_techs", symbol)? {
        validate_selection(&economy["research"], false)?;
        return Ok(None);
    }
    if economy["research"]["type"].as_str() != Some(symbol) && economy.get("research_bank").is_some() {
        return stored_progress(&economy["research_bank"], symbol).map(Some);
    }
    progress(&economy["research"], symbol).map(Some)
}

fn stored_progress(bank: &Value, symbol: &str) -> Result<(i64, i64)> {
    let rows = bank.as_array().ok_or("missing retained progress bank")?;
    let mut types = BTreeSet::new();
    let mut found = None;
    for row in rows {
        let name = row["type"].as_str().ok_or("invalid retained progress symbol")?;
        let value = (integer(row, "id")?, integer(row, "progress100")?);
        if value.0 < 0 || value.1 < 0 || !types.insert(name) { return Err("invalid/duplicate retained progress".into()); }
        if name == symbol { found = Some(value); }
    }
    found.ok_or_else(|| format!("retained progress missing for {symbol}"))
}

fn production_decay(state: &State, player: i64, city: i64, symbol: &str) -> Result<(i64, i64, i64)> {
    let path = "diagnostics.production_decay";
    let coverage = &state.data["diagnostics"]["coverage"];
    if !coverage["observed"].as_array().ok_or("missing decay coverage")?.iter().any(|p| p == path)
        || coverage["missing"].as_object().ok_or("missing decay coverage gaps")?.keys().any(|p| p.starts_with(path)) {
        return Err("production decay has no native coverage".into());
    }
    let data = &state.data["diagnostics"]["production_decay"];
    let order = if symbol.starts_with("UNIT_") { 0 } else if symbol.starts_with("BUILDING_") { 1 } else { return Err("unsupported production decay kind".into()); };
    let mut rules = data["rules"].as_array().ok_or("missing decay rules")?.iter().filter(|r| r["order"].as_i64() == Some(order));
    let rule = rules.next().ok_or("missing decay rule")?;
    if rules.next().is_some() { return Err("duplicate decay rule".into()); }
    let mut cities = data["cities"].as_array().ok_or("missing decay cities")?.iter().filter(|r| r["player"].as_i64() == Some(player) && r["city"].as_i64() == Some(city));
    let row = cities.next().ok_or("missing native decay city")?;
    if cities.next().is_some() { return Err("duplicate decay city".into()); }
    let mut orders = row["orders"].as_array().ok_or("missing decay orders")?.iter().filter(|r| r["type"] == symbol);
    let turns = integer(orders.next().ok_or("missing native decay clock")?, "turns")?;
    if orders.next().is_some() { return Err("duplicate decay clock".into()); }
    let (after, percent) = (integer(rule, "after")?, integer(rule, "percent")?);
    if turns < 0 || after < 0 || !(0..=100).contains(&percent) { return Err("invalid native decay state".into()); }
    Ok((turns, after, percent))
}

fn decayed_progress(amount: i64, old: (i64,i64,i64), next: (i64,i64,i64)) -> Result<i64> {
    if amount < 100 || old.0.checked_add(1) != Some(next.0) || old.1 != next.1 || old.2 != next.2 || next.0 <= next.1 {
        return Err("production decay lacks its exact native clock/rule transition".into());
    }
    // CvCity::doDecay uses whole production, integer percent division, then SetProduction(*100).
    (amount / 100).checked_mul(next.2).map(|n| n / 100 * 100).ok_or_else(|| "production decay overflow".into())
}

fn check_suspended_production(before: &State, after: &State, player: i64, city: i64, xy: (i64,i64), symbol: &str, end_turn: bool) -> Result<()> {
    let old_city = economy_city(before, player, city, xy)?;
    let next_city = economy_city(after, player, city, xy)?;
    let old = stored_progress(&old_city["production_bank"], symbol)?;
    let next = stored_progress(&next_city["production_bank"], symbol)?;
    if old == next { return Ok(()); }
    if !end_turn || old.0 != next.0 || next.1 >= old.1 || old_city["production"]["type"] == symbol {
        return Err("suspended production changed without native decay".into());
    }
    let expected = decayed_progress(old.1, production_decay(before, player, city, symbol)?, production_decay(after, player, city, symbol)?)?;
    if next.1 != expected { return Err("suspended production disagrees with measured decay rule".into()); }
    Ok(())
}

#[cfg(test)]
mod replacement_tests {
    use super::*;

    #[test]
    fn lost_wonder_requires_a_new_native_refund_with_exact_rounding() {
        let symbol="BUILDING_GREAT_LIBRARY";
        let state=|turn,amount,selected,culture,events| State {turn,player:0,phase:"human_active".into(),refusal:None,
            data:json!({"players":[{"id":0,"cities":[{"id":1174,"x":65,"y":33}]}],"diagnostics":{"coverage":{"observed":["diagnostics.production_refunds"],"missing":{}},"production_refunds":events,"economy":{"version":1,"players":[{"id":0,"blocking_type":-1,"policies":{"culture100":culture},
                "cities":[{"id":1174,"owner":0,"x":65,"y":33,"production":{"type":selected},"built_buildings":[],
                    "production_bank":[{"id":62,"type":symbol,"progress100":amount}]}]}]}}})};
        let proof=json!({"seq":1,"turn":128,"player":0,"city":1174,"x":65,"y":33,"building":62,"type":symbol,
            "class_id":62,"global_limit":1,"created":1,"production100":29633,"production_percent":100,"culture_percent":33,
            "culture_before100":48160,"culture_after100":57860,"refund":97});
        let old=state(128,29633,json!(symbol),48160,json!([]));
        let next=state(129,0,json!(null),59060,json!([proof.clone()]));
        assert!(native_wonder_refund(&old,&next,0,1174,(65,33),symbol).unwrap());
        for (field,bad) in [("refund",98),("created",0),("production100",29600),("culture_after100",57859),("seq",2),("turn",130),("city",1175)] {
            let mut changed=proof.clone();changed[field]=json!(bad);
            let after=state(129,0,json!(null),59060,json!([changed]));
            assert!(!native_wonder_refund(&old,&after,0,1174,(65,33),symbol).unwrap_or(false),"{field}");
        }
        let missing=state(129,0,json!(null),59060,json!([]));
        assert!(!native_wonder_refund(&old,&missing,0,1174,(65,33),symbol).unwrap());
        let mut undeclared=state(129,0,json!(null),59060,json!([proof]));
        undeclared.data["diagnostics"]["coverage"]["observed"]=json!([]);
        assert!(native_wonder_refund(&old,&undeclared,0,1174,(65,33),symbol).is_err());
        assert!(check_progress(Some((62,29633)),Some((62,0)),true).is_err());
    }

    #[test]
    fn saved_move_requires_its_real_target_or_exhaustion_on_the_same_mission() {
        let before = json!({"x":65,"y":33,"moves":120});
        let mission = json!({"type":0,"data1":64,"data2":33,"flags":16777216,"push_turn":41});
        assert!(check_saved_move(&before, &mission, &json!({"x":64,"y":33,"moves":60}), &json!([])).is_ok());
        assert!(check_saved_move(&before, &mission, &json!({"x":65,"y":34,"moves":0}), &mission).is_ok());
        assert!(check_saved_move(&before, &mission, &before, &json!([])).is_ok());
        for (after, remaining) in [
            (json!({"x":64,"y":33,"moves":120}), json!([])),
            (json!({"x":64,"y":34,"moves":60}), json!([])),
            (json!({"x":64,"y":33,"moves":60}), Value::Null),
            (json!({"x":65,"y":34,"moves":60}), mission.clone()),
            (before.clone(), mission.clone()),
        ] { assert!(check_saved_move(&before, &mission, &after, &remaining).is_err()); }
    }

    #[test]
    fn retained_progress_keeps_exact_hundredths_and_identity() {
        let bank = json!([{"id":1,"type":"TECH_POTTERY","progress100":1268},
                          {"id":4,"type":"TECH_MINING","progress100":634}]);
        let prior = stored_progress(&bank, "TECH_POTTERY").unwrap();
        assert_eq!(prior, (1,1268));
        assert!(check_progress(Some(prior), Some((1,1268)), false).is_ok());
        assert!(check_progress(Some(prior), Some((1,1267)), false).is_err());
        assert!(check_progress(Some(prior), Some((4,1268)), false).is_err());
        assert!(stored_progress(&bank, "TECH_UNKNOWN").is_err());
    }

    #[test]
    fn missing_duplicate_or_negative_retained_progress_is_not_zero() {
        for bank in [json!(null), json!([]), json!([{"id":1,"type":"TECH_POTTERY","progress100":-1}]),
            json!([{"id":1,"type":"TECH_POTTERY","progress100":1268},{"id":1,"type":"TECH_POTTERY","progress100":1268}])] {
            assert!(stored_progress(&bank, "TECH_POTTERY").is_err());
        }
    }
    #[test]
    fn decay_needs_native_timer_and_exact_whole_production_rounding() {
        assert_eq!(decayed_progress(400, (10,10,98), (11,10,98)).unwrap(), 300);
        assert_eq!(decayed_progress(899, (50,50,99), (51,50,99)).unwrap(), 700);
        for (old, next) in [((9,10,98),(10,10,98)), ((10,10,98),(12,10,98)), ((10,10,98),(11,10,99))] {
            assert!(decayed_progress(400, old, next).is_err());
        }
    }

    #[test]
    fn wounded_ranged_attacker_keeps_hp_with_zero_callback_slot() {
        let mut event = json!({"ranged":true,"defender_retaliates":false,
            "attacker_before_damage":53,"defender_inflicts":0,"attacker_final_damage":0});
        assert_eq!(event_damage(&event, "attacker").unwrap(), 53);
        event["attacker_final_damage"] = json!(53);
        assert!(event_damage(&event, "attacker").is_err());
        event["attacker_final_damage"] = json!(0);
        event["defender_inflicts"] = json!(1);
        assert!(event_damage(&event, "attacker").is_err());
    }
}

fn building_progress(state: &State, player_id: i64, id: i64, xy: (i64, i64), symbol: &str)
    -> Result<Option<(i64, i64)>> {
    let city = economy_city(state, player_id, id, xy)?;
    if contains_symbol(city, "built_buildings", symbol)? {
        validate_selection(&city["production"], true)?;
        return Ok(None);
    }
    if city["production"]["type"].as_str() != Some(symbol) && city.get("production_bank").is_some() {
        return stored_progress(&city["production_bank"], symbol).map(Some);
    }
    if city["production"]["kind"] != "building" { return Err("selected building production missing".into()); }
    progress(&city["production"], symbol).map(Some)
}

fn check_progress(before: Option<(i64, i64)>, after: Option<(i64, i64)>, end_turn: bool) -> Result<()> {
    match (before, after) {
        (None, None) => Ok(()),
        (Some(_), None) if end_turn => Ok(()),
        (Some((id, amount)), Some((next_id, next_amount)))
            if id == next_id && (if end_turn { next_amount > amount } else { next_amount == amount }) => Ok(()),
        _ => Err("research/production lost completion, changed identity or failed to advance".into()),
    }
}

fn unit_types(state: &State, player_id: i64) -> Result<BTreeMap<i64, String>> {
    let mut result = BTreeMap::new();
    for unit in player(state, player_id)?["units"].as_array().ok_or("missing units")? {
        let id = integer(unit, "id")?;
        let kind = unit["type"].as_str().filter(|s| valid_symbol(s, "UNIT_")).ok_or("invalid unit type")?;
        if id < 0 || result.insert(id, kind.into()).is_some() { return Err("invalid/duplicate unit identity".into()); }
    }
    Ok(result)
}

type UnitKey = (i64, i64);

struct CombatUnit {
    kind: String, xy: (i64, i64), moves: i64, damage: i64, max_hp: i64,
    experience100: i64, level: i64, ready: bool, promotions: BTreeSet<i64>,
}

struct CityHealth { xy: (i64, i64), damage: i64, max_hp: i64, components: Option<[i64;3]> }

struct Combat {
    promotion_effects: BTreeMap<String, (bool, bool, i64)>,
    types: BTreeMap<String, i64>, units: BTreeMap<UnitKey, CombatUnit>, event: Value, events: Vec<Value>,
    cities: BTreeMap<UnitKey, CityHealth>,
    city_changes: Vec<Value>,
}

fn combat(state: &State) -> Result<Combat> {
    let coverage = &state.data["diagnostics"]["coverage"];
    let observed = coverage["observed"].as_array().ok_or("missing combat coverage observations")?;
    let missing = coverage["missing"].as_object().ok_or("missing combat coverage gaps")?;
    if observed.iter().any(|v| !v.as_str().is_some_and(|s| !s.is_empty()))
        || missing.iter().any(|(path, why)| path.is_empty() || !why.as_str().is_some_and(|s| !s.is_empty()))
        || missing.keys().any(|path| path == "diagnostics" || path == "diagnostics.combat"
            || path.starts_with("diagnostics.combat.") || path.starts_with("diagnostics.combat[")) {
        return Err("invalid/unavailable combat coverage".into());
    }
    let value = &state.data["diagnostics"]["combat"];
    if integer(value, "version")? != 1 { return Err("invalid combat version".into()); }
    let mut result = Combat { promotion_effects: BTreeMap::new(), types: BTreeMap::new(), units: BTreeMap::new(), cities: BTreeMap::new(), city_changes: Vec::new(),
        event: value.get("last_event").ok_or("missing last combat event")?.clone(),
        events: value["events"].as_array().ok_or("missing ordered combat events")?.clone() };
    let mut ids = BTreeSet::new();
    for item in value["promotion_types"].as_array().ok_or("missing promotion types")? {
        let kind = item["type"].as_str().filter(|s| supported_promotion(s)).ok_or("unsupported promotion descriptor")?;
        let id = integer(item, "id")?;
        if id < 0 || !ids.insert(id) || result.types.insert(kind.into(), id).is_some() {
            return Err("invalid/duplicate promotion descriptor".into());
        }
    }
    if result.types.len() != 2 { return Err("missing supported promotion descriptor".into()); }
    if let Some(catalog) = value.get("promotion_catalog") {
        let mut catalog_types = BTreeMap::new();
        let mut catalog_ids = BTreeSet::new();
        for row in catalog.as_array().ok_or("invalid promotion catalog")? {
            let symbol = row["type"].as_str().filter(|s| valid_symbol(s, "PROMOTION_")).ok_or("invalid promotion symbol")?;
            let id = integer(row, "id")?;
            if id < 0 || !catalog_ids.insert(id) || catalog_types.insert(symbol.into(), id).is_some() { return Err("duplicate promotion catalog identity".into()); }
            result.promotion_effects.insert(symbol.into(), (row["insta_heal"].as_bool().ok_or("missing insta heal metadata")?,
                row["leader"].as_bool().ok_or("missing leader metadata")?, integer(row, "max_hp_change")?));
        }
        if result.types.iter().any(|(symbol, id)| catalog_types.get(symbol) != Some(id)) { return Err("promotion catalog changed legacy identities".into()); }
        result.types = catalog_types;
    }

    let mut roots = BTreeSet::new();
    let mut players = BTreeSet::new();
    for p in state.data["players"].as_array().ok_or("missing combat root players")? {
        let player = integer(p, "id")?;
        if !(0..64).contains(&player) || !players.insert(player) { return Err("invalid/duplicate combat player".into()); }
        for id in unit_types(state, player)?.keys() { roots.insert((player, *id)); }
    }
    for item in value["units"].as_array().ok_or("missing combat units")? {
        let key = (integer(item, "player")?, integer(item, "id")?);
        let root = unit(state, key.0, key.1)?;
        let mut parsed = CombatUnit { kind: root["type"].as_str().ok_or("missing combat unit type")?.into(),
            xy: (integer(root, "x")?, integer(root, "y")?), moves: integer(root, "moves")?, damage: integer(root, "damage")?,
            max_hp: integer(item, "max_hp")?, experience100: integer(item, "experience100")?, level: integer(item, "level")?,
            ready: item["promotion_ready"].as_bool().ok_or("invalid promotion readiness")?, promotions: BTreeSet::new() };
        for id in item["promotions"].as_array().ok_or("missing owned promotions")? {
            let id = id.as_i64().filter(|id| *id >= 0).ok_or("invalid owned promotion")?;
            if !parsed.promotions.insert(id) { return Err("duplicate owned promotion".into()); }
        }
        if item["in_combat"].as_bool().ok_or("invalid in_combat flag")? || parsed.max_hp <= 0
            || parsed.damage < 0 || parsed.damage >= parsed.max_hp || parsed.experience100 < 0 || parsed.level < 1
            || result.units.insert(key, parsed).is_some() { return Err("invalid/duplicate/stuck combat unit".into()); }
    }
    if roots != result.units.keys().copied().collect() { return Err("combat/root living unit identities disagree".into()); }
    {
        let health = state.data["diagnostics"].get("city_health").ok_or("missing diagnostics.city_health")?;
        if integer(health, "version")? != 1 || missing.keys().any(|path| path == "diagnostics.city_health"
            || path.starts_with("diagnostics.city_health.") || path.starts_with("diagnostics.city_health[")) {
            return Err("invalid/unavailable city health".into());
        }
        let mut roots = BTreeMap::new();
        for player in players {
            for (id, xy) in cities(state, player)? { roots.insert((player, id), xy); }
        }
        let mut parsed = BTreeMap::new();
        for item in health["cities"].as_array().ok_or("missing city health cities")? {
            let key = (integer(item, "player")?, integer(item, "id")?);
            let components = item.get("max_hp_components").map(|value| -> Result<[i64;3]> {
                let values = value.as_array().ok_or("city HP components must be an array")?;
                if values.len() != 3 { return Err("city HP requires base/population/buildings components".into()); }
                let mut parsed = [0;3];
                for (i,v) in values.iter().enumerate() { parsed[i] = v.as_i64().filter(|n| *n >= 0).ok_or("invalid city HP component")?; }
                if parsed.iter().try_fold(0_i64, |sum, n| sum.checked_add(*n)) != Some(integer(item, "max_hp")?) { return Err("city HP components disagree with maximum".into()); }
                Ok(parsed)
            }).transpose()?;
            let city = CityHealth { xy: *roots.get(&key).ok_or("city health/root identity mismatch")?,
                damage: integer(item, "damage")?, max_hp: integer(item, "max_hp")?, components };
            if city.max_hp <= 0 || city.damage < 0 || city.damage > city.max_hp || parsed.insert(key, city).is_some() {
                return Err("invalid/duplicate city health".into());
            }
        }
        if roots.keys().ne(parsed.keys()) { return Err("city health/root living city identities disagree".into()); }
        result.cities = parsed;
        result.city_changes = health["changes"].as_array().ok_or("missing ordered city damage changes")?.clone();
        let mut last_turn = 0;
        for (index, change) in result.city_changes.iter().enumerate() {
            if integer(change, "seq")? != index as i64 + 1 || integer(change, "turn")? < last_turn
                || integer(change, "turn")? > state.turn || !(0..64).contains(&integer(change, "player")?)
                || integer(change, "id")? < 0 {
                return Err("invalid city damage change identity/turn".into());
            }
            last_turn = integer(change, "turn")?;
            for field in ["old_damage", "new_damage", "observed_damage"] {
                if integer(change, field)? < 0 { return Err("invalid city damage change value".into()); }
            }
        }
    }
    if result.events.last().unwrap_or(&Value::Null) != &result.event { return Err("last combat event disagrees with event history".into()); }
    let mut last_turn = 0;
    for (index, e) in result.events.iter().enumerate() {
        if integer(e, "seq")? != index as i64 + 1 || integer(e, "turn")? < last_turn || integer(e, "turn")? > state.turn
            || e["phase"] != "engine_callback" || e["type"] != "combat" {
            return Err("invalid combat event identity/phase".into());
        }
        last_turn = integer(e, "turn")?;
        for who in ["attacker", "defender"] {
            let p = &e[who];
            if !matches!(p["kind"].as_str(), Some("unit" | "city")) || !(0..64).contains(&integer(p, "player")?)
                || integer(p, "id")? < 0 { return Err("invalid combat participant".into()); }
            let before = e.get(format!("{who}_before_damage")).ok_or("missing callback before damage")?;
            if !before.as_i64().is_some_and(|n| n >= 0) && !(p["kind"] == "city" && before.is_null()) {
                return Err("invalid callback before damage".into());
            }
        }
        if e["attacker"]["player"] == e["defender"]["player"] { return Err("combat participants have same owner".into()); }
        for key in ["ranged", "attacker_advances", "defender_retaliates"] {
            e[key].as_bool().ok_or("invalid combat event flag")?;
        }
        for key in ["attacker_inflicts", "defender_inflicts", "attacker_final_damage", "defender_final_damage"] {
            if integer(e, key)? < 0 { return Err("invalid combat event damage".into()); }
        }
        if integer(&e["plot"], "x")? < 0 || integer(&e["plot"], "y")? < 0 { return Err("invalid combat plot".into()); }
    }
    Ok(result)
}

fn combat_unit(combat: &Combat, key: UnitKey) -> Result<&CombatUnit> {
    combat.units.get(&key).ok_or_else(|| format!("missing combat unit {key:?}"))
}

fn event_damage(event: &Value, side: &str) -> Result<i64> {
    let before = integer(event, &format!("{side}_before_damage"))?;
    let incoming = integer(event, if side == "attacker" { "defender_inflicts" } else { "attacker_inflicts" })?;
    let final_damage = integer(event, &format!("{side}_final_damage"))?;
    if event["ranged"] == true && side == "attacker" {
        // VP ranged callbacks leave final attacker damage at zero, even for an already wounded archer.
        if event["defender_retaliates"] != false || incoming != 0 || final_damage != 0 {
            return Err("ranged callback unexpectedly damages its attacker".into());
        }
        return Ok(before);
    }
    if before.checked_add(incoming) != Some(final_damage) { return Err("combat callback damage arithmetic disagrees".into()); }
    Ok(final_damage)
}

// GameplayUnitCombat precedes ResolveCombat. Only an exact observable event can prove a death.
fn combat_effect(before: &Combat, after: &Combat, action: Option<&Action>) -> Result<BTreeSet<UnitKey>> {
    let e = &after.event;
    let ranged = action.is_some_and(|a| a.kind == "ranged_attack");
    if e["attacker"]["kind"] != "unit" || e["defender"]["kind"] != "unit" || e["ranged"] != ranged
        || e["defender_retaliates"] != !ranged || (ranged && (e["defender_inflicts"] != 0 || e["attacker_advances"] != false)) { return Err("expected a retaliating unit melee event".into()); }
    let attacker = (integer(&e["attacker"], "player")?, integer(&e["attacker"], "id")?);
    let defender = (integer(&e["defender"], "player")?, integer(&e["defender"], "id")?);
    if attacker.0 == defender.0 { return Err("combat participants have same owner".into()); }
    let plot = (integer(&e["plot"], "x")?, integer(&e["plot"], "y")?);
    let a = combat_unit(before, attacker)?;
    let d = combat_unit(before, defender)?;
    if d.xy != plot { return Err("combat target plot changed".into()); }
    if let Some(action) = action {
        if attacker != (action.player, action.unit) || defender != attack_target(&action.symbol)?
            || plot != (action.x, action.y) || integer(e, "turn")? != action.turn {
            return Err("attack event does not match exact actor/target/turn".into());
        }
    }
    let inflicted = [integer(e, "defender_inflicts")?, integer(e, "attacker_inflicts")?];
    let final_damage = [event_damage(e, "attacker")?, event_damage(e, "defender")?];
    if inflicted == [0, 0] { return Err("combat has no HP effect".into()); }
    let mut dead = BTreeSet::new();
    for (i, (key, prior)) in [(attacker, a), (defender, d)].iter().enumerate() {
        let side = if i == 0 { "attacker" } else { "defender" };
        if integer(e, &format!("{side}_before_damage"))? != prior.damage || event_damage(e, side)? != final_damage[i]
            || prior.damage.checked_add(inflicted[i]) != Some(final_damage[i]) {
            return Err("combat callback damage disagrees with before state".into());
        }
        if final_damage[i] >= prior.max_hp {
            if after.units.contains_key(key) { return Err("lethal combat participant is still present".into()); }
            dead.insert(*key);
        } else {
            let next = combat_unit(after, *key)?;
            if next.kind != prior.kind || next.max_hp != prior.max_hp || next.damage != final_damage[i]
                || next.experience100 < prior.experience100 || next.level != prior.level {
                return Err("resolved combat participant disagrees with callback".into());
            }
        }
    }
    if let Some(next) = after.units.get(&attacker) {
        let xy = if dead.contains(&defender) && e["attacker_advances"] == true { plot } else { a.xy };
        if next.xy != xy || (action.is_some() && next.moves >= a.moves) { return Err("attack position/movement effect missing".into()); }
    }
    if after.units.get(&defender).is_some_and(|u| u.xy != plot) { return Err("defender left combat plot".into()); }
    Ok(dead)
}

fn turn_combat_effect(before: &Combat, after: &Combat, events: &[Value], player_id: i64) -> Result<BTreeSet<UnitKey>> {
    let mut dead = BTreeSet::new();
    let mut checked: BTreeSet<UnitKey> = before.units.keys().filter(|key| key.0 == player_id).copied().collect();
    for event in events {
        if ["attacker", "defender"].iter().any(|who| event[*who]["player"].as_i64() == Some(player_id)) {
            for who in ["attacker", "defender"] {
                if event[who]["kind"] == "unit" { checked.insert((integer(&event[who], "player")?, integer(&event[who], "id")?)); }
            }
        }
    }
    for key in checked {
        let prior = combat_unit(before, key)?;
        let mut damage = prior.damage;
        let mut observed = false;
        for event in events {
            let side = ["attacker", "defender"].into_iter().find(|side| event[*side]["kind"] == "unit"
                && event[*side]["player"].as_i64() == Some(key.0) && event[*side]["id"].as_i64() == Some(key.1));
            let Some(side) = side else { continue; };
            if dead.contains(&key) { return Err("combat event references an already killed unit".into()); }
            let actual_before = integer(event, &format!("{side}_before_damage"))?;
            // End-turn healing can precede the first battle. Its value comes from the callback getter, never subtraction.
            if actual_before >= prior.max_hp || (if observed { actual_before != damage } else { actual_before > damage }) {
                return Err("combat event chain has unobserved damage/healing between hits".into());
            }
            if key.0 == player_id && side == "defender" && (integer(&event["plot"], "x")?, integer(&event["plot"], "y")?) != prior.xy {
                return Err("end-turn combat target plot changed".into());
            }
            if event["attacker"]["kind"] == "unit" && event["defender"]["kind"] == "unit"
                && (event["defender_retaliates"].as_bool() != Some(event["ranged"] == false)
                    || (event["ranged"] == true && event["attacker_advances"] != false)) {
                return Err("end-turn combat flags disagree with unit combat type".into());
            }
            for who in ["attacker", "defender"] {
                if event[who]["kind"] == "unit" { event_damage(event, who)?; }
            }
            damage = event_damage(event, side)?;
            observed = true;
            if damage >= prior.max_hp { dead.insert(key); }
        }
        if observed {
            if dead.contains(&key) {
                if after.units.contains_key(&key) { return Err("lethal end-turn combat unit remains present".into()); }
            } else if combat_unit(after, key)?.damage != damage { return Err("end-turn combat damage does not match final unit state".into()); }
        } else if key.0 == player_id {
            let next = after.units.get(&key).ok_or_else(|| format!("end_turn: own unit {key:?} disappeared without combat event"))?;
            if next.damage > prior.damage { return Err(format!("end_turn: own unit {key:?} damage increased without combat event")); }
        }
    }
    Ok(dead)
}

fn check_city_health(before: &Combat, after: &Combat, events: &[Value], player_id: i64, turn: i64, kind: &str) -> Result<()> {
    let end_turn = kind == "end_turn";
    if !after.city_changes.starts_with(&before.city_changes) { return Err("city damage history was omitted/reordered/altered".into()); }
    let changes = &after.city_changes[before.city_changes.len()..];
    if changes.iter().any(|change| change["turn"].as_i64().is_none_or(|t| t < turn)) {
        return Err("stale city damage change".into());
    }
    for event in events {
        for side in ["attacker", "defender"] {
            let participant = &event[side];
            if participant["kind"] == "city" && participant["player"].as_i64() == Some(player_id) {
                let key = (player_id, integer(participant, "id")?);
                if !before.cities.contains_key(&key) {
                    return Err("human city combat requires observed city health".into());
                }
            }
        }
    }
    let (old, new) = (&before.cities, &after.cities);
    for change in changes.iter().filter(|change| change["player"].as_i64() == Some(player_id)) {
        let key = (player_id, integer(change, "id")?);
        if !old.contains_key(&key) && (!new.contains_key(&key)
            || ["old_damage", "new_damage", "observed_damage"].iter().any(|field| change[*field].as_i64() != Some(0))) {
            return Err("city damage callback lacks a matching retained or undamaged new city".into());
        }
    }
    for (key, prior) in old.iter().filter(|(key, _)| key.0 == player_id) {
        let next = new.get(key).ok_or("human city disappeared during combat tracking")?;
        // Population/buildings change maximum HP; opening Tradition can add population immediately.
        let policy_hp = kind == "policy" && prior.components.zip(next.components).is_some_and(|(old, new)|
            old[0] == new[0] && new[1] >= old[1] && new[2] >= old[2]);
        if next.xy != prior.xy || (!matches!(kind, "end_turn" | "policy_branch") && !policy_hp && next.max_hp != prior.max_hp) {
            return Err("city health identity changed".into());
        }
        let mut hits = Vec::new();
        for event in events {
            let side = ["attacker", "defender"].into_iter().find(|side| event[*side]["kind"] == "city"
                && event[*side]["player"].as_i64() == Some(key.0) && event[*side]["id"].as_i64() == Some(key.1));
            let Some(side) = side else { continue; };
            let actual_before = integer(event, &format!("{side}_before_damage"))?;
            if side != "defender" { return Err("human city attacks are outside bounded combat".into()); }
            if (integer(&event["plot"], "x")?, integer(&event["plot"], "y")?) != prior.xy {
                return Err("city combat target plot changed".into());
            }
            let damage = event_damage(event, side)?;
            if damage <= actual_before || damage >= prior.max_hp { return Err("city hit lacks bounded nonlethal damage".into()); }
            hits.push((actual_before, damage, integer(event, "turn")?));
        }
        let mut damage = prior.damage;
        let mut hit = 0;
        for change in changes.iter().filter(|change| change["player"].as_i64() == Some(key.0) && change["id"].as_i64() == Some(key.1)) {
            let old_damage = integer(change, "old_damage")?;
            let new_damage = integer(change, "new_damage")?;
            if old_damage != damage || integer(change, "observed_damage")? != old_damage || (!end_turn && new_damage != damage) {
                return Err("city damage callback chain disagrees with observed state".into());
            }
            if new_damage > old_damage {
                if hits.get(hit) != Some(&(old_damage, new_damage, integer(change, "turn")?)) {
                    return Err("city damage increase lacks the exact combat callback".into());
                }
                hit += 1;
            }
            damage = new_damage;
        }
        if hit != hits.len() || next.damage != damage {
            return Err("city health disagrees with complete combat/healing callbacks".into());
        }
    }
    if new.iter().any(|(key, city)| key.0 == player_id && !old.contains_key(key) && city.damage != 0) {
        return Err("new own city has unexplained damage".into());
    }
    Ok(())
}

struct PromotionProof { kind: String, max_hp: i64, level: i64, owned: BTreeSet<i64> }

fn check_combat(before: &Combat, after: &Combat, action: Option<&Action>, turn: i64, player_id: i64,
                dead: &mut BTreeSet<UnitKey>, promoted: &mut BTreeMap<UnitKey, PromotionProof>) -> Result<()> {
    if before.types != after.types || before.promotion_effects != after.promotion_effects { return Err("promotion descriptor identity changed".into()); }
    if !after.events.starts_with(&before.events) { return Err("combat event history was omitted/reordered/altered".into()); }
    let events = &after.events[before.events.len()..];
    let old_seq = if before.event.is_null() { 0 } else { integer(&before.event, "seq")? };
    let new_seq = if after.event.is_null() { 0 } else { integer(&after.event, "seq")? };
    let kind = action.map(|a| a.kind.as_str()).unwrap_or("close");
    if new_seq < old_seq || (new_seq == old_seq && after.event != before.event) {
        return Err("combat event regressed or changed under the same sequence".into());
    }
    if matches!(kind, "attack" | "ranged_attack") && events.len() != 1 { return Err("attack requires exactly one new combat event".into()); }
    if new_seq > old_seq {
        if !matches!(kind, "attack" | "ranged_attack" | "end_turn") || events.iter().any(|e| e["turn"].as_i64().is_none_or(|t| t < turn)) {
            return Err("unexpected/stale combat event".into());
        }
        if matches!(kind, "attack" | "ranged_attack") { dead.extend(combat_effect(before, after, action)?); }
    }
    if kind == "end_turn" { dead.extend(turn_combat_effect(before, after, events, player_id)?); }
    check_city_health(before, after, events, player_id, turn, kind)?;
    for (key, prior) in &before.units {
        // Other players can upgrade, disband or lose units during their own turns.
        if key.0 != player_id && kind == "end_turn" { continue; }
        if let Some(next) = after.units.get(key) {
            let hp_change = action.filter(|a| matches!(a.kind.as_str(), "promote" | "promotion") && (a.player, a.unit) == *key)
                .and_then(|a| before.promotion_effects.get(&a.symbol)).map_or(0, |effect| effect.2);
            if next.kind != prior.kind || Some(next.max_hp) != prior.max_hp.checked_add(hp_change) { return Err("combat unit identity changed".into()); }
            let promotion_heal = action.is_some_and(|a| matches!(a.kind.as_str(), "promote" | "promotion") && (a.player, a.unit) == *key);
            let attack_participant = action.is_some_and(|a| matches!(a.kind.as_str(), "attack" | "ranged_attack")
                && (*key == (a.player, a.unit) || attack_target(&a.symbol).ok() == Some(*key)));
            if kind != "end_turn" && !attack_participant && !promotion_heal && next.damage != prior.damage {
                return Err(format!("{kind}: combat HP evidence changed without combat/healing action for unit {key:?}"));
            }
        } else if !dead.contains(key) && !action.is_some_and(|a| a.kind == "found" && (a.player, a.unit) == *key) {
            return Err("unit disappeared without verified combat death".into());
        }
    }
    if dead.iter().any(|key| after.units.contains_key(key)) { return Err("verified combat death reappeared".into()); }
    if let Some(a) = action.filter(|a| matches!(a.kind.as_str(), "promote" | "promotion")) {
        let key = (a.player, a.unit);
        let prior = combat_unit(before, key)?;
        let next = combat_unit(after, key)?;
        let mut expected = prior.promotions.clone();
        let effect = before.promotion_effects.get(&a.symbol).copied().unwrap_or((false, false, 0));
        if !effect.0 { expected.insert(*before.types.get(&a.symbol).ok_or("promotion descriptor missing")?); }
        if next.promotions != expected || next.level != prior.level + i64::from(!effect.1) || next.experience100 != prior.experience100
            || next.xy != prior.xy || next.moves != prior.moves || next.damage > prior.damage {
            return Err("promotion lacks exact ownership/level effect or changed unit state".into());
        }
        promoted.insert(key, PromotionProof { kind: next.kind.clone(), max_hp: next.max_hp,
            level: next.level, owned: next.promotions.clone() });
    }
    for (key, proof) in promoted {
        if dead.contains(key) { continue; }
        let next = combat_unit(after, *key)?;
        if next.kind != proof.kind || next.max_hp != proof.max_hp || next.level < proof.level || !proof.owned.is_subset(&next.promotions) {
            return Err("promotion completion lost identity/level/ownership".into());
        }
    }
    Ok(())
}

struct Training {
    city: i64, xy: (i64, i64), symbol: String, before_ids: BTreeSet<i64>,
    progress: (i64, i64), completed: Option<i64>, founded: Option<(i64, (i64, i64))>,
}

struct Project {
    city: i64, xy: (i64, i64), symbol: String, progress: (i64, i64), count: i64, completed: bool,
}

fn project_count(state: &State, player_id: i64, symbol: &str) -> Result<i64> {
    let mut found = None;
    for row in economy(state, player_id)?["project_counts"].as_array().ok_or("missing project counts")? {
        if row["type"].as_str() == Some(symbol) {
            let count = integer(row, "count")?;
            if count < 0 || found.replace(count).is_some() { return Err("invalid/duplicate project count".into()); }
        }
    }
    found.ok_or_else(|| "project completion identity missing".into())
}

impl Project {
    fn check(&mut self, before: &State, after: &State, player_id: i64, end_turn: bool) -> Result<()> {
        let count = project_count(after, player_id, &self.symbol)?;
        if self.completed {
            if count <= self.count { return Err("project completion lost".into()); }
            return Ok(());
        }
        let prior_city = economy_city(before, player_id, self.city, self.xy)?;
        let city = economy_city(after, player_id, self.city, self.xy)?;
        let active = prior_city["production"]["type"].as_str() == Some(&self.symbol);
        if Some(count) == self.count.checked_add(1) && end_turn && active {
            if city["production"]["type"].as_str() == Some(&self.symbol) { return Err("completed project stayed in queue".into()); }
            self.completed = true;
        } else {
            if count != self.count { return Err("project count changed without completion".into()); }
            let next = stored_progress(&city["production_bank"], &self.symbol)?;
            check_progress(Some(self.progress), Some(next), end_turn && active)?;
            self.progress = next;
        }
        Ok(())
    }
}

impl Training {
    fn check(&mut self, before: &State, state: &State, player_id: i64, end_turn: bool, dead: &BTreeSet<UnitKey>) -> Result<()> {
        let units = unit_types(state, player_id)?;
        let production = &economy_city(state, player_id, self.city, self.xy)?["production"];
        validate_selection(production, true)?;
        if let Some(id) = self.completed {
            if let Some((city, xy)) = self.founded {
                if units.contains_key(&id) { return Err("consumed trained settler reappeared".into()); }
                economy_city(state, player_id, city, xy)?;
                return Ok(());
            }
            if dead.contains(&(player_id, id)) { return Ok(()); }
            if units.get(&id) != Some(&self.symbol) { return Err("trained unit completion lost identity/ownership".into()); }
            unit(state, player_id, id)?;
            return Ok(());
        }
        let created: Vec<_> = units.iter().filter(|(id, kind)| !self.before_ids.contains(id) && **kind == self.symbol).collect();
        if production["kind"] == "unit" && production["type"].as_str() == Some(&self.symbol) {
            if !created.is_empty() { return Err("trained unit appeared before production completed".into()); }
            let next = progress(production, &self.symbol)?;
            check_progress(Some(self.progress), Some(next), end_turn)?;
            self.progress = next;
        } else {
            if let Some(bank) = economy_city(state, player_id, self.city, self.xy)?.get("production_bank") {
                if created.is_empty() {
                    check_suspended_production(before, state, player_id, self.city, self.xy, &self.symbol, end_turn)?;
                    self.progress = stored_progress(bank, &self.symbol)?;
                    return Ok(());
                }
            }
            if !end_turn || created.len() != 1 { return Err("training completion requires exactly one new owned unit and a finished queue".into()); }
            unit(state, player_id, *created[0].0)?;
            self.completed = Some(*created[0].0);
        }
        Ok(())
    }
}

fn check_training(training: &mut [Training], before: &State, state: &State, player_id: i64, end_turn: bool, dead: &BTreeSet<UnitKey>) -> Result<()> {
    let mut completed = BTreeSet::new();
    for item in training {
        item.check(before, state, player_id, end_turn, dead)?;
        if item.completed.is_some_and(|id| !completed.insert(id)) { return Err("one unit cannot complete two training orders".into()); }
    }
    Ok(())
}

#[derive(Clone)]
struct WorkPlot {
    index: i64, owner: i64, improvement_id: i64, improvement_type: Option<String>,
    pillaged: bool, progress: i64, build_time: BTreeMap<i64, i64>,
}

struct Work { build_id: i64, improvement_id: i64, plots: BTreeMap<(i64, i64), WorkPlot> }

fn work(state: &State) -> Result<Work> {
    let coverage = &state.data["diagnostics"]["coverage"];
    let observed = coverage["observed"].as_array().ok_or("missing/invalid diagnostic coverage observations")?;
    let missing = coverage["missing"].as_object().ok_or("missing/invalid diagnostic coverage gaps")?;
    if observed.iter().any(|v| !v.as_str().is_some_and(|s| !s.is_empty()))
        || missing.iter().any(|(path, why)| path.is_empty() || !why.as_str().is_some_and(|s| !s.is_empty())) {
        return Err("invalid diagnostic coverage paths/reasons".into());
    }
    if missing.keys().any(|path| path == "diagnostics" || path == "diagnostics.work" || path.starts_with("diagnostics.work.")) {
        return Err("work has a declared coverage gap".into());
    }
    let value = &state.data["diagnostics"]["work"];
    let build = &value["build"];
    let mut result = Work { build_id: integer(build, "id")?, improvement_id: integer(build, "improvement_id")?, plots: BTreeMap::new() };
    if integer(value, "version")? != 1 || build["type"] != "BUILD_FARM" || build["improvement_type"] != "IMPROVEMENT_FARM"
        || result.build_id < 0 || result.improvement_id < 0 { return Err("invalid work build identity/version".into()); }
    let mut indices = BTreeSet::new();
    for plot in value["plots"].as_array().ok_or("missing work plots")? {
        let xy = (integer(plot, "x")?, integer(plot, "y")?);
        let mut parsed = WorkPlot { index: integer(plot, "index")?, owner: integer(plot, "owner")?,
            improvement_id: integer(plot, "improvement_id")?, improvement_type: None,
            pillaged: plot["pillaged"].as_bool().ok_or("invalid work pillaged")?,
            progress: integer(plot, "progress")?, build_time: BTreeMap::new() };
        parsed.improvement_type = match plot.get("improvement_type").ok_or("missing work improvement type")? {
            Value::Null if parsed.improvement_id == -1 && !parsed.pillaged => None,
            Value::String(s) if parsed.improvement_id >= 0 && valid_symbol(s, "IMPROVEMENT_") => Some(s.clone()),
            _ => return Err("invalid work improvement identity".into()),
        };
        let yields = plot["yields"].as_array().ok_or("missing work yields")?;
        if yields.len() != 3 || yields.iter().any(|n| n.as_i64().is_none()) { return Err("invalid work yields".into()); }
        for time in plot["build_time"].as_array().ok_or("missing work build_time")? {
            let (id, value) = (integer(time, "player")?, integer(time, "value")?);
            if !(0..64).contains(&id) || value < 0 || parsed.build_time.insert(id, value).is_some() {
                return Err("invalid/duplicate work build_time".into());
            }
        }
        if xy.0 < 0 || xy.1 < 0 || parsed.index < 0 || !(-1..64).contains(&parsed.owner) || parsed.progress < 0
            || !indices.insert(parsed.index) || result.plots.insert(xy, parsed).is_some() {
            return Err("invalid/duplicate work plot identity/progress".into());
        }
    }
    Ok(result)
}

fn work_plot(work: &Work, xy: (i64, i64), player_id: i64) -> Result<&WorkPlot> {
    let plot = work.plots.get(&xy).ok_or("work target plot missing")?;
    if plot.owner != player_id || !plot.build_time.contains_key(&player_id) { return Err("work target ownership/build time missing".into()); }
    Ok(plot)
}

fn farm(work: &Work, plot: &WorkPlot) -> Result<bool> {
    let id_matches = plot.improvement_id == work.improvement_id;
    let type_matches = plot.improvement_type.as_deref() == Some("IMPROVEMENT_FARM");
    if id_matches != type_matches { return Err("farm improvement identity mismatch".into()); }
    Ok(id_matches && !plot.pillaged)
}

fn build_mission(state: &State, player_id: i64, unit_id: i64, build_id: i64) -> Result<Value> {
    let path = format!("diagnostics.ai.players[id={player_id}].units[id={unit_id}].mission");
    let missing = state.data["diagnostics"]["coverage"]["missing"].as_object().ok_or("missing mission coverage")?;
    if missing.keys().any(|gap| gap == &path || path.starts_with(&format!("{gap}."))
        || path.starts_with(&format!("{gap}[")) || gap.starts_with(&format!("{path}."))) {
        return Err("build mission has a declared coverage gap".into());
    }
    let players = state.data["diagnostics"]["ai"]["players"].as_array().ok_or("missing mission players")?;
    let mut players = players.iter().filter(|p| p["id"].as_i64() == Some(player_id));
    let player = players.next().ok_or("missing mission player")?;
    if players.next().is_some() { return Err("duplicate mission player".into()); }
    let units = player["units"].as_array().ok_or("missing mission units")?;
    let mut units = units.iter().filter(|u| u["id"].as_i64() == Some(unit_id));
    let mission = &units.next().ok_or("missing build mission unit")?["mission"];
    if units.next().is_some() { return Err("duplicate build mission unit".into()); }
    if integer(mission, "type")? < 0 || integer(mission, "data1")? != build_id || integer(mission, "data2")? != -1
        || integer(mission, "flags")? != 0 || integer(mission, "push_turn")? < 0 {
        return Err("invalid pending build mission".into());
    }
    Ok(mission.clone())
}

fn queued_mission(state: &State, player_id: i64, unit_id: i64) -> Result<&Value> {
    let rows = state.data["diagnostics"]["ai"]["players"].as_array().ok_or("missing mission players")?;
    let mut owners = rows.iter().filter(|p| p["id"].as_i64() == Some(player_id));
    let owner = owners.next().ok_or("missing mission owner")?;
    if owners.next().is_some() { return Err("duplicate mission owner".into()); }
    let mut units = owner["units"].as_array().ok_or("missing mission units")?.iter()
        .filter(|u| u["id"].as_i64() == Some(unit_id));
    let unit = units.next().ok_or("missing mission unit")?;
    if units.next().is_some() { return Err("duplicate mission unit".into()); }
    unit.get("mission").ok_or("missing saved mission field".into())
}

fn check_saved_move(before: &Value, mission: &Value, after: &Value, remaining: &Value) -> Result<()> {
    let prior_moves = integer(before, "moves")?;
    let moves = integer(after, "moves")?;
    let target = (integer(mission, "data1")?, integer(mission, "data2")?);
    let previous = (integer(before, "x")?, integer(before, "y")?);
    let position = (integer(after, "x")?, integer(after, "y")?);
    if prior_moves <= 0 || moves < 0 || moves > prior_moves { return Err("saved mission movement budget is invalid".into()); }
    let empty = remaining.as_array().is_some_and(|queue| queue.is_empty());
    let reached = position == target && empty && (moves < prior_moves || previous == target);
    let progressed = remaining == mission && moves == 0 && moves < prior_moves && position != previous;
    let cancelled = empty && position == previous && moves == prior_moves;
    if !reached && !progressed && !cancelled {
        return Err("saved mission neither reached its target, spent its movement on the same route, nor cancelled unchanged".into());
    }
    Ok(())
}

fn native_wonder_refund(before: &State, after: &State, player: i64, city: i64, xy: (i64,i64), symbol: &str) -> Result<bool> {
    let (Some(old_events),Some(events))=(before.data["diagnostics"].get("production_refunds"),after.data["diagnostics"].get("production_refunds")) else { return Ok(false); };
    let old_events=old_events.as_array().ok_or("invalid prior wonder refunds")?;
    let events=events.as_array().ok_or("invalid native wonder refunds")?;
    if events.len()<old_events.len() || events[..old_events.len()]!=old_events[..] { return Err("wonder refund history changed".into()); }
    let mut matches=events[old_events.len()..].iter().enumerate().filter(|(_,e)| e["player"]==player && e["city"]==city && e["type"]==symbol);
    let Some((offset,event))=matches.next() else { return Ok(false); };
    if matches.next().is_some() { return Err("duplicate native wonder refund".into()); }
    let coverage=&after.data["diagnostics"]["coverage"];
    if !coverage["observed"].as_array().ok_or("missing refund coverage")?.iter().any(|p|p=="diagnostics.production_refunds")
        || coverage["missing"].as_object().ok_or("missing refund coverage gaps")?.keys().any(|p|p.starts_with("diagnostics.production_refunds")) {
        return Err("wonder refund has no native coverage".into());
    }
    let old_city=economy_city(before,player,city,xy)?;
    let next_city=economy_city(after,player,city,xy)?;
    let old=stored_progress(&old_city["production_bank"],symbol)?;
    let next=stored_progress(&next_city["production_bank"],symbol)?;
    let (percent,culture_percent)=(integer(event,"production_percent")?,integer(event,"culture_percent")?);
    let expected=(old.1/100).checked_mul(percent).map(|v|v/100).and_then(|v|v.checked_mul(culture_percent)).map(|v|v/100)
        .ok_or("native wonder refund overflow")?;
    let refund100=expected.checked_mul(100).ok_or("native wonder culture overflow")?;
    let (culture_before,culture_after)=(integer(event,"culture_before100")?,integer(event,"culture_after100")?);
    if after.turn!=before.turn+1 || !(before.turn..=after.turn).contains(&integer(event,"turn")?)
        || integer(event,"seq")?!=(old_events.len()+offset+1) as i64 || old.0!=next.0 || old.1<100 || next.1!=0
        || next_city["production"]["type"]==symbol || contains_symbol(next_city,"built_buildings",symbol)?
        || integer(event,"building")?!=old.0 || integer(event,"production100")?!=old.1
        || (integer(event,"x")?,integer(event,"y")?)!=xy || integer(event,"class_id")?<0
        || integer(event,"global_limit")?<=0 || integer(event,"created")?<integer(event,"global_limit")?
        || percent<0 || culture_percent<0 || expected<=0 || integer(event,"refund")?!=expected
        || culture_after.checked_sub(culture_before)!=Some(refund100)
        || culture_before<integer(&economy(before,player)?["policies"],"culture100")?
        || culture_after>integer(&economy(after,player)?["policies"],"culture100")? {
        return Err("lost wonder lacks its exact native limit, reset and culture refund proof".into());
    }
    Ok(true)
}

struct Building {
    unit: i64, xy: (i64, i64), build_id: i64, improvement_id: i64,
    plot: WorkPlot, completed: bool, moves: i64, mission: Option<Value>, first_boundary: bool,
}

impl Building {
    fn check(&mut self, state: &State, player_id: i64, advance: bool) -> Result<()> {
        let work = work(state)?;
        let plot = work_plot(&work, self.xy, player_id)?;
        let current_unit = unit(state, player_id, self.unit)?;
        if work.build_id != self.build_id || work.improvement_id != self.improvement_id || plot.index != self.plot.index
            || current_unit["type"] != "UNIT_WORKER" {
            return Err("build identity changed".into());
        }
        let completed = farm(&work, plot)?;
        let moves = integer(current_unit, "moves")?;
        if self.completed {
            if !completed || plot.progress != 0 { return Err("farm completion disappeared".into()); }
        } else {
            if (integer(current_unit, "x")?, integer(current_unit, "y")?) != self.xy {
                return Err("building unit left target plot before completion".into());
            }
            if !completed {
                if let Some(expected) = &self.mission {
                    if build_mission(state, player_id, self.unit, self.build_id)? != *expected {
                        return Err("pending build mission changed".into());
                    }
                }
            }
            // VP queues later AutoMission work at end of turns; the first boundary can only restore moves.
            let restoring = advance && self.first_boundary && self.moves == 0 && moves > 0 && self.mission.is_some();
            if completed {
                if !advance || plot.progress != 0 { return Err("farm completion has invalid timing/progress".into()); }
            } else if advance && plot.progress >= plot.build_time[&player_id] {
                return Err("build reached its effective time without Farm completion".into());
            } else if (if advance { plot.progress < self.plot.progress || (plot.progress == self.plot.progress && !restoring) }
                       else { plot.progress != self.plot.progress })
                || plot.improvement_id != self.plot.improvement_id
                || plot.improvement_type != self.plot.improvement_type || plot.pillaged != self.plot.pillaged {
                return Err("build progress regressed, stalled or improvement changed".into());
            }
        }
        self.plot = plot.clone();
        self.completed = completed;
        self.moves = moves;
        if advance { self.first_boundary = false; }
        Ok(())
    }
}

fn stdout_reader(stdout: impl Read + Send + 'static) -> Receiver<Result<Option<String>>> {
    let (tx, rx) = mpsc::sync_channel(1);
    thread::spawn(move || {
        let mut input = BufReader::new(stdout);
        loop {
            let mut bytes = Vec::new();
            let line = match input.by_ref().take((MAX_RESPONSE + 1) as u64).read_until(b'\n', &mut bytes) {
                Ok(0) => Ok(None),
                Ok(_) if bytes.len() > MAX_RESPONSE => Err("oversized protocol response".into()),
                Ok(_) if !bytes.ends_with(b"\n") => Err("truncated protocol response".into()),
                Ok(_) => {
                    bytes.pop();
                    if bytes.last() == Some(&b'\r') { bytes.pop(); }
                    String::from_utf8(bytes).map(Some).map_err(|e| format!("invalid protocol UTF-8: {e}"))
                },
                Err(e) => Err(format!("protocol read: {e}")),
            };
            let finished = !matches!(line, Ok(Some(_)));
            if tx.send(line).is_err() || finished { break; }
        }
    });
    rx
}

fn receive(rx: &Receiver<Result<Option<String>>>, deadline: Instant) -> Result<Option<String>> {
    loop {
        check_deadline(deadline)?;
        match rx.recv_timeout(Duration::from_millis(20).min(deadline.saturating_duration_since(Instant::now()))) {
            Ok(line) => return line,
            Err(mpsc::RecvTimeoutError::Timeout) => (),
            Err(e) => return Err(format!("protocol reader stopped: {e}")),
        }
    }
}

fn log(log: &mut fs::File, direction: &str, line: &str) -> Result<()> {
    writeln!(log, "{}", json!({"direction":direction,"line":line})).and_then(|_| log.flush())
        .map_err(|e| format!("protocol journal: {e}"))
}

fn response(rx: &Receiver<Result<Option<String>>>, log_file: &mut fs::File, out: &Path,
            deadline: Instant, pid: u32, id: u64, status: &str, phase: &str, interactive: bool) -> Result<State> {
    let line = receive(rx, deadline)?.ok_or("EOF before expected response")?;
    log(log_file, "response", &line)?;
    let value: Value = serde_json::from_str(&line).map_err(|e| format!("invalid response JSON: {e}"))?;
    let keys = ["version", "id", "status", "pid", "turn", "active_player", "phase", "snapshot", "error"];
    if !value.as_object().is_some_and(|o| o.len() == keys.len() && keys.iter().all(|k| o.contains_key(*k))) {
        return Err("response must have exactly the nine protocol fields".into());
    }
    // Struct deserialization also rejects duplicate fields (Value alone silently keeps the last).
    let r: Response = serde_json::from_str(&line).map_err(|e| format!("invalid response envelope: {e}"))?;
    if r.version != 1 || r.id != id || r.pid != pid {
        return Err(format!("response version/id/pid mismatch for request {id}"));
    }
    if !["ready", "ok", "rejected", "error", "closed", "pending"].contains(&r.status.as_str()) {
        return Err("unknown response status".into());
    }
    if r.status == "error" && r.snapshot.is_none() {
        return Err(format!("host error: {}", r.error.as_deref().unwrap_or("missing error detail")));
    }
    let expected = match status {
        "ready" => "snap_initial.json".into(),
        "closed" => "snap_final.json".into(),
        _ => format!("snap_step_{id}.json"),
    };
    if r.snapshot.as_deref() != Some(&expected) { return Err(format!("unexpected snapshot path for request {id}")); }
    let path = out.join(&expected).canonicalize().map_err(|e| format!("snapshot {expected}: {e}"))?;
    if path.parent() != Some(out) { return Err("snapshot escapes the private run directory".into()); }
    let data = read_json(&path)?;
    snapshot_shape(&data)?;
    if integer(&data, "version")? != 2 || integer(&data, "turn")? != r.turn
        || integer(&data, "active_player")? != r.active_player || r.turn < 0 || !(0..64).contains(&r.active_player) {
        return Err("snapshot version/turn/active_player disagrees with response".into());
    }
    let pending = interactive && status == "turn_ok" && r.status == "pending" && r.phase == "diplomacy";
    let rejected = interactive && matches!(status,"ok"|"turn_ok") && r.status == "rejected";
    if !["initial", "human_active"].contains(&r.phase.as_str()) && !(status=="turn_ok" && (pending || rejected) && r.phase=="diplomacy") { return Err("invalid response phase".into()); }
    if rejected && !r.error.as_ref().is_some_and(|e| !e.is_empty()) {
        return Err("host rejection requires a reason".into());
    }
    let state = State { data, turn: r.turn, player: r.active_player, phase: r.phase,
        refusal: if rejected { r.error.clone() } else { None } };
    if state.phase == "human_active" { active_human(&state, state.player)?; }
    if !rejected && ((r.status != if status=="turn_ok" { "ok" } else { status } && !pending) || r.error.is_some()) {
        return Err(format!("host {}: {}", r.status, r.error.as_deref().unwrap_or("unexpected status")));
    }
    if !rejected && !pending && state.phase != phase { return Err(format!("response phase {} != {phase}", state.phase)); }
    Ok(state)
}

fn send(input: &mut impl Write, log_file: &mut fs::File, line: &str, deadline: Instant) -> Result<()> {
    check_deadline(deadline)?;
    log(log_file, "request", line)?;
    write_bounded(input, format!("{line}\n").as_bytes(), deadline)
}

fn write_bounded(output: &mut impl Write, mut pending: &[u8], deadline: Instant) -> Result<()> {
    while !pending.is_empty() {
        check_deadline(deadline)?;
        match output.write(pending) {
            Ok(0) => thread::sleep(Duration::from_millis(10)),
            Ok(written) => pending = &pending[written..],
            Err(e) if e.kind() == io::ErrorKind::Interrupted => (),
            Err(e) => return Err(format!("protocol write: {e}")),
        }
    }
    Ok(())
}

#[derive(Deserialize)]
#[serde(tag = "op", rename_all = "snake_case", deny_unknown_fields)]
enum ClientRequest {
    Action { version: u32, id: u64, player: i64, turn: i64, phase: String, unit: i64,
        #[serde(rename = "type")] kind: String, x: i64, y: i64, symbol: String },
    Close { version: u32, id: u64, player: i64 },
}
impl ClientRequest {
    fn identity(&self) -> (u32, u64, i64) {
        match self {
            Self::Action { version, id, player, .. } | Self::Close { version, id, player } => (*version, *id, *player),
        }
    }
}

fn client_reply(out: &Path, suffix: &str, player: i64, id: u64, status: &str, error: Option<&str>, deadline: Instant) -> Result<()> {
    let observation = read_json(&out.join(observation::filename(suffix, player)))?;
    let reply = json!({"version":1,"step":{"id":id,"status":status,"error":error},"observation":observation});
    #[cfg(not(windows))]
    let mut stdout = io::stdout().lock();
    #[cfg(windows)] {
        use std::os::windows::io::{AsHandle, AsRawHandle};
        use windows_sys::Win32::System::Pipes::{PIPE_NOWAIT, SetNamedPipeHandleState};
        // A File avoids Stdout's line buffer calling blocking write_all during flush.
        let mut stdout = fs::File::from(io::stdout().as_handle().try_clone_to_owned().map_err(|e| e.to_string())?);
        if unsafe { SetNamedPipeHandleState(stdout.as_raw_handle(), &PIPE_NOWAIT, std::ptr::null(), std::ptr::null()) } == 0 {
            return Err(format!("interactive stdout requires a pipe: {}", io::Error::last_os_error()));
        }
        return write_bounded(&mut stdout, format!("{reply}\n").as_bytes(), deadline);
    }
    #[cfg(not(windows))] {
        write_bounded(&mut stdout, format!("{reply}\n").as_bytes(), deadline)?;
        stdout.flush().map_err(|e| format!("client output: {e}"))
    }
}

fn drive(child: &mut Child, actions: &[Action], out: &Path, deadline: Instant,
         log_file: &mut fs::File, observers: &[i64], interactive: bool, observation_version: i64) -> Result<()> {
    let rx = stdout_reader(child.stdout.take().ok_or("host stdout missing")?);
    let mut input = child.stdin.take().ok_or("host stdin missing")?;
    #[cfg(windows)] {
        use std::os::windows::io::AsRawHandle;
        use windows_sys::Win32::System::Pipes::{PIPE_NOWAIT, SetNamedPipeHandleState};
        // Keep writes on this thread, but never let a host that stops reading defeat the deadline.
        if unsafe { SetNamedPipeHandleState(input.as_raw_handle(), &PIPE_NOWAIT, std::ptr::null(), std::ptr::null()) } == 0 {
            return Err(format!("set nonblocking host input: {}", io::Error::last_os_error()));
        }
    }
    let pid = child.id();
    let mut state = response(&rx, log_file, out, deadline, pid, 0, "ready", "initial", false)
        .map_err(|e| format!("ready: {e}"))?;
    let mut observations = observation::load(out, "initial", observers, state.turn, observation_version)?;
    let mut moved = BTreeMap::new();
    let mut research: BTreeSet<String> = BTreeSet::new();
    let mut production: BTreeMap<(i64, String), (i64, i64)> = BTreeMap::new();
    let mut training: Vec<Training> = Vec::new();
    let mut projects: Vec<Project> = Vec::new();
    let mut building: Vec<Building> = Vec::new();
    if state.data["diagnostics"]["economy"]["players"].as_array().is_some_and(|players|
        players.iter().any(|p| p["id"].as_i64() == Some(state.player) && p.get("research_bank").is_some())) {
        let initial_economy = economy(&state, state.player)?;
        if let Some(symbol) = initial_economy["research"]["type"].as_str() { research.insert(symbol.into()); }
        for city in initial_economy["cities"].as_array().ok_or("missing initial economy cities")? {
            let id = integer(city, "id")?;
            let xy = (integer(city, "x")?, integer(city, "y")?);
            if let Some(symbol) = city["production"]["type"].as_str() {
                if city["production"]["kind"] == "building" { production.insert((id, symbol.into()), xy); }
                if city["production"]["kind"] == "unit" {
                    training.push(Training { city: id, xy, symbol: symbol.into(), before_ids: unit_types(&state, state.player)?.into_keys().collect(),
                        progress: progress(&city["production"], symbol)?, completed: None, founded: None });
                }
                if city["production"]["kind"] == "project" {
                    projects.push(Project { city: id, xy, symbol: symbol.into(), progress: progress(&city["production"], symbol)?,
                        count: project_count(&state, state.player, symbol)?, completed: false });
                }
            }
        }
    }
    let mut policy_tracking = false;
    let mut combat_state = combat(&state).map_err(|e| format!("ready diagnostics: {e}"))?;
    let mut dead = BTreeSet::new();
    let mut promoted = BTreeMap::new();
    let client = interactive.then(|| stdout_reader(io::stdin()));
    let mut sequence = 0;
    let mut viewer = observers.first().copied().unwrap_or(0);
    let mut checkpoint_names = checkpoint_names();
    if interactive { client_reply(out, "initial", viewer, 0, "ready", None, deadline)?; }
    loop {
        let owned_action;
        let action = if let Some(client) = &client {
            let line = receive(client, deadline)?.ok_or("client EOF before close")?;
            let request: ClientRequest = serde_json::from_str(&line).map_err(|e| format!("invalid client command: {e}"))?;
            let (version, id, player) = request.identity();
            if version != 1 || id != sequence + 1 || id > i32::MAX as u64 || !observers.contains(&player) {
                return Err("client version/id/player mismatch".into());
            }
            viewer = player;
            match request {
                ClientRequest::Close { .. } => break,
                ClientRequest::Action { turn, phase, unit, kind, x, y, symbol, .. } => {
                    let line = format!("{id} {turn} {phase} {player} {unit} {kind} {x} {y} {symbol}");
                    owned_action = parse_action(&line, id, state.phase == "human_active", &mut checkpoint_names.clone())?;
                    &owned_action
                }
            }
        } else {
            match actions.get(sequence as usize) { Some(action) => action, None => break }
        };
        sequence += 1;
        check_deadline(deadline)?;
        if interactive && (out.join(format!("snap_step_{sequence}.json")).exists()
            || observers.iter().any(|p| out.join(observation::filename(&format!("step_{sequence}"), *p)).exists())) {
            return Err("run directory contains stale step artifacts".into());
        }
        // Player decisions have no debug-State input. The remaining State checks verify
        // identity/effects; they cannot supply an omitted observed actor or city selector.
        let observed_city = if observers.is_empty() { None } else {
            observations.iter().find(|o| o.player() == action.player)
                .ok_or("action player observation is missing")?.resolve(action)?
        };
        if action.turn != state.turn || action.player != state.player
            || (action.phase == "initial" && state.phase != "initial") {
            return Err(format!("action {} does not match current turn/player/phase", action.id));
        }
        if action.phase == "human_active" { active_human(&state, action.player)?; }
        {
            let combat = &combat_state;
            if matches!(action.kind.as_str(), "attack" | "ranged_attack" | "promote" | "promotion") {
                let actor = combat_unit(combat, (action.player, action.unit))?;
                if matches!(action.kind.as_str(), "attack" | "ranged_attack") {
                    let target = combat_unit(combat, attack_target(&action.symbol)?)?;
                    if actor.moves <= 0 || target.xy != (action.x, action.y) || actor.xy == target.xy {
                        return Err("attack target position/actor movement is invalid".into());
                    }
                } else if !actor.ready || actor.promotions.contains(combat.types.get(&action.symbol).ok_or("promotion is absent from engine catalog")?) {
                    return Err("promotion is not ready or already owned".into());
                }
            }
        }
        let before = if ["move", "skip", "found", "build", "continue_mission"].contains(&action.kind.as_str()) {
            Some(unit(&state, action.player, action.unit)?.clone())
        } else { None };
        let before_cities = if action.kind == "found" {
            economy(&state, action.player)?;
            if integer(before.as_ref().unwrap(), "moves")? == 0 { return Err("found unit has no movement".into()); }
            Some(cities(&state, action.player)?)
        } else { None };
        if action.kind == "research"
            && contains_symbol(economy(&state, action.player)?, "known_techs", &action.symbol)? {
            return Err("research is already known".into());
        }
        let city_id = if ["production", "train", "project", "process"].contains(&action.kind.as_str()) {
            let id = if observers.is_empty() {
                let owned = cities(&state, action.player)?;
                let mut matches = owned.iter().filter(|(_, xy)| **xy == (action.x, action.y));
                let (&id, _) = matches.next().ok_or("production city selector has no match")?;
                if matches.next().is_some() { return Err("ambiguous production city selector".into()); }
                id
            } else { observed_city.ok_or("observation did not resolve production city")? };
            let city = economy_city(&state, action.player, id, (action.x, action.y))?;
            if action.kind == "production" && contains_symbol(city, "built_buildings", &action.symbol)? {
                return Err("building is already built".into());
            }
            if action.kind == "train" {
                validate_selection(&city["production"], true)?;
                if city["production"]["kind"] != "none" && city.get("production_bank").is_none() { return Err("training requires an empty production queue".into()); }
            }
            Some(id)
        } else { None };
        if training.iter().any(|t| Some(t.city) == city_id && t.completed.is_none())
            && city_id.is_some_and(|id| economy_city(&state, action.player, id, (action.x, action.y)).is_ok_and(|c| c.get("production_bank").is_none())) {
            return Err("previous training has not completed".into());
        }
        let training_units = if action.kind == "train" && !training.iter().any(|t| Some(t.city) == city_id && t.symbol == action.symbol && t.completed.is_none()) { Some(unit_types(&state, action.player)?) } else { None };
        let new_build = if action.kind == "build" {
            let current_unit = before.as_ref().unwrap();
            if (integer(current_unit, "x")?, integer(current_unit, "y")?) != (action.x, action.y)
                || integer(current_unit, "moves")? == 0 { return Err("build unit must occupy target plot with movement".into()); }
            let work = work(&state)?;
            let plot = work_plot(&work, (action.x, action.y), action.player)?;
            if farm(&work, plot)? || building.iter().any(|b| b.xy == (action.x, action.y)) {
                return Err("build target is already completed or tracked".into());
            }
            if current_unit["type"] != "UNIT_WORKER" { return Err("build requires UNIT_WORKER".into()); }
            Some(Building { unit: action.unit, xy: (action.x, action.y),
                build_id: work.build_id, improvement_id: work.improvement_id, plot: plot.clone(), completed: false,
                moves: integer(current_unit, "moves")?, mission: None, first_boundary: false })
        } else { None };
        let mut before_research = BTreeMap::new();
        for symbol in &research {
            let progress = research_progress(&state, action.player, symbol)?;
            if action.kind == "research" && progress.is_some() && economy(&state, action.player)?.get("research_bank").is_none() {
                return Err("previous research has not completed".into());
            }
            before_research.insert(symbol.clone(), progress);
        }
        let mut before_production = BTreeMap::new();
        for ((id, symbol), xy) in &production {
            let progress = building_progress(&state, action.player, *id, *xy, symbol)?;
            if Some(*id) == city_id && progress.is_some() && economy_city(&state, action.player, *id, *xy)?.get("production_bank").is_none() {
                return Err("previous building has not completed".into());
            }
            before_production.insert((*id, symbol.clone()), progress);
        }
        let before_policies = if policy_tracking || matches!(action.kind.as_str(), "policy_branch" | "policy") {
            let value = policies(&state, action.player)?;
            if action.kind == "policy_branch" { policy_branch(&value, &action.symbol)?; }
            Some(value)
        } else { None };
        if action.kind == "move" {
            let before = before.as_ref().unwrap();
            if integer(before, "moves")? == 0 || (integer(before, "x")? == action.x && integer(before, "y")? == action.y) {
                return Err(format!("action {} move cannot spend movement", action.id));
            }
        }
        let line = if let Some(id) = city_id {
            format!("{} {} {} {} {} {} {} {} {}", action.id, action.turn, action.phase,
                action.player, id, action.kind, action.x, action.y, action.symbol)
        } else { action.line.clone() };
        send(&mut input, log_file, &format!("1 {line}"), deadline)?;
        let status = if interactive && action.kind=="end_turn" { "turn_ok" } else { "ok" };
        let mut reply_id = action.id;
        let mut next = response(&rx, log_file, out, deadline, pid, reply_id, status, &action.phase, interactive)
            .map_err(|e| format!("{} {}: {e}", action.kind, action.id))?;
        let mut next_observations = observation::load(out, &format!("step_{}", reply_id), observers, next.turn, observation_version)?;
        if next.phase=="diplomacy" && next.refusal.is_some() {
            return Err("initial end_turn rejection cannot enter a pending dialogue".into());
        }
        // The original pre-turn state and every existing effect check stay live across this sub-dialog.
        // No end_turn success is acknowledged until those checks run on the fully completed turn.
        while next.phase=="diplomacy" {
            if action.kind!="end_turn" || next.turn!=state.turn || next.player!=state.player
                || player(&next,state.player)?["human"]!=true || player(&next,state.player)?["alive"]!=true
                || player(&next,state.player)?["turn_active"]!=false {
                return Err("invalid suspended end_turn identity or player state".into());
            }
            let pending_view = next_observations.iter().find(|o| o.player()==state.player).ok_or("pending diplomacy observation missing")?;
            pending_view.pending_diplomacy()?;
            client_reply(out,&format!("step_{reply_id}"),viewer,reply_id,if next.refusal.is_some() { "rejected" } else { "pending" },next.refusal.as_deref(),deadline)?;
            let client = client.as_ref().ok_or("diplomacy requires interactive client")?;
            let line=receive(client,deadline)?.ok_or("client EOF during mandatory diplomacy")?;
            let request: ClientRequest=serde_json::from_str(&line).map_err(|e| format!("invalid diplomacy command: {e}"))?;
            let (version,id,player_id)=request.identity();
            if version!=1 || id!=sequence+1 || id>i32::MAX as u64 || player_id!=state.player { return Err("diplomacy request identity mismatch".into()); }
            let line=match request {
                ClientRequest::Close{..} => format!("1 {id} close"),
                ClientRequest::Action{turn,phase,unit,kind,x,y,symbol,..} => {
                    if turn!=state.turn || phase!="diplomacy" || unit!=-1 || kind!="diplomacy_choice" || symbol!="-" { return Err("only the pending diplomacy response is allowed".into()); }
                    pending_view.resolve_diplomacy(x,y)?;
                    format!("1 {id} {turn} {phase} {player_id} {unit} {kind} {x} {y} {symbol}")
                }
            };
            sequence=id; reply_id=id;
            if out.join(format!("snap_step_{id}.json")).exists() || observers.iter().any(|p| out.join(observation::filename(&format!("step_{id}"),*p)).exists()) { return Err("stale diplomacy step artifacts".into()); }
            send(&mut input,log_file,&line,deadline)?;
            let reply=response(&rx,log_file,out,deadline,pid,id,"turn_ok","human_active",true)?;
            let views=observation::load(out,&format!("step_{id}"),observers,reply.turn,observation_version)?;
            if reply.refusal.is_some() {
                unchanged_snapshot(&next,&reply,"diplomacy rejection")?;
                if reply.phase!=next.phase || views!=next_observations { return Err("diplomacy refusal changed observation or phase".into()); }
            }
            next=reply; next_observations=views;
        }
        if let Some(reason) = &next.refusal {
            unchanged_snapshot(&state, &next, "rejection")?;
            if next.phase != state.phase || next_observations != observations {
                return Err("rejection changed phase or player observations".into());
            }
            client_reply(out, &format!("step_{}", action.id), viewer, action.id, "rejected", Some(reason), deadline)?;
            continue;
        }
        if action.kind == "checkpoint" { unchanged_snapshot(&state, &next, "checkpoint")?; }
        if action.kind == "event_choice" {
            next_observations.iter().find(|o| o.player() == action.player)
                .ok_or("event player observation missing")?.event_consumed(action.x)?;
        }
        if matches!(action.kind.as_str(), "league_enact" | "league_repeal") {
            let before = observations.iter().find(|o| o.player() == action.player).ok_or("league player observation missing")?;
            let after = next_observations.iter().find(|o| o.player() == action.player).ok_or("league player observation missing")?;
            before.proposal_consumed(after)?;
        }
        if matches!(action.kind.as_str(), "research" | "production" | "train" | "project" | "process") {
            let prior = economy(&state, action.player)?;
            let after = economy(&next, action.player)?;
            if let Some(bank) = prior.get("research_bank") {
                if after.get("research_bank") != Some(bank) { return Err("replacement changed retained research progress".into()); }
                for city in prior["cities"].as_array().ok_or("missing replacement cities")? {
                    let id = integer(city, "id")?;
                    let xy = (integer(city, "x")?, integer(city, "y")?);
                    if city.get("production_bank") != economy_city(&next, action.player, id, xy)?.get("production_bank") {
                        return Err("replacement changed retained production progress".into());
                    }
                }
            }
        }
        if interactive && action.kind == "checkpoint" { checkpoint_names.insert(action.symbol.clone()); }
        if action.kind == "move" {
            moved.entry((action.player, action.unit)).or_insert(integer(before.as_ref().unwrap(), "moves")?);
        }
        if action.kind == "checkpoint" && next_observations != observations {
            return Err("checkpoint changed player observations".into());
        }
        if next.turn != state.turn + i64::from(action.kind == "end_turn") || next.player != action.player {
            return Err(format!("action {} produced wrong turn/player", action.id));
        }
        let after = combat(&next).map_err(|e| format!("{} diagnostics: {e}", action.kind))?;
        check_combat(&combat_state, &after, Some(action), state.turn, state.player, &mut dead, &mut promoted)?;
        moved.retain(|key, _| !dead.contains(key));
        combat_state = after;
        if let Some(before_cities) = before_cities {
            let units = player(&next, action.player)?["units"].as_array().ok_or("missing units after found")?;
            for unit in units {
                if integer(unit, "id")? == action.unit { return Err("found did not consume the specified unit".into()); }
            }
            let after_cities = cities(&next, action.player)?;
            if after_cities.len() != before_cities.len() + 1
                || before_cities.iter().any(|(id, xy)| after_cities.get(id) != Some(xy)) {
                return Err("found did not add exactly one own city".into());
            }
            let (&id, &xy) = after_cities.iter().find(|(id, _)| !before_cities.contains_key(id)).unwrap();
            let before = before.as_ref().unwrap();
            if xy != (integer(before, "x")?, integer(before, "y")?) { return Err("found city is not at unit tile".into()); }
            economy_city(&next, action.player, id, xy)?;
            if let Some(item) = training.iter_mut().find(|item| item.completed == Some(action.unit)) {
                if item.symbol != "UNIT_SETTLER" || before["type"] != "UNIT_SETTLER" || item.founded.is_some() {
                    return Err("only an unconsumed trained Settler can become a founded city".into());
                }
                item.founded = Some((id, xy));
            }
            moved.remove(&(action.player, action.unit));
        } else if let Some(before) = before {
            let after = unit(&next, action.player, action.unit)?;
            if action.kind == "continue_mission" {
                check_saved_move(&before, queued_mission(&state, action.player, action.unit)?,
                                 after, queued_mission(&next, action.player, action.unit)?)?;
                for other in player(&state, action.player)?["units"].as_array().ok_or("missing own units")? {
                    let id = integer(other, "id")?;
                    if id != action.unit && unit(&next, action.player, id)? != other {
                        return Err("saved mission changed a different own unit".into());
                    }
                }
            }
            if action.kind == "move" && (integer(after, "x")? != action.x || integer(after, "y")? != action.y
                || integer(after, "moves")? >= integer(&before, "moves")?) {
                return Err(format!("action {} move lacks target coordinates or movement spend", action.id));
            }
            if action.kind == "build" && integer(after, "moves")? >= integer(&before, "moves")? {
                return Err("build acknowledgment did not spend movement".into());
            }
        }
        // Authority's opener grants science for a kill (VP Authority.sql / CvPlayer::doInstantYield).
        let kill_science = !research.is_empty() && matches!(action.kind.as_str(), "attack" | "ranged_attack")
            && dead.contains(&attack_target(&action.symbol)?) && policies(&state, action.player)?.owned.contains("POLICY_HONOR");
        for (symbol, before) in before_research {
            let after = research_progress(&next, action.player, &symbol)?;
            let active = economy(&state, action.player)?["research"]["type"].as_str() == Some(&symbol);
            check_progress(before, after, (action.kind == "end_turn" && active) || (kill_science && before != after))?;
        }
        if action.kind == "research" {
            if research_progress(&next, action.player, &action.symbol)?.is_none() {
                return Err("research acknowledgment claims immediate completion".into());
            }
            research.insert(action.symbol.clone());
        }
        for (key, xy) in &production {
            let city = economy_city(&state, action.player, key.0, *xy)?;
            if action.kind=="end_turn" && native_wonder_refund(&state,&next,action.player,key.0,*xy,&key.1)? { continue; }
            if before_production[key].is_some() && city.get("production_bank").is_some() && city["production"]["type"].as_str() != Some(&key.1) {
                check_suspended_production(&state, &next, action.player, key.0, *xy, &key.1, action.kind == "end_turn")?;
            } else {
                check_progress(before_production[key], building_progress(&next, action.player, key.0, *xy, &key.1)?, action.kind == "end_turn" && city["production"]["type"].as_str() == Some(&key.1))?;
            }
        }
        if let Some(id) = city_id.filter(|_| action.kind == "production") {
            if building_progress(&next, action.player, id, (action.x, action.y), &action.symbol)?.is_none() {
                return Err("production acknowledgment claims immediate completion".into());
            }
            production.insert((id, action.symbol.clone()), (action.x, action.y));
        }
        check_training(&mut training, &state, &next, action.player, action.kind == "end_turn", &dead)?;
        if let Some(units) = training_units {
            let id = city_id.unwrap();
            let selected = &economy_city(&next, action.player, id, (action.x, action.y))?["production"];
            validate_selection(selected, true)?;
            if selected["kind"] != "unit" { return Err("training acknowledgment lacks unit selection".into()); }
            let mut item = Training { city: id, xy: (action.x, action.y), symbol: action.symbol.clone(),
                before_ids: units.into_keys().collect(), progress: progress(selected, &action.symbol)?, completed: None, founded: None };
            item.check(&next, &next, action.player, false, &dead)?;
            training.push(item);
        }
        for item in &mut projects { item.check(&state, &next, action.player, action.kind == "end_turn")?; }
        if matches!(action.kind.as_str(), "project" | "process") {
            let id = city_id.ok_or("new production lacks city selector")?;
            let selected = &economy_city(&next, action.player, id, (action.x, action.y))?["production"];
            validate_selection(selected, true)?;
            if selected["kind"].as_str() != Some(&action.kind) || selected["type"].as_str() != Some(&action.symbol) {
                return Err("project/process acknowledgment lacks exact selection".into());
            }
            if action.kind == "project" && !projects.iter().any(|p| p.city == id && p.symbol == action.symbol && !p.completed) {
                projects.push(Project { city: id, xy: (action.x, action.y), symbol: action.symbol.clone(),
                    progress: progress(selected, &action.symbol)?, count: project_count(&next, action.player, &action.symbol)?, completed: false });
            }
        }
        for item in &mut building { item.check(&next, action.player, action.kind == "end_turn")?; }
        if let Some(mut item) = new_build {
            item.check(&next, action.player, true)?;
            if !item.completed {
                let mission = build_mission(&next, action.player, item.unit, item.build_id)?;
                if integer(&mission, "push_turn")? != next.turn { return Err("build mission has wrong push turn".into()); }
                item.mission = Some(mission);
                item.first_boundary = true;
            }
            // A continued build spends the restored movement; its progress is checked instead.
            moved.remove(&(action.player, action.unit));
            building.push(item);
        }
        if let Some(before) = before_policies {
            check_policies(&before, &policies(&next, action.player)?,
                (matches!(action.kind.as_str(), "policy_branch" | "policy")).then_some(action.symbol.as_str()))?;
            policy_tracking = true;
        }
        if action.kind == "end_turn" {
            for (&(player_id, unit_id), &movement) in &moved {
                if integer(unit(&next, player_id, unit_id)?, "moves")? < movement {
                    return Err(format!("unit {unit_id} movement was not restored after end_turn"));
                }
            }
            moved.clear();
        }
        state = next;
        observations = next_observations;
        if interactive { client_reply(out, &format!("step_{reply_id}"), viewer, reply_id, "ok", None, deadline)?; }
    }
    let close_id = sequence + 1;
    send(&mut input, log_file, &format!("1 {close_id} close"), deadline)?;
    drop(input);
    let closed = response(&rx, log_file, out, deadline, pid, close_id, "closed", &state.phase, false)
        .map_err(|e| format!("close: {e}"))?;
    unchanged_snapshot(&state, &closed, "close")?;
    if observation::load(out, "final", observers, closed.turn, observation_version)? != observations {
        return Err("close changed player observations".into());
    }
    check_combat(&combat_state, &combat(&closed)?, None, state.turn, state.player, &mut dead, &mut promoted)?;
    for symbol in research {
        check_progress(research_progress(&state, state.player, &symbol)?, research_progress(&closed, state.player, &symbol)?, false)?;
    }
    for ((id, symbol), xy) in production {
        check_progress(building_progress(&state, state.player, id, xy, &symbol)?,
            building_progress(&closed, state.player, id, xy, &symbol)?, false)?;
    }
    if policy_tracking {
        check_policies(&policies(&state, state.player)?, &policies(&closed, state.player)?, None)?;
    }
    check_training(&mut training, &state, &closed, state.player, false, &dead)?;
    for item in &mut projects { item.check(&state, &closed, state.player, false)?; }
    for item in &mut building { item.check(&closed, state.player, false)?; }
    if receive(&rx, deadline)?.is_some() { return Err("extra response after closed".into()); }
    loop {
        check_deadline(deadline)?;
        if let Some(exit) = child.try_wait().map_err(|e| e.to_string())? {
            if !exit.success() { return Err(format!("host exit {exit}")); }
            break;
        }
        thread::sleep(Duration::from_millis(10));
    }
    let result = read_json(&out.join("result.json"))?;
    if result["status"] != "pass" || result["stages"]["teardown"] != "pass" || result.get("error") != Some(&Value::Null) {
        return Err("host result.json does not confirm successful teardown".into());
    }
    if interactive { client_reply(out, "final", viewer, close_id, "closed", None, deadline)?; }
    Ok(())
}

fn options(args: &[String], allowed: &[&str]) -> Result<(BTreeMap<String, String>, Vec<String>)> {
    let split = args.iter().position(|s| s == "--").ok_or("missing -- separator")?;
    let mut opts = BTreeMap::new();
    if split % 2 != 0 { return Err("options need values".into()); }
    for pair in args[..split].chunks_exact(2) {
        if !allowed.contains(&pair[0].as_str()) || opts.insert(pair[0].clone(), pair[1].clone()).is_some() {
            return Err(format!("unknown/duplicate option {}", pair[0]));
        }
    }
    for key in allowed {
        if !opts.contains_key(*key) { return Err(format!("missing {key}")); }
    }
    Ok((opts, args[split + 1..].to_vec()))
}

fn session(args: &[String]) -> Result<i32> {
    let split = args.iter().position(|s| s == "--").ok_or("missing -- separator")?;
    let interactive = args[..split].iter().any(|a| a == "--interactive");
    let mut args = args.to_vec();
    let (opts, host_args) = if interactive {
        args.remove(args[..split].iter().position(|a| a == "--interactive").unwrap());
        options(&args, &["--host", "--out", "--timeout-ms"])?
    } else { options(&args, &["--host", "--actions", "--out", "--timeout-ms"])? };
    let owner_game = host_args.windows(2).any(|w| w[0]=="--profile" && w[1]=="owner-game");
    let out = PathBuf::from(&opts["--out"]);
    fs::create_dir_all(&out).map_err(|e| format!("run directory: {e}"))?;
    let out = out.canonicalize().map_err(|e| e.to_string())?;
    let result_path = out.join("session_result.json");
    let observation_mode = if host_args.iter().any(|a| a.starts_with("--observe-players")) { "player_v1" } else { "debug_control" };
    let mut record = json!({"version":1,"status":"running","error":null,"host_exit_code":null,"host_pid":null,
        "observation_mode":observation_mode,"observe_players":[]});
    let mut result_file = fs::File::options().write(true).create_new(true).open(&result_path)
        .map_err(|e| format!("{}: {e}", result_path.display()))?;
    writeln!(result_file, "{record}").map_err(|e| e.to_string())?;
    let mut child: Option<OwnedChild> = None;
    let outcome = (|| {
        let timeout: u64 = opts["--timeout-ms"].parse().map_err(|_| "invalid --timeout-ms")?;
        if timeout == 0 { return Err("--timeout-ms must be positive".into()); }
        let deadline = Instant::now().checked_add(Duration::from_millis(timeout)).ok_or("timeout is too large")?;
        let actions = if interactive { Vec::new() } else { read_actions(Path::new(&opts["--actions"]))? };
        let observers = observation::players(&host_args)?;
        let observation_version = observation::version(&host_args)?;
        if interactive && observers.is_empty() { return Err("--interactive requires --observe-players".into()); }
        record["observe_players"] = json!(observers);
        if !observers.is_empty() && actions.iter().any(|a| !observers.contains(&a.player)) {
            return Err("every action player requires a requested observation".into());
        }
        if host_args.iter().any(|a| ["--actions", "--turns", "--session"].contains(&a.as_str()))
            || host_args.windows(2).filter(|w| w[0] == "--command" && w[1] == "none").count() != 1
            || host_args.iter().filter(|a| a.as_str() == "--command").count() != 1 {
            return Err("session host requires --command none and forbids --actions/--turns/--session".into());
        }
        let mut names = vec!["result.json".to_string(), "snap_initial.json".into(), "snap_final.json".into()];
        names.extend(actions.iter().map(|a| format!("snap_step_{}.json", a.id)));
        for &player in &observers {
            names.extend([observation::filename("initial", player), observation::filename("final", player)]);
            names.extend(actions.iter().map(|a| observation::filename(&format!("step_{}", a.id), player)));
        }
        if names.iter().any(|n| out.join(n).exists()) { return Err("run directory contains stale host artifacts".into()); }
        if interactive {
            for entry in fs::read_dir(&out).map_err(|e| e.to_string())? {
                let name = entry.map_err(|e| e.to_string())?.file_name().to_string_lossy().into_owned();
                if ["snap_", "obs_", "observation_audit_"].iter().any(|p| name.starts_with(p))
                    || ["commands.jsonl", "city_damage.jsonl", "combat_events.jsonl"].contains(&name.as_str()) {
                    return Err("run directory contains stale host artifacts".into());
                }
            }
        }
        let mut log_file = fs::File::options().write(true).create_new(true).open(out.join("protocol.jsonl"))
            .map_err(|e| format!("protocol log: {e}"))?;
        contain_process()?;
        let mut command = Command::new(&opts["--host"]);
        command.args(&host_args).args(["--session", "stdio"]).current_dir(&out)
            .stdin(Stdio::piped()).stdout(Stdio::piped()).stderr(Stdio::inherit());
        #[cfg(windows)] {
            use std::os::windows::process::CommandExt;
            use windows_sys::Win32::System::Threading::CREATE_NO_WINDOW;
            command.creation_flags(CREATE_NO_WINDOW);
        }
        child = Some(OwnedChild(command.spawn().map_err(|e| format!("launch host: {e}"))?));
        let owned = child.as_mut().unwrap();
        record["host_pid"] = json!(owned.0.id());
        fs::write(&result_path, format!("{record}\n")).map_err(|e| e.to_string())?;
        drive(&mut owned.0, &actions, &out, deadline, &mut log_file, &observers, interactive, observation_version)
    })();
    if let Some(owned) = child.as_mut() {
        // R11's no-kill profile closes the command pipe and waits for native EOF teardown.
        if outcome.is_err() && !owner_game { let _ = owned.0.kill(); }
        match owned.0.wait() {
            Ok(exit) => record["host_exit_code"] = json!(exit.code()),
            Err(e) => record["reap_error"] = json!(e.to_string()),
        }
    }
    record["status"] = json!(if outcome.is_ok() { "pass" } else { "fail" });
    if let Err(error) = &outcome {
        eprintln!("civ5-runtime: {error}");
        record["error"] = json!(error);
    }
    fs::write(result_path, format!("{}\n", serde_json::to_string_pretty(&record).map_err(|e| e.to_string())?))
        .map_err(|e| format!("write session result: {e}"))?;
    Ok(if outcome.is_ok() { 0 } else { 2 })
}

fn run(args: &[String]) -> Result<i32> {
    let (opts, stand_args) = options(args, &["--stand"])?;
    if stand_args.iter().any(|s| s == "--session-client" || s.starts_with("--session-client=")) {
        return Err("run supplies --session-client itself".into());
    }
    contain_process()?;
    let exe = env::current_exe().map_err(|e| e.to_string())?;
    let python = env::var_os("CIV5_PYTHON").unwrap_or_else(|| "python".into());
    let mut child = OwnedChild(Command::new(python).arg(&opts["--stand"]).arg("--session-client")
        .arg(exe).args(stand_args).spawn().map_err(|e| format!("launch stand: {e}"))?);
    loop {
        if CANCELLED.load(Ordering::SeqCst) { return Err("cancelled".into()); }
        if let Some(exit) = child.0.try_wait().map_err(|e| e.to_string())? { return Ok(exit.code().unwrap_or(2)); }
        thread::sleep(Duration::from_millis(20));
    }
}

fn main() {
    let args: Vec<_> = env::args().skip(1).collect();
    let result = match args.first().map(String::as_str) {
        Some("session") => session(&args[1..]),
        Some("run") => run(&args[1..]),
        _ => Err("usage: civ5-runtime run --stand <run.py> -- <stand args>\n       civ5-runtime session --host <exe> --actions <file> --out <dir> --timeout-ms <N> -- <host args>".into()),
    };
    let code = result.unwrap_or_else(|e| { eprintln!("civ5-runtime: {e}"); 2 });
    std::process::exit(code);
}
