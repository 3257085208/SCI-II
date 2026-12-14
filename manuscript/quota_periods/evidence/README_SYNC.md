# Raw evidence sync (round 7 / round 8)

Synced from two local distribution directories: `round7_dist/` and `round8_dist/`.

| Directory | Files | ZIPs | Raw parts | Size |
|-----------|-------|------|-----------|------|
| `round7/` | 77 | 73 | 72 | 388 MB |
| `round8/` | 111 | 107 | 105 | 463 MB |

## Integrity

Every file listed in the source `SHA256SUMS.txt` was re-hashed after upload:
184/184 matched (0 mismatches). The two `README_PACKAGES.md` and two
`SHA256SUMS_PREFLIGHT.txt` files are not covered by those manifests.

## Intentionally not uploaded

- `round7_preflight.zip` and `round8_preflight.zip` were withheld:
  their frozen `freeze7.py` / `freeze8.py` scripts embed a host address,
  which must not be published. All other content of those archives
  (pre-registration, plans, client code) is present in the `review_*.zip` files.
- No credentials, private keys or host addresses are present in the uploaded files.

## Notes

- ZIP parts are uploaded byte-identical to the originals (no re-compression).
- `round8/round7_d1_01_anomaly.zip` and `round8/audit_sample.zip` are audit samples.
- Upload was performed in batches of <=8 MB per commit because the network
  path rejects larger pushes; 151 commits, no force push.