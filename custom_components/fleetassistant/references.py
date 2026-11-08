"""The entities a profile promises, and whether they exist (step 2 of the roadmap).

A profile names sensors and calendars by entity id. Home Assistant accepts any
string there: the config entry loads, HAEO builds a plan against ``unknown``, and
the failure surfaces days later as a flat battery or a price of zero. This module
collects every entity a profile depends on and checks each one against a snapshot,
so the first thing a user sees is a repair naming the entity that is missing —
not a quietly wrong plan.

Pure code: no Home Assistant import, no I/O. ``runtime.py`` builds the snapshots
and raises the repairs; the rules here are testable on a laptop.
"""

from __future__ import annotations

import re
from collections.abc import Callable, Iterable, Mapping
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from typing import Any, Final, Literal

from .profile.schema import Issue

Requirement = Literal["forecast", "calendar", "entity"]

#: Keys whose value is a single entity id, and what the consumer needs from it.
#: Prices are forecasts too: HAEO reads a price series, not a scalar.
REFERENCE_KEYS: dict[str, Requirement] = {
    "entity_id": "entity",
    "forecast_entity": "forecast",
    "import_price_entity": "forecast",
    "export_price_entity": "forecast",
    "connected_entity": "entity",
    "current_soc_entity": "entity",
    "window_calendar": "calendar",
    "plan_entity": "entity",
}

PRICE_REFERENCE_KEYS = frozenset({"import_price_entity", "export_price_entity"})

#: How old the *first* point of a forecast may be before the series is reported
#: as stale. A forecast that starts two hours in the past is describing a window
#: that has already happened, and HAEO still plans against it (RL-53).
#: Heuristic on purpose: sources publish different steps (15 minutes for a tariff
#: series, 1 hour for a shifted-statistics forecast), so this bound is loose
#: enough not to cry wolf on any of them. Tighten per key once a source has been
#: measured against a live instance (e14 S2).
DEFAULT_FORECAST_MAX_AGE: Final = timedelta(hours=2)

#: Per requirement, overridable per call. Prices move faster than weather, so a
#: real deployment will want a shorter bound for ``import_price_entity`` and
#: ``export_price_entity``; see DEFAULT_FORECAST_MAX_AGE for why it is not split yet.
FORECAST_MAX_AGE: Final[dict[Requirement, timedelta]] = {"forecast": DEFAULT_FORECAST_MAX_AGE}

#: Boundary keys a forecast point may use. HAEO and HAFO write ``time``; Home
#: Assistant's own forecast convention writes ``datetime``. We read both so a
#: profile is not rejected for the name of one field.
FORECAST_TIME_KEYS: Final = ("time", "datetime")

#: HA's states that mean "the entity exists but cannot be read right now".
UNREADABLE_STATES = frozenset({"unavailable", "unknown"})


@dataclass(frozen=True)
class Reference:
    """One entity a profile depends on."""

    entity_id: str
    requirement: Requirement
    path: str
    label: str
    #: For a forecast reference: how old its first point may be (RL-53).
    max_age: timedelta | None = None

    @property
    def is_calendar(self) -> bool:
        return self.requirement == "calendar"


@dataclass(frozen=True)
class EntitySnapshot:
    """What Home Assistant knows about an entity at setup time."""

    state: str
    forecast_points: int = 0
    unit: str | None = None
    #: Boundary times of the first and last forecast point, when the source
    #: publishes parseable ones. ``None`` means "cannot judge" (RL-53).
    first_point: datetime | None = None
    last_point: datetime | None = None
    #: When the source says it last refreshed its forecast (HAFO publishes
    #: ``last_forecast_update``). Preferred over the point span, because a source
    #: can refresh a series that still starts in the past.
    updated_at: datetime | None = None

    @property
    def freshness(self) -> datetime | None:
        """The most trustworthy signal of how old this forecast is (RL-53)."""
        return self.updated_at or self.first_point

    @property
    def readable(self) -> bool:
        return self.state not in UNREADABLE_STATES


def parse_timestamp(raw: object) -> datetime | None:
    """Read an ISO 8601 timestamp from an attribute, tolerating the usual shapes."""
    if not isinstance(raw, str) or not raw:
        return None
    try:
        stamp = datetime.fromisoformat(raw.replace("Z", "+00:00"))
    except ValueError:
        return None
    return stamp.replace(tzinfo=UTC) if stamp.tzinfo is None else stamp


def forecast_bounds(forecast: object) -> tuple[datetime | None, datetime | None]:
    """Return the earliest and latest boundary time in a forecast attribute.

    Points are ``{"time": ISO 8601, "value": float}`` (HAEO, HAFO) or
    ``{"datetime": ISO 8601, ...}`` (Home Assistant's own convention). Anything
    unparseable is skipped rather than raised: a source that publishes odd times
    should lose the staleness check, not break setup.
    """
    if not isinstance(forecast, (list, tuple)):
        return None, None
    times: list[datetime] = []
    for point in forecast:
        if not isinstance(point, Mapping):
            continue
        raw = next((point[key] for key in FORECAST_TIME_KEYS if point.get(key)), None)
        stamp = parse_timestamp(raw)
        if stamp is not None:
            times.append(stamp)
    if not times:
        return None, None
    return min(times), max(times)


def collect_references(
    profile: Mapping[str, Any],
    *,
    published: Iterable[str] = (),
) -> tuple[Reference, ...]:
    """Return every entity reference in a profile, in a stable order.

    ``published`` lists entity ids this integration creates itself (the price
    sensors): they are references like any other, but a missing one is our bug,
    not the user's, so callers usually exclude them.
    """
    skip = {entity_id for entity_id in published}
    found: dict[tuple[str, str], Reference] = {}

    def add(entity_id: Any, requirement: Requirement, path: str, label: str) -> None:
        if not isinstance(entity_id, str) or not entity_id:
            return
        if entity_id in skip:
            return
        found.setdefault(
            (entity_id, requirement),
            Reference(entity_id, requirement, path, label, FORECAST_MAX_AGE.get(requirement)),
        )

    for index, system in enumerate(_sequence(profile.get("systems"))):
        for e_index, element in enumerate(_sequence(_mapping(system).get("elements"))):
            if not isinstance(element, Mapping):
                continue
            element_id = str(element.get("id") or f"element[{e_index}]")
            for key, requirement in REFERENCE_KEYS.items():
                if key in element:
                    add(element.get(key), requirement, f"$.systems[{index}].elements[{e_index}].{key}", element_id)

    for index, control in enumerate(_sequence(profile.get("controls"))):
        if not isinstance(control, Mapping):
            continue
        if "entity_id" in control:
            add(
                control.get("entity_id"),
                "entity",
                f"$.controls[{index}].entity_id",
                str(control.get("id") or f"control[{index}]"),
            )

    horizon = _mapping(_mapping(_mapping(profile.get("site")).get("haeo")).get("horizon"))
    if "forecast_entity" in horizon:
        add(horizon.get("forecast_entity"), "forecast", "$.site.haeo.horizon.forecast_entity", "horizon")

    return tuple(found.values())


def check_references(
    references: Iterable[Reference],
    lookup: Callable[[str], EntitySnapshot | None],
    *,
    min_forecast_points: int = 2,
    now: datetime | None = None,
) -> list[Issue]:
    """Compare references against snapshots and return one issue per problem.

    Codes: ``entity_missing`` (nothing by that id), ``entity_unavailable`` (exists
    but unreadable), ``entity_no_forecast`` (fewer than ``min_forecast_points``
    points, so HAEO cannot build a horizon), ``calendar_domain_mismatch``,
    ``entity_forecast_expired`` (every point is in the past) and
    ``entity_forecast_stale`` (the series starts longer ago than its ``max_age``).

    The two age codes exist because a forecast that is present but old passes every
    other check: the source stopped updating and HAEO plans against yesterday's
    numbers (RL-53). ``entity_forecast_stale`` is a warning — planning on a slightly
    late forecast beats not planning — while ``entity_forecast_expired`` is an error,
    because a series that ends before now holds nothing to plan against.
    """
    stamp = now or datetime.now(UTC)
    issues: list[Issue] = []
    for reference in references:
        snapshot = lookup(reference.entity_id)
        if snapshot is None:
            issues.append(
                Issue(
                    "entity_missing",
                    reference.path,
                    f"{reference.label} references {reference.entity_id}, which does not exist",
                )
            )
            continue
        if not snapshot.readable:
            issues.append(
                Issue(
                    "entity_unavailable",
                    reference.path,
                    f"{reference.label} references {reference.entity_id}, which is {snapshot.state}",
                    severity="warning",
                )
            )
            continue
        if reference.is_calendar:
            if not reference.entity_id.startswith("calendar."):
                issues.append(
                    Issue(
                        "calendar_domain_mismatch",
                        reference.path,
                        f"{reference.label} needs a calendar entity, got {reference.entity_id}",
                    )
                )
            continue
        if reference.requirement == "forecast" and snapshot.forecast_points < min_forecast_points:
            issues.append(
                Issue(
                    "entity_no_forecast",
                    reference.path,
                    f"{reference.label} references {reference.entity_id}, which publishes "
                    f"{snapshot.forecast_points} forecast points (need {min_forecast_points})",
                )
            )
            continue
        if reference.requirement == "forecast" and snapshot.last_point is not None and snapshot.last_point <= stamp:
            issues.append(
                Issue(
                    "entity_forecast_expired",
                    reference.path,
                    f"{reference.label} references {reference.entity_id}, whose forecast ends at "
                    f"{snapshot.last_point.isoformat()} — every point is in the past",
                )
            )
            continue
        if (
            reference.requirement == "forecast"
            and reference.max_age is not None
            and snapshot.freshness is not None
            and stamp - snapshot.freshness > reference.max_age
        ):
            signal = "was last updated at" if snapshot.updated_at is not None else "starts at"
            issues.append(
                Issue(
                    "entity_forecast_stale",
                    reference.path,
                    f"{reference.label} references {reference.entity_id}, whose forecast "
                    f"{signal} {snapshot.freshness.isoformat()}, more than {reference.max_age} ago",
                    severity="warning",
                )
            )
    return issues


#: Every reference repair id carries this marker, which is what lets a reload
#: recognise the repairs *it* owns in a registry it does not remember writing to.
REFERENCE_REPAIR_PREFIX = "reference_"


def repair_key(reference: Reference) -> str:
    """A stable, one-per-reference repair identifier."""
    return f"{REFERENCE_REPAIR_PREFIX}{reference.entity_id.replace('.', '_')}"


def repair_id(entry_id: str, reference: Reference) -> str:
    """The issue id of one reference repair.

    Issue ids are global to the domain, so the config entry id is part of the id:
    two fleetassistant sites in one Home Assistant must not fight over a repair.
    """
    return f"{entry_id}_{repair_key(reference)}"


def reference_repair_pattern(entry_id: str) -> str:
    """A regex that selects this entry's reference repairs in the issue registry.

    Home Assistant matches it from the start of the issue id, so the trailing
    separator matters: ``…_reference_`` must not also select a repair family we add
    later whose name starts with the same letters.
    """
    return rf"^{re.escape(entry_id)}_{REFERENCE_REPAIR_PREFIX}"


def is_reference_repair(entry_id: str, issue_id: str) -> bool:
    """Whether this issue id belongs to a reference repair of this entry."""
    return issue_id.startswith(f"{entry_id}_{REFERENCE_REPAIR_PREFIX}")


def stale_reference_repairs(
    entry_id: str, existing: Iterable[str], keep: Iterable[str]
) -> tuple[str, ...]:
    """The reference repairs this entry created that no reference needs any more.

    A reload has no memory of the repairs an *earlier* profile created — that
    memory lives in Home Assistant's issue registry, not in our runtime state
    (RL-45: a repair for the placeholder profile's ``sensor.replace_me_load_forecast``
    survived every reload). So the sweep is driven by what the registry holds: any
    issue under this entry's reference namespace that is not in ``keep`` is stale.
    """
    wanted = set(keep)
    return tuple(
        sorted(
            issue_id
            for issue_id in existing
            if is_reference_repair(entry_id, issue_id) and issue_id not in wanted
        )
    )


def _mapping(value: Any) -> Mapping[str, Any]:
    return value if isinstance(value, Mapping) else {}


def _sequence(value: Any) -> list[Any]:
    return list(value) if isinstance(value, (list, tuple)) else []
