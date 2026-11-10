# 2026-11-08 — luxpower-catalogue

| Field | Value |
|-------|-------|
| Role(s) | architect, source-verifier, engineer |
| Model(s) used | claude-opus-4-5 (traceability only) |
| Epic / deliverable | e04 (device packs, ADR-0022), OQ-023 |

## Done

- Added the **first real device-pack catalogue entry**: `device_packs/luxpower/pack.json`
  for LuxPower read through the LuxCloud HACS integration, plus
  `site_profiles/examples/luxpower_cloud_primary.json` (preflight: `READY`, 1 hub,
  5 elements, 1 control, 49 price points each side).
- Verified the integration from its own source (not its README): domain `luxcloud`,
  `iot_class: cloud_polling`, 30 s poll, `requirements: []`, v1.0.1 MIT; read surface
  `p_pv`/`p_battery`/`p_grid`/`p_load` (W), `soc` (%), five daily kWh counters; entity ids
  embed the inverter serial. See F-104..F-107, S-061.
- Taught device packs to be honestly **read-only**: `read_only: true` with `bindings: {}`
  is now valid, `read_only` plus any binding is an error, and a pack with no bindings and
  no flag still fails. `DevicePack.read_only` is carried through, `controls_from_pack`
  renders nothing for such a pack, and preflight says "read-only, nothing to command".
- Tests: six in `tests/unit/test_device_packs.py` (catalogue is read-only, no controls,
  read-only pack validates, read-only + binding rejected, missing bindings still an error,
  sources fetched) and one updated in `tests/unit/test_preflight.py` (the catalogue entry
  is announced with `verified=False`). Suite `349 passed, 7 deselected`; ruff clean.

## Decisions (link ADRs)

- **LuxPower is catalogued but not commanded.** A pack may describe a brand we can read
  and not write (ADR-0022: the pack is the contract, the integration is the transport).
  Writing a binding we cannot honour would put a lie in the audit trail.
- **Refused three tempting bindings.** No `set_export_limit` (the integration has no such
  entity); no `set_battery_target` (its two SOC numbers are cutoffs — a floor and a
  ceiling — so a target would invert the optimizer's intent); no `set_charger_amps`
  (our vocabulary means an EV charger's pilot amps, and the schema allows it on
  `ev_charger` only). The third becomes OQ-026.
- **The first real site is read-only by construction.** `cloud_primary` + `coarse`
  authority + a read-only pack means a LuxPower profile cannot dispatch today, which is
  the correct default for a cloud API nobody has characterised (C-12, C-18, C-24).

## New facts / sources (F-IDs, S-IDs)

- F-104 integration shape; F-105 read surface (and that no sensor carries a forecast
  attribute); F-106 serial-derived entity ids; F-107 writable surface + the two absences;
  F-108 **UNVERIFIED**: no published LuxPower cloud terms, rate limits or versioning.
- S-061 `BeardedTech0o/ha-luxcloud` (cloned 2026-11-08), with the inspected file list.

## New or changed open questions (OQ-IDs)

- **OQ-023** moved to `in-progress` with the first entry recorded (read-only).
- **OQ-025** new: LuxPower cloud ToS / rate limits / versioning — open, needs the vendor.
- **OQ-026** new: our capability vocabulary has no battery AC-charge-current limit.
- **RL-55** new: the pack and its profile have never met a live instance; placeholder
  ids must be replaced from a registry before anything binds (C-23).

## Blockers / needs human

- OQ-026 is a **capability-set decision** (C-09 / D06 §1), not a code detail: add
  `set_battery_charge_amps` (battery-only) or a shared `set_charge_power_kw` (battery and
  charger). Until it is decided, the LuxPower pack stays read-only.
- OQ-025 needs a request to LuxPower; until answered the pack's `tos_note` says so.

## Next action (exact, for the next agent)

Run the pack against a live integration when one exists: install `luxcloud` on the
operator VM, add the integration with a viewer account, dump `/api/states` + the entity
registry, replace every `..._replace_me_...` id, and record the observed units, signs and
cadence as F-IDs (RL-55). Then ask the human to close OQ-026 before any binding is added.

## Amendment (same day) — OQ-026 decided, the pack gains its one write

- The human chose **option A**: a new capability `set_battery_charge_amps(A)`, allowed on
  `battery` only, bound as a numeric setpoint. Amends C-09, D06 §1 and ADR-0002 (a new
  "Amendment (2026-11-08)" section, with the deferred `set_charge_power_kw` alternative,
  its costs — site-measured voltage, integer-amp quantisation, arithmetic in the fail-safe
  path — and its revisit trigger).
- Code: `CAPABILITY_UNITS` / `ALLOWED_CAPABILITIES` (`profile/schema.py`),
  `BINDABLE_CAPABILITIES` (`device_packs/__init__.py`),
  `BINDING_BY_CAPABILITY` (`adapters/ha_services.py`, a `NumberBinding`).
- The LuxPower pack is **no longer read-only**: one binding on
  `number.luxpower_replace_me_ac_charge_current`, 0-80 A, step-derived hysteresis 2 A,
  2 writes/min (matches the 30 s poll), `consent_required: true`, `backing: api`,
  `authority: coarse`, `fail_safe_value: 0` (stop diverting grid power into the battery —
  the direction that cannot cause a surprise import). The profile declares the matching
  control, so preflight now reports `1 control(s)`.
- Tests: the two catalogue tests were rewritten (one binding, a coarse control renders),
  plus `test_a_battery_may_cap_its_own_charge_current_but_a_charger_may_not` (schema) and
  `test_a_battery_charge_limit_is_a_number_write_not_a_charger_write` (adapter map).
- Facts/questions: F-109 (integer amperage 0-80, step 1) added; OQ-026 closed as option A;
  RL-55 extended to cover the write side — the binding has never met a live integration.
- Residual: the pack is still `verified: false`, and its entity id is still a placeholder
  until a real registry is read (C-23).
