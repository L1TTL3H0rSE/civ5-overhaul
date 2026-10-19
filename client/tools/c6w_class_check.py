"""Supplied finite H7 class composition; no native/owner-generation execution."""
import argparse
import copy
import hashlib
import json
from pathlib import Path
import re

CONTRACT_HASH = "d3a68c60ed2f5641b56790cd64d9885062ccf3b2b50fd02540d9f3249408fdae"
VECTOR_HASH = "fcb0dc4f5a1c8abfe0cad422ffe87992939708ad4ee8607f78fb4a0aef185b1a"
VALID_COUNT = 30
REJECT_COUNT = 32


def require(ok, message):
    if not ok:
        raise ValueError("C6w: " + message)


def integer(value, low, high):
    require(type(value) is int and low <= value <= high, "integer domain")
    return value


def keys(value, names):
    require(type(value) is dict and set(value) == set(names), "object fields")


def sequence(value, low, high):
    require(type(value) is list and low <= len(value) <= high, "array length")
    return value


def point(value):
    return tuple(integer(v, -32768, 32768) for v in sequence(value, 2, 2))


def _line(first, last):
    x0, y0 = first
    x1, y1 = last
    steep = abs(y1-y0) > abs(x1-x0)
    if steep:
        x0, y0, x1, y1 = y0, x0, y1, x1
    if x0 > x1:
        x0, x1, y0, y1 = x1, x0, y1, y0
    dx, dy = x1-x0, abs(y1-y0)
    error = dx // 2
    step = 1 if y0 < y1 else -1
    for x in range(x0, x1+1):
        yield (y0, x) if steep else (x, y0)
        error -= dy
        if error < 0:
            y0 += step
            error += dx


def compose(data):
    keys(data, ("initial_hex", "periods", "bounds", "write_polylines",
                "fill_polylines", "seeds", "final_sweep_side", "stack_capacity"))
    encoded = data["initial_hex"]
    require(type(encoded) is str and re.fullmatch(r"[0-9a-f]{8192}", encoded),
            "4096 class bytes as lowercase hex")
    cells = bytearray.fromhex(encoded)
    width, height = [integer(v, 1, 16384) for v in sequence(data["periods"], 2, 2)]
    xmin, ymin, xmax, ymax = [integer(v, 0, 16384) for v in sequence(data["bounds"], 4, 4)]
    require(xmin <= xmax <= width and ymin <= ymax <= height and
            xmax-xmin <= 64 and ymax-ymin <= 64, "injective storage rectangle")
    side = integer(data["final_sweep_side"], 0, 64)
    capacity = integer(data["stack_capacity"], 4096, 1048576)
    groups, visits = [], 0
    for name in ("write_polylines", "fill_polylines"):
        parsed = []
        for item in sequence(data[name], 0, 32):
            keys(item, ("label", "points"))
            label = integer(item["label"], 0, 255)
            require(name == "write_polylines" or label != 4, "fill label must mark visited")
            vertices = [point(p) for p in sequence(item["points"], 1, 4096)]
            visits += sum(max(abs(b[0]-a[0]), abs(b[1]-a[1]))+1
                          for a, b in zip(vertices, vertices[1:]))
            require(visits <= 131072, "total line visits exceed finite domain")
            parsed.append((label, vertices))
        groups.append(parsed)
    seeds = []
    for seed in sequence(data["seeds"], 0, 16):
        keys(seed, ("label", "point"))
        label = integer(seed["label"], 0, 255)
        require(label != 4, "seed label must mark visited")
        seeds.append((label, point(seed["point"])))

    stack, ledger = [], []

    def mapped(p):
        x, y = p
        nx, ny = 100*width+x, 100*height+y
        rx = nx % width if nx >= 0 else -((-nx) % width)
        ry = ny % height if ny >= 0 else -((-ny) % height)
        if xmin <= rx < xmax and ymin <= ry < ymax:
            return rx, ry, (ry % 64)*64 + rx % 64
        return None

    def write(index, label):
        cells[index] = label
        ledger.append(["write", index, label])

    def push(p, label):
        cell = mapped(p)
        if cell is not None and cells[cell[2]] == 4:
            write(cell[2], label)
            require(len(stack) < capacity, "supplied stack exhausted")
            stack.append(p)
            ledger.append(["push", *p])

    def drain(label):
        while stack:
            x, y = stack.pop()
            ledger.append(["pop", x, y])
            for p in ((x+1, y), (x-1, y), (x, y+1), (x, y-1)):
                push(p, label)

    for filling, polylines in enumerate(groups):
        for label, vertices in polylines:
            for first, last in zip(vertices, vertices[1:]):
                for p in _line(first, last):
                    cell = mapped(p)
                    if cell is not None:
                        if filling:
                            push(cell[:2], label)
                        else:
                            write(cell[2], label)
            if filling:
                drain(label)
    for label, p in seeds:
        push(p, label)
        drain(label)
    for x in range(side):
        for y in range(side):
            index = y*64+x
            if cells[index] == 4:
                write(index, 2)
    return {"classes_hex": cells.hex(), "ledger": ledger}


def check_cases(corpus):
    keys(corpus, ("schema", "scope", "vectors", "rejects"))
    require(corpus["schema"] == "c6w-class-mask-v1" and corpus["scope"] ==
            "Supplied finite composition; no owner-entry or generated-height claim", "corpus scope")
    rows, rejects = corpus["vectors"], corpus["rejects"]
    require(type(rows) is list and len(rows) == VALID_COUNT and
            [r["id"] for r in rows] == [f"C6W-V{i:02}" for i in range(1, VALID_COUNT+1)], "valid inventory")
    require(type(rejects) is list and len(rejects) == REJECT_COUNT and
            [r["id"] for r in rejects] == [f"C6W-R{i:02}" for i in range(1, REJECT_COUNT+1)], "reject inventory")
    for row in rows:
        keys(row, ("id", "case", "input", "expected"))
        actual = compose(row["input"])
        require(json.dumps(actual, sort_keys=True) == json.dumps(row["expected"], sort_keys=True), row["id"])
    for row in rejects:
        keys(row, ("id", "case", "input"))
        try:
            compose(row["input"])
        except ValueError:
            continue
        raise ValueError("C6w: accepted rejected input " + row["id"])


def check_contract(contract):
    encoded = json.dumps(contract, sort_keys=True, separators=(",", ":")).encode()
    require(hashlib.sha256(encoded).hexdigest() == CONTRACT_HASH, "fixed contract and boundaries")


def validate(spec_path, self_test=False):
    spec_path = Path(spec_path)

    def read(name):
        path = spec_path / name
        require(path.stat().st_size < 1048576, "artifact size")
        raw = path.read_bytes().replace(b"\r\n", b"\n")
        return json.loads(raw), hashlib.sha256(raw).hexdigest()

    contract, _ = read("c6w-class-mask.json")
    corpus, digest = read("contract-vectors/c6w-class-mask.json")
    require(digest == VECTOR_HASH, "fixed LF-normalized corpus")
    check_contract(contract)
    check_cases(corpus)
    if self_test:
        mutations = [
            lambda c: c["vectors"][0]["expected"].update(classes_hex="00"*4096),
            lambda c: c["vectors"][1]["expected"]["ledger"].append(["pop", 0, 0]),
            lambda c: c["vectors"][2]["expected"]["ledger"].reverse(),
            lambda c: c["vectors"][3]["expected"].update(extra=True),
            lambda c: c["vectors"].pop(),
            lambda c: c["rejects"].pop(),
            lambda c: c.update(scope="owner execution"),
            lambda c: c["rejects"][0].update(input=copy.deepcopy(c["vectors"][0]["input"])),
        ]
        for mutate in mutations:
            bad = copy.deepcopy(corpus)
            mutate(bad)
            try:
                check_cases(bad)
            except ValueError:
                continue
            raise ValueError("C6w: semantic corruption accepted")
        for field in ("status", "input_domain", "unknown", "validation"):
            bad = copy.deepcopy(contract)
            bad[field] = "corrupted"
            try:
                check_contract(bad)
            except ValueError:
                continue
            raise ValueError("C6w: contract corruption accepted")
        print("PASS: C6w rejects 12 contract/corpus corruptions.")
    print(f"PASS: C6w {VALID_COUNT} supplied compositions, {REJECT_COUNT} domain rejects. "
          "Owner H7 entry and generated raw16 remain unverified (0/7).")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--spec-path", type=Path, default=Path(__file__).resolve().parents[1] / "spec")
    parser.add_argument("--self-test", action="store_true")
    args = parser.parse_args()
    validate(args.spec_path, args.self_test)
