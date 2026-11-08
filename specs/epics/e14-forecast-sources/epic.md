# e14 — forecast sources (HAFO first)

| Field | Value |
|-------|-------|
| Deliverable | — (supporting epic; documents and checks the forecast inputs of D04/D05) |
| Depends on | e04 (bridge), e05 (price model for the horizon) |
| Constraints | C-04, C-06, C-11, C-23 |
| ADRs | ADR-0004 (pinned versions), ADR-0007 (horizon strategy) |
| Skill | `.pi/skills/verify-sources` |
| Output paths | `docs/deliverables/D04-haeo-provisioning-bridge.md`, `references.py`, `tests/fixtures/`, `site_profiles/examples/` |

## Goal

A site's load and solar forecasts come from somewhere we do not own. Today a
profile names an entity, the bridge hands that id to HAEO, and HAEO reads the
`forecast` attribute — so the integration is only as good as the shape and
freshness of whatever publishes that entity. This epic makes the supported
shapes explicit, proves one external source end to end (HAFO), and adds the one
check we are missing: a forecast that is present but **old**.

HAFO is the first target because it is the same authors' companion integration
(`hass-energy/hafo`), it is HACS-default and MIT, it forecasts from *past data*
via recorder statistics, and its output is already in HAEO's shape
(F-098..F-101). No adapter code is expected on our side; the work is proof,
documentation and one guard.

## Stories

| ID | Story | Owner role |
|----|-------|-----------|
| S1 | Source-verify HAFO's contract: domain, entry keys, attribute keys, payload shape, unit and device-class mirroring, and which recorder data the engine reads. Record F-IDs and S-IDs. **Done 2026-11-08** (F-098..F-102, S-057..S-060) — source-verified only, nothing installed. | source-verifier |
| S2 | Run it live: give a VM source sensor `state_class`, let statistics accumulate, create a HAFO helper, point a profile's `forecast_entity` at it, and record HAEO consuming it (optimiser `success`, forecast points counted). Replaces RL-54 with evidence. | engineer |
| S3 | Staleness guard (RL-53): a max-age bound per forecast reference, read from the sensor's own freshness signal where one exists (`last_forecast_update` for HAFO) and from the point span otherwise, with a repair code and a test that fails on yesterday's forecast. **Done 2026-11-08**: `FORECAST_MAX_AGE` (2 h) per reference, `entity_forecast_stale` + `entity_forecast_expired`, `last_forecast_update` preferred over the point span, 9 tests in `tests/unit/test_references.py`. Residuals noted on RL-53 (heuristic bound; no horizon-span check). | engineer |
| S4 | Forecast-source matrix in D04 and the runbook: which shapes HAEO reads, which sources we have run, and the requirement that a source publish long-term statistics where the engine needs them (F-101). | architect |
| S5 | Tests: a recorded HAFO sensor snapshot in `tests/fixtures/` exercising `check_references` (point count, `time` key) and preflight, with no HA instance. | engineer |
| S6 | Review and human gate. | reviewer, claims-auditor, human |

## Acceptance criteria

- [ ] A HAFO helper sensor has fed a HAEO element on the VM, with the optimiser
      reporting `success` and the forecast point count recorded (S2).
- [ ] `check_references` rejects a forecast older than its bound, and a stale
      HAFO sensor raises a repair rather than optimising on yesterday's data (S3).
- [ ] The supported forecast shapes are documented, and every source row says
      whether it has been run or only read (S4).
- [ ] No claim about a forecast source is made from its README alone: S1's rows
      cite the code that formats the payload (F-099).
- [ ] Nothing here adds a second optimizer, a vendor client, or a write path
      (C-02, C-04, C-22).
