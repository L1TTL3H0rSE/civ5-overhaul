"""Check fixed routing/drain examples; never execute or infer a native frame."""
import copy
import hashlib
import json

VECTOR_HASH = "19faaf839bc1289c5a41c5d6a3739a1cf26bfc37b09015f16c18f54b8731d859"
CONTRACT_HASH = "95cf53729c2c8e98184c36d268f8b6c15c2e603e76da8fabd45c56c8b9b780bd"
SCOPE = (
    "Supplied inputs only; no game, engine or client execution. Normal queue modes, valid records, "
    "stable queue context and no concurrent producers. Callback posts have the listed order and "
    "no other effects. Gameplay retained/new batches are supplied outcomes, not an eligibility "
    "algorithm. Synchronization outputs identify selected call paths only. No full-frame, "
    "AI-phase busy, wait-completion or runtime acceptance claim."
)
OP_RULES = {
    "route": ("C6Q-ROUTE-01", "C6Q-ROUTE-02", "C6Q-ROUTE-03"),
    "middle": ("C6Q-MIDDLE-01", "C6Q-MIDDLE-02"),
    "sync": ("C6Q-SYNC-02",),
    "gameplay": ("C6Q-SYNC-01",),
    "local_pump": ("C6Q-ORDER-01",),
}


def require(ok, message):
    if not ok:
        raise ValueError("C6q: " + message)


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"))


def evaluate(operation, data):
    if operation == "route":
        producer = data["producer"]
        if producer == "native_status":
            status = data["status"]
            require(type(status) is int and -(1 << 31) <= status < 1 << 31,
                    "signed native status")
            event = {0: "AIProcessingStartedForPlayer", 1: "AIProcessingEndedForPlayer",
                     2: "native_status_2_name_unknown"}.get(status)
            return {"queue": "intermediate" if event else None, "event": event}
        routes = {
            "lua_ai_start": ("intermediate", "AIProcessingStartedForPlayer"),
            "lua_ai_end": ("intermediate", "AIProcessingEndedForPlayer"),
            "native_active_start": ("gameplay", "ActivePlayerTurnStart"),
            "ui_score_setter": ("gameplay", "SerialEventScoreDirty"),
        }
        require(producer in routes, "bounded producer set")
        queue, event = routes[producer]
        return {"queue": queue, "event": event}
    if operation == "middle":
        require(type(data["passes"]) is int and 1 <= data["passes"] <= 2,
                "one or two supplied drain invocations")
        require(type(data["lock_available"]) is bool, "explicit middle lock")
        pending, previous = list(data["pending"]), list(data["previous_delivery"])
        delivery, cleared, reentry = [], [], []
        for _ in range(data["passes"]):
            if not data["lock_available"]:
                delivery.append([])
                continue
            cleared.append(previous)
            batch, pending = pending, []
            delivery.append(batch)
            for event in batch:
                pending.extend(data["callback_posts"].get(event, []))
                if event in data["reenter_from"]:
                    reentry.append([])
            previous = batch
        return {"delivery": delivery, "cleared": cleared, "pending": pending,
                "previous_delivery": previous, "reentry_delivery": reentry}
    if operation == "sync":
        require(data["backend"] in ("shared", "worker"), "known synchronization backend")
        require(all(type(data[key]) is bool for key in
                    ("native_busy_result", "worker_present", "same_executor")),
                "explicit observed helper inputs")
        path = "none"
        if data["native_busy_result"] and not data["same_executor"]:
            if data["backend"] == "shared":
                path = "shared_synchronization_path"
            elif data["worker_present"]:
                path = "worker_synchronization_path"
        return {"path": path}
    if operation == "gameplay":
        require(type(data["lock_available"]) is bool, "explicit gameplay lock")
        if not data["lock_available"]:
            return {"steps": ["refuse_reentry"], "delivered": [], "new_pending": []}
        batch = list(data["eligible_new"])
        steps = ["retirement", "eligibility_transfer"]
        if data["retained_after_retirement"] or batch:
            steps.append("core_sync_helper")
        steps.extend(["dispatch_suffix", "release_lock"])
        return {"steps": steps, "delivered": batch,
                "new_pending": [posted for event in batch
                                for posted in data["callback_posts"].get(event, [])]}
    if operation == "local_pump":
        require(all(data[key] is True for key in (
            "normal_modes", "locks_available", "stable_context",
            "no_concurrent_producers", "gameplay_batch_eligible")), "local pump assumptions")
        queues = {queue: list(data[queue]) for queue in ("gameplay", "intermediate")}
        delivery = []
        for queue in ("gameplay", "intermediate"):
            batch, queues[queue] = queues[queue], []
            for event in batch:
                delivery.append([queue, event])
                for target, posted in data["callback_posts"].get(event, []):
                    require(target in queues, "only two modeled callback destinations")
                    queues[target].append(posted)
        return {"queue_calls": ["gameplay", "intermediate", "serial"], "delivery": delivery,
                "gameplay_pending": queues["gameplay"], "intermediate_pending": queues["intermediate"]}
    raise ValueError("C6q: unknown operation " + str(operation))


def check(contract, vectors):
    require(contract["schema"] == 1 and contract["task"] == "C6q", "contract identity")
    require(hashlib.sha256(canonical(contract).encode("utf-8")).hexdigest() == CONTRACT_HASH,
            "fixed contract provenance, statements, statuses and limits")
    rules = {row["id"]: row for row in contract["rules"]}
    require(len(rules) == len(contract["rules"]) == 10, "ten distinct rules")
    require(vectors["schema"] == 1 and vectors["suite"] == "c6q" and
            vectors["evidence_scope"] == SCOPE, "supplied-input scope")
    rows = vectors["vectors"]
    require([row["id"] for row in rows] == [f"C6Q-V{i:02}" for i in range(1, 25)],
            "24 fixed vector IDs")
    require({row["operation"] for row in rows} == set(OP_RULES), "five bounded operations")
    for row in rows:
        require(set(row) == {"id", "rule", "operation", "input", "expected"}, "vector fields")
        require(row["rule"] in OP_RULES[row["operation"]] and
                rules[row["rule"]]["status"] == "BINARY", "example/rule association")
        require(canonical(evaluate(row["operation"], row["input"])) == canonical(row["expected"]),
                "supplied-state result " + row["id"])


def validate(spec, self_test=False):
    def read(name):
        path = spec / name
        require(path.stat().st_size <= 1 << 20, name + " size")
        blob = path.read_bytes().replace(b"\r\n", b"\n")
        return json.loads(blob), hashlib.sha256(blob).hexdigest()

    contract, _ = read("c6q-event-routing.json")
    vectors, digest = read("contract-vectors/c6q-event-routing.json")
    require(digest == VECTOR_HASH, "fixed UTF-8 corpus with CRLF normalized to LF")
    check(contract, vectors)
    if self_test:
        mutations = [
            lambda c, v: c.update(original_exe_sha256="0" * 64),
            lambda c, v: c.update(game_engine_client_executed=True),
            lambda c, v: c["rules"][-1].update(status="BINARY"),
            lambda c, v: c["rules"][6].update(limits=""),
            lambda c, v: v.update(evidence_scope="Runtime acceptance"),
            lambda c, v: v["vectors"].pop(),
            lambda c, v: v["vectors"][0]["expected"].update(queue="gameplay"),
            lambda c, v: v["vectors"][2]["expected"].update(event="AIProcessingStep"),
            lambda c, v: v["vectors"][7]["expected"].update(queue="serial"),
            lambda c, v: v["vectors"][9]["expected"].update(pending=[]),
            lambda c, v: v["vectors"][10]["expected"]["delivery"][0].append("C"),
            lambda c, v: v["vectors"][10]["expected"].update(reentry_delivery=[["C"]]),
            lambda c, v: v["vectors"][11]["expected"]["delivery"][1].append("A"),
            lambda c, v: v["vectors"][12]["expected"].update(path="shared_synchronization_path"),
            lambda c, v: v["vectors"][13]["expected"].update(path="shared_synchronization_path"),
            lambda c, v: v["vectors"][14]["expected"].update(path="none"),
            lambda c, v: v["vectors"][15]["expected"].update(path="worker_synchronization_path"),
            lambda c, v: v["vectors"][16]["expected"].update(path="worker_synchronization_path"),
            lambda c, v: v["vectors"][17]["expected"].update(path="none"),
            lambda c, v: v["vectors"][19]["expected"]["steps"].insert(2, "core_sync_helper"),
            lambda c, v: v["vectors"][20]["expected"]["steps"].remove("core_sync_helper"),
            lambda c, v: v["vectors"][21]["expected"]["delivered"].insert(0, "R"),
            lambda c, v: v["vectors"][22]["expected"]["delivery"].reverse(),
            lambda c, v: v["vectors"][22]["input"].update(no_concurrent_producers=False),
            lambda c, v: v["vectors"][23]["expected"].update(gameplay_pending=[]),
        ]
        for mutate in mutations:
            bad_contract, bad_vectors = copy.deepcopy(contract), copy.deepcopy(vectors)
            mutate(bad_contract, bad_vectors)
            try:
                check(bad_contract, bad_vectors)
            except ValueError:
                continue
            raise ValueError("C6q: corruption accepted")
        print(f"PASS: C6q rejects {len(mutations)} contract/vector corruptions.")
    print("PASS: C6q 10 contract rows, 24 supplied-input vectors. "
          "Native execution, AI callback busy values and full-frame order NOT RUN.")
