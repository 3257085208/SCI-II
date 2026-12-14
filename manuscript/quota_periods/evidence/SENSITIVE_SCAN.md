# Sensitive-content scan (uploaded mirror)

Scope: `project_archive/` (2.16 GB, 6493 files) and `evidence/round7|round8` (891 MB, 188 files).
Method: text files ≤4 MB (4,079 scanned) matched for public IPv4, host:port, user@host,
credentials (password/token/private-key patterns). No file was deleted or rewritten.

## Results

| Category | Files | Notes |
|----------|-------|-------|
| Public IPv4 literals | **99** | 92 in `project_archive/`, 7 pre-existing elsewhere in the repo |
| host:port strings | 49 | mostly experiment reports and shell snippets |
| user@host strings | 8 | freeze scripts and asset-survey tools |
| Credential-like (password/token/key) | **0** | none found |

## Main clusters

1. `project_archive/lec-asset-survey-20261213/` — a read-only infrastructure inventory
   (`inventory.json/csv`, `work/records.json`, `work/probe.json`, `work/ssh_status.json`,
   `work/ports/*.txt`) listing node addresses and open ports. Largest: 378 addresses in one file.
2. `project_archive/SCI-II/round*/scripts/freeze*.py` — freeze scripts that call `ssh` to a host.
3. Experiment READMEs/reports quoting `host:port` in command examples.
4. **Pre-existing** (not added by this sync): `research_data/vps2_readonly/collector_light_ovh.log`
   contains ~12,400 distinct public addresses from an earlier collection run.

## Assessment

- Repository visibility: **private**.
- The flagged files contain infrastructure addresses, not credentials; no keys or passwords were found.
- Risk is limited to infrastructure disclosure if the repository is made public or shared outside the team.

## Recommended actions (not executed)

1. If the repo is ever publicised, redact or move clusters 1–4 to a private annex.
2. Replace literal addresses in freeze scripts with environment variables before publishing.
3. Keep `round7_preflight.zip` / `round8_preflight.zip` out of public releases (already excluded from `evidence/`).