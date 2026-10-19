"""Check supplied-state H6 examples; no terrain generation or native execution."""
import copy
import hashlib
import json

VECTOR_HASH = "c38edac5ffe8ac4430e2ffdf403ec2788c1f8c94a0b99eb0cda59463e8ff9a2a"
# Canonical JSON pins source identities, rule classes and unresolved boundaries.
CONTRACT_HASH = "bd42e200e0f544f4e6f7e89e448ae1a533e0efc3367be8e557896e6caf22a259"
OPERATIONS = {
    "priorities": 1, "anchor": 2, "shuffle": 3, "bounded_draw": 3,
    "active_cell": 4, "cell_compatible": 5, "candidate": 6, "mask_class": 7,
    "orientation": 8, "shuffle_draw_count": 9,
}


def require(ok, message):
    if not ok:
        raise ValueError("C6m: " + message)


def bounded_draw(bound, draws, cursor):
    require(1 <= bound <= 0xffffffff, "positive uint32 bound")
    value, covered = 0, 0
    while True:
        require(cursor < len(draws), "supplied draws exhausted")
        value = ((value << 15) | (draws[cursor] & 32767)) & 0xffffffff
        covered = ((covered << 15) | 32767) & 0xffffffff
        cursor += 1
        if covered >= bound or covered == 0xffffffff:
            return value % bound, cursor


def compatible(pattern_mask, map_mask, pattern_tag, map_tag, claim, occupied):
    if claim and occupied:
        return False
    if not pattern_mask or not map_mask:
        return True
    return bool(pattern_mask & map_mask) and (
        not pattern_tag or not map_tag or pattern_tag == map_tag)


def evaluate(operation, data):
    if operation == "priorities":
        return list(range(data["maximum"], -1, -1))
    if operation == "anchor":
        width, height = data["dimensions"]
        x, y = data["xy"]
        require(-2 <= x < width+2 and -2 <= y < height+2, "expanded anchor bounds")
        q = x-y//2
        return {"count": (width+4)*(height+4), "ordinal": (x+2)*(height+4)+y+2,
                "cube": [q, y, -q-y]}
    if operation == "bounded_draw":
        value, used = bounded_draw(data["bound"], data["draws"], 0)
        return {"value": value, "consumed": used}
    if operation == "shuffle":
        values, used = list(data["values"]), 0
        for last in range(1, len(values)):
            chosen, used = bounded_draw(last+1, data["draws"], used)
            values[last], values[chosen] = values[chosen], values[last]
        return {"values": values, "consumed": used}
    if operation == "active_cell":
        return data["mask"] != 0xffffffff or data["claim"] != 0
    if operation == "cell_compatible":
        return compatible(*(data[k] for k in
                            ("pattern_mask", "map_mask", "pattern_tag", "map_tag", "claim", "occupied")))
    if operation == "candidate":
        width, height = data["dimensions"]
        claims = []
        for x, y, pattern, terrain, pattern_tag, map_tag, claim, occupied in data["cells"]:
            if 0 <= x < width and 0 <= y < height:
                if not compatible(pattern, terrain, pattern_tag, map_tag, claim, occupied):
                    return {"accepted": False, "claimed": []}
                if claim:
                    claims.append([x, y])
        return {"accepted": bool(claims), "claimed": claims}
    if operation == "mask_class":
        if data["mask"] & 0xf3ef9fff:
            return 0
        return 1 if data["mask"] & 0x0c102000 else 2
    if operation == "orientation":
        q, r, s = data["cube"]
        require(q+r+s == 0 and 0 <= data["slot"] < 4, "cube plane/orientation slot")
        return ([q, r, s], [-s-2, -r+3, -q-1], [s+4, r, q-4],
                [-q+2, -r+3, -s-5])[data["slot"]]
    if operation == "shuffle_draw_count":
        n, p, r = (data[k] for k in ("anchors", "patterns", "orientations"))
        require(all(0 <= value <= 32767 for value in (n, p, r)), "single-draw lengths")
        return data["passes"]*(max(0, n-1)+n*(max(0, p-1)+max(0, r-1)))
    raise ValueError("C6m: unknown operation " + str(operation))


def check(contract, vectors):
    digest = hashlib.sha256(json.dumps(contract, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
    require(digest == CONTRACT_HASH, "fixed source identities and contract semantics")
    require(contract["schema"] == "c6m-placement-contract-v1" and
            contract["status"] == "PARTIAL", "bounded contract")
    validation = contract["validation"]
    require(validation["generated_named_heights_passed"] == 0 and
            validation["generated_named_heights_required"] == 7 and
            validation["generated_full_plot_table_passed"] is False and
            validation["original_function_executed"] is False and
            validation["game_engine_client_executed"] is False and
            validation["independent_reload_repeatability_checked"] is False,
            "generation/execution remain unverified")
    rules = [f"C6M-H6-{i:02}" for i in range(1, 10)]
    require([r["id"] for r in contract["rules"]] == rules, "nine contract rules")
    require(vectors["schema"] == "c6m-placement-v1" and vectors["scope"] ==
            "Supplied-input static contract vectors, not original-client capture or generated raster acceptance",
            "supplied-input scope")
    rows = vectors["vectors"]
    require(len(rows) == validation["supplied_input_vectors_passed"] == 59 and
            [r["id"] for r in rows] == [f"C6M-V{i:02}" for i in range(1, 60)],
            "vector inventory")
    require({row["op"] for row in rows} == set(OPERATIONS), "operation coverage")
    for row in rows:
        require(row["rule"] == f'C6M-H6-{OPERATIONS[row["op"]]:02}', "operation/rule association")
        actual = evaluate(row["op"], row["input"])
        require(json.dumps(actual, sort_keys=True) == json.dumps(row["expected"], sort_keys=True),
                "supplied-state result " + row["id"])
    require(contract["owner_logical_grid"] == [166, 118] and contract["owner_h6_grid"] == [170, 122] and
            contract["owner_logical_to_h6_offset"] == [2, 2], "padded H6 input grid")
    owner = {"anchors": 21924, "patterns": 299, "orientations": 4, "passes": 5}
    require(contract["orientation_count"] == 4 and contract["owner_explicit_shuffle_rand_calls"] ==
            evaluate("shuffle_draw_count", owner) == 33105235, "owner explicit draw budget")


def validate(spec, self_test=False):
    def read(name):
        path = spec / name
        require(path.stat().st_size <= 1 << 20, name + " size")
        blob = path.read_bytes().replace(b"\r\n", b"\n")
        return json.loads(blob), hashlib.sha256(blob).hexdigest()
    contract, _ = read("c6m-placement.json")
    vectors, digest = read("contract-vectors/c6m-placement.json")
    require(contract["validation"]["text_hash_format"] == "UTF-8 with CRLF normalized to LF" and
            contract["validation"]["vector_sha256"] == digest == VECTOR_HASH,
            "fixed supplied vector corpus")
    check(contract, vectors)
    if self_test:
        mutations = [
            lambda c, v: c["inputs"].update(original_exe_sha256="0"*64),
            lambda c, v: c["rules"][0].update(classification="MEASURED"),
            lambda c, v: c["unknown"].clear(),
            lambda c, v: c["validation"].update(generated_named_heights_passed=7),
            lambda c, v: c["validation"].update(game_engine_client_executed=True),
            lambda c, v: c.update(owner_explicit_shuffle_rand_calls=0),
            lambda c, v: v["vectors"].pop(),
            lambda c, v: v["vectors"][0].update(expected=[0]),
            lambda c, v: v["vectors"][6].update(expected={"values": [0, 1, 2, 3], "consumed": 0}),
            lambda c, v: v["vectors"][42].update(expected=[1, 2, 3]),
        ]
        for mutate in mutations:
            bad_contract, bad_vectors = copy.deepcopy(contract), copy.deepcopy(vectors)
            mutate(bad_contract, bad_vectors)
            try:
                check(bad_contract, bad_vectors)
            except ValueError:
                continue
            raise ValueError("C6m: corruption accepted")
        print(f"PASS: C6m rejects {len(mutations)} contract/vector corruptions.")
    print("PASS: C6m 9 rules, 59 supplied-input placement vectors. "
          "Seeded H6 replay, seven raw16 heights and full terrain generation NOT RUN.")
