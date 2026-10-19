"""Check public supplied-input examples; never read dumps or execute game code."""
import copy
import hashlib
import json

VECTOR_HASH = "24cc93f89285c6bc5a6adf6e60a5c5873dba6882d2d6af8d1ef45839061907a5"
CONTRACT_HASH = "22b8abff8c0f75cc2cfd9fb3ac40d71206e9e81754e23f68c2e5941a1a80c8f0"
OPERATIONS = {"map_cell", "owner_grid_position", "initial_padded_cell"}
WONDER_MASKS = dict(
    GEYSER=32768, CRATER=65536, GIBRALTAR=67108864, FUJI=262144,
    MESA=524288, REEF=1048576, VOLCANO=2097152, POTOSI=131072,
    ULURU=4194304, MT_SINAI=8388608, MT_KAILASH=16777216, SRI_PADA=33554432,
    KILIMANJARO=2048, LAKE_VICTORIA=4096, SOLOMONS_MINES=4,
)
WONDER_MASKS = {"FEATURE_" + name: mask for name, mask in WONDER_MASKS.items()}


def require(ok, message):
    if not ok:
        raise ValueError("C6p: " + message)


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"))


def text_hash(blob):
    return hashlib.sha256(blob.replace(b"\r\n", b"\n")).hexdigest()


def evaluate(operation, data):
    if operation == "initial_padded_cell":
        require(data == {}, "initial cell takes no arguments")
        return {"mask": 8192, "tag": 255, "occupied": False}
    if operation == "owner_grid_position":
        require(isinstance(data, list) and len(data) == 2 and
                all(type(value) is int for value in data), "integer coordinate pair")
        x, y = data
        require(0 <= x < 166 and 0 <= y < 118, "logical coordinate bounds")
        return [x + 2, y + 2]
    require(operation == "map_cell", "known operation")
    require(isinstance(data, dict) and set(data) == {
        "plot_present", "terrain", "hills", "mountain", "continent", "feature"}, "cell keys")
    for name in ("plot_present", "hills", "mountain"):
        require(type(data[name]) is bool, name + " boolean")
    terrain, tag, feature = (data[name] for name in ("terrain", "continent", "feature"))
    require(type(terrain) is int and -(1 << 31) <= terrain < 1 << 31, "terrain integer")
    require(type(tag) is int and 0 <= tag <= 255, "continent byte")
    if feature is not None:
        require(isinstance(feature, dict) and set(feature) == {"type", "natural_wonder"}, "feature keys")
        require(isinstance(feature["type"], str), "feature type string")
        require("\0" not in feature["type"], "feature type without NUL")
        require(type(feature["natural_wonder"]) is bool, "natural_wonder boolean")
    if not data["plot_present"]:
        return {"mask": 16384, "tag": 0, "occupied": False}
    if terrain in (5, 6):
        mask, tag = (8192 if terrain == 5 else 16384), 0
    elif data["mountain"]:
        mask = 1024
    else:
        mask = {0: 1, 2: 4, 3: 8, 4: 16}.get(terrain, 2)
        if data["hills"]:
            mask *= 32
    if feature is not None and feature["natural_wonder"]:
        tag = data["continent"]
        if feature["type"] not in ("FEATURE_FOUNTAIN_YOUTH", "FEATURE_EL_DORADO"):
            mask = WONDER_MASKS.get(feature["type"], 262144)
    return {"mask": mask, "tag": tag, "occupied": False}


def check(contract, vectors):
    require(hashlib.sha256(canonical(contract).encode()).hexdigest() == CONTRACT_HASH,
            "fixed source/status/limit contract")
    require(contract["schema"] == "c6p-h6-inputs-contract-v1" and contract["status"] == "PARTIAL",
            "bounded contract")
    require(vectors["schema"] == "c6p-h6-inputs-v1" and vectors["scope"] ==
            "Supplied-input scalar writer and captured owner coordinate relation; no native or generation acceptance",
            "supplied-input scope")
    rows = vectors["vectors"]
    require(len(rows) == 62 and [r["id"] for r in rows] == [f"C6P-V{i:02}" for i in range(1, 63)],
            "fixed vector inventory")
    require({r["op"] for r in rows} == OPERATIONS, "operation coverage")
    require(sum("expected_error" in r for r in rows) == 13, "malformed-input coverage")
    for row in rows:
        require(row["basis"] == "SUPPLIED_INPUT", "vector evidence class")
        require(("expected" in row) != ("expected_error" in row), "one expected outcome")
        try:
            actual = evaluate(row["op"], row["input"])
        except ValueError as error:
            require("expected_error" in row and str(error) == "C6p: " + row["expected_error"],
                    "input rejection " + row["id"])
        else:
            require("expected" in row and canonical(actual) == canonical(row["expected"]),
                    "scalar result " + row["id"])


def validate(spec, self_test=False):
    def read(name):
        path = spec / name
        require(path.stat().st_size <= 1 << 20, name + " size")
        blob = path.read_bytes()
        return json.loads(blob), text_hash(blob)

    contract, _ = read("c6p-h6-inputs.json")
    vectors, digest = read("contract-vectors/c6p-h6-inputs.json")
    require(contract["validation"]["vector_sha256"] == digest == VECTOR_HASH,
            "fixed normalized-LF vector corpus")
    check(contract, vectors)
    if self_test:
        mutations = [
            lambda c, v: c["sources"].update(core_dll_sha256="0" * 64),
            lambda c, v: c["captured"].update(phase="H6 generation entry"),
            lambda c, v: c["validation"].update(exact_h6_entry_inputs_proven=True),
            lambda c, v: c["validation"].update(indirect_pre_h6_mutations_excluded=True),
            lambda c, v: c["validation"].update(generated_named_heights_passed=7),
            lambda c, v: c["limits"].clear(),
            lambda c, v: v.update(scope="Native generation accepted"),
            lambda c, v: v["vectors"].pop(),
            lambda c, v: v["vectors"][0].update(basis="NATIVE_CAPTURE"),
            lambda c, v: v["vectors"][11]["expected"].update(mask=1024),
            lambda c, v: v["vectors"][21]["expected"].update(tag=0),
            lambda c, v: v["vectors"][43].update(expected=[0, 0]),
            lambda c, v: v["vectors"][48]["expected"].update(occupied=0),
            lambda c, v: v["vectors"][49].update(expected_error="other rejection"),
        ]
        for mutate in mutations:
            bad_contract, bad_vectors = copy.deepcopy(contract), copy.deepcopy(vectors)
            mutate(bad_contract, bad_vectors)
            try:
                check(bad_contract, bad_vectors)
            except ValueError:
                continue
            raise ValueError("C6p: corruption accepted")
        blob = (spec / "contract-vectors/c6p-h6-inputs.json").read_bytes().replace(b"\r\n", b"\n")
        require(text_hash(blob.replace(b"\n", b"\r\n")) == VECTOR_HASH, "CRLF normalization")
        require(text_hash(blob + b" ") != VECTOR_HASH, "non-newline corpus mutation")
        print(f"PASS: C6p rejects {len(mutations)} contract/vector corruptions; LF/CRLF hashes agree.")
    print("PASS: C6p 49 supplied-input cases and 13 malformed-input rejections. "
          "Captured T129 idle inputs are not H6 entry acceptance; generated raw16 remains 0/7.")


if __name__ == "__main__":
    import argparse
    from pathlib import Path

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--self-test", action="store_true")
    args = parser.parse_args()
    validate(Path(__file__).resolve().parents[1] / "spec", args.self_test)
