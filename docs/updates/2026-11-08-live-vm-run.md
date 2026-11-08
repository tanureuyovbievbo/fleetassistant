# 2026-11-08 — live VM run

| Field | Value |
|-------|-------|
| Role(s) | engineer / source-verifier |
| Model(s) used | pi agent session (traceability only) |
| Epic / deliverable | e04 / D04 (live gate for the HAEO bridge) |

## Done

- **Access.** Reached a real Home Assistant OS 18.4 VM (VirtualBox, `192.168.1.7`).
  The guest had no SSH; installed and configured HAEO's neighbour `core_ssh`
  through the Supervisor API (`POST /addons/core_ssh/options` wrapped as
  `{"options": {...}}` with `authorized_keys`, `apks`, `server.tcp_forwarding`, then
  a separate `{"network": {"22/tcp": 22}}` call — without the mapping the server
  refuses to start). Transfers host→VM via a small node static server on
  `192.168.1.5:8000`; `python -m http.server` is silently blocked by two inbound
  **Block** rules for `python.exe` on the Windows *Public* profile.
- **Install.** Copied `custom_components/fleetassistant` into
  `/homeassistant/custom_components` (39 `.py` files); HA logged
  `We found a custom integration fleetassistant`, `ha core check` passed.
- **Environment** (the pinned stack, live): HA `2026.11.0`, Python 3.14 in the
  container, HAEO `0.5.0` from HACS.
- **Test bed.** Template sensors `sensor.live_load_forecast` (1.1 kW) and
  `sensor.live_pv_forecast` (4.48 kW), each carrying a 48-point `forecast`
  attribute; profile `site_profiles/examples/haos_vm_live.json` (grid, solar,
  battery, load; no `meter` — HAEO 0.5.0 has no such element).
- **Options without the UI.** The REST options flow returns 500 for a
  programmatic create, so the entry's options were set by stopping core and
  rewriting `.storage/core.config_entries` (backup kept).
- **Result of the run.** Profile accepted; both price sensors published
  (`import = 0.31 USD/kWh, flat, 49 points`; `export = 0.0, no_export_value`);
  the hub write **succeeded** (HAEO's hub entry gained
  `advanced.relax_infeasible: true`); the first element write **failed** on
  `InvalidData: Schema validation failed at 'element_type'`.
- **Six defects and one class of bug recorded** (RL-39..RL-45): the partial hub
  options payload, the stored-vs-wire shape conflation for horizon and element
  fields, `element_type` in the element payload, an unguarded `_apply_profile`,
  blocking file I/O in the event loop, and a stale reference repair.

## Decisions (link ADRs)

- None. The payload-shape work is an implementation bug against ADR-0015, not a
  new decision — but ADR-0015's field table needs a second column: *stored shape*
  and *flow shape*. That edit is part of the fix, not a new ADR.
- The VM copy was patched (three `*_LIVE_VERIFIED` flags, `verified=True`,
  `options_data()` full payload) and those patches are **not** in this repository.
  The repo still sends the old shapes; nothing here claims otherwise.

## New facts / sources (F-IDs, S-IDs)

- F-073 hub options flow validates the whole schema.
- F-074 horizon stored shape vs `HorizonSelector` wire shape.
- F-075 element forms reject `element_type`; type comes from the flow handler.
- F-076 element fields are `NormalizingChooseSelector` values.
- F-077 element section keys and top-level fields.
- F-078 HAEO raises `Network has no primary cost` on an empty hub.
- F-079 HAOS 18.4 / HA 2026.11.0 runs Python 3.14; the add-on has no python3.
- F-080 static list-of-dict template attributes produce no entity.
- S-049 the live instance, S-050 the installed HAEO 0.5.0 source.

## New or changed open questions (OQ-IDs)

- OQ-002 — wire shapes now live-confirmed; element creation still unproven.
- OQ-006 — `relax_infeasible` round-trip **confirmed live** (hub data changed).
- OQ-009 — the subentries flow is not reachable over REST (500); the in-process
  flow API is the working path.

## Blockers / needs human

- None for the next step: fixing RL-40..RL-42 is ordinary work.
- Human decision still pending from the previous session: the version scheme
  (ADR-0026) and D01/D11/D12.

## Next action (exact, for the next agent)

1. Split each field into `stored` and `flow` renderings: add `flow_value()` next
   to `tag_value()` in `haeo_bridge/fields.py`, and make `HubPlan.options_data()`
   emit `{"active_choice": ...}` for the horizon plus the full advanced section.
2. Drop `CONF_ELEMENT_TYPE` from `element_payload()` and map our section keys to
   HAEO's (`pricing`, `power_limits`, `storage`, `limits`, `forecast`,
   `efficiency`, `curtailment`) — F-077.
3. Guard `_apply_profile` so any exception becomes a `blocked` report plus a
   repair (`RL-43`), and move `AuditLog` I/O off the loop (`RL-44`).
4. Re-run the VM apply with the same profile; expect either element creation or
   a new, narrower schema error — record it the same way.
