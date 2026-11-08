# 2026-11-08 — forecast-staleness

| Field | Value |
|-------|-------|
| Role(s) | engineer |
| Model(s) used | claude (traceability only) |
| Epic / deliverable | e14 S3 / D04 |

## Done

- Closed RL-53: forecast references are now judged on **age**, not only on point
  count. `references.FORECAST_MAX_AGE` bounds how old the freshest signal may be
  (2 h default), and each collected forecast `Reference` carries that bound.
- The freshness signal is chosen per source: a source's own
  `last_forecast_update` attribute when it publishes one (HAFO does, F-099),
  otherwise the span of its own points. A source that publishes no parseable
  boundary times is not judged — losing the check rather than failing setup.
- Two codes: `entity_forecast_stale` (warning; the series was last refreshed, or
  starts, longer ago than the bound) and `entity_forecast_expired` (every point is
  in the past). Both flow through the existing per-reference repair
  (`translation_key="entity_reference"`), so no translation change was needed.
- `forecast_bounds` and `parse_timestamp` live in `references.py` (HA-free) so the
  parsing is testable without a Home Assistant instance; `runtime._snapshot`
  fills `first_point`, `last_point` and `updated_at` from the state.
- Nine tests in `tests/unit/test_references.py` cover: too-old start, recent
  start, all-points-past, no parseable times, source signal beating the point
  span, a stalled source with current-looking points, an entity reference never
  being judged on age, the per-reference bound, and both boundary keys
  (`time` and `datetime`, `Z` suffix, naive read as UTC).

## Live acceptance (VM, HA 2026.11.0, HAEO 0.5.0)

- Deployed this tree to the operator VM, injected
  `last_forecast_update: 2026-11-01T00:00:00+00:00` on `sensor.live_pv_forecast`
  and reloaded the entry: the repair
  `01M6Y6BK9JR2RMWJG0940Y0PTH_reference_sensor_live_pv_forecast` came back with
  `code: entity_forecast_stale` and the message "… whose forecast was last updated
  at 2026-11-01T00:00:00+00:00, more than 2:00:00 ago".
- The same reload flagged the profile's own `sensor.live_load_forecast` — a
  `template` sensor with no freshness attribute whose static 48-point timestamps
  had started four hours earlier — from the point span. The guard therefore caught
  a genuinely stale test bed, not only the injected one.
- Injecting a fresh signal and reloading removed the PV repair while the load
  repair stayed; both config entries stayed `loaded`.
- `template/reload` restored the real sensor (48 points, no `last_forecast_update`)
  and both stale repairs remained, which is the correct reading of that test bed.
- Recorded as F-103.

## Decisions (link ADRs)

- One bound for every forecast reference rather than a table per key. Sources
  publish different steps (15 min for a tariff series, 1 h for HAFO), so a
  split table would need a measured number per source; a loose constant that
  cannot cry wolf is the honest intermediate. Recorded as a residual on RL-53.
- Stale is a warning, expired is still a warning: the plan is still usable with a
  late forecast, and blocking setup would trade a quiet grid for no plan at all.
- The horizon-span check ("does the forecast reach the end of the horizon?") is
  deliberately **not** implemented: HAEO's behaviour with a short forecast has not
  been observed, and guessing it would put an invented rule in `prevalidate`.

## New facts / sources (F-IDs, S-IDs)

- None new. The attribute name comes from F-099 (S-057, S-058); the `time` key
  from F-073.

## New or changed open questions (OQ-IDs)

- None. RL-53 residuals cover the two gaps (heuristic bound, no span check).

## Blockers / needs human

- None.

## Next action (exact, for the next agent)

- `git add -A && git commit` with a `fix(references):` message; then e14 S5
  (recorded HAFO snapshot fixture) or the human gate on D04.
