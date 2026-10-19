"""Validate selected root-entry actions and direct calls; no native execution or frame simulation."""
import copy
import hashlib
import json

CONTRACT_HASH = "7fc116a3bc6bf053b46db0c926bc2b84374a914571522386bf29b0154f91e770"
VECTOR_HASH = "431697d55ff1530bd3441e2dd33a24cc622f8cb5cd3e67b0844b89774e6104a7"
SCOPE = (
    "Supplied call-time observations only, valid object lifetimes and returning callbacks. "
    "This is an ordered projection of selected root-entry actions and direct calls, not a complete execution "
    "trace. Mode observations apply only to reached routes. Current-state identity is supplied at "
    "its call site. A supplied gate change during the state callback does not add a second root "
    "gate read. Other callback effects, nested calls, consumer admission/delivery, rendering and "
    "lifecycle continuation are not modeled."
)


def require(ok, message):
    if not ok:
        raise ValueError("C6r: " + message)


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"))


def normal_mode(mode):
    require(type(mode["controller_present"]) is bool, "explicit controller observation")
    if not mode["controller_present"]:
        return True
    flags = mode["flags"]
    require(type(flags) is int and 0 <= flags < 1 << 32, "unsigned 32-bit mode flags")
    return flags & 2 == 0


def evaluate(data):
    require(data["valid_lifetimes"] is True and data["callbacks_return"] is True,
            "valid lifetimes and returning callbacks required")
    require(all(type(data[key]) is bool for key in ("current_at_entry", "pending_at_entry")),
            "explicit entry observations")
    markers = []
    if not data["current_at_entry"]:
        if not data["pending_at_entry"]:
            return {"scope": "normal", "markers": ["return_zero_before_queue_state_portion"]}
        markers.extend(["promote_pending", "clear_pending", "promoted_state_begin"])
    if not normal_mode(data["earlier_mode"]):
        return {"scope": "unsupported_alternate_route", "route": "earlier"}
    markers.extend(["earlier_consumer", "root_busy_read"])
    require(type(data["root_busy_result"]) is bool, "explicit root busy observation")
    if not data["root_busy_result"]:
        if not normal_mode(data["gameplay_mode"]):
            return {"scope": "unsupported_alternate_route", "route": "gameplay"}
        markers.append("gameplay_consumer")
    if not normal_mode(data["intermediate_mode"]):
        return {"scope": "unsupported_alternate_route", "route": "intermediate"}
    markers.extend(["intermediate_consumer", "serial_consumer"])
    require(type(data["state_disable_gate"]) is bool, "explicit later state gate observation")
    if not data["state_disable_gate"]:
        identity = data["current_state_at_tick"]
        require(identity in ("game_view", "opaque"), "supplied current identity at call site")
        require(data["gate_after_state_tick"] is None or
                type(data["gate_after_state_tick"]) is bool, "optional supplied post-tick gate")
        # The root has no second gate test between these two calls.
        tick = "game_view_tick" if identity == "game_view" else "opaque_state_tick"
        markers.extend([tick, "post_state_helper"])
    return {"scope": "normal", "markers": markers}


def check(contract, corpus):
    require(contract["schema"] == 1 and contract["task"] == "C6r", "contract identity")
    require(hashlib.sha256(canonical(contract).encode("utf-8")).hexdigest() == CONTRACT_HASH,
            "fixed source identities, rule statuses, statements and limits")
    require(corpus["schema"] == 1 and corpus["suite"] == "c6r" and
            corpus["evidence_scope"] == SCOPE == contract["input_scope"], "projection scope")
    rules = {row["id"]: row for row in contract["rules"]}
    require(len(rules) == len(contract["rules"]) == 7, "seven distinct rules")
    rows = corpus["vectors"]
    require([row["id"] for row in rows] == [f"C6R-V{i:02}" for i in range(1, 15)],
            "14 fixed vector IDs")
    require({row["rule"] for row in rows} ==
            {id for id, rule in rules.items() if rule["status"] == "BINARY"}, "five binary rules covered")
    for row in rows:
        require(set(row) == {"id", "rule", "input", "expected"}, "vector fields")
        require(rules[row["rule"]]["status"] == "BINARY", "example rule class")
        require(canonical(evaluate(row["input"])) == canonical(row["expected"]),
                "supplied projection " + row["id"])


def validate(spec, self_test=False):
    def read(name):
        path = spec / name
        require(path.stat().st_size <= 1 << 20, name + " size")
        blob = path.read_bytes().replace(b"\r\n", b"\n")
        return json.loads(blob), hashlib.sha256(blob).hexdigest()

    contract, _ = read("c6r-root-order.json")
    corpus, digest = read("contract-vectors/c6r-root-order.json")
    require(digest == VECTOR_HASH, "fixed vector corpus with CRLF normalized to LF")
    check(contract, corpus)
    if self_test:
        mutations = [
            lambda c, v: c.update(original_exe_sha256="0" * 64),
            lambda c, v: c.update(game_engine_client_executed=True),
            lambda c, v: c["rules"][-1].update(status="BINARY"),
            lambda c, v: c["rules"][2].update(limits=""),
            lambda c, v: v.update(evidence_scope="Complete native frame"),
            lambda c, v: v["vectors"].pop(),
            lambda c, v: v["vectors"][0].update(expected={"scope": "unsupported_alternate_route", "route": "earlier"}),
            lambda c, v: v["vectors"][1]["expected"]["markers"].remove("clear_pending"),
            lambda c, v: v["vectors"][2]["expected"]["markers"].insert(0, "promote_pending"),
            lambda c, v: v["vectors"][3]["expected"]["markers"].insert(2, "gameplay_consumer"),
            lambda c, v: v["vectors"][4]["expected"]["markers"].append("post_state_helper"),
            lambda c, v: v["vectors"][5]["expected"].update(scope="native_refusal"),
            lambda c, v: v["vectors"][6]["expected"].update(route="earlier"),
            lambda c, v: v["vectors"][7]["input"].update(root_busy_result=True),
            lambda c, v: v["vectors"][8].update(expected={"scope": "unsupported_alternate_route", "route": "gameplay"}),
            lambda c, v: v["vectors"][9]["input"]["earlier_mode"].update(controller_present=True),
            lambda c, v: v["vectors"][10]["input"]["intermediate_mode"].update(flags=2),
            lambda c, v: v["vectors"][11]["input"]["gameplay_mode"].update(flags=6),
            lambda c, v: v["vectors"][12]["expected"]["markers"].__setitem__(-2, "game_view_tick"),
            lambda c, v: v["vectors"][13]["expected"]["markers"].remove("post_state_helper"),
            lambda c, v: v["vectors"][13]["expected"]["markers"].reverse(),
            lambda c, v: v["vectors"][13]["input"].update(callbacks_return=False),
        ]
        for mutate in mutations:
            bad_contract, bad_corpus = copy.deepcopy(contract), copy.deepcopy(corpus)
            mutate(bad_contract, bad_corpus)
            try:
                check(bad_contract, bad_corpus)
            except ValueError:
                continue
            raise ValueError("C6r: corruption accepted")
        print(f"PASS: C6r rejects {len(mutations)} contract/vector corruptions.")
    print("PASS: C6r 7 rules, 14 supplied action-and-call projections. "
          "Native execution, consumer delivery and complete UI-frame behavior NOT RUN.")
