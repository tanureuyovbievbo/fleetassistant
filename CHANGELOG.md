# Changelog

All notable changes to this project are documented here. The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/). Versioning follows [Semantic Versioning](https://semver.org/). Integration releases use the same version as `manifest.json` (see D02).

## [Unreleased]

### Added
- First real device-pack catalogue entry (OQ-023): `device_packs/luxpower/pack.json` for
  LuxPower read through the LuxCloud cloud integration, with
  `site_profiles/examples/luxpower_cloud_primary.json`, facts F-104..F-109 and source S-061.
  It carries exactly **one** write — the inverter's AC charge current limit — and nothing
  else: the integration has no export-limit entity, and its two SOC numbers are cutoffs
  rather than a target. A pack may also declare `read_only: true` with no bindings at all;
  `read_only` together with a binding is rejected, and a pack with no bindings and no flag
  is still an error. Preflight announces such a pack as "read-only, nothing to command"
  rather than listing an empty capability set.
- New control capability `set_battery_charge_amps(A)`, allowed on `battery` only (OQ-026,
  option A; amends C-09, D06 §1 and ADR-0002). It is deliberately not `set_charger_amps`,
  which means an EV charger's pilot amps. The deferred alternative `set_charge_power_kw`
  and its revisit trigger are recorded in the ADR amendment.

### Changed
- The live test platform is a Docker container, not a virtual machine (2026-11-13). The
  HAOS 18.4 VirtualBox guest that hosted every Track B run up to 2026-11-10 was deleted; its
  `/config` — the fleetassistant, HAEO, LuxCloud and `ha_mcp_tools` installs, the stored
  config entries, the price sensors and the 51 MB recorder database — now runs unchanged in
  `homeassistant/home-assistant:latest` on `http://localhost:8123`. No integration code
  changed. `docs/ops/LIVE_TESTING.md` Track B is rewritten for `docker compose` (back up
  `./config` instead of snapshotting a VM; `docker cp` instead of `scp`), `VERSION_MATRIX.md`
  names the new instance, and `docs/updates/2026-11-13-docker-platform-migration.md` records
  the extraction and the two container-only fixes (Supervisor-only `hassio` entry removed,
  `.storage/http` `server_port` 80 → 8123).
- The updates index (`docs/updates/README.md`) is maintained again: every session entry
  from 2026-11-05 onward is listed with a one-line summary, so the newest row is the
  handoff note.
- `specs/state.yaml` no longer hides an entry: two `summary:` keys under one date were
  merged into separate list items, so YAML had silently dropped one 2026-11-08 record.

### Fixed
- A forecast that is old, or entirely in the past, is now reported instead of
  used silently: every forecast reference carries a `max_age` (2 h default) and
  is judged on the freshest signal its source publishes — `last_forecast_update`
  where it exists (HAFO does), the span of the points otherwise — raising
  `entity_forecast_stale` or `entity_forecast_expired` through the existing
  per-reference repair. A source that publishes no parseable times is not judged.
  Verified on the VM (F-103): an injected old `last_forecast_update` raised the repair
  and a fresh one removed it (RL-53, e14 S3, `docs/updates/2026-11-08-forecast-staleness.md`).
- Forecast sources are documented and one is source-verified: HAFO (domain `hafo`, MIT,
  HACS-default) publishes `[{"time", "value"}]` — the boundary key HAEO reads — and
  mirrors the source unit and device class, so its helper sensors are drop-in
  `forecast_entity` values. Recorded as F-098..F-102, S-057..S-060, with the D04
  forecast-source matrix, a LIVE_TESTING section, and `site_profiles/examples/hafo_forecasts.json`.
  Not yet run live: HAFO's only engine reads recorder long-term statistics, which the VM's
  `template` test bed does not produce (RL-54). New epic e14, and a new review row RL-53
  for the missing stale-forecast guard.
- New patch epic `e13-live-verified-parity` (release `R1a-live-parity`): the checks that
  pass on the simulated VM bed must pass unchanged on live-verified data — replayed
  real-site snapshots offline first, then a hardware bench — and every "verified"
  claim must carry its level (`simulated` / `replayed` / `bench` / `site`). Closes
  RL-49, RL-52 and half of OQ-023 when it lands.
- Every place that describes verification now states its scope: the live evidence is a
  Home Assistant VM with simulated `template` entities and a constant price, and no
  hardware (inverter, meter, battery, charger, thermostat) has ever been connected
  (RL-52; README, `docs/ops/LIVE_TESTING.md`, `docs/ops/VERSION_MATRIX.md`, the D04
  document, the fact ledger's live rows and OQ-023).
- A reference repair no longer outlives the profile that created it: the check reads the entry's own repairs from the issue registry and, on Home Assistant versions that have it, runs the documented issue refresh, so a repair for an entity that is no longer referenced is deleted on the next reload while a repair that is still valid keeps its issue id and its *ignored* state (RL-45, RL-50, F-095..F-097).
- **Every element payload now carries every declared section**, empty or not
  (F-086). HAEO wraps each non-empty section in `vol.Required`, so a battery with
  no pricing rules was rejected with `required key not provided at 'pricing'`; both
  the stored and the form payloads now list all sections of the field table, which
  is also what HAEO stores for an empty section (`{}`). Same run: the battery's
  `storage.initial_charge_percentage` is required with no default, so the field
  table and the profile schema now demand the starting SOC instead of never
  sending it.
- **Policy rules go through HAEO's own rule flow** (F-090). A policy element is not
  a normal subentry: HAEO keeps one `Policies` subentry per hub, its form accepts
  one rule per submission, and the stored data must carry `element_type` and
  `name` or the subentry is silently excluded from the model. `flows.upsert_policy`
  owns that subentry, `fields.policy_rule_payload`/`policy_rule_stored` render the
  two shapes, and the element diff skips it (RL-46).
- **Price sensors claim the entity id the plan references** (F-091). HAEO would not
  optimise because it was waiting on `sensor.fleetassistant_haos_vm_live_price_import`
  while Home Assistant had derived `…_live_test_price_import` from the entry title:
  a `suggested_object_id` is only a hint. The sensor now renames its registry entry
  to the id the compiled plan wrote (RL-47).
- **Price sensors publish `$/kWh`** (F-092). That literal is the only price unit
  HAEO 0.5.0 reads; a monetary device class forced `USD` and HAEO answered
  "supplied one in USD, which does not convert". Prices of a non-USD site are now
  labelled as they are read, not silently mislabelled, and OQ-024 tracks the gap
  (RL-48).
- **The hub diff reads the entry's data, not its options** (F-093). HAEO stores hub
  settings in the config entry's data and leaves `options` empty, so every reload
  reported `update_hub`; merging `{**data, **options}` makes a re-apply a `noop`
  (audit seq 76).
- **Subentry updates stay on the event loop** (F-089). `async_update_subentry` is
  loop-only and `hass.config_entries.subentries` has no `async_remove_subentry`, so
  `ha_port` schedules the call through the loop, tolerates a sync or an awaitable
  result, and raises a named `DriverError` when the subentry is gone.
- **Percentage fields are written as percentages again** (F-084, F-085,
  ADR-0018 amendment). A live element form rejected our efficiency with
  `MultipleInvalid: Value does not match any choice selector` because HAEO's
  `EFFICIENCY` selector only accepts 50–100; the cause is deeper than the form —
  HAEO stores `STATE_OF_CHARGE` and `EFFICIENCY` as percentages and divides by 100
  when it loads them. Writing `0.95` therefore meant 0.95 %, and `0.1` SOC meant
  0.1 % of capacity. `fields.tag_value("percent", ...)` now passes the profile value
  through unchanged, and the battery SOC fields (`initial_charge_percentage`,
  `min_charge_percentage`, `max_charge_percentage`), both efficiencies and the `ev`
  equivalents use it. F-053 and OQ-021 are marked superseded.
- **The two wire shapes HAEO needs, now rendered explicitly** (F-074, F-076,
  F-081). `payload()`/`options_data()` keep producing the tagged values HAEO
  stores (the diff depends on them); `ElementPlan.form_payload()` and
  `fields.form_value` produce the choose-selector data its *forms* accept, and the
  hub options flow gets `common.horizon` as `{"active_choice": ..., "preset"|"entity": ...}`.
  Element submissions no longer carry `element_type`, and `connection` goes over
  the wire as a plain participant name.
- `HubPlan.options_data` writes the whole hub schema (`common.horizon` plus all of
  `advanced`), because HAEO validates the full payload on submit and rejected a
  partial section with `InvalidData: Schema validation failed at 'common'` (F-073).
- An exception from the HAEO driver can no longer fail the config entry: the apply
  call is guarded and anything unexpected becomes a `blocked` report with a
  `haeo_apply_exception` repair, so prices and dispatch survive a bridge bug
  (RL-43).
- `AuditLog` no longer touches the filesystem on the event loop: it is built in the
  executor, `defer_writes=True` hands each write to a single worker thread (keeping
  the on-disk order identical to the hash chain), and `async_unload_entry` flushes
  pending writes before the entry goes away (RL-44).
- The live contract workflow could not have passed: it ran on Python 3.12, but HA
  `2026.1.1` requires `>=3.13.2` (F-066), and it never installed a test harness,
  so every `tests/contract/ha` test skipped and `tests/contract/haeo` failed on
  import. It now installs `pytest-homeassistant-custom-component==0.13.306` (the
  release that pins HA 2026.1.1, F-067) on Python 3.13, clones HAEO at the
  requested tag, installs HAEO's own declared requirements (F-071), and asserts
  that the installed HA, the installed harness and the matrix agree before it
  runs anything.
- The live HA tests placed the integrations in a `<repo>/ha-config` directory,
  which Home Assistant never scans. The harness's `hass` fixture uses the config
  directory inside its own package (F-070), so `tests/contract/ha/conftest.py` now
  links both integrations there and forces the rescan through
  `enable_custom_integrations` (F-069).
- `manifest.json` keys are sorted the way hassfest requires, and declare the integration
  categories (`energy.energy_prices`, `energy.solar_batteries`).
- `LICENSE` is the untouched Apache-2.0 text so licence scanners detect it; the edit-later
  note now lives at the top of `NOTICE` (RL-33).
- Dropped `async_setup`, which hassfest flags unless a module-level `CONFIG_SCHEMA` exists -
  and that import would break the "imports without Home Assistant" rule.

### Added
- **The live run completes: fleetassistant provisions HAEO** (F-094, S-052). On HA
  2026.11.0 with haeo@0.5.0 the integration created the hub plus grid, solar,
  battery, load and policy elements, published both price sensors, and HAEO
  optimised — `sensor.optimizer_status: success`, `sensor.optimizer_cost: 0.0`,
  duration ≈ 5.7 ms — with the next apply logging
  `{"operations": [], "status": "noop"}` (seq 76). Because a real instance now
  accepts the payloads end to end, `HAEO_SURFACE_LIVE_VERIFIED`,
  `ELEMENT_FIELDS_LIVE_VERIFIED`, `HA_PORT_LIVE_VERIFIED` and
  `FORECAST_FORMAT_VERIFIED` are `True`, `HaeoTypeMap.verified` follows
  `ELEMENT_FIELDS_LIVE_VERIFIED` instead of a hard-coded `False`, and the two live
  contract tests that asserted otherwise are no longer `xfail` (RL-49 records what
  that evidence is worth). Facts F-086..F-094 and source S-052; the run is
  `docs/updates/2026-11-08-live-vm-run-2.md`.
- Review register: RL-47 (the entity-id rename is uncovered offline and can collide),
  RL-48 (the price unit is HAEO's `$/kWh` only), RL-49 (four verification flags now
  rest on one manual VM run), plus OQ-024 for non-USD sites.
- **First live run against a real HAEO 0.5.0** (HAOS 18.4 / HA 2026.11.0 VM): the
  integration installs and loads, validates the profile, publishes both price
  sensors, and writes HAEO's hub options (`advanced.relax_infeasible: true` landed
  in HAEO's own entry). Element creation is blocked by a payload-shape bug. The
  run, its exact commands and its six findings are in
  `docs/updates/2026-11-08-live-vm-run.md`; `docs/ops/LIVE_TESTING.md` §5 is the
  operator's view of it. (Superseded by the completed run above.)
- Facts F-073..F-080 and sources S-049/S-050: HAEO's options flow validates the
  whole hub schema; horizon and element fields have *two* shapes (stored tagged
  value vs choose-selector wire value); element forms reject `element_type`; the
  element section keys; `Network has no primary cost` on an empty hub; HA 2026.11.0
  runs Python 3.14; a static list-of-dicts template attribute yields no entity.
- Review register: RL-39 (the `verified` flag is the only gate), RL-40 (partial hub
  options payload), RL-41 (stored vs wire shapes), RL-42 (`element_type` and flat
  element fields), RL-43 (`_apply_profile` is unguarded, so a driver exception
  fails the entry), RL-44 (`audit.py` blocks the event loop), RL-45 (stale
  reference repair never cleared).
- `docs/ops/LIVE_TESTING.md`: the three ways to test a fleetassistant install
  live — the offline preflight, the live contract run (setup, run, and how to read
  `xfail` vs XPASS vs `error`), and the VM run (snapshot, install HAEO, create one
  hub by hand, install the integration without a release tag, what a correct
  onboarding looks like, what a first apply must be watched for) — plus the
  rollback table and every fact it relies on.
- Review register: RL-35 (no test creates a HAEO hub, so the subentry test can
  never XPASS), RL-36 (the harness package is superseded upstream but load-bearing
  while the matrix stays on HA 2026.1.1), RL-37 (four of the five "live" HAEO
  tests assert our own constants and never contact HAEO), RL-38 (no automated test
  drives `apply_plan` against live HAEO).
- `custom_components/fleetassistant/brand/{icon,logo}.png`, required by HACS validation.
- CI now runs on every branch push, not only on `main` and pull requests.
- **Licence decided: Apache-2.0** (ADR-0023, closes OQ-003). `LICENSE` is the
  canonical Apache-2.0 text, `NOTICE` names Home Assistant (Apache-2.0) and HAEO
  (MIT) and states the absence of affiliation, `pyproject.toml` declares
  `license = "Apache-2.0"`, and `tests/unit/test_licensing.py` guards the text,
  the NOTICE, the no-affiliation claim, and that nothing upstream is vendored.
  The copyright holder is a deliberate blank placeholder and `LICENSE` carries a
  removable edit-later note (RL-33). The hosted fleet stays closed: Apache-2.0 has
  no network-service clause.
- Telemetry transport (`telemetry/transport.py`): `HttpSink`, `MqttSink`, a
  bounded `Spool` that drops the oldest envelope, and a `TelemetryPublisher` that
  validates every payload before sending, falls through sinks, spools failures,
  drains on the next cycle and reports depth. Runtime still builds no publisher
  (RL-30: no collector endpoint or credentials).
- Telemetry producer (`telemetry/producer.py`): envelopes are grouped per
  `(quality, source, authority)` so a commanded setpoint is never laundered into a
  measured value; dispatch rejections become flags, never zero metrics.
- Device packs (`device_packs/`, ADR-0022): data-only brand contracts with a
  per-capability entity binding and safety envelope. A cloud integration binding
  full authority is an error; an unverified or unsourced pack says so in the
  issue list.
- Commitments ledger wired into dispatch: `CommitmentsLedger.conflicts()` /
  `headroom()` and `Dispatcher._conflict()` refuse a dispatch that would deliver a
  capability another program already holds, audit it as `dispatch.refused`, and
  leave the devices untouched.
- Price repairs: `price_divergence` (worst period, both values, chosen value) and
  `price_degraded` (stale, fallback and missing period counts) (closes RL-22).
- Reference re-check: referenced entities are subscribed and re-validated on every
  state change (closes RL-24).
- Fleet allocation (`fleet/allocation.py`): merit order with availability,
  opt-out, comfort reserve, battery-life and share caps, simultaneous capacity from
  declared windows, `dispatch_delta` with hysteresis, bounded `feedback_trim`.
- `tools/preflight.py`: offline validate → compile → prevalidate → tariffs →
  references, human or JSON output, exit code 1 when blocked.
- `docs/ops/VERSION_MATRIX.md`: HA × HAEO × integration pins, the one (unverified)
  supported combination, the procedure that verifies it, and the per-tenant
  rollback table (D08 item 4).
- Dispatch loop (`dispatch.py`, ADR-0021): a plan older than 15 minutes is
  discarded, 30 minutes of optimizer silence writes the per-capability fail-safe
  **once** per outage, a good plan clears the lockout, and unloading the entry
  forces the fallback. Diagnostics expose the last ten outcomes; the audit chain
  records `dispatch.apply` / `dispatch.fail_safe`.
- `MappedPlanSource`: a plan is built from the entities each control names in
  `plan_entity`. A non-numeric state is skipped, never coerced to zero; a missing
  mapping produces a repair, not a guess at HAEO's entity ids (OQ-022).
- Options toggle `dispatch_enabled` (default off) and the `dispatch_failed_safe`
  repair, cleared automatically when a plan is applied again.
- `HaServiceAdapter.read_state` now reads the state machine through an injected
  reader and falls back to the last write only when the entity is missing or
  unreadable (closes RL-23; residual gaps RL-26..RL-28).
- Review register `docs/verification/REVIEW_LATER.md` (18 deliberate gaps, each with
  file, trigger and owner) plus `tests/unit/test_review_register.py`, which fails when
  a code reference `RL-xx` has no row or a row has no trigger/owner.
- Live write path behind the options flag `apply_haeo_plan` (default off):
  `runtime.py` runs `apply_plan` with `FlowHaeoDriver(HomeAssistantFlowPort(hass))`
  in an executor thread, stores the report on `SiteRuntime`, appends a `haeo.apply`
  audit record and raises/clears the `haeo_apply_incomplete` repair issue.
- `HomeAssistantFlowPort` bridges each flow call onto `hass.loop` and blocks, so the
  synchronous bridge driver can run outside the event loop; the driver accepts a
  blocking port (regression test `test_a_blocking_port_is_accepted`).
- Options flow toggle for provisioning, with description text; `SiteRuntime`
  diagnostics now expose the last apply's operations and issues.

### Added
- Setup-time verification of every entity a profile names (forecast sensors, price
  entities, calendars, control entities, the HAEO horizon sensor) with error/warning
  repairs instead of a plan that silently optimises against `unknown` (ADR-0020).
- Local-backed control adapters: `number`/`climate`/`switch` bindings driven through
  an injected service caller, so a gateway site can write export limits, battery
  targets, charger amps, thermostat setpoints and shed circuits (ADR-0020).
- `entity_id` and `scale` on profile controls, so a local control names the entity it
  drives and can convert our unit into the entity's unit.

### Added
- Published price sensors: one sensor per price input (`price_import`, `price_export`),
  carrying the compiled series in a HAEO-shaped `forecast` attribute plus the
  provenance of every period (ADR-0019).
- Dual tariff sources: `pricing/sources.py` merges a user-entered schedule with a
  cloud quote under a per-site authority (`cloud`, `user`, `user_unless_stale`),
  marks lapsed quotes `stale`, prefers a fresh secondary, and records every
  divergence with both values and the applied one.
- `CloudTariffSource`: an injected fetcher, a TTL cache and a request counter, so a
  vendor adapter (when one exists) cannot hide its quota from us (C-22).
- Profile keys `pricing.authority`, `pricing.cloud.stale_after_minutes` and
  `pricing.export.{currency_per_kwh,hour_multipliers}`, plus a `price_authority`
  options-flow selector.

### Added
- Charger modelling: `ev_charger` compiles to HAEO's `deferrable_load`
  (`schedule.window_calendar`, `power.max_power`, `deficit_price`/`overage_price`),
  with `window_calendar` now required by the site-profile schema (ADR-0016). HAEO's
  `ev` element, which models a vehicle, stays unused and recorded.
- Degradation pricing: a battery's `degradation_cost` compiles into a `policy`
  element whose rule prices the battery's discharge (`{source: [battery], target:
  ["*"]}`), because HAEO places a rule's price on the source's outbound edges for a
  single source and a wildcard destination (ADR-0017, F-056).
- Ratio conversion: HAEO's `*_percentage` fields are 0..1 ratios, so profile
  percentages leave as `value / 100` (F-052); the previous payload would have meant
  2000 % for a 20 % floor.
- `policy` payload support (`flat` keys on `ElementPlan`, `contracts.POLICY_*`) and
  policy pre-validation: `policy_rules_missing`, `policy_price_invalid`,
  `policy_connected`, plus rule endpoints checked for dangling names.
- Site-profile schema: element keys for the HAEO fields we now fill
  (`window_calendar`, `initial_soc_pct`, `import_price_entity`, `export_price_entity`,
  `deficit_price`, …).

### Added
- HAEO element field table (`haeo_bridge/fields.py`) recorded from the pinned v0.5.0
  schemas: tagged `entity`/`constant` values, section names (`power_limits`,
  `pricing`, `forecast`, `curtailment`, `storage`, `limits`, `efficiency`,
  `advanced`, `vehicle`, `charging`), and the required/optional key per element.
  Evidence: SOURCES S-021..S-028, FACTS F-040..F-049, `ELEMENT_FIELDS_LIVE_VERIFIED`
  still `False`.
- Topology renders into a per-element `connection` field (`connection_target`) with a
  synthesised `<system>_bus` junction per system; the driver no longer has connection
  read/write operations (ADR-0015).
- `haeo_bridge/prevalidate.py` learns `haeo_field_missing`, `element_unconnected`,
  `dangling_connection` (now also for a bad `connection` target) and the warning
  `profile_key_unmapped`, so a profile key with no HAEO field is reported instead of
  written.
- `pricing.compiler.price_entity_id()` and `compile_plan(price_entities=...)`: grid
  price fields are filled from the price sensors we publish, overridable per site.
- `contracts.NON_ELEMENT_SUBENTRY_TYPES`, `CONNECTIONS_ARE_ELEMENT_FIELDS`,
  `PRUNE_UNKNOWN_ELEMENTS` (False): HAEO's own switchboard junction is never deleted.

### Added
- HAEO flow driver (`haeo_bridge/flows.py`) that provisions hubs, elements and
  hub options by answering HAEO's config/options/subentry flows, plus its Home
  Assistant port (`haeo_bridge/ha_port.py`) which is the only module touching `hass`
  for HAEO writes. Live verification is still gated (`HA_PORT_LIVE_VERIFIED`).
- `DriverError` with stable issue codes, apply status `partial`, and a driver
  `preflight` hook so unsupported plans block before any write.


### Added
- e04 spike, source half: HAEO v0.5.0's configuration surface read from the pinned tag and recorded in `haeo_bridge/contracts.py`.
  - Hub creation data is sectioned (`common`/`advanced`) and its horizon is a tagged value (`{"value": "5_days"}` or `{"value": ["sensor.x"]}`); `relax_infeasible` is options-only and defaults to `False`.
  - Elements and connections are config **subentries** of the hub entry, not config entries. HAEO registers 13 element types; none is `meter`, `thermostat`, or `relay`.
  - Element field values are tagged `entity`/`constant` values; a forecast point names its boundary `time`.
  - Pre-validation now separates `haeo_type_unverified` (live gate), `haeo_kind_unmapped` (modelling gap), `haeo_type_unknown`, and `horizon_preset_unsupported`.
  - New offline regression suite `tests/unit/test_haeo_contract_surface.py`; live `xfail(strict=True)` tests reshaped to fail the moment a live instance confirms the surface.
  - Evidence: SOURCES S-007..S-016, FACTS F-015..F-030, OQ-002/006/007/009 narrowed, OQ-016/OQ-017 opened, ADR-0013 proposed, spike note in `specs/archive/spikes/`.
- v1 core implementation (pure Python, no Home Assistant required at import time):
  - `profile/` — versioned site-profile schema (v1) with codes for dangling references, HAEO-name leaks, capability/unit mismatches, and cloud-primary authority violations; JSON/YAML loader and migration hook.
  - `haeo_bridge/` — plan compiler, referential-integrity pre-validation, version pin gate, and an idempotent applier that diffs hubs/elements/connections. Element type names and hub option keys stay unverified, so applying is blocked by design (C-23).
  - `pricing/` — flat, TOU block, and dynamic-series providers; generic target/incentive overlays; compiler that emits forecast-series price inputs plus a required priced battery-degradation term.
  - `adapters/` — capability descriptors (limits, rate limit, hysteresis, consent, backing, authority, fail-safe), safety pipeline, and API-backed plus Modbus-backed stub adapters behind one contract.
  - `executor.py`, `audit.py`, `ledger.py`, `telemetry.py` — plan execution with staleness and fail-safe, SHA-256 hash-chained audit log, commitments ledger that rejects over-commitment, telemetry envelope v1 with dedupe and firm/estimated separation.
  - Home Assistant glue: `config_flow.py` (config + options), `runtime.py` (repairs on validation failure), `manifest.json` with zero pip requirements, `hacs.json`.
- Telemetry transport (`telemetry/transport.py`): `HttpSink`/`MqttSink` over injected
  callables, a bounded oldest-first `Spool`, and `TelemetryPublisher` that validates
  before sending, retries on 5xx/connection errors, falls through to the next sink on
  a 4xx, and reports spool depth (RL-30 partly closed: runtime does not wire it yet).
- Tests: 304 passing (schema examples and broken variants, bridge plan/apply/idempotency/version gate, element field table and connectivity, flow driver against a fake port, pricing, adapters, executor, ledger, telemetry, boundary probes).
- CI: `ci.yml` (ruff, boundary probes, pytest, hassfest, HACS validation, manifest pin check), `release.yml` (zip + release), `haeo-contract.yml` (manual live-HAEO contract run).

### Added
- Repository bootstrap: README, AGENTS.md (model-agnostic agent instructions), CONVENTIONS.md.
- Planning spine: `specs/` (state, release plan with epics e00–e12, execution status, product vision/scope/glossary, ADR-0001 to ADR-0010, tech-architecture plans).
- Documentation: project brief, constraints C-01 to C-24, deliverable stubs D01 to D12 with required outlines and acceptance criteria, facts ledger, sources register, open questions, update log.
- Agentic harness in `.pi/`: generic agent roles, project skills, and orchestration prompts.
- Placeholder directories for the integration, site profiles, rule packs, fleet services, and tests. No implementation code.

### Changed
- Review register: RL-23 closed; RL-26 (fail-safe is not a hardware net), RL-27
  (read-back has no quality flag) and RL-28 (fixed 60 s cadence) opened.
- **Efficiency units closed (OQ-021).** HAEO's segment computes `output = input *
  efficiency` and documents the field as a 0..1 ratio, while its own default is
  `95.0`. The bridge now always writes efficiency as a ratio (`92.5` → `0.925`,
  default `0.95`) instead of passing percentages through, and the site-profile
  validator rejects values outside 1..100 with a warning below 50 (F-057..F-060,
  ADR-0018, RL-19).
- Product renamed from HA-OPENDERMS (domain `openderms`) to fleetassistant (domain `fleetassistant`) to match the repository (ADR-0011). Resolves OQ-008.
### Added

- **Discovery-before-creation rule (ADR-0024, C-25).** Every write path must read
  the target first, adopt a pre-existing element instead of adding a second one,
  and delete only subentries our own previous plan declared. Enforced by a
  `strict` xfail in `tests/unit/test_ha_driver.py` that fails today because the
  plan still synthesizes its own `<system>_bus` beside HAEO's switchboard.

### Changed

- **Connected elements now target HAEO's own switchboard junction** (ADR-0025).
  The plan carries a symbolic `HUB_SWITCHBOARD` that `FlowHaeoDriver` resolves from
  the hub's subentries at apply time; the synthetic `<system>_bus` junction is gone,
  so a hub has one centre instead of two. Junction subentries are marked unmanaged
  so the no-prune diff leaves them alone, and `preflight.py` prints `<hub
  switchboard>` rather than a fabricated name. Closes OQ-018 (decision), RL-09, RL-34.

