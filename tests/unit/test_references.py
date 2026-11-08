"""Entity references a profile promises must exist (step 2).

The failure these tests prevent is quiet: a profile naming a sensor that was
never created loads cleanly, HAEO plans against ``unknown``, and the site looks
fine until someone reads the bill.
"""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

import pytest
from helpers import example

from custom_components.fleetassistant.references import (
    DEFAULT_FORECAST_MAX_AGE,
    EntitySnapshot,
    Reference,
    check_references,
    collect_references,
    forecast_bounds,
    is_reference_repair,
    repair_id,
    repair_key,
    stale_reference_repairs,
)

EXAMPLES = "site_profiles/examples"


def _profile(name: str) -> dict:
    return example(name)


def test_references_come_from_elements_controls_and_the_horizon():
    profile = _profile("solark_gateway_primary.yaml")
    profile["site"]["haeo"] = {"horizon": {"mode": "forecast_sensor", "forecast_entity": "sensor.horizon"}}
    references = collect_references(profile)

    by_entity = {reference.entity_id: reference for reference in references}
    assert "sensor.house_load_forecast" in by_entity
    assert by_entity["sensor.house_load_forecast"].requirement == "forecast"
    assert by_entity["calendar.replace_me_ev_charging_window"].requirement == "calendar"
    assert by_entity["sensor.horizon"].requirement == "forecast"


def test_control_entities_are_collected_as_plain_entities():
    profile = _profile("solark_gateway_primary.yaml")
    profile["controls"][0]["entity_id"] = "number.solark_export_limit"
    references = {r.entity_id: r for r in collect_references(profile)}
    assert references["number.solark_export_limit"].requirement == "entity"
    assert references["number.solark_export_limit"].path == "$.controls[0].entity_id"


def test_published_price_sensors_are_not_reported_missing():
    profile = _profile("tesla_cloud_primary.yaml")
    published = {"sensor.fleetassistant_tesla_home_price_import"}
    references = collect_references(profile, published=published)
    assert all(reference.entity_id not in published for reference in references)


def test_an_absent_entity_is_an_error_naming_itself():
    references = [Reference("sensor.gone", "forecast", "$.systems[0].elements[1].forecast_entity", "load")]
    (issue,) = check_references(references, lambda entity_id: None)
    assert issue.code == "entity_missing"
    assert "sensor.gone" in issue.message
    assert issue.is_error


def test_an_unavailable_entity_warns_rather_than_blocks():
    references = [Reference("sensor.flaky", "forecast", "$.p", "load")]
    (issue,) = check_references(references, lambda entity_id: EntitySnapshot(state="unavailable", forecast_points=48))
    assert issue.code == "entity_unavailable"
    assert not issue.is_error


def test_a_forecast_with_one_point_cannot_drive_a_horizon():
    references = [Reference("sensor.thin", "forecast", "$.p", "load")]
    (issue,) = check_references(references, lambda entity_id: EntitySnapshot(state="3.2", forecast_points=1))
    assert issue.code == "entity_no_forecast"
    assert "need 2" in issue.message


def test_two_boundaries_are_enough():
    references = [Reference("sensor.thin", "forecast", "$.p", "load")]
    assert check_references(references, lambda entity_id: EntitySnapshot(state="3.2", forecast_points=2)) == []


def test_a_calendar_reference_must_be_a_calendar():
    references = [Reference("sensor.window", "calendar", "$.p", "ev")]
    (issue,) = check_references(references, lambda entity_id: EntitySnapshot(state="on"))
    assert issue.code == "calendar_domain_mismatch"


def test_a_plain_entity_needs_no_forecast():
    references = [Reference("number.export_limit", "entity", "$.p", "grid")]
    assert check_references(references, lambda entity_id: EntitySnapshot(state="5.0")) == []


def test_repair_keys_are_stable_and_unique_per_entity():
    a = Reference("sensor.load", "forecast", "$.a", "load")
    b = Reference("sensor.load", "entity", "$.b", "load")
    assert repair_key(a) == repair_key(b) == "reference_sensor_load"
    assert repair_key(Reference("calendar.w", "calendar", "$.c", "ev")) == "reference_calendar_w"


@pytest.mark.parametrize("name", ["tesla_cloud_primary.yaml", "solark_gateway_primary.yaml", "multi_hub_adu.json"])
def test_example_entity_ids_have_a_domain_and_an_object(name: str):
    for reference in collect_references(example(name)):
        domain, _, object_id = reference.entity_id.partition(".")
        assert domain and object_id, reference
        assert domain in {"sensor", "calendar", "number", "switch", "climate", "select", "input_number"}


def test_repair_ids_live_in_the_entry_namespace():
    reference = Reference("sensor.live_load_forecast", "forecast", "$.a", "load")

    assert repair_id("01ENTRY", reference) == "01ENTRY_reference_sensor_live_load_forecast"
    assert is_reference_repair("01ENTRY", "01ENTRY_reference_sensor_live_load_forecast")
    # Another entry's repair, and our other repair families, are not reference repairs.
    assert not is_reference_repair("01ENTRY", "01OTHER_reference_sensor_live_load_forecast")
    assert not is_reference_repair("01ENTRY", "01ENTRY_plan_0")
    assert not is_reference_repair("01ENTRY", "01ENTRY_profile_3")


def test_a_stale_repair_is_found_from_the_registry_not_from_memory():
    # RL-45: the profile that created the repair may have been replaced in a
    # previous life of the process, so the runtime remembers nothing about it.
    reference = Reference("sensor.live_load_forecast", "forecast", "$.a", "load")
    existing = [
        "01ENTRY_reference_sensor_replace_me_load_forecast",
        repair_id("01ENTRY", reference),
        "01ENTRY_plan_0",
        "01OTHER_reference_sensor_someone_elses",
    ]

    stale = stale_reference_repairs("01ENTRY", existing, [repair_id("01ENTRY", reference)])

    assert stale == ("01ENTRY_reference_sensor_replace_me_load_forecast",)


def test_a_reference_that_reports_again_keeps_its_repair():
    reference = Reference("sensor.live_pv_forecast", "forecast", "$.b", "solar")
    issue_id = repair_id("01ENTRY", reference)

    assert stale_reference_repairs("01ENTRY", [issue_id], [issue_id]) == ()


def test_the_sweep_is_scoped_to_one_entry():
    existing = [
        "01ENTRY_reference_sensor_gone",
        "01OTHER_reference_sensor_gone",
    ]

    assert stale_reference_repairs("01ENTRY", existing, []) == ("01ENTRY_reference_sensor_gone",)


# --------------------------------------------------------------------------------------------
# Forecast age (RL-53). A series can be complete, parseable and useless: the source stopped
# updating and HAEO keeps planning against the window that already happened.

NOW = datetime(2026, 11, 8, 15, 0, tzinfo=UTC)


def _forecast_reference() -> Reference:
    return Reference("sensor.house_load_forecast", "forecast", "$.load", "load", DEFAULT_FORECAST_MAX_AGE)


def test_a_forecast_that_starts_too_long_ago_is_reported_as_stale():
    snapshot = EntitySnapshot(
        state="1.1",
        forecast_points=48,
        first_point=NOW - timedelta(hours=6),
        last_point=NOW + timedelta(hours=18),
    )

    (issue,) = check_references([_forecast_reference()], lambda entity_id: snapshot, now=NOW)

    assert issue.code == "entity_forecast_stale"
    assert not issue.is_error  # planning on a late forecast beats not planning
    assert "more than 2:00:00 ago" in issue.message


def test_a_forecast_that_starts_recently_is_left_alone():
    snapshot = EntitySnapshot(
        state="1.1",
        forecast_points=48,
        first_point=NOW - timedelta(minutes=30),
        last_point=NOW + timedelta(hours=47),
    )

    assert check_references([_forecast_reference()], lambda entity_id: snapshot, now=NOW) == []


def test_a_forecast_whose_points_are_all_in_the_past_is_expired():
    snapshot = EntitySnapshot(
        state="1.1",
        forecast_points=48,
        first_point=NOW - timedelta(days=3),
        last_point=NOW - timedelta(hours=1),
    )

    (issue,) = check_references([_forecast_reference()], lambda entity_id: snapshot, now=NOW)

    assert issue.code == "entity_forecast_expired"
    assert issue.is_error  # nothing in the series to plan against
    assert "every point is in the past" in issue.message


def test_a_forecast_without_parseable_times_is_not_judged():
    # "Cannot judge" must not become "is fine" or "is broken": a source that
    # publishes no boundary times loses the check and nothing else.
    snapshot = EntitySnapshot(state="1.1", forecast_points=48)

    assert check_references([_forecast_reference()], lambda entity_id: snapshot, now=NOW) == []


def test_the_sources_own_freshness_signal_wins_over_the_point_span():
    # HAFO refreshes its forecast but replays a window that starts in the past
    # (F-099): judging it on the first point would report a healthy sensor.
    snapshot = EntitySnapshot(
        state="1.1",
        forecast_points=48,
        first_point=NOW - timedelta(days=7),
        last_point=NOW + timedelta(hours=17),
        updated_at=NOW - timedelta(minutes=4),
    )

    assert check_references([_forecast_reference()], lambda entity_id: snapshot, now=NOW) == []


def test_a_stalled_source_is_stale_even_when_its_points_look_current():
    snapshot = EntitySnapshot(
        state="1.1",
        forecast_points=48,
        first_point=NOW - timedelta(minutes=10),
        last_point=NOW + timedelta(hours=47),
        updated_at=NOW - timedelta(days=1),
    )

    (issue,) = check_references([_forecast_reference()], lambda entity_id: snapshot, now=NOW)

    assert issue.code == "entity_forecast_stale"
    assert "was last updated at" in issue.message


def test_a_plain_entity_is_never_judged_on_age():
    snapshot = EntitySnapshot(
        state="5.0",
        first_point=NOW - timedelta(days=30),
        last_point=NOW - timedelta(days=30),
    )

    assert check_references([Reference("number.limit", "entity", "$.p", "grid")], lambda _: snapshot, now=NOW) == []


def test_collected_forecast_references_carry_a_max_age():
    references = collect_references(example("solark_gateway_primary.yaml"))
    ages = {reference.requirement: reference.max_age for reference in references}

    assert ages["forecast"] == DEFAULT_FORECAST_MAX_AGE
    assert ages["entity"] is None


def test_forecast_bounds_read_both_boundary_keys():
    forecast = [
        {"time": "2026-11-08T15:00:00+00:00", "value": 1.0},
        {"datetime": "2026-11-08T16:00:00Z", "value": 1.2},  # HAFO/HA convention + Z suffix
        {"time": "2026-11-08T17:00:00", "value": 1.4},  # naive: read as UTC
        {"time": "not a timestamp", "value": 1.6},
        None,
    ]

    first, last = forecast_bounds(forecast)

    assert first == datetime(2026, 11, 8, 15, 0, tzinfo=UTC)
    assert last == datetime(2026, 11, 8, 17, 0, tzinfo=UTC)
    assert forecast_bounds([]) == (None, None)
    assert forecast_bounds("nope") == (None, None)
