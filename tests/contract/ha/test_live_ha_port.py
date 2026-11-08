"""Live contract tests for the Home Assistant flow port.

These run only inside a real Home Assistant test runtime with HAEO installed
(``pytest -m live``), which is what the ``haeo-contract`` workflow provisions and
what ``docs/ops/LIVE_TESTING.md`` describes. Until they pass,
``HA_PORT_LIVE_VERIFIED`` stays false and the bridge refuses to apply a plan that
needs connections.

Two known limits, recorded rather than hidden:

- ``tests/contract/ha/conftest.py`` makes HAEO *discoverable*; nothing here
  creates a HAEO hub, so the subentry test cannot pass yet (RL-35).
- These tests drive the port, not ``apply_plan``. The only proof that a full plan
  provisions a live hub is the manual VM run in ``docs/ops/LIVE_TESTING.md``
  (RL-38).
"""

from __future__ import annotations

from typing import TYPE_CHECKING

import pytest

try:  # pragma: no cover - the harness is only installed for the live matrix
    import pytest_homeassistant_custom_component  # noqa: F401

    HAVE_TEST_HARNESS = True
except ImportError:  # pragma: no cover
    HAVE_TEST_HARNESS = False

if TYPE_CHECKING:
    from homeassistant.core import HomeAssistant

pytestmark = pytest.mark.live

requires_ha = pytest.mark.skipif(
    not HAVE_TEST_HARNESS,
    reason=(
        "pytest-homeassistant-custom-component is not installed; "
        "see docs/ops/LIVE_TESTING.md for the pinned version"
    ),
)


@requires_ha
@pytest.mark.xfail(strict=True, reason="OQ-016: the flow port has not run against a live instance")
async def test_port_reads_a_live_haeo_hub(hass: HomeAssistant) -> None:
    from custom_components.fleetassistant.const import SUPPORTED_HAEO_VERSIONS
    from custom_components.fleetassistant.haeo_bridge import contracts
    from custom_components.fleetassistant.haeo_bridge.ha_port import HomeAssistantFlowPort

    port = HomeAssistantFlowPort(hass)
    entries = await port.entries(contracts.HAEO_DOMAIN)
    assert entries is not None
    version = await port.haeo_version()
    assert version in SUPPORTED_HAEO_VERSIONS


@requires_ha
@pytest.mark.xfail(strict=True, reason="OQ-016 + RL-35: no test creates the HAEO hub this needs")
async def test_port_creates_an_element_subentry(hass: HomeAssistant) -> None:
    from custom_components.fleetassistant.haeo_bridge.flows import interpret
    from custom_components.fleetassistant.haeo_bridge.ha_port import HomeAssistantFlowPort

    port = HomeAssistantFlowPort(hass)
    entries = await port.entries("haeo")
    assert entries, "a HAEO hub must exist in the live instance"
    step = interpret(await port.init_subentry_flow(entries[0].entry_id, "grid"))
    assert step.kind == "form"


@requires_ha
@pytest.mark.xfail(strict=True, reason="the port stays unverified until the two tests above pass")
async def test_port_is_marked_verified(hass: HomeAssistant) -> None:
    from custom_components.fleetassistant.haeo_bridge import ha_port

    assert ha_port.HA_PORT_LIVE_VERIFIED is True
