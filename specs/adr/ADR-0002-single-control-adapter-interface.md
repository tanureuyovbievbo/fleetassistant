# ADR-0002 — Single control-adapter interface for all device access

| Field | Value |
|-------|-------|
| Status | accepted, amended 2026-11-08 (seven capabilities) |
| Date | 2026-11-05 |
| Source | Project brief |
| Constraints | C-09, C-12, C-15, C-18 |

## Context
Safety, consent, audit, and authority tiers must apply to every device write without exception.

## Decision
All device access goes through one interface: `set_export_limit`, `set_battery_target`, `set_battery_charge_amps`, `set_charger_amps`, `set_thermostat_setpoint`, `set_charging_schedule`, `shed_circuit`. Each capability has a descriptor with min/max, rate limit, hysteresis, consent, backing (`api`/`local`), and authority tier. API adapters come first and Modbus adapters later, with the identical contract.

## Amendment (2026-11-08) — a battery's charge-current limit gets its own verb

OQ-026: the first real device pack (LuxPower, through LuxCloud) exposes exactly one clean
write — the inverter's AC charge current limit in amperes (F-107). The set had no room for
it. `battery` allowed only `set_battery_target` (a SOC target; LuxCloud offers cutoffs) and
`set_export_limit` (no such entity exists), and `set_charger_amps` means an EV charger's
pilot amps — a limit the EVSE imposes on the vehicle, with its own loop, hysteresis and
fail-safe direction. Reusing it would have put a wrong meaning in the audit trail.

Added: **`set_battery_charge_amps(A)`**, allowed on `battery` only, bound like a numeric
setpoint (`number.set_value`). The unit is the device's own, so nothing is converted and an
installer can read the fail-safe value (`0 A` = stop diverting grid power into the battery).

Considered and deferred: **`set_charge_power_kw`** (kW, `battery` + `ev_charger`, one verb,
converted to amps through a declared site `electrical` block). Deferred because the voltage
is a site measurement, not a nameplate constant (208 V vs 240 V is a 13 % misreport), the
device quantises to integer amps (3.0 kW → 13 A → 3.12 kW on read-back, so hysteresis and
the audit would live in different units), and the arithmetic would land in the fail-safe
write path. Revisit when a second brand speaks only kW, or a site's metered voltage differs
from nameplate; the guard test is
`test_every_bindable_capability_is_one_the_adapter_layer_can_write` together with
`tests/schema/test_profile_schema.py::test_a_battery_may_cap_its_own_charge_current_but_a_charger_may_not`.

## Consequences
Adding a vendor means adding an adapter and nothing else. A boundary check in CI enforces that no other module writes to a device. Every write passes through one safety pipeline and emits an audit record.

## Rejected alternatives
- **Direct service calls from automations or the executor:** there is no central safety pipeline and no audit.
- **One interface per vendor:** there is no shared contract test suite, and safety behavior differs per vendor.
