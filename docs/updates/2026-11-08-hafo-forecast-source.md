# 2026-11-08 — hafo-forecast-source

| Field | Value |
|-------|-------|
| Role(s) | source-verifier, architect |
| Model(s) used | claude (traceability only) |
| Epic / deliverable | e14 (new, in-progress) / D04 |

## Done
- Source-verified HAFO (`hass-energy/hafo`) rather than taking its README's word:
  domain `hafo`, entry keys `source_entity` / `history_days` (default 7) /
  `forecast_type` (`historical_shift`), attributes `forecast`,
  `last_forecast_update`, `source_entity`, `history_days`; payload
  `[{"time": ISO 8601, "value": float}]` from `_format_forecast`; unit and
  device class mirrored from the source and persisted (F-098..F-100, S-057..S-058).
- Found the requirement that decides whether it works at all: `historical_shift`
  reads recorder **long-term statistics** (`statistics_during_period(..., "hour",
  ..., {"mean"})`) and shifts hourly means forward by `history_days` (F-101,
  S-059). A `template` sensor without `state_class` therefore yields an empty
  forecast.
- Confirmed the unit question is HAEO's, not ours: HAEO converts power to kW
  (`_POWER_TO_KW`, `BASE_UNITS[POWER] = kW`) and infers a device class from the
  unit, so a HAFO sensor in W is usable (F-102, S-060).
- Wrote the forecast-source matrix into `docs/deliverables/D04-haeo-provisioning-bridge.md`
  and a HAFO section into `docs/ops/LIVE_TESTING.md`, both marked run-vs-read.
- Added `site_profiles/examples/hafo_forecasts.json` (preflight: `READY`).
- New epic `specs/epics/e14-forecast-sources/` (S1..S6, tasks e14-t01..t06) in release
  R1; `specs/execution-status.yaml` `e14: in-progress`; `specs/epics/README.md` row.
- New review rows: RL-53 (no forecast **staleness** check anywhere — a frozen
  forecast passes every gate) and RL-54 (HAFO is documented from source, never run).

## Decisions (link ADRs)
- No adapter code. The bridge hands an entity id to HAEO and HAEO reads
  `forecast`, so a matching source needs no code from us — a claim that is now
  backed by the key in `contracts.FORECAST_BOUNDARY_KEY` equalling HAFO's `time`.
- The guard worth building is staleness (RL-53), not shape conversion.

## New facts / sources (F-IDs, S-IDs)
- F-098..F-102; S-057..S-060.

## New or changed open questions (OQ-IDs)
- None opened; OQ-007 (what an input sensor must look like) is narrowed for HAFO
  and stays open for vendor sources.

## Blockers / needs human
- e14 S2 needs ~1 day of statistics on the VM before a HAFO helper can produce
  anything, or a different HA instance that already has history. That is the only
  thing between "source-verified" and "run".
- S3 changes runtime behaviour (a plan can be blocked or repaired by a stale
  forecast); it should go through the same gate as any behaviour change.

## Next action (exact, for the next agent)
- Do not install HAFO as part of an unrelated task. To close RL-54: add
  `state_class: measurement` to the test-bed template sensors, wait for hourly
  statistics, create a HAFO helper over one, point `forecast_entity` at it, and
  record the optimiser result as an F-row.
