# Live testing — Docker instance and CI

The offline suite (`python -m pytest -q`) proves the core logic without Home
Assistant. `tools/preflight.py` proves a site profile compiles. Neither proves
that HAEO accepts what the bridge writes. Only two things do:

| Track | What it proves | Writes to a device? |
| --- | --- | --- |
| **A. Live contract run** (`pytest -m live`) | HAEO's surface and our flow port behave as recorded, in a throw-away Home Assistant runtime | no |
| **B. Instance run** (this document, part 3) | the integration loads, onboards and publishes in a real instance | no, while `apply_haeo_plan` is off |
| **C. First real apply** (part 4) | a compiled plan provisions HAEO through HAEO's own flows | HAEO config only; devices only once `dispatch_enabled` is on |

Both tracks are needed. A green contract run with no instance run leaves the HA glue
(the config flow, the repair issues, the price sensors) unproven; an instance run
without a contract run exercises a bridge whose facts are still guesses.

**Platform (changed 2026-11-13).** Track B runs in a Docker container, not a virtual
machine. `C:\Users\Aft3rmath\homeassistant\docker-compose.yml` starts
`homeassistant/home-assistant:latest` with `8123:8123` and `./config:/config`; that
`./config` is the `/config` carried over from the now-deleted HAOS 18.4 VM, so the
fleetassistant, HAEO, LuxCloud and `ha_mcp_tools` installs and every stored entry came
with it (see `docs/updates/2026-11-13-docker-platform-migration.md`). Where the steps
below say "VM", read "the container", and where they say "snapshot", back up `./config`.

**Scope of this evidence: simulated data only.** Every run described in this file used
synthetic entities — Home Assistant `template` sensors over hand-written numbers (a flat
load, a flat PV series, a constant grid price) and a profile that references nothing else.
No real inverter, energy meter, battery, charger, heat pump or thermostat has ever been
connected, no vendor cloud API has been called with real credentials, and no device pack
has been verified against hardware. That instance proves the Home Assistant ↔ HAEO seam; it
says nothing about a physical site (RL-52).

## Pinned stack

| Layer | Value | Why this value |
| --- | --- | --- |
| Home Assistant | `2026.1.1` | `hacs.json`, and HAEO's own `hacs.json` (F-071). Needs Python >= 3.13.2 (F-066) |
| HAEO | `v0.5.0` | `SUPPORTED_HAEO_VERSIONS` in `custom_components/fleetassistant/const.py` |
| HAEO requirements | `highspy>=1.15.1`, `numpy>=2.3.2` | HAEO's manifest (F-071); the Supervisor installs them on a real HAOS host |
| Test harness | `pytest-homeassistant-custom-component==0.13.306` | the release that pins `homeassistant==2026.1.1` (F-067) |
| Python for the harness | 3.13 | what the workflow uses; matching CI keeps a version difference out of the explanation |

Do not widen any of these on the strength of a changelog. `docs/ops/VERSION_MATRIX.md`
records what is supported and how a new combination earns a row.

## 1. Offline preflight (always first)

Cheap, and it removes the schema/topology errors before you blame HAEO.

```powershell
cd C:\Windows\System32\fleetassistant
python -m pip install pytest pyyaml ruff
python -m pytest -q
python tools/check_boundaries.py
python tools/preflight.py site_profiles/examples/solark_gateway_primary.yaml
```

Exit code 0 from `preflight.py` means the profile is structurally applyable. It
does **not** mean the site will converge — that needs Track A or B.

## 2. Track A — the live contract run

### Set up once

```powershell
cd C:\Windows\System32\fleetassistant
py -3.13 -m venv .venv-live
.\.venv-live\Scripts\Activate.ps1
pip install "pytest-homeassistant-custom-component==0.13.306" pytest pyyaml
git clone --depth 1 --branch v0.5.0 https://github.com/hass-energy/haeo haeo-src
# HAEO's declared requirements, exactly as its manifest asks for them:
pip install "highspy>=1.15.1" "numpy>=2.3.2"
```

`haeo-src` is gitignored scratch space. On Linux or macOS use
`python3.13 -m venv .venv-live && . .venv-live/bin/activate` and the same pip
lines.

### Run

```powershell
$env:HAEO_VERSION = "0.5.0"
python -m pytest -q tests/contract -m live
```

`-m live` is required: `pyproject.toml` defaults to `-m 'not live'`, and the live
tests skip themselves unless `HAEO_VERSION` is set.

No config directory is needed. `tests/contract/ha/conftest.py` links `haeo` and
`fleetassistant` into the directory the `hass` fixture actually scans, which is
inside the harness package (F-070) — building a `<repo>/ha-config` folder and
running pytest from the repo, as the first version of the workflow did, does
nothing. Set `HAEO_SRC` if your checkout lives elsewhere.

### Read the result

| You see | Meaning | Action |
| --- | --- | --- |
| `xfail` | the fact is still unverified | nothing; this is the expected state |
| `failure` on an `xfail(strict=True)` test | **XPASS**: the fact now holds | part 4, step 1 |
| `error`, "no HAEO checkout at …" | harness misassembled | clone the tag, or set `HAEO_SRC` |
| `error`, fixture `hass` not found | harness not installed | `pip install pytest-homeassistant-custom-component==0.13.306` |
| `skipped`, "async def functions are not natively supported" | `asyncio_mode` lost | confirm `pyproject.toml` still sets `asyncio_mode = "auto"` |
| `AssertionError` in "Assert the stack matches the pinned matrix" (CI) | harness and matrix disagree | install the harness release built for the matrix HA, or move the matrix deliberately |

The suite is **green-as-designed while every live fact is still unverified**. A
wholly green run is not evidence that the stack works.

Two known limits of Track A, recorded as RL-35 and RL-38:

- Nothing in the suite creates a HAEO hub, so
  `test_port_creates_an_element_subentry` cannot pass yet.
- The suite drives the flow port, not `apply_plan`. A full plan reaching a live
  hub is proven by Track B/C, by hand.

## 3. Track B — the instance run

### 3.1 Back up the config first

The rollback table in `docs/ops/VERSION_MATRIX.md` assumes you can return to a known
state, and the first apply edits HAEO's config entries. In Docker that state is the
config directory:

```bash
docker compose -f C:/Users/Aft3rmath/homeassistant/docker-compose.yml stop
cp -a C:/Users/Aft3rmath/homeassistant/config C:/Users/Aft3rmath/homeassistant/config-before-run
docker compose -f C:/Users/Aft3rmath/homeassistant/docker-compose.yml up -d
```

### 3.2 Install HAEO

Install HAEO v0.5.0 through HACS (custom repository, tag `v0.5.0`) or copy
`custom_components/haeo` into the config directory. Then open HAEO's own UI and create
**one hub by hand**.

Why by hand: `test_port_creates_an_element_subentry` assumes a hub exists, and
ADR-0024 (discovery before creation) means fleetassistant reads HAEO's state
before it writes any. Home Assistant installs `highspy`/`numpy` from HAEO's manifest by
itself in both a container and on HAOS (F-071); the Container image is musl-based and
points pip at HA's musllinux wheel index, so the sdist never has to build. If the install
is refused, `docker exec homeassistant pip install highspy numpy` is the manual fallback.

### 3.3 Install fleetassistant

There is no `v*` tag in this repository yet (`git tag -l` is empty), so there is
no release asset for HACS to download. Copy the folder instead:

```bash
# from the repo root, into the running container's config directory
docker cp custom_components/fleetassistant homeassistant:/config/custom_components/fleetassistant
docker exec homeassistant ha core check
docker restart homeassistant
```

Home Assistant only looks in `<config directory>/custom_components/<domain>`
(F-069). `<config directory>` is `/config` inside the container, which is
`C:\Users\Aft3rmath\homeassistant\config` on the host. Restart Home Assistant, then
**Settings → Devices & Services → Add integration → fleetassistant**.

The form asks for `site_name`, `site_id` and `deployment_profile`
(`cloud_primary` | `gateway_primary`) — `config_flow.py`. YAML setup is not
supported (C-05).

### 3.4 What a correct onboarding looks like

| Signal | Where | Notes |
| --- | --- | --- |
| one config entry, no setup error | Settings → Devices & Services | the default profile is intentionally valid-but-placeholder (`site.py:default_profile`) |
| a repair issue about placeholder entity ids | Settings → Repairs | expected: `sensor.replace_me_load_forecast` is a placeholder |
| price sensors exist with pinned object ids | Developer Tools → States | `sensor.py` pins them; renaming one breaks the plan's literal reference (RL-21) |
| an audit file appeared | `/config/fleetassistant/audit_<entry_id>.jsonl` | append-only, hash-chained; the cheapest way to see what the integration did |
| nothing written to HAEO yet | HAEO's UI | `apply_haeo_plan` is off and the live constants are false, so `apply_plan()` reports `blocked` before any flow call |

Then load a real profile: entry → **Configure** → paste the profile JSON into
`profile_json` (`site_profiles/examples/tesla_cloud_primary.yaml`,
`solark_gateway_primary.yaml`, `multi_hub_adu.json`). Leave `apply_haeo_plan` and
`dispatch_enabled` off for this pass.

### 3.5 What to look at if it fails

Filter the log on `custom_components.fleetassistant`, read the newest
`/config/fleetassistant/audit_*.jsonl` record, and check Repairs. A `blocked`
apply with a version or surface reason is the fail-closed path working (ADR-0012),
not a bug: it means a `*_LIVE_VERIFIED` constant is still false.

## 4. Track C — the first real apply

Only after Track A shows XPASS on the relevant tests.

1. **Flip the flags in one commit**: `HAEO_SURFACE_LIVE_VERIFIED`,
   `ELEMENT_FIELDS_LIVE_VERIFIED` (`haeo_bridge/contracts.py`),
   `HA_PORT_LIVE_VERIFIED` (`haeo_bridge/ha_port.py`). Delete the `xfail` markers
   that guarded them in `tests/contract/haeo/test_live_haeo.py` and
   `tests/contract/ha/test_live_ha_port.py` — a strict xfail turns red the moment
   its assertion starts holding, so leaving them in makes the suite permanently
   failing. Record the run in `docs/verification/` and add the matrix row with a
   date.
2. **Apply in the VM**: entry → Configure → `apply_haeo_plan` on → reload. Watch
   HAEO's config entries appear from HAEO's own flows (`ADR-0014`); fleetassistant
   never writes HAEO storage.
3. **Only then** consider `dispatch_enabled`, and expect vendor device packs to be
   unverified (OQ-023).

First-apply watch list:

| Item | Why |
| --- | --- |
| OQ-018 / RL-09 | does HAEO accept a translated switchboard name as a connection target? |
| RL-10 | elements removed from a profile are never pruned; delete them in HAEO by hand |
| RL-21 | renaming a price sensor silently breaks the plan's literal reference |
| ADR-0025 | elements target HAEO's own switchboard junction; we create no junction |

## 5. The live run — what actually happened (2026-11-08)

Run on a VirtualBox VM: HAOS 18.4, HA `2026.11.0`, HAEO `0.5.0`, fleetassistant
installed by hand. Every entity in the profile was a `template` sensor over
simulated values, and the price was a constant — no hardware was involved (see the
scope note at the top). Narratives: `docs/updates/2026-11-08-live-vm-run.md` (first
attempt) and `docs/updates/2026-11-08-live-vm-run-2.md` (the completed run).

**It now provisions HAEO end to end.** The integration creates the hub, five
elements and a policy rule through HAEO's own flows, publishes the two price
sensors HAEO reads, HAEO optimises, and re-applying is a `noop`.

| Step | Result |
| --- | --- |
| install + restart | `We found a custom integration fleetassistant` — loads, `ha core check` clean |
| profile + references | accepted; `sensor.fleetassistant_haos_vm_live_price_import = 0.31 $/kWh` (49 points), export `0.0` |
| hub write | **succeeded** — `common.horizon` + all of `advanced`, `relax_infeasible: true` |
| element writes | **succeeded** — `network`, `junction`, `grid`, `solar`, `battery`, `load`, `policy` subentries exist |
| HAEO optimise | **succeeded** — `sensor.optimizer_status: success`, cost `0.0 $`, duration ≈ 5.7 ms |
| second apply | **noop** — `{"operations": [], "status": "noop"}` at audit seq 76 |

Six defects stood between "it loads" and "it provisions", and each one is now a
regression we know how to read (F-086..F-094):

1. **Two payload shapes per field.** HAEO *stores* tagged values
   (`{"type": "entity", "value": [...]}`) but its *forms* take choose-selector
   wire data (`{"active_choice": "entity", "entity": [...]}`). Every form
   submission therefore failed one schema error at a time: `'common'` →
   `'common.horizon'` → `'element_type'` (F-073..F-077, RL-40, RL-41, RL-42).
2. **Every declared section must be sent, even an empty one**, and a battery must
   carry `storage.initial_charge_percentage` (F-086).
3. **Percentages are percentages.** SOC and efficiency are stored 0–100 and
   divided by 100 only when HAEO loads them; the form refuses anything outside
   50–100 for efficiency (F-084, F-085).
4. **A policy element is one shared `Policies` subentry**, one rule per
   submission, and its data must repeat `element_type` and `name` or HAEO drops
   it silently (F-090, RL-46).
5. **The price sensor must own the exact entity id the plan wrote**, and publish
   `$/kWh`; a `suggested_object_id` is only a hint, and a monetary unit is
   rejected (F-091, F-092, RL-47, RL-48).
6. **Hub settings live in the entry's data, not its options**, so a diff that
   reads `entry.options` reports a change forever (F-093).

Fixed along the way and worth knowing about: a driver exception used to fail the
entry rather than block the apply (RL-43), `AuditLog` wrote to disk on the event
loop (RL-44), and a stale reference repair survived a profile swap (RL-45, closed
2026-11-08 — the repair lifecycle below is the acceptance check for it).

To reproduce from a fresh VM: `docs/updates/2026-11-08-live-vm-run-2.md` records
the channel (core_ssh over SSH, a node static file server for transfers,
`.storage/core.config_entries` for options because the REST options flow returns
500) and the exact deploy loop used for every fix.

### Repair lifecycle (RL-45)

The reference repairs have to follow the profile, so check all three halves:

1. Break one reference: `POST /api/states/sensor.live_pv_forecast` with `{"state": "unavailable"}`,
   then reload the entry (`POST /api/services/homeassistant/reload_config_entry` with its `entry_id`).
   Expect one repair `…_reference_sensor_live_pv_forecast` (WebSocket `repairs/list_issues`).
2. Reload again while it stays broken: the same issue id must survive (a valid repair is never
   deleted, so a user who ignored it keeps that choice).
3. Restore the sensor (`POST /api/services/template/reload`) and reload once more: the repair must
   be gone, and both config entries must stay `loaded`.

A repair that outlives the profile that created it is RL-45 again; a repair that disappears and
reappears on every reload means the refresh/`ignore` semantics regressed (RL-50 explains why two
code paths exist for this).

## What the next patch must add (e13)

The runs in this file are level `simulated`: synthetic entities, constant price, no
hardware. The follow-on epic — `specs/epics/e13-live-verified-parity/epic.md` — turns that
into a ladder instead of a caveat, and the checks do not change:

| Level | Data | Where it runs |
| --- | --- | --- |
| `simulated` | `template` sensors over hand-written values (today) | this VM run |
| `replayed` | recorded snapshots of a real site, replayed offline | `pytest`, no hardware |
| `bench` | real device entities on one local bench | this document, one more section |
| `site` | a live customer site | later |

The rule the patch enforces: the same checks — schema, preflight, compile, pre-validate,
references, tariffs, payload shapes — must pass on `replayed` data exactly as they pass on
`simulated` data, and the report must print the level beside every PASS. A level is
invalidated by a Home Assistant, HAEO or device-pack version bump; nothing in a future
"verified" claim should be a boolean a human edits.

### Forecast sources and HAFO

The test bed uses `template` sensors, so its forecasts are simulated like
everything else here (RL-52). HAFO (`https://github.com/hass-energy/hafo`)
is the first external forecast source we have read: it publishes
`[{"time", "value"}]`, exactly the key HAEO reads, and mirrors the source
unit. It has not been run on the VM, for a concrete reason — its only engine
(`historical_shift`) reads recorder long-term statistics (F-101), and a
`template` sensor without `state_class` has none, so the helper would publish
an empty forecast and our reference check would reject it
(`entity_no_forecast`).

To exercise it here later: give the source sensor a `state_class`, let
statistics accumulate for at least `history_days`, create a HAFO helper over
it, point `forecast_entity` at the helper, and expect the profile horizon to
be no longer than the helper's output (e14 S2).

## Rollback

One layer at a time, never all four (`docs/ops/VERSION_MATRIX.md`):

| Failure | Rollback |
| --- | --- |
| the bridge cannot provision HAEO | set `apply_haeo_plan` off; HAEO keeps its last applied plan |
| fleetassistant regresses | install the previous zip; the config entry and profile are untouched |
| HA Core upgrade breaks something | restore the snapshot; roll the image, not the integration |
| a device integration disappears | the pack binds nothing, `control_unbound` is raised, the site runs optimizer-only |

## Sources

Facts used here are recorded in `docs/verification/FACTS_LEDGER.md`:

| Fact | Claim |
| --- | --- |
| F-066 | HA 2026.1.1 requires Python >= 3.13.2 |
| F-067 | `pytest-homeassistant-custom-component==0.13.306` pins `homeassistant==2026.1.1` |
| F-068 | the harness package is superseded upstream by `pytest-homeassistant`, which only ships for HA >= 2026.11.0 / Python >= 3.14.2 |
| F-069 | HA loads custom integrations from `<config directory>/custom_components/<domain>` |
| F-070 | the `hass` fixture's config dir is the harness package's `testing_config`; `enable_custom_integrations` rescans it |
| F-071 | HAEO v0.5.0 declares `highspy>=1.15.1` and `numpy>=2.3.2`, and pins `homeassistant: 2026.1.1` in its `hacs.json` |
