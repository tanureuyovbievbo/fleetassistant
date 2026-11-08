# 2026-11-08 — live testing route

| Field | Value |
|-------|-------|
| Role(s) | source-verifier / engineer |
| Epic / deliverable | e02 / D02 (support routes), e04 / D04 (live gate) |

## Done

- Answered the standing question "how do I test this live against my HA VM?" as a
  document instead of an explanation: `docs/ops/LIVE_TESTING.md`, three tracks —
  offline preflight, live contract run, VM run — plus the first-apply watch list
  and the rollback table.
- `docs/ops/VERSION_MATRIX.md` now treats the test harness as part of the pin and
  requires deleting the `xfail` markers when the flags flip.
- Repaired the live contract path: workflow on Python 3.13 with a pinned harness,
  HAEO cloned and required installed, a stack assertion step; new
  `tests/contract/ha/conftest.py` that puts both integrations where the `hass`
  fixture actually looks (F-070); `asyncio_mode = "auto"` in `pyproject.toml`
  (without it the async tests report "async def functions are not natively
  supported").
- Review register RL-35..RL-38 added documenting what the live gate still cannot
  prove.

## Decisions (link ADRs)

- No new ADR. The live-testing route is operational, not architectural; it applies
  ADR-0012 (fail-closed until verified) and ADR-0024 (create one hub by hand before
  any apply).

## New facts / sources (F-IDs, S-IDs)

- F-066 HA 2026.1.1 requires Python >=3.13.2 (S-041).
- F-067 harness 0.13.306 pins HA 2026.1.1 (S-042).
- F-068 the harness is superseded by `pytest-homeassistant`, which needs Python
  >=3.14.2 and HA >=2026.11.0 (S-043, S-044).
- F-069 custom integrations load only from `<config>/custom_components/<domain>`
  (S-045).
- F-070 the `hass` fixture's config dir is the harness package's `testing_config`
  (S-046).
- F-071 HAEO v0.5.0 requires `highspy>=1.15.1` and `numpy>=2.3.2` and pins HA
  2026.1.1 in `hacs.json` (S-047).
- F-072 HACS custom repositories need a repository with HACS's expected structure
  (S-048).

## New or changed open questions (OQ-IDs)

- None opened. OQ-016 and OQ-018 remain open until a live run happens; both now
  have a documented route (Track A, then Track B/C).

## Blockers / needs human

- Running Track A or Track B requires the VM (the human has one). Nothing else in
  the live gate can be automated from this repository.
- No `v*` tag exists, so HACS cannot install this integration as a release asset
  yet; the VM route copies the folder. Release tagging is still the open decision
  recorded in `specs/state.yaml` (version scheme).

## Next action (exact, for the next agent)

Run Track A in the VM or on CI (`pytest -q tests/contract -m live` with
`HAEO_VERSION=0.5.0`), read the result table in `docs/ops/LIVE_TESTING.md`, then
Track B. On XPASS, flip the three `*_LIVE_VERIFIED` constants **and delete the
`xfail` markers** in one commit. Do not start a new deliverable without human
approval (AGENTS.md gate).
