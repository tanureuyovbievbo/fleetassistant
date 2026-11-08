# 2026-11-08 — verification-parity-goal

| Field | Value |
|-------|-------|
| Role(s) | architect, source-verifier |
| Model(s) used | claude (traceability only) |
| Epic / deliverable | e13 (new, planned) / none — patch on top of D04..D07 |

## Done
- Recorded the scope of all live evidence: every run so far used a Home Assistant VM with
  simulated `template` entities and a constant price, and no hardware
  (RL-52; `README.md`, `docs/ops/LIVE_TESTING.md`, `docs/ops/VERSION_MATRIX.md`, the D04
  document, the fact ledger's live rows, OQ-023).
- Turned that caveat into a goal with its own epic: `specs/epics/e13-live-verified-parity/`
  (`epic.md` + `e13-tasks.yaml`), release `R1a-live-parity` (patch) in
  `specs/release-plan.yaml`, stories and status in `specs/execution-status.yaml`, row in
  `specs/epics/README.md`.
- The goal, in one sentence: **live-verified data must pass the same checks the simulated
  data passes today** — same schema, preflight, compile, pre-validate, reference and tariff
  path — and every "verified" claim must name the level it was proven at
  (`simulated` / `replayed` / `bench` / `site`).

## Decisions (link ADRs)
- Levels are intended as data, not prose: S3 replaces the four `*_LIVE_VERIFIED`
  constants with a verification-level record that a version bump invalidates. No ADR yet —
  S1/S2 of e13 must write one before any constant is removed.
- The patch does not change the checks. It changes their input (real data) and their
  reporting (a level beside each result), so nothing already verified has to be re-proven
  from scratch.

## New facts / sources (F-IDs, S-IDs)
- None new; this entry scopes existing ones (F-073..F-097 are `simulated`-level).

## New or changed open questions (OQ-IDs)
- OQ-023 narrowed: its "no pack is verified" half is now an e13 story (S5) with a
  hardware acceptance criterion.
- OQ-004 stays open and gains weight: the level model needs a version-pair per level, which
  is the same question as the supported-version floor.

## Blockers / needs human
- e13 cannot start without either a local hardware bench or a named first real site. That is
  a human decision (budget and access), and it is the only thing between `simulated` and
  `bench`.

## Next action (exact, for the next agent)
- Do not start e13 on your own: the gate for D04/D02 is still the next human step, and e13
  waits on a bench or a named site. When it starts, begin with S1 (define the dataset and
  record real F/S rows) and S2 (record + replay), because S2 is the only story that can be
  built without hardware.
