//! The player-facing decision boundary. This module never receives the private debug State.
use serde::{Deserialize, Deserializer};
use std::{collections::BTreeSet, path::Path};
use crate::{Action, Result, attack_target, read_file, supported_promotion, valid_symbol};

// Nullable fields remain mandatory: absent knowledge must not silently become a default.
fn nullable<'de, D: Deserializer<'de>, T: Deserialize<'de>>(d: D) -> std::result::Result<Option<T>, D::Error> {
    Option::<T>::deserialize(d)
}

#[derive(Deserialize, PartialEq, Eq)]
#[serde(deny_unknown_fields)]
pub struct Observation {
    version: i64, turn: i64, viewer: Viewer, map: Map, own: Own,
    contacts: Vec<Contact>, plots: Vec<Plot>, visible_units: Vec<VisibleUnit>, visible_cities: Vec<VisibleCity>,
    #[serde(default)] choices: Option<Choices>,
    #[serde(default)] mandatory: Option<Mandatory>,
    #[serde(default)] terminal: Option<Terminal>,
}
#[derive(Deserialize, PartialEq, Eq)]
#[serde(deny_unknown_fields)]
struct Terminal { state: String, reason: TerminalReason }
#[derive(Deserialize, PartialEq, Eq)]
#[serde(deny_unknown_fields)]
struct TerminalReason {
    alive: bool, observer: bool, game_state: i64, winner_team: i64,
    #[serde(deserialize_with = "nullable")] victory: Option<String>,
}
#[derive(Deserialize, PartialEq, Eq)]
#[serde(deny_unknown_fields)]
struct Choices { #[serde(default)] diplomacy: Option<Vec<Diplomacy>>, #[serde(default)] congress: Option<Vec<League>>, #[serde(default)] events: Option<Vec<Event>>, #[serde(default)] promotions: Option<Vec<PromotionChoices>>, research: Vec<String>, production: Vec<CityChoices>, policy_branches: Vec<String>, policies: Vec<String> }
#[derive(Deserialize, PartialEq, Eq)]
#[serde(deny_unknown_fields)]
struct Diplomacy { from: i64, state: i64, message: String, options: Vec<DiplomacyOption> }
#[derive(Deserialize, PartialEq, Eq)]
#[serde(deny_unknown_fields)]
struct DiplomacyOption { id: i64, text_key: String, text: String }
#[derive(Deserialize, PartialEq, Eq)]
#[serde(deny_unknown_fields)]
struct League { id: i64, remaining: i64, can_propose: bool, options: Vec<LeagueOption> }
#[derive(Deserialize, PartialEq, Eq)]
#[serde(deny_unknown_fields)]
struct LeagueOption { id: i64, choice: i64, enact: bool, #[serde(rename="type")] kind: String,
    description: String, choice_text: String, help: String }
#[derive(Deserialize, PartialEq, Eq)]
#[serde(deny_unknown_fields)]
struct EventOption { id: i64, #[serde(rename="type")] kind: String,
    #[serde(deserialize_with="nullable")] description_key: Option<String>, #[serde(deserialize_with="nullable")] description: Option<String>,
    #[serde(deserialize_with="nullable")] help_key: Option<String>, #[serde(deserialize_with="nullable")] help: Option<String> }
#[derive(Deserialize, PartialEq, Eq)]
#[serde(deny_unknown_fields)]
struct Event { id: i64, #[serde(rename="type")] kind: String,
    #[serde(deserialize_with="nullable")] description_key: Option<String>, #[serde(deserialize_with="nullable")] description: Option<String>,
    #[serde(deserialize_with="nullable")] help_key: Option<String>, #[serde(deserialize_with="nullable")] help: Option<String>, options: Vec<EventOption> }
#[derive(Deserialize, PartialEq, Eq)]
#[serde(deny_unknown_fields)]
struct PromotionChoices { unit: i64, promotions: Vec<String> }
#[derive(Deserialize, PartialEq, Eq)]
#[serde(deny_unknown_fields)]
struct CityChoices { city: i64, buildings: Vec<String>, units: Vec<String>, projects: Vec<String>, processes: Vec<String> }
#[derive(Deserialize, PartialEq, Eq)]
#[serde(deny_unknown_fields)]
struct Mandatory { research: bool, production: Vec<i64>, policy: bool, blocking_type: i64 }
#[derive(Deserialize, PartialEq, Eq)]
#[serde(deny_unknown_fields)]
struct Viewer { player: i64, team: i64, can_issue_commands: bool }
#[derive(Deserialize, PartialEq, Eq)]
#[serde(deny_unknown_fields)]
struct Map { width: i64, height: i64 }
#[derive(Deserialize, PartialEq, Eq)]
#[serde(deny_unknown_fields)]
struct Own {
    units: Vec<OwnUnit>, cities: Vec<OwnCity>, economy: Economy,
    #[serde(default)] details: Option<OwnDetails>,
}
#[derive(Deserialize, PartialEq, Eq)]
#[serde(deny_unknown_fields)]
struct OwnDetails { version: i64, player: i64, units: Vec<UnitOrders>, cities: Vec<CityDetails>, economy: DisplayEconomy }
#[derive(Deserialize, PartialEq, Eq)]
#[serde(deny_unknown_fields)]
struct UnitOrders {
    id: i64, activity: i64, automated: bool,
    #[serde(default)] needs_order: Option<bool>,
    #[serde(default)] can_continue_mission: Option<bool>,
    #[serde(deserialize_with = "nullable")] mission: Option<Mission>,
}
#[derive(Deserialize, PartialEq, Eq)]
#[serde(deny_unknown_fields)]
struct Mission { #[serde(rename = "type")] kind: i64, data1: i64, data2: i64, flags: i64, push_turn: i64 }
#[derive(Deserialize, PartialEq, Eq)]
#[serde(deny_unknown_fields)]
struct CityDetails { id: i64, food100: i64, growth_threshold: i64, growth_turns: i64, yields: Vec<Yield> }
#[derive(Deserialize, PartialEq, Eq)]
#[serde(deny_unknown_fields)]
struct Yield { #[serde(rename = "type")] kind: String, rate100: i64 }
#[derive(Deserialize, PartialEq, Eq)]
#[serde(deny_unknown_fields)]
struct DisplayEconomy { treasury100: i64, gross_income100: i64, expenses: i64, net_income100: i64,
    happiness: i64, unhappiness: i64, excess_happiness: i64,
    #[serde(default)] citizen_needs: Option<CitizenNeeds> }
#[derive(Deserialize, PartialEq, Eq)]
#[serde(deny_unknown_fields)]
struct CitizenNeeds { happiness: i64, unhappiness: i64, raw_ratio_percent: i64, cities: Vec<CityNeeds> }
#[derive(Deserialize, PartialEq, Eq)]
#[serde(deny_unknown_fields)]
struct CityNeeds { city: i64, total: i64, local_happiness: i64, occupation: i64, empire: i64,
    distress: i64, poverty: i64, illiteracy: i64, boredom: i64, isolation: i64,
    religious_unrest: i64, pillaged_tiles: i64, famine: i64, buildings: i64, specialists: i64 }
#[derive(Deserialize, PartialEq, Eq)]
#[serde(deny_unknown_fields)]
struct OwnUnit {
    id: i64, #[serde(rename = "type")] kind: String, x: i64, y: i64, moves: i64,
    damage: i64, max_hp: i64, experience100: i64, level: i64, promotion_ready: bool, promotions: Vec<String>,
}
#[derive(Deserialize, PartialEq, Eq)]
#[serde(deny_unknown_fields)]
struct OwnCity { id: i64, x: i64, y: i64, name: String, pop: i64, damage: i64, max_hp: i64 }
#[derive(Deserialize, PartialEq, Eq)]
#[serde(deny_unknown_fields)]
struct Economy { version: i64, players: Vec<EconomyPlayer> }
#[derive(Deserialize, PartialEq, Eq)]
#[serde(deny_unknown_fields)]
struct EconomyPlayer {
    id: i64, blocking_type: i64, policies: Policies, research: Research, known_techs: Vec<String>, cities: Vec<EconomyCity>,
    #[serde(default)] research_bank: Option<Vec<StoredProgress>>,
    #[serde(default)] project_counts: Option<Vec<ProjectCount>>,
}
#[derive(Deserialize, PartialEq, Eq)]
#[serde(deny_unknown_fields)]
struct ProjectCount { id: i64, #[serde(rename = "type")] symbol: String, count: i64 }
#[derive(Deserialize, PartialEq, Eq)]
#[serde(deny_unknown_fields)]
struct StoredProgress { id: i64, #[serde(rename = "type")] symbol: String, progress100: i64 }
#[derive(Deserialize, PartialEq, Eq)]
#[serde(deny_unknown_fields)]
struct Policies { version: i64, culture100: i64, next_cost: i64, free: i64, owned: Vec<String>, branches: Vec<Branch>,
    #[serde(default)] finishers: Option<Vec<Finisher>> }
#[derive(Deserialize, PartialEq, Eq)]
#[serde(deny_unknown_fields)]
struct Finisher { #[serde(rename = "type")] symbol: String, policies: Vec<String> }
#[derive(Deserialize, PartialEq, Eq)]
#[serde(deny_unknown_fields)]
struct Branch {
    id: i64, #[serde(rename = "type")] kind: String,
    #[serde(deserialize_with = "nullable")] opener: Option<String>, unlocked: bool,
}
#[derive(Deserialize, PartialEq, Eq)]
#[serde(deny_unknown_fields)]
struct Research {
    id: i64, #[serde(rename = "type", deserialize_with = "nullable")] kind: Option<String>,
    #[serde(deserialize_with = "nullable")] progress100: Option<i64>,
    #[serde(deserialize_with = "nullable")] cost: Option<i64>,
}
#[derive(Deserialize, PartialEq, Eq)]
#[serde(deny_unknown_fields)]
struct Production {
    id: i64, kind: String, #[serde(rename = "type", deserialize_with = "nullable")] symbol: Option<String>,
    #[serde(deserialize_with = "nullable")] progress100: Option<i64>,
    #[serde(deserialize_with = "nullable")] cost: Option<i64>,
}
#[derive(Deserialize, PartialEq, Eq)]
#[serde(deny_unknown_fields)]
struct EconomyCity { id: i64, owner: i64, x: i64, y: i64, production: Production, built_buildings: Vec<String>,
    #[serde(default)] production_bank: Option<Vec<StoredProgress>> }
#[derive(Deserialize, PartialEq, Eq)]
#[serde(deny_unknown_fields)]
struct Contact { player: i64, team: i64, at_war: bool }
#[derive(Deserialize, PartialEq, Eq)]
#[serde(deny_unknown_fields)]
struct Plot {
    x: i64, y: i64, visible: bool, #[serde(deserialize_with = "nullable")] owner: Option<i64>,
    improvement: i64, route: i64, #[serde(deserialize_with = "nullable")] current: Option<CurrentPlot>,
}
#[derive(Deserialize, PartialEq, Eq)]
#[serde(deny_unknown_fields)]
struct CurrentPlot {
    plot_type: i64, terrain: i64, feature: i64, resource: i64, improvement_pillaged: bool, route_pillaged: bool,
    #[serde(default)] symbols: Option<PlotSymbols>,
    #[serde(default)] river_edges: Option<RiverEdges>,
}
#[derive(Deserialize, PartialEq, Eq)]
#[serde(deny_unknown_fields)]
struct RiverEdges { east: bool, southeast: bool, southwest: bool }
#[derive(Deserialize, PartialEq, Eq)]
#[serde(deny_unknown_fields)]
struct PlotSymbols {
    terrain: String,
    #[serde(deserialize_with = "nullable")] feature: Option<String>,
    #[serde(deserialize_with = "nullable")] resource: Option<String>,
    #[serde(deserialize_with = "nullable")] improvement: Option<String>,
}
#[derive(Deserialize, PartialEq, Eq)]
#[serde(deny_unknown_fields)]
struct VisibleUnit {
    #[serde(deserialize_with = "nullable")] owner: Option<i64>, id: i64,
    #[serde(rename = "type")] kind: String, x: i64, y: i64, damage: i64, max_hp: i64,
}
#[derive(Deserialize, PartialEq, Eq)]
#[serde(deny_unknown_fields)]
struct VisibleCity {
    #[serde(deserialize_with = "nullable")] owner: Option<i64>, id: i64, x: i64, y: i64,
    name: String, pop: i64, damage: i64, max_hp: i64,
}

fn symbols(values: &[String], prefix: &str) -> bool {
    values.iter().all(|v| valid_symbol(v, prefix)) && values.iter().collect::<BTreeSet<_>>().len() == values.len()
}

fn validate_bank(bank: &[StoredProgress], prefixes: &[&str]) -> Result<()> {
    let mut types = BTreeSet::new();
    for row in bank {
        if row.id < 0 || row.progress100 < 0 || !types.insert(&row.symbol)
            || !prefixes.iter().any(|prefix| valid_symbol(&row.symbol, prefix)) {
            return Err("invalid or duplicate retained progress".into());
        }
    }
    Ok(())
}

fn bank_selection(bank: &[StoredProgress], id: i64, symbol: &Option<String>, amount: Option<i64>) -> Result<()> {
    if let Some(symbol) = symbol {
        if !bank.iter().any(|row| row.id == id && &row.symbol == symbol && Some(row.progress100) == amount) {
            return Err("selected and retained progress disagree".into());
        }
    }
    Ok(())
}

fn selection(id: i64, symbol: &Option<String>, progress: Option<i64>, cost: Option<i64>, prefix: &str) -> bool {
    if id == -1 { return symbol.is_none() && progress.is_none() && cost.is_none(); }
    id >= 0 && symbol.as_ref().is_some_and(|s| valid_symbol(s, prefix))
        && progress.is_some_and(|n| n >= 0) && cost.is_some_and(|n| n > 0)
}

impl Observation {
    pub fn player(&self) -> i64 { self.viewer.player }
    pub fn pending_diplomacy(&self) -> Result<()> {
        if self.viewer.can_issue_commands || !self.choices.as_ref().and_then(|c| c.diplomacy.as_ref()).is_some_and(|d| d.len()==1) {
            return Err("pending turn lacks an inactive player's mandatory diplomacy choice".into());
        }
        Ok(())
    }
    pub fn resolve_diplomacy(&self, from: i64, choice: i64) -> Result<()> {
        self.pending_diplomacy()?;
        if !self.choices.as_ref().and_then(|c| c.diplomacy.as_ref()).is_some_and(|d| d.iter().any(|d| d.from==from && d.options.iter().any(|o| o.id==choice))) {
            return Err("diplomacy choice outside observed legal options".into());
        }
        Ok(())
    }
    pub fn event_consumed(&self, id: i64) -> Result<()> {
        let events = self.choices.as_ref().and_then(|c| c.events.as_ref()).ok_or("event activity observation missing")?;
        if events.iter().any(|e| e.id == id) { return Err("chosen event is still active".into()); }
        Ok(())
    }
    pub fn proposal_consumed(&self, after: &Observation) -> Result<()> {
        let before = self.choices.as_ref().and_then(|c| c.congress.as_ref()).ok_or("proposal choices missing")?;
        let after = after.choices.as_ref().and_then(|c| c.congress.as_ref()).ok_or("proposal result missing")?;
        if before.len()!=1 || after.len()!=1 || after[0].id!=before[0].id
            || after[0].remaining!=before[0].remaining-1 {
            return Err("proposal did not consume exactly one native proposal".into());
        }
        Ok(())
    }
    fn xy(&self, x: i64, y: i64) -> bool { (0..self.map.width).contains(&x) && (0..self.map.height).contains(&y) }
    fn known_owner(&self, owner: Option<i64>) -> bool {
        owner.is_none_or(|p| p == -1 || p == self.viewer.player || self.contacts.iter().any(|c| c.player == p))
    }
    fn visible(&self, x: i64, y: i64) -> bool { self.plots.iter().any(|p| p.x == x && p.y == y && p.visible) }

    fn validate(&self, player: i64, turn: i64) -> Result<()> {
        if ![1, 2].contains(&self.version) || self.turn != turn || self.viewer.player != player || !(0..64).contains(&self.viewer.team)
            || self.map.width <= 0 || self.map.height <= 0 {
            return Err("observation version/viewer/turn/map mismatch".into());
        }
        let mut contacts = BTreeSet::new();
        for c in &self.contacts {
            if !(0..64).contains(&c.player) || !(0..64).contains(&c.team) || c.player == player
                || !contacts.insert(c.player) || (c.team == self.viewer.team && c.at_war) {
                return Err("invalid/duplicate observation contact".into());
            }
        }
        let mut unit_ids = BTreeSet::new();
        for u in &self.own.units {
            if u.id < 0 || !unit_ids.insert(u.id) || !valid_symbol(&u.kind, "UNIT_") || !self.xy(u.x, u.y)
                || u.moves < 0 || u.max_hp <= 0 || u.damage < 0 || u.damage >= u.max_hp || u.experience100 < 0
                || u.level < 1 || !symbols(&u.promotions, "PROMOTION_") {
                return Err("invalid/duplicate own observed unit".into());
            }
        }
        let mut city_ids = BTreeSet::new();
        let mut city_plots = BTreeSet::new();
        for c in &self.own.cities {
            if c.id < 0 || !city_ids.insert(c.id) || !city_plots.insert((c.x, c.y)) || !self.xy(c.x, c.y)
                || c.name.is_empty() || c.pop < 1 || c.max_hp <= 0 || c.damage < 0 || c.damage > c.max_hp {
                return Err("invalid/duplicate own observed city".into());
            }
        }
        if self.own.economy.version != 1 || self.own.economy.players.len() != 1 || self.own.economy.players[0].id != player {
            return Err("observation economy must contain exactly its viewer".into());
        }
        let economy = &self.own.economy.players[0];
        let r = &economy.research;
        if let Some(rows) = &economy.project_counts {
            let mut ids = BTreeSet::new(); let mut types = BTreeSet::new();
            if rows.iter().any(|r| r.id < 0 || r.count < 0 || !valid_symbol(&r.symbol, "PROJECT_") || !ids.insert(r.id) || !types.insert(&r.symbol)) {
                return Err("invalid project completion counts".into());
            }
        }
        if let Some(bank) = &economy.research_bank {
            if self.version != 2 { return Err("retained progress requires v2".into()); }
            validate_bank(bank, &["TECH_"])?;
            bank_selection(bank, r.id, &r.kind, r.progress100)?;
        }
        let policies = &economy.policies;
        if let Some(rows) = &policies.finishers {
            let mut types = BTreeSet::new();
            if rows.iter().any(|r| !valid_symbol(&r.symbol, "POLICY_") || !types.insert(&r.symbol) || !symbols(&r.policies, "POLICY_")) {
                return Err("invalid policy finisher metadata".into());
            }
        }
        if !selection(r.id, &r.kind, r.progress100, r.cost, "TECH_") || !symbols(&economy.known_techs, "TECH_")
            || policies.version != 1 || policies.culture100 < 0 || policies.next_cost < 0 || policies.free < 0
            || !symbols(&policies.owned, "POLICY_") {
            return Err("invalid observed research/policy economy".into());
        }
        let mut branch_ids = BTreeSet::new();
        let mut branch_types = BTreeSet::new();
        for b in &policies.branches {
            if b.id < 0 || !branch_ids.insert(b.id) || !branch_types.insert(&b.kind) || !valid_symbol(&b.kind, "POLICY_BRANCH_")
                || b.opener.as_ref().is_some_and(|s| !valid_symbol(s, "POLICY_")) {
                return Err("invalid/duplicate observed policy branch".into());
            }
        }
        let mut economy_ids = BTreeSet::new();
        for c in &economy.cities {
            if c.production_bank.is_some() != economy.research_bank.is_some() { return Err("incomplete retained progress".into()); }
            if let Some(bank) = &c.production_bank {
                validate_bank(bank, &["BUILDING_", "UNIT_", "PROJECT_", "PROCESS_"])?;
                bank_selection(bank, c.production.id, &c.production.symbol, c.production.progress100)?;
            }
            let p = &c.production;
            let prefix = match p.kind.as_str() { "none" | "building" => "BUILDING_", "unit" => "UNIT_", "project" => "PROJECT_", "process" => "PROCESS_", _ => "" };
            if c.owner != player || !economy_ids.insert(c.id)
                || !self.own.cities.iter().any(|own| (own.id, own.x, own.y) == (c.id, c.x, c.y))
                || prefix.is_empty() || (p.kind == "none") != (p.id == -1)
                || !selection(p.id, &p.symbol, p.progress100, p.cost, prefix) || !symbols(&c.built_buildings, "BUILDING_") {
                return Err("observed city economy identity/production mismatch".into());
            }
        }
        if economy_ids != city_ids { return Err("observation economy omits an own city".into()); }
        if let Some(d) = &self.own.details {
            if self.version != 2 || d.version != 1 || d.player != player
                || d.units.len() != unit_ids.len() || d.units.iter().map(|u| u.id).collect::<BTreeSet<_>>() != unit_ids
                || d.cities.len() != city_ids.len() || d.cities.iter().map(|c| c.id).collect::<BTreeSet<_>>() != city_ids {
                return Err("own display details version/identity/roster mismatch".into());
            }
            if let Some(n) = &d.economy.citizen_needs {
                if n.cities.iter().map(|c| c.city).collect::<Vec<_>>() != d.cities.iter().map(|c| c.id).collect::<Vec<_>>()
                    || n.cities.iter().any(|c| c.total < 0 || c.local_happiness < 0)
                    || n.cities.iter().map(|c| c.total as i128).sum::<i128>() != n.unhappiness as i128
                    || n.cities.iter().map(|c| c.local_happiness as i128).sum::<i128>() != n.happiness as i128
                    || n.raw_ratio_percent as i128 != n.happiness as i128 * 100 / n.unhappiness.max(1) as i128 / 2 {
                    return Err("citizen needs roster or native totals disagree".into());
                }
            }
            for u in &d.units {
                if u.activity < -1 || u.mission.as_ref().is_some_and(|m| m.kind < 0 || m.push_turn < 0 || m.push_turn > self.turn) {
                    return Err("invalid own unit orders".into());
                }
                if u.needs_order.is_some() != u.can_continue_mission.is_some()
                    || u.can_continue_mission == Some(true) && u.mission.is_none() {
                    return Err("invalid native mission readiness".into());
                }
            }
            for c in &d.cities {
                if c.food100 < 0 || c.growth_threshold <= 0 || c.yields.is_empty()
                    || c.yields.iter().any(|y| !valid_symbol(&y.kind, "YIELD_"))
                    || c.yields.iter().map(|y| &y.kind).collect::<BTreeSet<_>>().len() != c.yields.len() {
                    return Err("invalid own city food/yields".into());
                }
            }
        }
        if self.version == 2 {
            let terminal = self.terminal.as_ref().ok_or("v2 observation requires terminal")?;
            let r = &terminal.reason;
            let expected = if r.observer { "observer" } else if !r.alive { "defeated" }
                else if r.winner_team == self.viewer.team { "victory" } else if r.winner_team >= 0 { "defeated" } else { "alive" };
            if terminal.state != expected || !(-1..64).contains(&r.winner_team) || !(0..=2).contains(&r.game_state)
                || r.victory.as_ref().is_some_and(|v| !valid_symbol(v, "VICTORY_"))
                || (r.winner_team == -1) != r.victory.is_none()
                || (expected != "alive" && self.viewer.can_issue_commands)
                || ((r.observer || !r.alive) && (!self.contacts.is_empty() || !self.plots.is_empty()
                    || !self.visible_units.is_empty() || !self.visible_cities.is_empty())) {
                return Err("invalid terminal state/reason or restricted viewer disclosure".into());
            }
            let choices = self.choices.as_ref().ok_or("v2 observation requires choices")?;
            if let Some(dialogs) = &choices.diplomacy {
                if dialogs.len()>1 || dialogs.iter().any(|d| ![4,12,13,28].contains(&d.state) || !contacts.contains(&d.from) || d.message.is_empty()
                    || d.options.iter().map(|o| o.id).collect::<Vec<_>>() != if d.state==28 { vec![1,2] } else if d.state==13 { vec![1] } else { vec![0] }
                    || d.options.iter().any(|o| !o.text_key.starts_with("TXT_KEY_") || o.text.is_empty())) {
                    return Err("invalid mandatory diplomacy dialog".into());
                }
            }
            if let Some(leagues) = &choices.congress {
                if leagues.len()>1 { return Err("more than one active league".into()); }
                for league in leagues {
                    let mut options = BTreeSet::new();
                    if league.id<0 || league.remaining<0 || (!league.can_propose && !league.options.is_empty()) || league.options.iter().any(|o| o.id<0 || o.choice< -1
                        || (!o.enact && o.choice != -1) || !valid_symbol(&o.kind,"RESOLUTION_")
                        || !options.insert((o.enact,o.id,o.choice))) {
                        return Err("invalid/duplicate native league option".into());
                    }
                }
            }
            if let Some(events) = &choices.events {
                let mut ids = BTreeSet::new();
                for event in events {
                    let mut options = BTreeSet::new();
                    if event.id < 0 || !ids.insert(event.id) || event.kind.is_empty()
                        || event.options.iter().any(|o| o.id < 0 || !options.insert(o.id) || o.kind.is_empty()) {
                        return Err("invalid/duplicate observed event identity".into());
                    }
                }
            }
            let mandatory = self.mandatory.as_ref().ok_or("v2 observation requires mandatory")?;
            if !symbols(&choices.research, "TECH_") || !symbols(&choices.policy_branches, "POLICY_BRANCH_")
                || !symbols(&choices.policies, "POLICY_") || mandatory.blocking_type != economy.blocking_type
                || mandatory.policy != matches!(mandatory.blocking_type, 0 | 11) {
                return Err("invalid observed choices/mandatory status".into());
            }
            let mut choice_cities = BTreeSet::new();
            for c in &choices.production {
                if !choice_cities.insert(c.city) || !symbols(&c.buildings, "BUILDING_") || !symbols(&c.units, "UNIT_")
                    || !symbols(&c.projects, "PROJECT_") || !symbols(&c.processes, "PROCESS_") {
                    return Err("invalid/duplicate observed city choices".into());
                }
            }
            if let Some(rows) = &choices.promotions {
                if rows.len() != unit_ids.len() || rows.iter().map(|r| r.unit).collect::<BTreeSet<_>>() != unit_ids
                    || rows.iter().any(|r| !symbols(&r.promotions, "PROMOTION_")) { return Err("invalid/foreign promotion choices".into()); }
            }
            let required: BTreeSet<_> = mandatory.production.iter().copied().collect();
            if choice_cities != city_ids || required.len() != mandatory.production.len() || !required.is_subset(&city_ids) {
                return Err("choices/mandatory contains foreign or missing city".into());
            }
        }
        let mut plots = BTreeSet::new();
        let rivers = self.plots.iter().filter_map(|p| p.current.as_ref()).any(|c| c.river_edges.is_some());
        for p in &self.plots {
            if !self.xy(p.x, p.y) || !plots.insert((p.x, p.y)) || !self.known_owner(p.owner)
                || p.improvement < -1 || p.route < -1 || p.visible != p.current.is_some() {
                return Err("invalid observed plot/visibility/owner".into());
            }
            if let Some(c) = &p.current {
                if c.river_edges.is_some() != rivers || rivers && self.version != 2 {
                    return Err("river edges require all visible v2 plots".into());
                }
                if c.plot_type < 0 || c.terrain < 0 || c.feature < -1 || c.resource < -1
                    || (p.improvement == -1 && c.improvement_pillaged) || (p.route == -1 && c.route_pillaged) {
                    return Err("invalid currently visible plot".into());
                }
                if c.symbols.is_some() != self.own.details.is_some() {
                    return Err("visible plot symbols and own details must use the same v2 extension".into());
                }
                if let Some(s) = &c.symbols {
                    if !valid_symbol(&s.terrain, "TERRAIN_") ||
                        [(c.feature, &s.feature, "FEATURE_"), (c.resource, &s.resource, "RESOURCE_"),
                         (p.improvement, &s.improvement, "IMPROVEMENT_")].iter().any(|(id, name, prefix)|
                            (*id == -1) != name.is_none() || name.as_ref().is_some_and(|s| !valid_symbol(s, prefix))) {
                        return Err("visible plot symbol/type mismatch".into());
                    }
                }
            }
        }
        let mut visible_units = BTreeSet::new();
        for u in &self.visible_units {
            if u.id < 0 || u.owner == Some(-1) || u.owner == Some(player) || !self.known_owner(u.owner)
                || !visible_units.insert((u.owner, u.id)) || !self.visible(u.x, u.y)
                || !valid_symbol(&u.kind, "UNIT_") || u.max_hp <= 0 || u.damage < 0 || u.damage >= u.max_hp {
                return Err("invalid/hidden/duplicate visible foreign unit".into());
            }
        }
        let mut visible_cities = BTreeSet::new();
        let mut visible_city_plots = BTreeSet::new();
        for c in &self.visible_cities {
            if c.id < 0 || c.owner == Some(-1) || c.owner == Some(player) || !self.known_owner(c.owner)
                || !visible_cities.insert((c.owner, c.id)) || !visible_city_plots.insert((c.x, c.y)) || !self.visible(c.x, c.y)
                || c.name.is_empty() || c.pop < 1 || c.max_hp <= 0 || c.damage < 0 || c.damage > c.max_hp {
                return Err("invalid/hidden/duplicate visible foreign city".into());
            }
        }
        Ok(())
    }

    /// Resolve and reject known prerequisites using only this player's observation.
    /// Remaining engine legality and all effect verification belong to the private verifier/host.
    pub fn resolve(&self, action: &Action) -> Result<Option<i64>> {
        if action.player != self.viewer.player || action.turn != self.turn
            || (!self.viewer.can_issue_commands && (action.kind != "checkpoint" || action.phase != "initial")) {
            return Err("observation does not authorize this player/turn command".into());
        }
        if matches!(action.kind.as_str(), "move" | "production" | "train" | "project" | "process" | "build" | "attack" | "ranged_attack") && !self.xy(action.x, action.y) {
            return Err("observed action target is outside the map".into());
        }
        let economy = &self.own.economy.players[0];
        if matches!(action.kind.as_str(), "league_enact" | "league_repeal") && !self.choices.as_ref().and_then(|c| c.congress.as_ref())
            .is_some_and(|leagues| leagues.iter().any(|l| l.options.iter().any(|o| o.enact == (action.kind=="league_enact") && o.id==action.x && o.choice==action.y))) {
            return Err("league proposal outside observed legal options".into());
        }
        if action.kind == "event_choice" && !self.choices.as_ref().and_then(|c| c.events.as_ref())
            .is_some_and(|events| events.iter().any(|e| e.id == action.x && e.options.iter().any(|o| o.id == action.y))) {
            return Err("event choice outside current legal options".into());
        }
        if action.kind == "research" && (economy.known_techs.contains(&action.symbol) || (economy.research.id >= 0 && economy.research_bank.is_none())) {
            return Err("observed research is already known or unfinished".into());
        }
        if action.kind == "policy" && economy.policies.owned.contains(&action.symbol) { return Err("observed policy is already owned".into()); }
        if action.kind == "policy_branch" {
            let p = &economy.policies;
            let b = p.branches.iter().find(|b| b.kind == action.symbol).ok_or("observed policy branch is missing")?;
            if b.unlocked || b.opener.as_ref().is_some_and(|s| p.owned.contains(s)) || (p.free == 0 && p.culture100 / 100 < p.next_cost) {
                return Err("observed policy branch is owned or unaffordable".into());
            }
        }
        if matches!(action.kind.as_str(), "production" | "train" | "project" | "process") {
            let city = self.own.cities.iter().find(|c| (c.x, c.y) == (action.x, action.y)).ok_or("observed production city has no match")?;
            let economy = economy.cities.iter().find(|c| c.id == city.id).ok_or("observed city economy missing")?;
            if (economy.production.kind != "none" && economy.production_bank.is_none()) || (action.kind == "production" && economy.built_buildings.contains(&action.symbol)) {
                return Err("observed production is unfinished or already built".into());
            }
            return Ok(Some(city.id));
        }
        if matches!(action.kind.as_str(), "move" | "skip" | "found" | "build" | "continue_mission" | "attack" | "ranged_attack" | "promote" | "promotion") {
            let unit = self.own.units.iter().find(|u| u.id == action.unit).ok_or("observed own unit is missing")?;
            if matches!(action.kind.as_str(), "move" | "found" | "build" | "attack" | "ranged_attack") && unit.moves <= 0 {
                return Err("observed unit has no movement".into());
            }
            match action.kind.as_str() {
                "continue_mission" => {
                    let order = self.own.details.as_ref().and_then(|d| d.units.iter().find(|u| u.id == action.unit))
                        .ok_or("saved mission observation missing")?;
                    if order.can_continue_mission != Some(true) || order.mission.is_none() || unit.moves <= 0 {
                        return Err("saved movement mission is not executable".into());
                    }
                }
                "move" if (unit.x, unit.y) == (action.x, action.y) => return Err("observed move has no position effect".into()),
                "found" if unit.kind != "UNIT_SETTLER" => return Err("observed founding unit is not a Settler".into()),
                "build" => {
                    if unit.kind != "UNIT_WORKER" || (unit.x, unit.y) != (action.x, action.y)
                        || !self.plots.iter().any(|p| (p.x, p.y) == (action.x, action.y) && p.visible && p.owner == Some(action.player)) {
                        return Err("observed Worker must occupy a visible owned target".into());
                    }
                }
                "attack" | "ranged_attack" => {
                    let (player, id) = attack_target(&action.symbol)?;
                    let mut targets = self.visible_units.iter().filter(|u| u.owner == Some(player) && u.id == id);
                    let target = targets.next().ok_or("attack target is not an identified visible unit")?;
                    if targets.next().is_some() || (target.x, target.y) != (action.x, action.y) || (unit.x, unit.y) == (target.x, target.y)
                        || !self.contacts.iter().any(|c| c.player == player && c.at_war) {
                        return Err("observed attack target/war is invalid or ambiguous".into());
                    }
                }
                "promotion" => {
                    let choices = self.choices.as_ref().and_then(|c| c.promotions.as_ref()).ok_or("legal promotion list missing")?;
                    if !choices.iter().any(|row| row.unit == action.unit && row.promotions.contains(&action.symbol)) {
                        return Err("promotion absent from real legal list".into());
                    }
                }
                "promote" if !supported_promotion(&action.symbol) || !unit.promotion_ready || unit.promotions.contains(&action.symbol) => {
                    return Err("observed promotion is unavailable or already owned".into());
                }
                _ => (),
            }
        }
        Ok(None)
    }
}

pub fn players(args: &[String]) -> Result<Vec<i64>> {
    let flags: Vec<_> = args.iter().enumerate().filter(|(_, s)| s.starts_with("--observe-players")).collect();
    if flags.is_empty() { return Ok(Vec::new()); }
    if flags.len() != 1 || flags[0].1 != "--observe-players" { return Err("duplicate/invalid --observe-players option".into()); }
    let loaded_v2 = args.windows(2).filter(|w| w[0] == "--observation-version" && w[1] == "2").count() == 1;
    if args.windows(2).filter(|w| w[0] == "--mode" && (w[1] == "new" || (w[1] == "load" && loaded_v2))).count() != 1
        || args.iter().filter(|a| *a == "--mode").count() != 1 {
        return Err("player observations require --mode new, or load with explicit version 2".into());
    }
    let list = args.get(flags[0].0 + 1).ok_or("missing --observe-players value")?;
    let mut result = Vec::new();
    for item in list.split(',') {
        if item.is_empty() || !item.bytes().all(|b| b.is_ascii_digit()) { return Err("invalid observation player list".into()); }
        let id = item.parse::<i64>().map_err(|_| "invalid observation player ID")?;
        if !(0..64).contains(&id) || item != id.to_string() || result.contains(&id) {
            return Err("invalid/noncanonical/duplicate observation player ID".into());
        }
        result.push(id);
    }
    Ok(result)
}

pub fn filename(suffix: &str, player: i64) -> String { format!("obs_{suffix}_p{player}.json") }

pub fn version(args: &[String]) -> Result<i64> {
    let flags: Vec<_> = args.iter().enumerate().filter(|(_, s)| s.starts_with("--observation-version")).collect();
    if flags.is_empty() { return Ok(1); }
    if flags.len() != 1 || flags[0].1 != "--observation-version" || players(args)?.is_empty() {
        return Err("invalid/duplicate --observation-version or missing observers".into());
    }
    match args.get(flags[0].0 + 1).map(String::as_str) {
        Some("1") => Ok(1), Some("2") => Ok(2), _ => Err("observation version must be 1 or 2".into()),
    }
}

pub fn load(out: &Path, suffix: &str, players: &[i64], turn: i64, version: i64) -> Result<Vec<Observation>> {
    let mut observations = Vec::new();
    for &player in players {
        let name = filename(suffix, player);
        let path = out.join(&name).canonicalize().map_err(|e| format!("observation {name}: {e}"))?;
        if path.parent() != Some(out) { return Err("observation escapes private run directory".into()); }
        let bytes = read_file(&path)?;
        let raw: serde_json::Value = serde_json::from_slice(&bytes).map_err(|e| e.to_string())?;
        if raw["version"] != version || (version == 1 && ["choices", "mandatory", "terminal"].iter().any(|k| raw.get(k).is_some())) {
            return Err("unexpected observation version/extension".into());
        }
        let observation: Observation = serde_json::from_slice(&bytes)
            .map_err(|e| format!("invalid observation {name}: {e}"))?;
        observation.validate(player, turn)?;
        observations.push(observation);
    }
    Ok(observations)
}
