"""Check supplied root clock inputs and conditional argument forwarding, without native execution."""
import copy
import hashlib
import json
import re
import struct
from pathlib import Path

CONTRACT_HASH = "5cb4e44d9a01f99e47f195959c221f59351838d95e726a815f0f4cca567a7f78"
VECTOR_HASH = "1894195750a28e6a8aa4e1e1f0ec2218a0c29e4a42d931e527bc718be879b8e1"
SCOPE = (
    "Supplied observations at the named read or call boundaries, with valid object lifetimes, "
    "normal ABI behavior and normally completing reached calls. Initialization, integer arithmetic "
    "and finite stored-binary32 forwarding are separate examples, not one simulated frame. "
    "Callback effects between observations are not inferred. Receiver identity and both function "
    "gate results are explicit inputs. Unreached gate inputs are inert. Normally completed "
    "root-pair and selected embedded-call reachability must agree. No x87 numeric oracle, "
    "actual callback delivery, cadence, accumulator or whole-frame contract is supplied."
)
FAMILIES = {
    "initialization": ["C6T-INIT-01"],
    "integer": ["C6T-INTEGER-02", "C6T-FLOAT-03"],
    "forwarding": ["C6T-FORWARD-04"],
}


def require(ok, message):
    if not ok:
        raise ValueError("C6t: " + message)


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False)


def fields(data, names):
    require(type(data) is dict and set(data) == set(names.split()), "exact input fields")


def booleans(data, names):
    require(all(type(data[key]) is bool for key in names.split()), "explicit boolean observations")


def normal_path(data):
    require(data["normal_completion"] is True and data["valid_lifetimes"] is True,
            "normally completing calls, normal ABI and valid lifetimes required")


def evaluate(data):
    require(type(data) is dict and type(data.get("kind")) is str and data["kind"] in FAMILIES,
            "known input family")
    kind = data["kind"]
    if kind == "initialization":
        fields(data, "kind guard_set_after_prelude current_at_admission pending_at_admission "
               "normal_completion valid_lifetimes")
        normal_path(data)
        booleans(data, "guard_set_after_prelude current_at_admission pending_at_admission")
        actions = ["prelude", "initialization_guard_read"]
        if not data["guard_set_after_prelude"]:
            actions += ["set_initialization_guard", "initial_clock_read", "store_initial_previous"]
        actions += ["steam_callbacks", "state_admission_read"]
        if not data["current_at_admission"]:
            if not data["pending_at_admission"]:
                return {"actions": actions + ["return_zero_before_delta"], "later_sample_reached": False}
            actions += ["promote_pending", "clear_pending", "promoted_state_begin"]
        return {"actions": actions + ["current_clock_read", "previous_read"],
                "later_sample_reached": True}
    if kind == "integer":
        fields(data, "kind previous current")
        require(all(type(data[key]) is int and 0 <= data[key] < 1 << 32
                    for key in ("previous", "current")), "uint32 readings, excluding bool")
        baseline = data["previous"] if data["current"] >= data["previous"] else 0
        delta = data["current"] - baseline
        correction = delta >= 1 << 31
        stages = ["signed_integer_load"]
        if correction:
            stages.append("add_unsigned_correction")
        stages += ["multiply_scale", "store_binary32"]
        return {"baseline": baseline, "delta_u32": delta,
                "previous_after_local_store": data["current"],
                "signed_load_operand": delta - (1 << 32) if correction else delta,
                "correction_required": correction, "conversion_stages": stages,
                "generated_binary32": "UNKNOWN"}
    fields(data, "kind stored_binary32_bits root_pair_reached embedded_call_reached receiver_identity "
           "context_update_enabled outer_function_valid numeric_function_valid normal_completion valid_lifetimes")
    normal_path(data)
    booleans(data, "root_pair_reached embedded_call_reached context_update_enabled "
             "outer_function_valid numeric_function_valid")
    require(data["receiver_identity"] in ("context_step", "opaque"), "call-time receiver qualification")
    require(data["embedded_call_reached"] == data["root_pair_reached"],
            "normal completion requires matching root-pair and embedded-call reachability")
    bits = data["stored_binary32_bits"]
    require(type(bits) is str and re.fullmatch(r"[0-9a-f]{8}", bits) is not None,
            "eight lowercase hex digits for supplied binary32")
    require(int(bits, 16) & 0x7f800000 != 0x7f800000, "finite supplied binary32 only")
    arguments, push = [], None
    if data["root_pair_reached"]:
        arguments += [["state_tick", bits], ["post_state_helper", bits]]
    if data["embedded_call_reached"]:
        arguments.append(["embedded_virtual_step", bits])
        if (data["receiver_identity"] == "context_step" and data["context_update_enabled"]
                and data["outer_function_valid"]):
            arguments.append(["numeric_helper", bits])
            if data["numeric_function_valid"]:
                # Exact widening of supplied finite binary32, not generation by the x87 source path.
                push = struct.pack(">d", struct.unpack(">f", bytes.fromhex(bits))[0]).hex()
    return {"forwarded_arguments": arguments, "numeric_push_binary64_bits": push}


def check(contract, corpus):
    require(hashlib.sha256(canonical(contract).encode("utf-8")).hexdigest() == CONTRACT_HASH,
            "fixed contract, sources, constants, classes and limitations")
    require(type(corpus) is dict and set(corpus) == {"schema", "suite", "evidence_scope", "vectors"},
            "corpus fields")
    require(type(corpus["schema"]) is int and corpus["schema"] == 1 and corpus["suite"] == "c6t"
            and corpus["evidence_scope"] == SCOPE == contract["input_scope"], "supplied input scope")
    rows = corpus["vectors"]
    require(type(rows) is list and all(type(row) is dict for row in rows), "vector list")
    require([row.get("id") for row in rows] == [f"C6T-V{i:02}" for i in range(1, 17)], "16 fixed vector IDs")
    covered = set()
    for row in rows:
        require(set(row) == {"id", "rules", "input", "expected"}, "vector fields")
        expected = evaluate(row["input"])
        require(row["rules"] == FAMILIES[row["input"]["kind"]], "family rule qualification")
        covered.update(row["rules"])
        require(canonical(expected) == canonical(row["expected"]), "literal result " + row["id"])
    require(covered == {row["id"] for row in contract["rules"] if row["status"] == "BINARY"},
            "all four binary rules covered")


def read_json(path):
    def unique_object(pairs):
        result = {}
        for key, value in pairs:
            require(key not in result, "duplicate JSON field")
            result[key] = value
        return result

    def invalid_constant(value):
        raise ValueError("C6t: non-finite JSON constant " + value)

    require(path.stat().st_size <= 1 << 20, "bounded public input size")
    blob = path.read_bytes().replace(b"\r\n", b"\n")
    value = json.loads(blob, object_pairs_hook=unique_object, parse_constant=invalid_constant)
    return value, hashlib.sha256(blob).hexdigest()


def validate(spec, self_test=False):
    spec = Path(spec)
    contract, _ = read_json(spec / "c6t-delta-source.json")
    corpus, digest = read_json(spec / "contract-vectors/c6t-delta-source.json")
    require(digest == VECTOR_HASH, "fixed vector corpus, normalized LF")
    check(contract, corpus)
    if self_test:
        mutations = [
            lambda c, v: c.update(original_exe_sha256="0" * 64),
            lambda c, v: c.update(game_engine_client_executed=True),
            lambda c, v: c["constants"].update(scale_binary32_bits="3a831270"),
            lambda c, v: c["rules"][-1].update(status="BINARY"),
            lambda c, v: c["rules"][3].update(limits=""),
            lambda c, v: v.update(evidence_scope="Every frame delivers callbacks"),
            lambda c, v: v["vectors"].pop(),
            lambda c, v: v["vectors"][0]["expected"]["actions"].append("current_clock_read"),
            lambda c, v: v["vectors"][1]["expected"]["actions"].remove("promoted_state_begin"),
            lambda c, v: v["vectors"][2]["input"].update(guard_set_after_prelude=1),
            lambda c, v: v["vectors"][3]["input"].update(kind=[]),
            lambda c, v: v["vectors"][3]["input"].update(previous=True),
            lambda c, v: v["vectors"][3]["input"].update(current=1016.0),
            lambda c, v: v["vectors"][3]["input"].update(current=-1),
            lambda c, v: v["vectors"][3]["input"].update(previous=1 << 32),
            lambda c, v: v["vectors"][3]["input"].update(fpu_precision=24),
            lambda c, v: v["vectors"][6]["expected"].update(delta_u32=32),
            lambda c, v: v["vectors"][7]["expected"].update(signed_load_operand=4294967295),
            lambda c, v: v["vectors"][7]["expected"]["conversion_stages"].remove("add_unsigned_correction"),
            lambda c, v: v["vectors"][9]["expected"].update(correction_required=True),
            lambda c, v: v["vectors"][3]["expected"].update(generated_binary32="3c83126f"),
            lambda c, v: v["vectors"][10]["input"].update(stored_binary32_bits="7f800000"),
            lambda c, v: v["vectors"][10]["input"].update(stored_binary32_bits="7fc00000"),
            lambda c, v: v["vectors"][10]["input"].update(stored_binary32_bits="0.25"),
            lambda c, v: v["vectors"][10]["input"].update(normal_completion=False),
            lambda c, v: v["vectors"][10]["input"].update(valid_lifetimes=False),
            lambda c, v: v["vectors"][10]["input"].update(numeric_function_valid=1),
            lambda c, v: v["vectors"][10]["input"].update(receiver_identity="assumed_context"),
            lambda c, v: v["vectors"][10]["input"].update(embedded_call_reached=False),
            lambda c, v: v["vectors"][12]["expected"].update(numeric_push_binary64_bits="3fd0000000000000"),
            lambda c, v: v["vectors"][13]["expected"]["forwarded_arguments"].append(["numeric_helper", "3e800000"]),
            lambda c, v: v["vectors"][14]["input"].update(embedded_call_reached=True),
            lambda c, v: v["vectors"][15]["expected"].update(numeric_push_binary64_bits="3fd0000000000000"),
        ]
        for mutate in mutations:
            bad_contract, bad_corpus = copy.deepcopy(contract), copy.deepcopy(corpus)
            mutate(bad_contract, bad_corpus)
            try:
                check(bad_contract, bad_corpus)
            except ValueError:
                continue
            raise ValueError("C6t: corruption accepted")
        print(f"PASS: C6t rejects {len(mutations)} contract/vector corruptions.")
    print("PASS: C6t 6 rules, 16 supplied initialization/integer/forwarding examples. "
          "Generated x87 bits, native delivery and cadence NOT ESTABLISHED.")


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--self-test", action="store_true")
    parser.add_argument("--spec", type=Path, default=Path(__file__).resolve().parents[1] / "spec")
    args = parser.parse_args()
    try:
        validate(args.spec, args.self_test)
    except (ValueError, OSError) as error:
        parser.exit(1, str(error) + "\n")
