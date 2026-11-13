# Updates log

One file per working session: `YYYY-MM-DD-<short-slug>.md`. Copy [`_TEMPLATE.md`](_TEMPLATE.md). The newest file is the handoff note for the next agent or human.

| Date | Entry | Summary |
|------|-------|---------|
| 2026-11-05 | [2026-11-05-bootstrap.md](2026-11-05-bootstrap.md) | Repository scaffold, planning spine, harness. No code. |
| 2026-11-05 | [2026-11-05-haeo-source-spike.md](2026-11-05-haeo-source-spike.md) | HAEO v0.5.0 read from source: hubs, elements, connections, horizon, price inputs. |
| 2026-11-05 | [2026-11-05-ha-flow-driver.md](2026-11-05-ha-flow-driver.md) | Driving HAEO's config flows from the bridge (ADR-0014). |
| 2026-11-05 | [2026-11-05-code-increment-1.md](2026-11-05-code-increment-1.md) | First code increment: plan compile, pre-validation, driver skeleton. |
| 2026-11-05 | [2026-11-05-rename.md](2026-11-05-rename.md) | Product rename to fleetassistant (ADR-0011). |
| 2026-11-06 | [2026-11-06-element-fields.md](2026-11-06-element-fields.md) | Element field table and topology as connection fields (ADR-0015). |
| 2026-11-06 | [2026-11-06-charger-and-degradation.md](2026-11-06-charger-and-degradation.md) | Charger carrier, degradation policy, ratio conversion (ADR-0016, ADR-0017). |
| 2026-11-06 | [2026-11-06-first-write-path.md](2026-11-06-first-write-path.md) | Review register opened; first write path `apply_haeo_plan` (RL-01..RL-18). |
| 2026-11-06 | [2026-11-06-tariff-sources.md](2026-11-06-tariff-sources.md) | Dual tariff sources and published price sensors (ADR-0019). |
| 2026-11-06 | [2026-11-06-references-and-adapters.md](2026-11-06-references-and-adapters.md) | Entity-reference checks and local control adapters (ADR-0020). |
| 2026-11-06 | [2026-11-06-dispatch-loop.md](2026-11-06-dispatch-loop.md) | Dispatch loop, fail-safe-once, state-machine read-back (ADR-0021). |
| 2026-11-06 | [2026-11-06-discover-before-create.md](2026-11-06-discover-before-create.md) | Device packs principle (ADR-0022) and discovery-before-creation (ADR-0024, C-25). |
| 2026-11-06 | [2026-11-06-license.md](2026-11-06-license.md) | Apache-2.0 chosen; HAEO stays MIT and is not relicensed (ADR-0023). |
| 2026-11-06 | [2026-11-06-ci-and-merge.md](2026-11-06-ci-and-merge.md) | CI wired and the first branch merged. |
| 2026-11-06 | [2026-11-06-first-ci-run.md](2026-11-06-first-ci-run.md) | First CI run against the real harness. |
| 2026-11-06 | [2026-11-06-efficiency-units.md](2026-11-06-efficiency-units.md) | Efficiency and unit handling in the field table (ADR-0018). |
| 2026-11-06 | [2026-11-06-switchboard-sentinel.md](2026-11-06-switchboard-sentinel.md) | Elements target HAEO's own switchboard via a symbolic sentinel (ADR-0025). |
| 2026-11-06 | [2026-11-06-offline-completion.md](2026-11-06-offline-completion.md) | Every offline step closed: telemetry producer, pack loader, commitments guard, fleet allocation, preflight CLI. |
| 2026-11-08 | [2026-11-08-live-testing.md](2026-11-08-live-testing.md) | `docs/ops/LIVE_TESTING.md` and a live contract harness that can actually run (C-27, RL-35..RL-38). |
| 2026-11-08 | [2026-11-08-live-vm-run.md](2026-11-08-live-vm-run.md) | First live run on the VM: install, test bed, apply blocked at `element_type` (F-073..F-080, RL-39..RL-45). |
| 2026-11-08 | [2026-11-08-live-vm-run-2.md](2026-11-08-live-vm-run-2.md) | Live run completed: nine defects fixed, flags flipped, re-apply a noop (F-084..F-094, RL-46..RL-49). |
| 2026-11-08 | [2026-11-08-verification-parity-goal.md](2026-11-08-verification-parity-goal.md) | RL-52 (all evidence is simulated) and epic e13: live-verified data must pass the same checks, with a level. |
| 2026-11-08 | [2026-11-08-hafo-forecast-source.md](2026-11-08-hafo-forecast-source.md) | HAFO source-verified as a drop-in forecast source (F-098..F-102, S-057..S-060, e14, RL-54). |
| 2026-11-08 | [2026-11-08-forecast-staleness.md](2026-11-08-forecast-staleness.md) | RL-53: forecasts are judged for age and for being entirely past; live-verified (F-103). |
| 2026-11-08 | [2026-11-08-rl45-stale-reference-repairs.md](2026-11-08-rl45-stale-reference-repairs.md) | RL-45: repairs follow the issue registry, not memory; live-verified (F-095..F-097, S-053..S-056). |
| 2026-11-08 | [2026-11-08-luxpower-catalogue.md](2026-11-08-luxpower-catalogue.md) | First real device pack (LuxPower/LuxCloud), read-only support, OQ-026, then option A: one coarse write. |
| 2026-11-10 | [2026-11-10-session-close.md](2026-11-10-session-close.md) | Session close: gate packet, what is committed, what waits on a human. |
| 2026-11-13 | [2026-11-13-docker-platform-migration.md](2026-11-13-docker-platform-migration.md) | Live platform moved from the VirtualBox HAOS VM to Docker; config extracted offline and verified; OQ-027. |
