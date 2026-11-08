# 2026-11-08 — rl45-stale-reference-repairs

| Field | Value |
|-------|-------|
| Role(s) | engineer, source-verifier |
| Model(s) used | claude (traceability only) |
| Epic / deliverable | e04 / D04 |

## Done
- Closed RL-45: a reference repair created by an earlier profile no longer survives reloads.
  `runtime._check_references` now reads the entry's existing repairs from
  `homeassistant.helpers.issue_registry` instead of from in-memory state that is empty on a
  fresh setup.
- Two paths, and why: on Home Assistant versions that expose
  `issue_registry.async_refresh_issues`, the check runs inside that refresh — issues that are
  not created again in the block are deleted when it ends, and a repair that is still valid is
  never deleted, so a user's *ignore* survives. Below that version the check sweeps the
  registry through the new pure helper `references.stale_reference_repairs`. Our declared floor
  (2026.1.1) does not have the refresh API (F-095), which is why both paths exist.
- `references.py` (still HA-free) gained `REFERENCE_REPAIR_PREFIX`, `repair_id`,
  `reference_repair_pattern`, `is_reference_repair`, `stale_reference_repairs`.
- Four new unit tests in `tests/unit/test_references.py`, including the exact RL-45 shape
  (a repair for a reference the current profile no longer contains).
- Deployed to the operator VM and accepted live (F-097): repair created, kept with the same
  issue id across a reload while the sensor stayed unavailable, deleted one reload after it
  recovered; both config entries stayed `loaded`.
- Re-verified after the last refactor (publish loop takes the broken references instead of
  the whole runtime): the same three-step sequence passed again on the VM.
- Registered RL-50 for the compatibility branch (unreachable on any instance we hold), narrowed
  OQ-004 to "record the first release that has each API", and registered RL-51 for a startup
  race seen in the same log (HAEO's first tick can precede our price entity, one ERROR, clears
  on the next tick).
- `docs/ops/LIVE_TESTING.md` gained the three-step repair acceptance check as a runbook section.

## Limits of this evidence

- The broken reference was a `template` sensor, so the repair lifecycle was proven
  with simulated data on a VM; no hardware, no vendor API and no dispatched command
  was involved (RL-52).

## Decisions (link ADRs)
- No ADR. The repair lifecycle follows Home Assistant's documented refresh pattern
  (S-055, F-096) rather than a delete-all-then-recreate sweep, which the docs call out as wrong.

## New facts / sources (F-IDs, S-IDs)
- F-095, F-096, F-097; S-053, S-054, S-055, S-056.

## New or changed open questions (OQ-IDs)
- OQ-004 updated: `async_refresh_issues` is absent at 2026.1.1 and present at 2026.11.0, so the
  floor has a concrete API consequence; the task now names the method.

## Blockers / needs human
- None for RL-45. The floor decision (OQ-004) is a human call, and RL-49 still records that the
  four `*_LIVE_VERIFIED` flags rest on manual VM runs.

## Next action (exact, for the next agent)
- Ask the human gate for D04 and D02, naming RL-49 (flags rest on manual runs), RL-50 (the
  compatibility sweep is never executed) and OQ-024 (non-USD prices) as the three items worth a
  decision. Nothing is committed yet — the working tree holds the whole live-run series.
