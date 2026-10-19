"""Check fixed supplied-state examples, not native phases or a complete UI frame."""
import copy
import hashlib
import json

VECTOR_HASH = "62572dc1207eda2ffa2a0ea0b331886125454bd6bf9c4106eb3e3e469773c870"
# Canonical JSON pins source identities, evidence classes, statements and limits.
CONTRACT_HASH = "a2f75cef3409f54ded3532cde8e3210a440381ecce33250de79f5a371b470b2a"
SCOPE = (
    "Supplied inputs only; no original process or engine execution. Entries and counters are "
    "explicit test inputs, not recorded native values. Queue vectors assume eligible supplied "
    "batches and specify no eligibility algorithm. Scheduling examples assume a counter stable "
    "between the admission read and compare-exchange; no concurrent interleavings or "
    "negative-counter runtime occurrence is claimed."
)
OP_RULES = {
    "selection_capability": ("C6O-SELECT-01", "C6O-SELECT-02", "C6O-SELECT-03"),
    "core_busy": ("C6O-BUSY-01", "C6O-BUSY-02"),
    "pending_dirty_merge": ("C6O-DIRTY-01", "C6O-DIRTY-02"),
    "core_schedule_order": ("C6O-DIRTY-03", "C6O-BUSY-03"),
    "queue_pump_order": ("C6O-QUEUE-01",),
    "gameplay_queue_pass": ("C6O-QUEUE-02",),
}


def require(ok, message):
    if not ok:
        raise ValueError("C6o: " + message)


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"))


def evaluate(operation, data):
    if operation == "selection_capability":
        require(data["capability"] in ("work", "found"), "known capability")
        capability = "can_" + data["capability"]
        return {"returns": [any(0 <= entry["owner"] < 64 and entry["resolved"] and
                                entry[capability] for entry in data["entries"])]}
    if operation == "core_busy":
        if data["lua_arguments"]:
            return {"returns": []}
        if not (data["on_ui_thread"] and data["provider_present"] and data["async_enabled"]):
            return {"returns": [False]}
        busy = (data["shared_counter"] > 0 if data["shared_counter_mode"] else
                data["worker_present"] and data["worker_counter"] > 0)
        return {"returns": [busy]}
    if operation == "pending_dirty_merge":
        require(data["on_ui_thread"] is True, "merge examples require the designated UI thread")
        live, pending = set(data["live_bits"]), set(data["pending_bits"])
        require(all(0 <= bit < data["allocated_bits"] for bit in live | pending),
                "allocated dirty bits")
        calls, events = [], []
        if not data["suppress_merge"]:
            for bit in sorted(pending):
                calls.append([bit, True])
                live.add(bit)
                if bit == 12:
                    events.append("SerialEventScoreDirty")
            pending.clear()
        return {"live_bits": sorted(live), "pending_bits": sorted(pending),
                "merge_calls": calls, "posted_events": events}
    if operation == "core_schedule_order":
        counter = data["counter"]
        require(type(counter) is int and -(1 << 31) <= counter < 1 << 31,
                "signed 32-bit selected counter")
        merge = "merge_suppressed" if data["suppress_merge"] else "merge_pending"
        if data["asynchronous"]:
            require(data["counter_stable_during_admission"] is True,
                    "concurrent counter interleavings are outside these examples")
            if counter > 0:
                return {"steps": ["refuse_active_update"], "counter_after_admission": counter}
            return {"steps": [merge, "compare_exchange_counter_0_to_1", "dispatch_or_wake_update"],
                    "counter_after_admission": 1 if counter == 0 else counter}
        return {"steps": ["skip_update"] if data["skip_update"] else ["update", merge]}
    if operation == "queue_pump_order":
        require(data["locks_available"] is True and data["eligible"] is True,
                "pump examples require locks and already eligible batches")
        queues = ["gameplay", "intermediate", "serial"]
        return {"delivery": [event for queue in queues for event in data[queue]],
                "queue_calls": queues}
    if operation == "gameplay_queue_pass":
        batch = list(data["eligible_batch"])
        if not data["lock_available"]:
            return {"delivered": [], "new_pending": [], "unchanged_input_batch": batch}
        return {"delivered": batch,
                "new_pending": [event for source in batch
                                for event in data["callback_posts"].get(source, [])]}
    raise ValueError("C6o: unknown operation " + str(operation))


def check(contract, vectors):
    require(contract["schema"] == 1 and contract["task"] == "C6o", "contract identity")
    require(hashlib.sha256(canonical(contract).encode("utf-8")).hexdigest() == CONTRACT_HASH,
            "fixed contract identities, evidence classes and limits")
    rules = {row["id"]: row for row in contract["rules"]}
    require(len(rules) == len(contract["rules"]) == 16, "sixteen distinct contract rows")
    require(vectors["schema"] == 1 and vectors["suite"] == "c6o" and
            vectors["evidence_scope"] == SCOPE, "supplied-input scope")
    rows = vectors["vectors"]
    require([row["id"] for row in rows] == [f"C6O-V{i:02}" for i in range(1, 42)],
            "41 fixed vector IDs")
    require({row["operation"] for row in rows} == set(OP_RULES), "six example operations")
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

    contract, _ = read("c6o-ui-scheduling.json")
    vectors, digest = read("contract-vectors/c6o-ui-scheduling.json")
    require(digest == VECTOR_HASH, "fixed UTF-8 vector corpus with CRLF normalized to LF")
    check(contract, vectors)
    if self_test:
        mutations = [
            lambda c, v: c.update(original_exe_sha256="0" * 64),
            lambda c, v: c["rules"][-1].update(status="BINARY"),
            lambda c, v: c["rules"][7].update(limits=""),
            lambda c, v: c["rules"][6].update(statement="Always set counter to 1 before dispatch."),
            lambda c, v: v.update(evidence_scope="Original runtime acceptance"),
            lambda c, v: v["vectors"].pop(),
            lambda c, v: v["vectors"][6].update(expected={"returns": [True]}),
            lambda c, v: v["vectors"][23].update(expected={"returns": [False]}),
            lambda c, v: v["vectors"][27]["expected"].update(posted_events=[]),
            lambda c, v: v["vectors"][28]["expected"].update(pending_bits=[]),
            lambda c, v: v["vectors"][29]["expected"]["merge_calls"].reverse(),
            lambda c, v: v["vectors"][38]["expected"].update(steps=["skip_update", "merge_pending"]),
            lambda c, v: v["vectors"][40]["expected"].update(counter_after_admission=1),
            lambda c, v: v["vectors"][37]["expected"].update(delivered=["A", "B", "C"]),
            lambda c, v: v["vectors"][34]["input"].update(eligible=False),
            lambda c, v: v["vectors"][40]["input"].update(counter_stable_during_admission=False),
        ]
        for mutate in mutations:
            bad_contract, bad_vectors = copy.deepcopy(contract), copy.deepcopy(vectors)
            mutate(bad_contract, bad_vectors)
            try:
                check(bad_contract, bad_vectors)
            except ValueError:
                continue
            raise ValueError("C6o: corruption accepted")
        print(f"PASS: C6o rejects {len(mutations)} contract/vector corruptions.")
    print("PASS: C6o 16 contract rows, 41 supplied-input vectors. "
          "Native execution, AI-phase coverage, concurrent admission and full UI-frame timing NOT RUN.")
