# 2026-11-10 — session-close

| Field | Value |
|-------|-------|
| Role(s) | architect, source-verifier, engineer, reviewer |
| Model(s) used | claude-opus-4-5 (traceability only) |
| Epic / deliverable | e04, e13, e14 / D02, D04, D06 |

## Done

- **Live run completed end to end on the VM** (HAOS 18.4, HA 2026.11.0, HAEO 0.5.0,
  entry `01M6Y6BK9JR2RMWJG0940Y0PTH`): the bridge created the hub, grid, solar, battery,
  load and policy elements through HAEO's own flows, published both price sensors in
  `$/kWh`, HAEO optimised (`sensor.optimizer_status = success`, cost `0.0`, 5.7 ms), and
  the next apply was a noop (seq 76). Facts F-086..F-094, source S-052.
- **Nine defects found by that run and fixed** — wire shapes (choose-selector numbers,
  plain-string connection, form vs stored), required empty sections, `element_type`,
  percent fields (F-084/F-085, ADR-0018 amended), one-rule-per-submission policy subentry
  (RL-46), a loop-thread subentry update, price-sensor entity ids and unit, hub settings
  read from `entry.data` (F-089..F-093), and `AuditLog` I/O moved off the event loop.
- **The four `*_LIVE_VERIFIED` flags flipped to `True`** on that evidence, with
  `HaeoTypeMap.verified` now following `ELEMENT_FIELDS_LIVE_VERIFIED` (RL-39 closed by
  construction, not by a flipped default). RL-49 records that the evidence is one manual
  run.
- **RL-45 closed** (stale reference repairs): the registry is now the source of truth —
  `async_refresh_issues` where it exists, a registry sweep below the floor — live-verified
  (F-095..F-097, S-053..S-056). RL-50 records the untested sweep path.
- **RL-53 closed** (forecast staleness): every forecast reference carries a `max_age`
  (2 h default) and is judged on `last_forecast_update` or the point span, raising
  `entity_forecast_stale` / `entity_forecast_expired` through the existing repair.
  Live-verified with an injected old timestamp, which also caught the VM's own stale static
  bed (F-103).
- **LuxPower catalogued as the first real device pack**, source-verified from
  BeardedTech0o/ha-luxcloud (F-104..F-109, S-061), with
  `site_profiles/examples/luxpower_cloud_primary.json` and RL-55 (never exercised).
- **Episode e13 created** (`R1a-live-parity`): live-verified data must pass the same checks,
  with a level (`simulated` / `replayed` / `bench` / `site`) attached to every claim, and
  the boolean flags replaced by a version-scoped record. **e14 created** for forecast
  sources; HAFO is source-verified and its helper sensors are drop-in `forecast_entity`
  values, but its only engine reads recorder long-term statistics (RL-54).
- Committed in five slices on top of `e0eecd9`: `19b4929` harness, `a27761f` HAEO wire
  shapes, `2c9cf80` runtime, `ea76420` docs/verification, `f1ae86b` HAFO, `21ec9ce`
  references. Nothing pushed.

## Decisions (link ADRs)

- **OQ-026 decided, option A**: new capability `set_battery_charge_amps(A)`, allowed on
  `battery` only, bound as a numeric setpoint. Amends C-09, D06 §1 and ADR-0002. The
  deferred alternative `set_charge_power_kw` (kW + a declared site voltage) is recorded in
  the ADR amendment with its costs — site-measured voltage (208 vs 240 V is a 13 %
  misreport), integer-amp quantisation, and arithmetic in the fail-safe write path — and
  its revisit trigger: a second brand that speaks only kW, or a metered voltage that
  differs from nameplate.
- **A pack may be honestly read-only**: `read_only: true` with `bindings: {}` is legal,
  `read_only` plus a binding is an error, and a pack with neither is still an error —
  silence is never read as read-only (ADR-0022).
- **Fleetassistant never speaks a vendor protocol** (explained in session, ADR still to be
  written): the vendor integration is the transport, the pack is the brand contract, and
  the cloud app is orchestration over a versioned site API — never the device or control
  path (C-11/C-15). Owning a client requires three conditions, and even then it ships as
  its own integration. Not yet recorded as an ADR; `ADR-0026` is still the id reserved for
  the version-scheme decision.

## New facts / sources (F-IDs, S-IDs)

- F-084..F-085 percent fields; F-086..F-094 the completed run (verified end state,
  section keys, policy subentry, loop-only subentry update, `$/kWh` only, `entry.data`);
  F-095..F-097 the issue-registry APIs at both ends of the version range;
  F-098..F-102 HAFO; F-103 forecast staleness live; F-104..F-109 LuxPower.
- S-049 the live instance; S-050 the installed HAEO 0.5.0 source; S-051 the loader's
  percent conversion; S-052 the completed run; S-053..S-056 the issue registry at
  2026.1.1 / 2026.11.0 plus the repairs developer docs; S-057..S-060 HAFO;
  S-061 BeardedTech0o/ha-luxcloud.

## New or changed open questions (OQ-IDs)

- **OQ-024** (non-USD prices: HAEO reads only `$/kWh`) — open, needs a human.
- **OQ-025** (no published LuxPower cloud ToS, rate limits or versioning) — open, needs the
  vendor.
- **OQ-026** — **closed** (option A).
- **OQ-023** — `in-progress`: one catalogue entry exists, no hardware has been touched.
- Review rows added: RL-46 (policy list replaced wholesale), RL-47 (entity-id rename
  collision), RL-48 (one unit, one currency), RL-49 (flags on one manual run), RL-50 (the
  sweep path has no evidence), RL-51 (preflight noise), RL-52 (all evidence is simulated),
  RL-53 **closed**, RL-54 (HAFO never created on the VM), RL-55 (the pack has never met
  the integration).

## Blockers / needs human

- **The D04 / D02 gate.** Four items are worth a human call: RL-49, RL-50, RL-52, OQ-024.
- **The version scheme** (0.1.0a1 ladder + ADR-0026) and D01/D11/D12.
- **A commit for the current working tree**: the device-pack catalogue, the
  `set_battery_charge_amps` capability, and every ledger entry describing them are
  uncommitted (19 modified, 3 untracked). Nothing is pushed.
- **First real-site data** would come from installing LuxCloud on the VM and reading entity
  ids from the registry; it is the only way to move RL-52/RL-55 off "simulated".

## Next action (exact, for the next agent)

1. Ask the human for the gate verdict on D04/D02, presenting RL-49, RL-50, RL-52 and
   OQ-024 in one page.
2. If the human opens a LuxCloud account path, install it on the VM, read the real entity
   ids from the registry, and rewrite `device_packs/luxpower/pack.json` +
   `site_profiles/examples/luxpower_cloud_primary.json` (replace `..._replace_me_...`),
   then record the observed units and `p_battery` sign as facts and narrow RL-55.
3. Otherwise continue e13 S2 (recorded snapshots + replay) and e14 S2 (HAFO on the VM),
   neither of which needs the human.
