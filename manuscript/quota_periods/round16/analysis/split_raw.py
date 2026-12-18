#!/usr/bin/env python3
"""Split R16RAW1 raw archives into <= 12 MiB volumes for the private repository and verify reassembly.
Usage: split_raw.py --src raw_node_root (contains <node>/<track>/*.r16.gz + raw_index.csv) --out raw_round16_out --max-bytes 11534336
Writes parts next to a copied raw_index.csv under <out>/<node>/<track>/volumes/, and <out>/RAWVOLUMES.csv."""
import argparse, csv, hashlib, shutil
from pathlib import Path


def sha(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for c in iter(lambda: f.read(1 << 20), b""):
            h.update(c)
    return h.hexdigest()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--src", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--max-bytes", type=int, default=11 * 1024 * 1024)
    ap.add_argument("--pilots", action="store_true", help="also include PILOT_* node dirs")
    a = ap.parse_args()
    rows = []
    out = a.out
    out.mkdir(parents=True, exist_ok=True)
    nodes = sorted([p.name for p in a.src.iterdir() if p.is_dir()])
    if not a.pilots:
        nodes = [n for n in nodes if not n.startswith("PILOT")]
    for node in nodes:
        for trdir in sorted((a.src / node).iterdir()):
            if not trdir.is_dir() or trdir.name == "volumes":
                continue
            tr = trdir.name
            for p in sorted(trdir.glob("*.r16.gz")):
                orig_bytes = p.stat().st_size
                orig_sha = sha(p)
                parts = []
                vol_dir = out / node / tr / "volumes"
                vol_dir.mkdir(parents=True, exist_ok=True)
                with open(p, "rb") as f:
                    idx = 0
                    while True:
                        chunk = f.read(a.max_bytes)
                        if not chunk:
                            break
                        name = p.name + ".part%03d" % idx
                        q = vol_dir / name
                        with open(q, "wb") as w:
                            w.write(chunk)
                        parts.append((name, len(chunk), sha(q)))
                        idx += 1
                # reassembly check
                hr = hashlib.sha256()
                total = 0
                for name, nb, _ in parts:
                    with open(vol_dir / name, "rb") as r:
                        for c in iter(lambda: r.read(1 << 20), b""):
                            hr.update(c); total += len(c)
                ok = (hr.hexdigest() == orig_sha and total == orig_bytes)
                if not ok:
                    raise RuntimeError("reassembly mismatch for " + str(p))
                rows.append({"node": node, "track": tr, "file": "%s/%s" % (tr, p.name), "original_bytes": orig_bytes, "original_sha256": orig_sha,
                             "volumes": len(parts), "parts": ";".join(n for n, _, _ in parts),
                             "part_bytes": ";".join(str(b) for _, b, _ in parts), "part_sha256": ";".join(s for _, _, s in parts),
                             "max_part_bytes": max(b for _, b, _ in parts), "reassembly_ok": True})
    with open(out / "RAWVOLUMES.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["node", "track", "file", "original_bytes", "original_sha256", "volumes", "parts", "part_bytes", "part_sha256", "max_part_bytes", "reassembly_ok"])
        w.writeheader(); w.writerows(rows)
    # copy raw_index.csv snapshots
    for node in nodes:
        src_idx = a.src / node / "raw_index.csv"
        if src_idx.exists():
            (out / node).mkdir(parents=True, exist_ok=True)
            shutil.copy2(src_idx, out / node / "raw_index.csv")
    print("volumes rows", len(rows), "total original MB %.1f" % (sum(r["original_bytes"] for r in rows) / 1e6), "max part", max((r["max_part_bytes"] for r in rows), default=0))
    # check archive size per node/track
    for node in nodes:
        tot = sum(p.stat().st_size for p in (out / node).rglob("*") if p.is_file())
        print("  ", node, "archived MB %.1f" % (tot / 1e6))


if __name__ == "__main__":
    main()
