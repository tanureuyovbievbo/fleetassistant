"""The recorded HAEO surface must stay consistent with the profile schema.

These are *offline* checks: they do not talk to HAEO. They fail when a code
change would silently turn a modelling decision into a guess, which is what
C-23 and ADR-0012 exist to prevent.

Facts asserted here were read from ``hass-energy/haeo@v0.5.0``; see
``custom_components/fleetassistant/haeo_bridge/contracts.py`` for the anchors.
"""

from __future__ import annotations

from helpers import example

from custom_components.fleetassistant.const import SUPPORTED_HAEO_VERSIONS
from custom_components.fleetassistant.haeo_bridge import contracts
from custom_components.fleetassistant.haeo_bridge.plan import DEFAULT_TYPE_MAP, HaeoTypeMap, HubPlan, compile_plan
from custom_components.fleetassistant.haeo_bridge.prevalidate import prevalidate
from custom_components.fleetassistant.profile.schema import ELEMENT_KINDS


def test_surface_version_is_pinned_and_supported() -> None:
    assert contracts.HAEO_SURFACE_VERSION in SUPPORTED_HAEO_VERSIONS
    assert len(contracts.HAEO_SURFACE_COMMIT) == 40


def test_surface_is_live_verified() -> None:
    # Flipped 2026-11-08 by the VM run: a real HAEO 0.5.0 created the hub, five
    # elements and the price sensors, optimised, and a re-apply was a noop
    # (F-086..F-093, docs/ops/LIVE_TESTING.md). Flipping this back is a regression.
    assert contracts.HAEO_SURFACE_LIVE_VERIFIED is True


def test_every_profile_kind_has_a_type_or_a_recorded_gap() -> None:
    assert set(DEFAULT_TYPE_MAP) == set(ELEMENT_KINDS)
    assert not contracts.CANDIDATE_KIND_TO_TYPE.keys() - set(ELEMENT_KINDS)


def test_mapped_types_exist_in_haeo() -> None:
    for kind, haeo_type in contracts.CANDIDATE_KIND_TO_TYPE.items():
        if haeo_type is not None:
            assert contracts.is_known_element_type(haeo_type), kind


def test_unresolved_kinds_are_exactly_the_ones_without_an_element() -> None:
    assert {"meter", "thermostat", "relay"} == contracts.UNRESOLVED_KINDS
    for kind in contracts.UNRESOLVED_KINDS:
        assert contracts.CANDIDATE_KIND_TO_TYPE[kind] is None


def test_haeo_has_no_element_named_after_the_unresolved_kinds() -> None:
    for kind in contracts.UNRESOLVED_KINDS:
        assert kind not in contracts.ELEMENT_TYPES


def test_hub_creation_data_is_sectioned_with_a_choose_selector_horizon() -> None:
    hub = HubPlan(system_id="s", hub="solark_house", horizon_mode="preset", preset_days=5)
    data = hub.config_data()
    assert data[contracts.CONF_INTEGRATION_TYPE] == contracts.INTEGRATION_TYPE_HUB
    assert data[contracts.HUB_SECTION_COMMON][contracts.CONF_NAME] == "solark_house"
    # HAEO's forms read the horizon through a ChooseSelector, not the tagged
    # stored shape: submitting {"value": ...} fails at 'common.horizon' (F-074).
    assert data[contracts.HUB_SECTION_COMMON][contracts.CONF_HORIZON] == {
        "active_choice": "preset",
        "preset": "5_days",
    }
    assert data[contracts.HUB_SECTION_ADVANCED][contracts.CONF_DEBOUNCE_SECONDS] == 2
    assert data[contracts.HUB_SECTION_ADVANCED][contracts.CONF_ADVANCED_MODE] is False


def test_forecast_sensor_horizon_is_a_choose_selector_entity() -> None:
    hub = HubPlan(
        system_id="s",
        hub="h",
        horizon_mode="forecast_sensor",
        forecast_entity="sensor.openderms_horizon",
    )
    horizon = hub.config_data()[contracts.HUB_SECTION_COMMON][contracts.CONF_HORIZON]
    assert horizon == {"active_choice": "entity", "entity": "sensor.openderms_horizon"}


def test_relax_infeasible_is_written_explicitly_even_though_haeo_defaults_off() -> None:
    assert contracts.HAEO_DEFAULT_RELAX_INFEASIBLE is False
    hub = HubPlan(system_id="s", hub="h", horizon_mode="preset", preset_days=5)
    assert hub.options_data()[contracts.HUB_SECTION_ADVANCED][contracts.CONF_RELAX_INFEASIBLE] is True


def test_unsupported_preset_days_are_rejected_by_prevalidate() -> None:
    profile = example("solark_gateway_primary.yaml")
    profile["systems"][0]["haeo"]["horizon"] = {"mode": "preset", "preset_days": 4}
    plan = compile_plan(profile, HaeoTypeMap(verified=True))
    codes = {issue.code for issue in prevalidate(plan)}
    assert "horizon_preset_unsupported" in codes


def test_preset_names_round_trip() -> None:
    for preset, days in contracts.HORIZON_PRESETS.items():
        assert contracts.horizon_preset_for(days) == preset
        assert contracts.preset_days(preset) == days
    assert contracts.horizon_preset_for(4) is None


def test_hub_options_payload_covers_the_whole_schema() -> None:
    # Live 2026-11-08: HAEO validated the whole hub schema and rejected a payload
    # that carried only the advanced section (F-073).
    hub = HubPlan(system_id="s", hub="h", horizon_mode="preset", preset_days=7, debounce_seconds=5)
    data = hub.options_data()
    assert data[contracts.HUB_SECTION_COMMON][contracts.CONF_HORIZON] == {
        "active_choice": "preset",
        "preset": "7_days",
    }
    advanced = data[contracts.HUB_SECTION_ADVANCED]
    assert advanced == {
        contracts.CONF_DEBOUNCE_SECONDS: 5,
        contracts.CONF_ADVANCED_MODE: False,
        contracts.CONF_RELAX_INFEASIBLE: True,
        contracts.CONF_RECORD_FORECASTS: False,
    }


def test_hub_diff_view_matches_the_advanced_values_the_payload_writes() -> None:
    hub = HubPlan(system_id="s", hub="h", horizon_mode="preset", preset_days=7, advanced_mode=True, record_forecasts=True)
    view = hub.options()
    assert view["advanced_mode"] is True
    assert view["record_forecasts"] is True
    assert view["debounce_seconds"] == contracts.DEFAULT_DEBOUNCE_SECONDS


def test_form_payload_carries_every_section_the_form_declares() -> None:
    """HAEO wraps each non-empty section in ``vol.Required``, so the key must exist.

    A live apply stopped at ``required key not provided at 'pricing'`` on a battery
    whose profile carried no salvage value (F-086): the stored payload may omit an
    empty section, the form submission may not.
    """
    from custom_components.fleetassistant.haeo_bridge.plan import ElementPlan

    element = ElementPlan(
        system_id="main",
        name="battery",
        kind="battery",
        haeo_type="battery",
        connection="Switchboard",
        sections={
            "storage": {"capacity": {"type": "constant", "value": 10.0}},
        },
    )

    form = element.form_payload()
    from custom_components.fleetassistant.haeo_bridge import fields as field_table

    assert set(field_table.section_names("battery")) <= set(form)
    assert form["pricing"] == {}
    assert form["advanced"] == {}
    # The stored shape carries the same keys: HAEO stores an empty section as
    # ``{}``, so a leaner payload would look like a change on every re-apply.
    stored = element.payload()
    assert set(stored) == {"name", "element_type", "connection"} | set(field_table.section_names("battery"))
    assert stored["pricing"] == {}


def test_policy_rules_use_the_forms_own_field_names_and_endpoints() -> None:
    """HAEO's policy flow takes one rule per submission, in its own field names.

    Live 2026-11-08 a policy element submitted as ``{"rules": [...]}`` failed with
    ``Schema validation failed at 'rules'`` (F-087): the form wants
    ``rule_name``/``enabled``/``source``/``target``/``price``, endpoints as
    ``{"active_choice": "none"}`` (any) or ``{"active_choice": "elements", "elements": [...]}``.
    """
    from custom_components.fleetassistant.haeo_bridge import fields as field_table

    rule = {
        "name": "battery discharge wear",
        "enabled": True,
        "source": ["battery"],
        "target": ["*"],
        "price": {"type": "constant", "value": 0.03},
    }

    wire = field_table.policy_rule_payload(rule)
    assert wire["rule_name"] == "battery discharge wear"
    assert wire["enabled"] is True
    assert wire["source"] == {"active_choice": "elements", "elements": ["battery"]}
    assert wire["target"] == {"active_choice": "none"}
    assert wire["price"] == {"active_choice": "constant", "constant": 0.03}
    assert "rules" not in wire

    stored = field_table.policy_rule_stored(rule)
    assert stored == {
        "name": "battery discharge wear",
        "enabled": True,
        "source": ["battery"],
        "price": {"type": "constant", "value": 0.03},
    }


def test_element_form_payload_is_choose_selector_shaped_and_untagged() -> None:
    from custom_components.fleetassistant.haeo_bridge.plan import ElementPlan

    element = ElementPlan(
        system_id="s",
        name="Grid",
        kind="grid",
        haeo_type="grid",
        sections={
            "pricing": {
                "price_source_target": {"type": "entity", "value": ["sensor.price_import"]},
                "price_target_source": {"type": "constant", "value": 0.12},
            },
            "power_limits": {"max_power_source_target": {"type": "none", "value": None}},
        },
        connection="House",
    )
    stored = element.payload()
    form = element.form_payload()

    # The stored shape stays tagged: it is what the driver diffs against.
    assert stored[contracts.CONF_ELEMENT_TYPE] == "grid"
    assert stored["connection"] == {"type": "connection_target", "value": "House"}
    assert stored["pricing"]["price_source_target"] == {"type": "entity", "value": ["sensor.price_import"]}

    # The form shape is what a subentry flow accepts (F-074, F-075).
    assert contracts.CONF_ELEMENT_TYPE not in form
    assert form["connection"] == "House"
    assert form["pricing"]["price_source_target"] == {
        "active_choice": "entity",
        "entity": ["sensor.price_import"],
    }
    assert form["pricing"]["price_target_source"] == {"active_choice": "constant", "constant": 0.12}
    assert form["power_limits"]["max_power_source_target"] == {"active_choice": "none"}


def test_form_value_passes_untagged_values_through() -> None:
    from custom_components.fleetassistant.haeo_bridge import fields

    rules = [{"rule": "charge"}]
    assert fields.form_value(rules) is rules
    assert fields.form_value("plain") == "plain"
