# 2026-11-13 — docker-platform-migration

| Field | Value |
|-------|-------|
| Role(s) | engineer |
| Model(s) used | traceability only: coding agent session (pi) |
| Epic / deliverable | platform change (affects e13/e14 evidence and `SPIKE-LIVE-ACCESS`) |

## Done

The live test instance no longer runs in a virtual machine. It runs in Docker on the
Windows host, and the VM that hosted every run recorded up to 2026-11-10 is deleted.

**Removed.** The host had one guest: VirtualBox `Home Assistant` (HAOS 18.4, HA
`2026.11.0`), disk at `V:\Downloads (please delete sometimes)\haos_ova-18.4.vdi\haos_ova-18.4.vdi`
(5,626,790,400 bytes, 32 GiB virtual, poweroff, **no snapshots**). No VMware product is
installed on this host, so the "VMware" install and the VirtualBox install are the same
guest. `VBoxManage unregistervm "Home Assistant" --delete` removed the definition and the
disk; the now-empty `C:\Users\Aft3rmath\VirtualBox VMs\Home Assistant` folder was removed
as well. `VBoxManage list vms` is empty.

**New platform.** `C:\Users\Aft3rmath\homeassistant\docker-compose.yml`:

```yaml
services:
  homeassistant:
    image: homeassistant/home-assistant:latest   # 2026.11.1
    container_name: homeassistant
    restart: unless-stopped
    ports: ["8123:8123"]
    environment: { TZ: America/Los_Angeles }
    volumes: ["./config:/config"]
```

**How the configuration moved (offline, no credentials).** The guest was powered off, so
there was no share, no SSH and no API to read. Extracted instead:

1. `VBoxManage clonemedium <vdi> V:\ha-backup-haos18.4.raw --format RAW` (32 GiB raw).
2. In the WSL2 `docker-desktop` distro: `losetup -f --show -P` on the raw image, then
   `mount -t ext4 -o ro /dev/loop4p8 /mnt/haos` — partition 8 is `hassos-data`
   (p1 vfat, p2 squashfs, p3 erofs, p7+p8 ext4).
3. `/mnt/haos/supervisor/homeassistant` is `/config`. Copied to
   `C:\Users\Aft3rmath\homeassistant\migration\config-haos-2026-11-10` (71 MB, 20 entries).
4. `/config` then replaced the fresh container config; the pre-migration container config
   is kept at `C:\Users\Aft3rmath\homeassistant\config-fresh-2026-11-13`.

**Two changes were required to make an HAOS config run in a container:**

| Symptom | Cause | Fix |
|---|---|---|
| Frontend answered on port 80 inside the container, nothing on 8123 | the VM's `.storage/http` had `server_port: 80` (the live run changed it) | set `server_port: 8123` |
| `Missing SUPERVISOR environment variable`, then `Setup failed for 'hassio'` and cascading failures of `backup`, `usb`, `bluetooth`, `cloud`, `default_config` | the `hassio` config entry is Supervisor-only | removed the entry from `.storage/core.config_entries` (backup: `.storage/core.config_entries.bak-prehassio`) |

Custom integrations carried over unchanged: `haeo` 0.5.0
(`highspy>=1.15.1`, `numpy>=2.3.2`), `fleetassistant` 0.1.0, `luxcloud` 1.0.1,
`ha_mcp_tools` 9.1.2 (`mcp>=1.24.0`, `ruamel.yaml>=0.18.0`, `voluptuous-openapi>=0.4.1`,
`ha-mcp==9.1.2`). HA installed their requirements into the container itself (the HiGHS
1.16.0 banner in the log is `highspy` loading).

**Verified after the move** (2026-11-13 10:09–10:12 PST, `http://localhost:8123`):

- `GET /` → 200, `GET /api/` → 401 (frontend and API up; no onboarding — users migrated).
- Users in `.storage/auth`: `Tanure Uyovbievbo`, `Supervisor`, `Home Assistant Content`.
- Entity registry by platform: `haeo` 59, `template` 6, `marketplace` 6, `backup` 6,
  `fleetassistant` 2, `person` 1, `shopping_list` 1, `google_translate` 1, `input_boolean` 1.
- The two pinned price sensors are present with their planned object ids:
  `sensor.fleetassistant_haos_vm_live_price_import`, `sensor.fleetassistant_haos_vm_live_price_export` (RL-21 unchanged).
- Template sensors from the live bed are back: `sensor.live_load_forecast`,
  `sensor.live_pv_forecast`, `sensor.fa_test_1`, `sensor.fa_var_a/e/f`.
- The optimizer is live: 735 state rows in 10 minutes, `sensor.optimizer_status` and
  `sensor.optimizer_duration` updating, `number.battery_*` / `switch.policies_*` /
  `sensor.grid_*` present.
- `fleetassistant` is running: `/config/fleetassistant/audit_01M6Y6BK9JR2RMWJG0940Y0PTH.jsonl`
  appended during startup.
- No `ERROR` or `Traceback` after 10:08 (the hassio cascade above belongs to the 10:06 run).

## Decisions (link ADRs)

- Docker (Container) is the live platform from now on; no ADR opened — this is a test-host
  change, not a product decision. The evidence in `docs/ops/LIVE_TESTING.md` §5 keeps its
  VM attribution because that is where those runs happened.
- Kept two rollback artifacts instead of destroying everything: the VM disk as
  `V:\ha-backup\haos_ova-18.4-vm-2026-11-13.vdi` (5,626,790,400 bytes) and the extracted
  config at `C:\Users\Aft3rmath\homeassistant\migration\config-haos-2026-11-10`. The 32 GiB
  intermediate raw file was deleted.

## New facts / sources (F-IDs, S-IDs)

- F-110 — `homeassistant/home-assistant:latest`
  is musl-based and advertises `PIP_EXTRA_INDEX_URL=https://wheels.home-assistant.io/musllinux-index/`,
  so custom-integration requirements (`numpy`, `highspy`, `ha-mcp`) install from HA's own wheel index.
- F-111: a HAOS `/config` carries a `hassio` config entry that must be removed before the
  config runs in a container; `backup`, `usb`, `bluetooth`, `cloud` and `default_config` fail
  with it in place.
- F-112: HAOS `/config` is on partition 8 (`hassos-data`, ext4) at `/supervisor/homeassistant`
  of the HAOS disk image.

## New or changed open questions (OQ-IDs)

- OQ-027 — the live bed still references the deleted VM by name: `site_profiles/examples/haos_vm_live.json`
  (`site.id: haos_vm_live`) and the pinned price sensor object ids
  `sensor.fleetassistant_haos_vm_live_price_*` come from that site. Renaming the site now would
  rename the entities and break the plan's literal references (RL-21). Decide whether to keep
  the historical id or migrate the site id deliberately in one commit.

## Blockers / needs human

- Reproducing Track B no longer has a snapshot step: back up `C:\Users\Aft3rmath\homeassistant\config`
  (or run `docker compose down` and copy the folder) before a run that writes HAEO config.
- The Supervisor-only capabilities are gone with the VM: HAOS backups, add-ons (the `core_ssh`
  add-on installed on 2026-11-08 does not exist here), and the Supervisor API. Track B steps that
  used them are now docker commands.
- `V:\` is a scratch drive named "Downloads (please delete sometimes)"; the 5.4 GB archive sitting
  on it is the only copy of the old instance. Move it if that drive is cleaned.

## Next action (exact, for the next agent)

Read `specs/state.yaml`, then continue the human gate for D04/D02 as recorded there. Treat
"the VM" in older documents as "the Docker instance at `http://localhost:8123`"; do not
re-plan Track B against a virtual machine. If a live run is required, `docker compose up -d`
in `C:\Users\Aft3rmath\homeassistant` is the whole startup procedure.
