"""Check supplied coast topology primitives and explicit jitter call counts."""
import copy
import hashlib
import json

CONTRACT_HASH = "2aa9503238a58bb17070ab95374427e5420afb218f5ab2e66b55e3dc415ed0bd"
VECTOR_HASH = "a657a2068fee7917bdf5bb8789a787d453944d4801543fa6a83db679c666cebd"
SCOPE = "SUPPLIED_COAST_PRIMITIVES"
PRIMARY = {0, 1, 2, 6, 7, 8, 12, 13, 14, 18, 19, 20}
SECONDARY = {3, 4, 5, 9, 10, 11, 15, 16, 17, 21, 22, 23}


def require(ok, message):
    if not ok:
        raise ValueError("C6u: " + message)


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=True)


def text_hash(blob):
    return hashlib.sha256(blob.replace(b"\r\n", b"\n")).hexdigest()


def integer(value, lower, upper, name):
    require(type(value) is int and lower <= value <= upper, name)


def keys(data, expected, name):
    require(type(data) is dict and set(data) == set(expected), name)


def directions(values, allowed, name):
    require(type(values) is list and len(values) <= 3, name)
    require(all(type(v) is int and v in allowed for v in values), name)
    bases = [v % 6 for v in values]
    require(all(a < b for a, b in zip(bases, bases[1:])), name + " order")


def select_adjacent(data):
    keys(data, ("direction", "side", "secondary", "a", "b", "ab"), "selection keys")
    require(type(data["direction"]) is int and data["direction"] in PRIMARY, "primary direction")
    integer(data["side"], 0, 1, "side")
    directions(data["secondary"], SECONDARY, "secondary directions")
    for name in ("a", "b", "ab"):
        directions(data[name], PRIMARY, name + " directions")
    a, b = ((4, 5), (5, 3), (3, 4))[data["direction"] % 3]
    if data["direction"] >= 12:
        a, b = a + 12, b + 12
    first, target, fallback = (a, "a", b) if data["side"] == 0 else (b, "b", a)

    def match(values, wanted, opposite=False):
        base = ((wanted % 6) + (3 if opposite else 0)) % 6
        return next((i for i, d in enumerate(values)
                     if (d >= 12) == (wanted >= 12) and d % 6 == base), None)

    if match(data["secondary"], first) is not None:
        slot = match(data[target], first, True)
        if slot is not None:
            return {"target": target, "slot": slot}
    slot = match(data["ab"], fallback, True)
    return None if slot is None else {"target": "ab", "slot": slot}


def scan(data):
    keys(data, ("nodes",), "scan keys")
    nodes = data["nodes"]
    require(type(nodes) is list and len(nodes) <= 255 * 255 * 3, "nodes")
    seen = set()
    for node in nodes:
        keys(node, ("at", "next", "previous"), "node keys")
        at = node["at"]
        require(type(at) is list and len(at) == 3, "node coordinates")
        for value in at[:2]:
            integer(value, 0, 254, "node coordinate")
        integer(at[2], 0, 2, "node slot")
        require(tuple(at) not in seen, "duplicate node")
        seen.add(tuple(at))
        for name in ("next", "previous"):
            if node[name] is not None:
                integer(node[name], 0, len(nodes) - 1, "link ordinal")
    for i, node in enumerate(nodes):
        for name, reverse in (("next", "previous"), ("previous", "next")):
            target = node[name]
            require(target is None or nodes[target][reverse] == i, "reciprocal links")
    require(all((node["next"] is None) == (node["previous"] is None) for node in nodes),
            "closed-cycle scope")
    order = sorted(range(len(nodes)), key=lambda i: (nodes[i]["at"][1], nodes[i]["at"][0], nodes[i]["at"][2]))
    visited, lines, discarded = set(), [], []
    # Terminal-link behavior is unqualified; the admitted graph consists of cycles.
    for start in order:
        if nodes[start]["next"] is None or start in visited:
            continue
        current, points = start, 2
        while current not in visited:
            target = nodes[current]["next"]
            points += 2
            visited.add(current)
            current = target
        line = {"start": start, "end": current, "phase": "remaining",
                "points": points, "closed": current == start}
        (lines if points >= 4 else discarded).append(line)
    return {"lines": lines, "discarded": discarded, "visited": [i for i in order if i in visited]}


def jitter(data):
    keys(data, ("points",), "jitter keys")
    integer(data["points"], 4, 2 * (255 * 255 * 3 + 1), "point count")
    count, depth = data["points"], 0
    while count >= 6 and depth < 4:
        count = (count + 1) // 2 + 1
        depth += 1
    reduced = count
    sizes = []
    for _ in range(depth):
        count = 2 * count - 2
        sizes.append(count)
    return {"depth": depth, "reduced": reduced, "padded": count,
            "upsampled": sizes, "leading": depth, "interior": sum(v - 2 for v in sizes),
            "discarded_final": depth, "calls": sum(sizes)}


def evaluate(operation, data):
    keys(data, ("scope", "arguments"), "input keys")
    require(data["scope"] == SCOPE, "supplied scope")
    args = data["arguments"]
    if operation == "classify":
        keys(args, ("mask",), "classify keys")
        integer(args["mask"], 0, 0xffffffff, "mask")
        mask = args["mask"]
        return 0 if mask & 0xf3ef9fff else 1 if mask & 0x0c102000 else 2
    if operation == "directed_edge":
        keys(args, ("source", "target", "direction"), "edge keys")
        integer(args["source"], 0, 2, "source type")
        integer(args["target"], 0, 2, "target type")
        integer(args["direction"], 0, 5, "direction")
        offset = {(0, 1): 0, (1, 0): 6, (1, 2): 12, (2, 1): 18}.get((args["source"], args["target"]))
        return None if offset is None else args["direction"] + offset
    if operation == "select_adjacent":
        return select_adjacent(args)
    if operation == "scan":
        return scan(args)
    if operation == "jitter":
        return jitter(args)
    raise ValueError("C6u: operation")


def check(contract, corpus):
    require(hashlib.sha256(canonical(contract).encode()).hexdigest() == CONTRACT_HASH,
            "fixed source/status/limit contract")
    require(corpus["schema"] == "c6u-coast-topology-v1" and corpus["scope"] == SCOPE, "corpus scope")
    rows = corpus["vectors"]
    require(len(rows) == contract["validation"]["vectors"] and
            [r["id"] for r in rows] == [f"C6U-V{i:02}" for i in range(1, len(rows) + 1)], "vector inventory")
    for row in rows:
        require(row["basis"] == "SUPPLIED_LITERAL", "vector basis")
        require(("expected" in row) != ("expected_error" in row), "one expected outcome")
        try:
            actual = evaluate(row["operation"], row["input"])
        except ValueError as error:
            require("expected_error" in row and str(error) == row["expected_error"], "rejection " + row["id"])
        else:
            require("expected" in row and canonical(actual) == canonical(row["expected"]), "result " + row["id"])


def validate(spec, self_test=False):
    def read(name):
        path = spec / name
        require(path.stat().st_size <= 1 << 20, name + " size")
        raw = path.read_bytes()
        return json.loads(raw), text_hash(raw)

    contract, _ = read("c6u-coast-topology.json")
    corpus, digest = read("contract-vectors/c6u-coast-topology.json")
    require(contract["validation"]["vector_sha256"] == digest == VECTOR_HASH, "fixed LF-normalized corpus")
    check(contract, corpus)
    if self_test:
        mutations = [
            lambda c, v: c.update(status="COMPLETE_GENERATION"),
            lambda c, v: c["sources"].update(original_exe_sha256="0" * 64),
            lambda c, v: c["classification"].update(land_mask=0),
            lambda c, v: c["composition"].update(scheduled_completion="PROVEN"),
            lambda c, v: c["composition"].update(sentinel="ZERO"),
            lambda c, v: c["validation"].update(generated_named_heights_passed=7),
            lambda c, v: c["limits"].clear(),
            lambda c, v: v.update(scope="NATIVE"),
            lambda c, v: v["vectors"].pop(),
            lambda c, v: v["vectors"][0].update(basis="CAPTURED"),
            lambda c, v: v["vectors"][0].update(expected=0),
            lambda c, v: v["vectors"][0].update(expected=False),
            lambda c, v: v["vectors"][0]["input"].update(scope="NATIVE"),
            lambda c, v: v["vectors"][-1].update(expected_error="wrong"),
        ]
        for mutate in mutations:
            bad_contract, bad_corpus = copy.deepcopy(contract), copy.deepcopy(corpus)
            mutate(bad_contract, bad_corpus)
            try:
                check(bad_contract, bad_corpus)
            except ValueError:
                continue
            raise ValueError("C6u: corruption accepted")
        raw = (spec / "contract-vectors/c6u-coast-topology.json").read_bytes().replace(b"\r\n", b"\n")
        require(text_hash(raw.replace(b"\n", b"\r\n")) == VECTOR_HASH, "CRLF normalization")
        require(text_hash(raw + b" ") != VECTOR_HASH, "non-newline mutation")
        print(f"PASS: C6u {len(mutations)} contract/vector corruption checks; LF/CRLF hash normalization.")
    print(f"PASS: C6u {len(corpus['vectors'])} supplied literal/rejection vectors; generated raw16 remains 0/7.")


if __name__ == "__main__":
    import argparse
    from pathlib import Path

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--self-test", action="store_true")
    args = parser.parse_args()
    validate(Path(__file__).resolve().parents[1] / "spec", args.self_test)
