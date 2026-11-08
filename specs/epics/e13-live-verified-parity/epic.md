# e13 — live-verified parity (patch) — the same checks, on real data

| Field | Value |
|-------|-------|
| Deliverable | — (patch epic; closes the verification gap registered as RL-49, RL-52 and half of OQ-023) |
| Depends on | e04, e06, e07 (the code being verified), and a human decision on the bench |
| Constraints | C-04, C-06, C-11, C-17, C-18, C-23 |
| ADRs | ADR-0004 (pinned versions), ADR-0012 (live surface gate), ADR-0022 (device packs) |
| Skill | `.pi/skills/verify-sources`, `.pi/skills/haeo-bridge-contract` |
| Output paths | `tests/fixtures/live/`, `tools/verify_levels.py` (name TBD), `docs/ops/LIVE_TESTING.md`, `docs/verification/` |

## Goal

Right now two different things are called "verified": the offline suite passing on a
**simulated** test bed, and a manual VM run of the same simulated bed. The goal of this
patch is that **live-verified data — entities from real hardware at a real site — passes
the same checks, through the same code path, as the simulated data does today**, and that
every claim names the level it was proven at.

The checks themselves do not change. What changes is that they are fed real data and that
their results carry a level, so "verified" can no longer mean "verified against my own
test bed" without saying so.

Three levels, used everywhere a verification claim appears:

| Level | Data | What it proves |
|-------|------|----------------|
| `simulated` | `template` sensors over hand-written values, constant price (today's VM run) | the HA ↔ HAEO seam: payload shapes, flows, repairs, sensors |
| `replayed` | recorded snapshots of a real site, replayed offline | that the same checks pass on real data without hardware in CI |
| `bench` | real device entities, real credentials, one local hardware bench | units, sign conventions, latency, staleness, and that a command does what the pack claims |
| `site` | a live customer site | the whole product, under real load and real failures |

## Stories

| ID | Story | Owner role |
|----|-------|-----------|
| S1 | Define `live-verified data` precisely (which entities, from which integration, with which attributes) and record the first real dataset as F-IDs and S-IDs. No claim without a source and an access date. | source-verifier |
| S2 | Capture real snapshots (`/api/states` + attributes + forecast arrays + registry ids) into `tests/fixtures/live/<site>/`, and replay them through the **unchanged** path: schema load → `preflight` → `compile_plan` → `prevalidate` → `collect_references` → `resolve_tariffs`. | engineer |
| S3 | Make the levels data, not prose: replace the four `*_LIVE_VERIFIED` constants and the `HaeoTypeMap.verified` default with a single verification-level record (level + HA version + HAEO version + date + source). A HAEO or pack version bump invalidates the level automatically (RL-49). | architect, engineer |
| S4 | One gate that runs the identical checks for `simulated` and `replayed` and fails if the two diverge; a report that prints the level next to every PASS. | engineer |
| S5 | Verify the first device pack against hardware with those same checks: entity exists at the expected id and domain, unit, range, sign convention, authority. Closes half of OQ-023. | engineer, source-verifier |
| S6 | Bench run, end to end, acceptance table identical to `docs/ops/LIVE_TESTING.md` §5 (install → profile → hub → elements → optimise → noop → repairs), with `dispatch_enabled` still off. Then one commanded setpoint in a read-only-first rehearsal. | engineer, human |
| S7 | Review and human gate: every "verified" claim in README, the ledgers and the flags now carries a level. | reviewer, claims-auditor, human |

## Acceptance criteria

- [ ] `tests/fixtures/live/` holds a real-site snapshot, and the offline suite runs the same
      checks over it as over the simulated bed (`pytest` alone is enough; no hardware).
- [ ] One command reports the level (`simulated` / `replayed` / `bench` / `site`) beside every
      check it runs, and fails on divergence between `simulated` and `replayed`.
- [ ] No constant, flag, README sentence or fact row can say "verified" without a level, a
      version pair and a source (RL-49, RL-52).
- [ ] A version bump of HA, HAEO or a device pack invalidates the level without a human
      remembering to edit a boolean.
- [ ] The first device pack is hardware-verified, or its row says plainly that it is not.
- [ ] A bench run is recorded with the §5 table and one commanded setpoint that was read back.
- [ ] Nothing in this epic writes to a device without passing the existing safety pipeline
      (C-04, C-11, C-15).
