"""Check bounded supplied scalar pairs using the accepted C6p evaluator."""
import copy
import hashlib
import json

import c6p_inputs_check as scalar

VECTOR_HASH = "bc3a2b8f8513bd3eb132b6cc9b96561ae0c316cceed4cad06e2965cfa9f9e0aa"
CONTRACT_HASH = "aa452c82b6dccdf252452ca40c0ccf80076781c46a5f2cfa0996d9c9e8717af4"


def require(ok, message):
    if not ok:
        raise ValueError("C6s: " + message)


def evaluate(data):
    require(isinstance(data, dict) and set(data) == {"scope", "before", "after"}, "pair keys")
    require(data["scope"] == "SUPPLIED_SCALAR_INPUTS", "supplied scalar scope")
    before = scalar.evaluate("map_cell", data["before"])
    after = scalar.evaluate("map_cell", data["after"])
    return {"before": before, "after": after, "same": before == after}


def check(contract, vectors):
    require(hashlib.sha256(scalar.canonical(contract).encode()).hexdigest() == CONTRACT_HASH,
            "fixed source/status/limit contract")
    require(contract["schema"] == "c6s-save-scalar-contract-v1" and contract["status"] == "PARTIAL",
            "bounded contract")
    require(vectors["schema"] == "c6s-save-scalar-v1" and vectors["scope"] ==
            "Supplied scalar pairs only; no save parsing or native generation acceptance", "corpus scope")
    rows = vectors["vectors"]
    require(len(rows) == 25 and [row["id"] for row in rows] == [f"C6S-V{i:02}" for i in range(1, 26)],
            "fixed vector inventory")
    require(sum("expected_error" in row for row in rows) == 9, "rejection coverage")
    for row in rows:
        require(row["basis"] == "SUPPLIED_INPUT", "vector evidence class")
        require(("expected" in row) != ("expected_error" in row), "one expected outcome")
        try:
            actual = evaluate(row["input"])
        except ValueError as error:
            require("expected_error" in row and str(error) == row["expected_error"],
                    "pair rejection " + row["id"])
        else:
            require("expected" in row and scalar.canonical(actual) == scalar.canonical(row["expected"]),
                    "literal pair result " + row["id"])


def validate(spec, self_test=False):
    # Qualify the shared helper against its own pinned contract and literal corpus.
    scalar.validate(spec)

    def read(name):
        path = spec / name
        require(path.stat().st_size <= 1 << 20, name + " size")
        blob = path.read_bytes()
        return json.loads(blob), scalar.text_hash(blob)

    contract, _ = read("c6s-save-scalar.json")
    vectors, digest = read("contract-vectors/c6s-save-scalar.json")
    require(contract["validation"]["vector_sha256"] == digest == VECTOR_HASH,
            "fixed normalized-LF vector corpus")
    check(contract, vectors)
    if self_test:
        mutations = [
            lambda c, v: c["sources"].update(save_sha256="0" * 64),
            lambda c, v: c["sources"].update(writer_dll_identity_proven=True),
            lambda c, v: c["comparison"].update(captured_phase="H6 entry"),
            lambda c, v: c["comparison"]["field_mismatches"].update(feature_id=0),
            lambda c, v: c["comparison"].update(natural_wonder_basis="Independently serialized flag"),
            lambda c, v: c["derived_scalar"].update(mismatches=1),
            lambda c, v: c["validation"].update(indirect_pre_h6_mutations_excluded=True),
            lambda c, v: c["validation"].update(generated_named_heights_passed=7),
            lambda c, v: c["limits"].clear(),
            lambda c, v: v.update(scope="Native generation accepted"),
            lambda c, v: v["vectors"].pop(),
            lambda c, v: v["vectors"][0].update(basis="NATIVE_CAPTURE"),
            lambda c, v: v["vectors"][0]["expected"]["before"].update(mask=32),
            lambda c, v: v["vectors"][7]["expected"]["before"].update(tag=0),
            lambda c, v: v["vectors"][9]["expected"].update(same=False),
            lambda c, v: v["vectors"][0]["expected"].update(same=1),
            lambda c, v: v["vectors"][16].update(expected_error="C6s: pair keys"),
        ]
        for mutate in mutations:
            bad_contract, bad_vectors = copy.deepcopy(contract), copy.deepcopy(vectors)
            mutate(bad_contract, bad_vectors)
            try:
                check(bad_contract, bad_vectors)
            except ValueError:
                continue
            raise ValueError("C6s: corruption accepted")
        blob = (spec / "contract-vectors/c6s-save-scalar.json").read_bytes().replace(b"\r\n", b"\n")
        require(scalar.text_hash(blob.replace(b"\n", b"\r\n")) == VECTOR_HASH, "CRLF normalization")
        require(scalar.text_hash(blob + b" ") != VECTOR_HASH, "non-newline corpus mutation")
        print(f"PASS: C6s rejects {len(mutations)} contract/vector corruptions; LF/CRLF hashes agree.")
    print("PASS: C6s 16 literal scalar pairs and 9 malformed/scope rejections. "
          "Private T128/T129 comparison is pinned evidence, not rerun here; generated raw16 remains 0/7.")


if __name__ == "__main__":
    import argparse
    from pathlib import Path

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--self-test", action="store_true")
    args = parser.parse_args()
    validate(Path(__file__).resolve().parents[1] / "spec", args.self_test)
