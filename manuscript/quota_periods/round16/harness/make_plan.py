#!/usr/bin/env python3
"""Build freeze/plan.json and freeze/plan.csv from the committed design CSVs (unmodified).
Also writes freeze/pilot_plan.json (non-formal pipeline validation, LEC-069 only)."""
import csv, json
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
DESIGN = ROOT.parent / "round16_design"


def stage_spec(label, dur_s):
    if label == "B350":
        return {"label": "B350", "kind": "burst", "dur_s": float(dur_s), "period_ms": 350, "width_ms": 40, "reqs": 1050}
    if label == "B200":
        return {"label": "B200", "kind": "burst", "dur_s": float(dur_s), "period_ms": 200, "width_ms": 40, "reqs": 600}
    if label == "Closed16":
        return {"label": "Closed16", "kind": "closed", "dur_s": float(dur_s)}
    raise ValueError(label)


def main():
    items = []
    for node in ("LEC-069", "LEC-058"):
        rows = list(csv.DictReader(open(DESIGN / (node + ".csv"))))
        for r in rows:
            stages = [stage_spec(lbl, float(r["seconds_per_stage"])) for lbl in r["stages"].split("|")]
            items.append({"track": r["experiment"], "node": node, "block": int(r["block"]), "order": int(r["order"]), "arm": r["arm"],
                          "offset_ms": int(r["offset_ms"]), "offset_us": int(r["offset_ms"]) * 1000, "seed": int(r["shared_seed"]),
                          "warm_s": 5.0, "stages": stages})
    (ROOT / "freeze").mkdir(exist_ok=True)
    (ROOT / "freeze" / "plan.json").write_text(json.dumps(items, indent=1, sort_keys=True) + "\n")
    with open(ROOT / "freeze" / "plan.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["track", "node", "block", "order", "arm", "offset_ms", "seed", "warm_s", "stages"])
        for it in items:
            w.writerow([it["track"], it["node"], it["block"], it["order"], it["arm"], it["offset_ms"], it["seed"], it["warm_s"],
                        "|".join("%s:%s" % (s["label"], s["dur_s"]) for s in it["stages"])])
    # pilot plan (non-formal, PILOT_LEC-069 alias, not part of the design CSVs)
    pilot = []
    def add(track, block, order, arm, seq, dur, warm, offset_ms, seed):
        pilot.append({"track": track, "node": "PILOT_LEC-069", "block": block, "order": order, "arm": arm,
                      "offset_ms": offset_ms, "offset_us": offset_ms * 1000, "seed": seed, "warm_s": warm,
                      "stages": [stage_spec(lbl, dur) for lbl in seq], "role": "pilot_not_formal"})
    add("PILOT", 0, 0, "H100", ["B350", "Closed16", "B200", "Closed16"], 8.0, 3.0, 25, 169690)
    add("PILOT", 0, 1, "Original", ["B350", "Closed16", "B200", "Closed16"], 8.0, 3.0, 25, 169690)
    add("PILOT", 0, 2, "Sparse", ["Closed16", "B200", "Closed16", "B350"], 8.0, 3.0, 325, 169690)
    add("PILOT", 0, 3, "H5", ["B350", "Closed16", "B200", "Closed16"], 8.0, 3.0, 25, 169690)
    for o, (arm, seq) in enumerate([("off", ["B350", "Closed16", "B200"]), ("count", ["B350", "Closed16", "B200"]),
                                    ("shadow_original", ["B350", "Closed16", "B200"]), ("shadow_sparse", ["B350", "Closed16", "B200"]),
                                    ("live_original", ["B200", "Closed16", "B350"]), ("live_sparse", ["B350", "Closed16", "B200"])]):
        add("PILOT_OVERHEAD", 1, o, arm, seq, 4.0, 3.0, 100, 169700)
    (ROOT / "freeze" / "pilot_plan.json").write_text(json.dumps(pilot, indent=1, sort_keys=True) + "\n")
    print("plan items", len(items), "pilot items", len(pilot))


if __name__ == "__main__":
    main()
