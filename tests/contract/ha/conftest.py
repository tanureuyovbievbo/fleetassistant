"""Harness for the live Home Assistant contract tests.

The `hass` fixture and `enable_custom_integrations` come from
`pytest-homeassistant-custom-component`. That package pins a Home Assistant
release, so the number installed *is* the matrix row: `0.13.306` ->
`homeassistant==2026.1.1` (F-067). Read `docs/ops/LIVE_TESTING.md` before
changing it.

Why this file exists: the `hass` fixture points Home Assistant at the harness
package's own `testing_config` directory (F-070), so a custom integration is only
discoverable if it sits in
`<site-packages>/pytest_homeassistant_custom_component/testing_config/custom_components/`.
Building a separate config directory and running pytest from it does nothing
(the previous workflow did exactly that). This conftest links the two integrations
under test into the directory Home Assistant actually reads.
"""

from __future__ import annotations

import os
import shutil
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[3]
DEFAULT_HAEO_SRC = REPO_ROOT / "haeo-src" / "custom_components" / "haeo"

try:  # pragma: no cover - the harness is only installed for the live matrix
    from pytest_homeassistant_custom_component.common import get_test_config_dir

    HAVE_TEST_HARNESS = True
except ImportError:  # pragma: no cover
    HAVE_TEST_HARNESS = False
    get_test_config_dir = None  # type: ignore[assignment]


requires_harness = pytest.mark.skipif(
    not HAVE_TEST_HARNESS,
    reason=(
        "pytest-homeassistant-custom-component is not installed; "
        "see docs/ops/LIVE_TESTING.md for the pinned version"
    ),
)


def _link(source: Path, destination: Path) -> None:
    """Expose `source` at `destination`, preferring a symlink.

    A Windows checkout without developer mode cannot create directory symlinks,
    so fall back to a copy. Both work: Home Assistant only reads the folder.
    """
    if destination.exists() or destination.is_symlink():
        return
    try:
        destination.symlink_to(source, target_is_directory=True)
    except OSError:  # pragma: no cover - Windows without symlink privilege
        shutil.copytree(source, destination)


@pytest.fixture(scope="session", autouse=True)
def custom_integrations_in_the_test_config() -> None:
    """Place `haeo` and `fleetassistant` where the `hass` fixture looks."""
    if not HAVE_TEST_HARNESS:  # pragma: no cover - covered by requires_harness
        return

    haeo_src = Path(os.environ.get("HAEO_SRC") or DEFAULT_HAEO_SRC)
    if not (haeo_src / "manifest.json").is_file():
        raise RuntimeError(
            f"no HAEO checkout at {haeo_src}. Clone the pinned tag "
            f"(git clone --depth 1 --branch v0.5.0 https://github.com/hass-energy/haeo haeo-src) "
            "or point HAEO_SRC at custom_components/haeo. See docs/ops/LIVE_TESTING.md."
        )

    custom_components = Path(get_test_config_dir("custom_components"))
    _link(REPO_ROOT / "custom_components" / "fleetassistant", custom_components / "fleetassistant")
    _link(haeo_src, custom_components / "haeo")


@pytest.fixture(autouse=True)
def discoverable_custom_integrations(request: pytest.FixtureRequest) -> None:
    """Let Home Assistant scan the custom components it was just given.

    `enable_custom_integrations` drops the loader's cached custom-component map,
    so the next import rescans the directory. Requesting it here keeps the test
    modules from having to know about the harness.
    """
    if not HAVE_TEST_HARNESS:  # pragma: no cover - covered by requires_harness
        return
    request.getfixturevalue("enable_custom_integrations")
