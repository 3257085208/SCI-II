#!/usr/bin/env python3
"""Deterministic Round 18 random table and plan builder (seed 17018)."""
import argparse, csv, hashlib, json, random
from pathlib import Path

SEED = 17018
NODES = ["LEC-069", "LEC-058"]
ARMS = ["H5", "H100", "Original", "Sparse", "busy_only"]
FORWARD = ["B350", "Closed16", "B200", "Closed16"]
REVERSE = ["Closed16", "B200", "Closed16", "B350"]
STAGE_DEF = {
    "B350": {"label": "B350", "kind": "burst", "dur_s": 56.0, "period_ms": 350, "width_ms": 40, "reqs": 1050},
    "B200": {"label": "B200", "kind": "burst", "dur_s": 56.0, "period_ms": 200, "width_ms": 40, "reqs": 600},
    "Closed16": {"label": "Closed16", "kind": "closed", "dur_s": 56.0},
}

def generate_table(path):
    rng = random.Random(SEED)
    rows = []
    for node in NODES:
        # pilot: two blocks per host, one forward and one reverse; arm order drawn from seed
        for block in (0, 1):
            direction = "forward" if block == 0 else "reverse"
            order = list(ARMS)
            rng.shuffle(order)
            offset_ms = rng.randrange(0, 13) * 25
            seed = rng.randrange(1 << 30)
            for oi, arm in enumerate(order):
                rows.append({"phase": "pilot", "node": node, "block": block, "order": oi, "arm": arm,
                             "direction": direction, "offset_ms": offset_ms, "seed": seed, "warm_s": 5.0,
                             "stages": "|".join(FORWARD if direction == "forward" else REVERSE)})
        # formal: 20 paired blocks per host; even blocks forward, odd reverse (10 + 10)
        for block in range(20):
            direction = "forward" if block % 2 == 0 else "reverse"
            order = list(ARMS)
            rng.shuffle(order)
            offset_ms = rng.randrange(0, 13) * 25
            seed = rng.randrange(1 << 30)
            for oi, arm in enumerate(order):
                rows.append({"phase": "formal", "node": node, "block": block, "order": oi, "arm": arm,
                             "direction": direction, "offset_ms": offset_ms, "seed": seed, "warm_s": 5.0,
                             "stages": "|".join(FORWARD if direction == "forward" else REVERSE)})
    cols = ["phase", "node", "block", "order", "arm", "direction", "stages", "offset_ms", "seed", "warm_s"]
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=cols)
        w.writeheader()
        w.writerows(rows)
    return rows

def load_table(path):
    with open(path, newline="") as f:
        return list(csv.DictReader(f))

def build_plan(rows, phase, track):
    plan = []
    for r in rows:
        if r["phase"] != phase:
            continue
        labels = r["stages"].split("|")
        if len(labels) != 4:
            raise ValueError("expected four stages")
        plan.append({
            "track": track, "node": r["node"], "block": int(r["block"]), "order": int(r["order"]),
            "arm": r["arm"], "direction": r["direction"], "offset_ms": int(r["offset_ms"]),
            "offset_us": int(r["offset_ms"]) * 1000, "seed": int(r["seed"]), "warm_s": float(r["warm_s"]),
            "stages": [dict(STAGE_DEF[x]) for x in labels],
        })
    plan.sort(key=lambda x: (x["node"], x["block"], x["order"]))
    return plan

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--table", type=Path, required=True)
    ap.add_argument("--pilot", type=Path)
    ap.add_argument("--formal", type=Path)
    ap.add_argument("--generate", action="store_true")
    a = ap.parse_args()
    if a.generate or not a.table.exists():
        rows = generate_table(a.table)
    else:
        rows = load_table(a.table)
    if a.pilot:
        p = build_plan(rows, "pilot", "pilot")
        a.pilot.write_text(json.dumps(p, indent=2, sort_keys=True) + "\n")
        print("pilot items", len(p))
    if a.formal:
        p = build_plan(rows, "formal", "main")
        a.formal.write_text(json.dumps(p, indent=2, sort_keys=True) + "\n")
        print("formal items", len(p))
    print("table rows", len(rows), "sha256", hashlib.sha256(a.table.read_bytes()).hexdigest())

if __name__ == "__main__":
    main()
