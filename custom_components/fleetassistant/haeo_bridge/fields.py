"""HAEO element fields: what each element type stores, and how we fill it.

Read from ``hass-energy/haeo`` v0.5.0 ``core/schema/elements/*.py`` and
``core/schema/sections/*.py`` on 2026-11-06. Three facts shape this module:

1. **Every element config is sectioned.** ``grid`` stores
   ``pricing``/``power_limits``; ``battery`` stores
   ``storage``/``limits``/``power_limits``/``pricing``/``efficiency``/``advanced``;
   ``load`` and ``solar`` store ``forecast``/``curtailment``; ``ev`` stores
   ``vehicle``/``charging``/``trip``/``public_charging``/``efficiency``/``advanced``.
2. **Every value is a tagged schema value**, not a bare number:
   ``{"type": "constant", "value": 12.0}`` or ``{"type": "entity", "value": ["sensor.x"]}``.
3. **Connectivity is a field, not an entry.** ``ConnectedCommonConfig`` requires
   ``connection`` = ``{"type": "connection_target", "value": "<element name>"}``,
   so topology is expressed by pointing each element at a junction (switchboard).

Names and shapes here are source-verified, and since 2026-11-08 they are also
live-verified: a real HAEO 0.5.0 accepted payloads built from this table for grid,
solar, battery, load and policy elements (``ELEMENT_FIELDS_LIVE_VERIFIED``, F-086,
F-090; docs/ops/LIVE_TESTING.md). Every rejection that run produced is now a
regression we know how to read.

Nothing here imports Home Assistant.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, field
from typing import Any, Literal

from . import contracts

ValueKind = Literal["entity", "constant", "none", "percent"]

SOURCE_ELEMENTS = "haeo@0.5.0 core/schema/elements/"
SOURCE_SECTIONS = "haeo@0.5.0 core/schema/sections/"

#: Section name holding an element's own power limits (grid, battery).
SECTION_POWER_LIMITS = "power_limits"
SECTION_PRICING = "pricing"
SECTION_STORAGE = "storage"
SECTION_LIMITS = "limits"
SECTION_EFFICIENCY = "efficiency"
SECTION_ADVANCED = "advanced"
SECTION_FORECAST = "forecast"
SECTION_CURTAILMENT = "curtailment"
SECTION_VEHICLE = "vehicle"
SECTION_CHARGING = "charging"
SECTION_PUBLIC_CHARGING = "public_charging"
SECTION_SCHEDULE = "schedule"
SECTION_POWER = "power"

#: Field name HAEO requires on every connected element (``sections/common.py``).
CONNECTION_FIELD = "connection"
#: Tagged-value type for a connection target (``core/schema/connection_target.py``).
CONNECTION_TARGET_TYPE = "connection_target"
#: Element type used as the shared node elements connect to (``element_type.py``).
JUNCTION_TYPE = "junction"
#: Symbolic connection target: HAEO's own switchboard junction, whose title HAEO
#: takes from a translated string (F-062) and which therefore cannot be written
#: into a plan. The driver resolves it from the hub's subentries at apply time
#: (ADR-0025).
HUB_SWITCHBOARD = "hub_switchboard"


def is_switchboard(connection: str | None) -> bool:
    """True when ``connection`` is the symbolic switchboard target."""
    return connection == HUB_SWITCHBOARD


@dataclass(frozen=True)
class FieldSpec:
    """One HAEO element field and where its value comes from."""

    section: str
    field: str
    kind: ValueKind
    #: Profile key that fills it. ``None`` means we always write ``default``.
    profile_key: str | None = None
    required: bool = False
    default: Any = None
    unit: str = ""
    source: str = ""


def _f(  # noqa: PLR0913 - a field table row is inherently wide
    section: str,
    field: str,
    kind: ValueKind,
    profile_key: str | None = None,
    *,
    required: bool = False,
    default: Any = None,
    unit: str = "",
    source: str = "",
) -> FieldSpec:
    return FieldSpec(
        section=section,
        field=field,
        kind=kind,
        profile_key=profile_key,
        required=required,
        default=default,
        unit=unit,
        source=source,
    )


GRID_FIELDS = (
    _f(SECTION_PRICING, "price_source_target", "entity", "import_price_entity", required=True, unit="currency/kWh", source=SOURCE_ELEMENTS + "grid.py"),
    _f(SECTION_PRICING, "price_target_source", "entity", "export_price_entity", required=True, unit="currency/kWh", source=SOURCE_ELEMENTS + "grid.py"),
    _f(SECTION_POWER_LIMITS, "max_power_source_target", "constant", "import_limit_kw", unit="kW", source=SOURCE_ELEMENTS + "grid.py"),
    _f(SECTION_POWER_LIMITS, "max_power_target_source", "constant", "export_limit_kw", unit="kW", source=SOURCE_ELEMENTS + "grid.py"),
)

BATTERY_FIELDS = (
    _f(SECTION_STORAGE, "capacity", "constant", "capacity_kwh", required=True, unit="kWh", source=SOURCE_ELEMENTS + "battery.py"),
    # Required by HAEO's StorageSocConfig with no default: a live apply stopped at
    # ``required key not provided at 'storage.initial_charge_percentage'``
    # (2026-11-08, F-083). Never defaulted here — the starting state of a battery is
    # site data, not a convention.
    _f(SECTION_STORAGE, "initial_charge_percentage", "percent", "initial_soc_pct", required=True, unit="%", source=SOURCE_ELEMENTS + "battery.py"),
    _f(SECTION_LIMITS, "min_charge_percentage", "percent", "min_soc_pct", unit="%", source=SOURCE_ELEMENTS + "battery.py"),
    _f(SECTION_LIMITS, "max_charge_percentage", "percent", "max_soc_pct", unit="%", source=SOURCE_ELEMENTS + "battery.py"),
    _f(SECTION_POWER_LIMITS, "max_power_target_source", "constant", "max_charge_kw", unit="kW", source=SOURCE_ELEMENTS + "battery.py"),
    _f(SECTION_POWER_LIMITS, "max_power_source_target", "constant", "max_discharge_kw", unit="kW", source=SOURCE_ELEMENTS + "battery.py"),
    # Efficiency is a percentage (0..100) on the wire and a 0..1 ratio in the model:
    # HAEO divides by 100 when it loads the field (F-084), and only then does the
    # segment compute ``output = input * efficiency`` (F-058). HAEO's form rejects
    # anything outside 50..100 (F-085), which is exactly what a live apply hit when
    # we sent a ratio (2026-11-08).
    _f(SECTION_EFFICIENCY, "efficiency_source_target", "percent", "charge_efficiency_pct", required=True, default=95.0, unit="%", source=SOURCE_SECTIONS + "efficiency.py"),
    _f(SECTION_EFFICIENCY, "efficiency_target_source", "percent", "discharge_efficiency_pct", required=True, default=95.0, unit="%", source=SOURCE_SECTIONS + "efficiency.py"),
    _f(SECTION_PRICING, "salvage_value", "constant", "salvage_value", unit="currency/kWh", source=SOURCE_ELEMENTS + "battery.py"),
    # Required by BatteryAdvancedConfig with no default in the schema; HAEO's own
    # form default is 100.0 (a penalty rate, not a price). We write it explicitly.
    _f(SECTION_ADVANCED, "charge_limit_cost", "constant", "charge_limit_cost", required=True, default=100.0, unit="currency/kWh", source=SOURCE_ELEMENTS + "battery.py"),
)

LOAD_FIELDS = (
    _f(SECTION_FORECAST, "forecast", "entity", "forecast_entity", required=True, unit="kW", source=SOURCE_ELEMENTS + "load.py"),
    _f(SECTION_CURTAILMENT, "curtailment", "constant", "curtailment_allowed", default=False, unit="bool", source=SOURCE_ELEMENTS + "load.py"),
)

SOLAR_FIELDS = (
    _f(SECTION_FORECAST, "forecast", "entity", "forecast_entity", required=True, unit="kW", source=SOURCE_ELEMENTS + "solar.py"),
    _f(SECTION_CURTAILMENT, "curtailment", "constant", "curtailment_allowed", default=True, unit="bool", source=SOURCE_ELEMENTS + "solar.py"),
)

EV_FIELDS = (
    _f(SECTION_VEHICLE, "capacity", "constant", "capacity_kwh", required=True, unit="kWh", source=SOURCE_ELEMENTS + "ev.py"),
    _f(SECTION_VEHICLE, "energy_per_distance", "constant", "energy_per_distance", required=True, unit="kWh/km", source=SOURCE_ELEMENTS + "ev.py"),
    _f(SECTION_VEHICLE, "current_soc", "entity", "current_soc_entity", required=True, unit="%", source=SOURCE_ELEMENTS + "ev.py"),
    _f(SECTION_VEHICLE, "min_charge_percentage", "percent", "min_soc_pct", unit="%", source=SOURCE_ELEMENTS + "ev.py"),
    _f(SECTION_CHARGING, "max_charge_rate", "constant", "max_charge_kw", required=True, unit="kW", source=SOURCE_ELEMENTS + "ev.py"),
    _f(SECTION_CHARGING, "max_discharge_rate", "constant", "max_discharge_kw", unit="kW", source=SOURCE_ELEMENTS + "ev.py"),
    _f(SECTION_CHARGING, "connected", "entity", "connected_entity", required=True, unit="bool", source=SOURCE_ELEMENTS + "ev.py"),
    _f(SECTION_PUBLIC_CHARGING, "public_charging_price", "constant", "public_charging_price", default=0.6, unit="currency/kWh", source=SOURCE_ELEMENTS + "ev.py"),
    # Efficiency is a percentage on the wire (F-084); HAEO's form rejects anything
    # outside 50..100 (F-085) and its loader divides by 100 for the model (F-058).
    _f(SECTION_EFFICIENCY, "efficiency_source_target", "percent", "charge_efficiency_pct", required=True, default=95.0, unit="%", source=SOURCE_SECTIONS + "efficiency.py"),
    _f(SECTION_EFFICIENCY, "efficiency_target_source", "percent", "discharge_efficiency_pct", required=True, default=95.0, unit="%", source=SOURCE_SECTIONS + "efficiency.py"),
    _f(SECTION_ADVANCED, "charge_limit_cost", "constant", "charge_limit_cost", required=True, default=100.0, unit="currency/kWh", source=SOURCE_ELEMENTS + "ev.py"),
)

#: HAEO's ``ev`` models a vehicle, so no profile kind maps to it (ADR-0016).
#: Kept as a recorded table for the day a gateway profile carries vehicle state.
EV_VEHICLE_FIELDS = EV_FIELDS

#: A controllable charger is a deferrable load: HAEO requires a run-window
#: calendar and pays a deficit/overage price for energy delivered outside the
#: window's requirement (``core/schema/elements/deferrable_load.py``).
DEFERRABLE_LOAD_FIELDS = (
    _f(SECTION_SCHEDULE, "window_calendar", "entity", "window_calendar", required=True, unit="calendar", source=SOURCE_ELEMENTS + "deferrable_load.py"),
    _f(SECTION_POWER, "max_power", "constant", "max_charge_kw", unit="kW", source=SOURCE_ELEMENTS + "deferrable_load.py"),
    _f(SECTION_PRICING, "deficit_price", "constant", "deficit_price", default=10.0, unit="currency/kWh", source=SOURCE_ELEMENTS + "deferrable_load.py"),
    _f(SECTION_PRICING, "overage_price", "constant", "overage_price", default=0.0, unit="currency/kWh", source=SOURCE_ELEMENTS + "deferrable_load.py"),
)

#: Per HAEO element type: the fields we fill (source-verified names only).
#: Keyed by HAEO type, not profile kind: the sections belong to the element, and
#: a kind that maps to ``junction`` (or to nothing) carries no fields at all.
ELEMENT_FIELDS: dict[str, tuple[FieldSpec, ...]] = {
    "grid": GRID_FIELDS,
    "battery": BATTERY_FIELDS,
    "load": LOAD_FIELDS,
    "solar": SOLAR_FIELDS,
    "deferrable_load": DEFERRABLE_LOAD_FIELDS,
}

#: Profile keys that describe the site, not the element. They must never reach
#: HAEO: its flows reject unknown fields, and vendor names are not model inputs.
PROFILE_ONLY_KEYS = frozenset(
    {
        "id",
        "kind",
        "name",
        "notes",
        "vendor",
        "model",
        "topology",
        "peak_kw",
        "degradation_cost",
        "forecast_entity",  # consumed by LOAD/SOLAR fields, not free-form
        "haeo_name",
    }
)

#: OQ-021 superseded: HAEO stores efficiency as a percentage and divides by 100 at
#: load time (F-084), so our percent-valued fields are written unchanged. A live
#: HAEO 0.5.0 accepted these payloads on 2026-11-08 (F-086, F-090).
ELEMENT_FIELDS_LIVE_VERIFIED = True
ELEMENT_FIELDS_SOURCE = (
    f"SOURCE_VERIFIED field table from haeo@{contracts.HAEO_SURFACE_VERSION} "
    "core/schema/elements/*.py; LIVE_VERIFIED 2026-11-08 on a real instance (F-086..F-093)"
)


def tag_value(kind: ValueKind, value: Any) -> dict[str, Any]:
    """Wrap a raw value the way HAEO stores it."""
    if kind == "entity":
        if isinstance(value, str):
            value = [value]
        return {"type": "entity", "value": list(value)}
    if kind == "none":
        return {"type": "none", "value": None}
    if kind == "percent":
        # HAEO stores percentages (0..100) and divides by 100 when it loads them:
        # ``config_loader.py`` treats STATE_OF_CHARGE and EFFICIENCY as percent
        # fields (F-084), so the adapters downstream already work on ratios.
        # A 20 in a profile therefore reaches HAEO as 20, not 0.2 — sending 0.2
        # would mean 0.2 % of capacity (F-053 was wrong on this point).
        return {"type": "constant", "value": float(value)}
    return {"type": "constant", "value": value}


#: HAEO's forms read a ChooseSelector value through ``active_choice``; the stored
#: shape puts the same choice in ``type``. Live 2026-11-08: submitting the stored
#: shape fails the subentry schema, and HAEO's ``preprocess_choose_selector_input``
#: converts this wire shape back to the stored one, so they are a round trip (F-074).
CHOICE_KEY = "active_choice"
CHOICE_ENTITY = "entity"
CHOICE_CONSTANT = "constant"
CHOICE_NONE = "none"
#: HAEO's policy endpoints choose between "any element" and named elements.
POLICY_CHOICE_ELEMENTS = "elements"
POLICY_RULE_NAME_FIELD = "rule_name"


def form_value(stored: Any) -> Any:
    """One stored tagged value in the shape HAEO's forms accept.

    Anything that is not a tagged value (a policy's ``rules`` list, a plain
    string) is passed through untouched.
    """
    if not isinstance(stored, dict) or "type" not in stored:
        return stored
    kind = stored.get("type")
    value = stored.get("value")
    if kind == "entity":
        if isinstance(value, str):
            value = [value]
        return {CHOICE_KEY: CHOICE_ENTITY, CHOICE_ENTITY: list(value or [])}
    if kind == "none":
        return {CHOICE_KEY: CHOICE_NONE}
    return {CHOICE_KEY: CHOICE_CONSTANT, CHOICE_CONSTANT: value}


def _endpoint_choice(names):
    """One policy endpoint as HAEO's endpoint choose selector reads it.

    ``POLICY_WILDCARD`` means "any element", which HAEO models as the ``none``
    choice (``""`` after normalisation), not as a literal participant (F-087).
    """
    chosen = [str(name) for name in (names or []) if str(name) != contracts.POLICY_WILDCARD]
    if not chosen:
        return {CHOICE_KEY: CHOICE_NONE}
    return {CHOICE_KEY: POLICY_CHOICE_ELEMENTS, POLICY_CHOICE_ELEMENTS: chosen}


def policy_rule_payload(rule):
    """One profile rule in the shape HAEO's policy *form* accepts (F-087).

    HAEO's policy flow adds exactly one rule per submission and appends it to the
    single ``Policies`` subentry, so a policy element with several rules is
    several flow calls. The field names differ from the stored rule: the form asks
    for ``rule_name``/``enabled``/``source``/``target``/``price``.
    """
    payload = {
        POLICY_RULE_NAME_FIELD: str(rule.get("name", "")),
        "enabled": bool(rule.get("enabled", True)),
        "price": form_value(rule.get("price")),
    }
    for key in ("source", "target"):
        if key in rule:
            payload[key] = _endpoint_choice(rule[key])
    return payload


def policy_rule_stored(rule):
    """What HAEO stores for one rule, so a diff compares like with like (F-087).

    The wildcard endpoint is not stored at all (HAEO drops the ``none`` choice),
    the price stays a tagged value and ``enabled`` is always present.
    """
    stored = {
        "name": str(rule.get("name", "")),
        "enabled": bool(rule.get("enabled", True)),
        "price": rule.get("price"),
    }
    for key in ("source", "target"):
        names = [str(name) for name in (rule.get(key) or []) if str(name) != contracts.POLICY_WILDCARD]
        if names:
            stored[key] = names
    return stored


def connection_target(name: str) -> dict[str, Any]:
    """Tagged connection target pointing an element at a junction by name."""
    return {"type": CONNECTION_TARGET_TYPE, "value": name}


@dataclass(frozen=True)
class CompiledFields:
    """Sections for one element, plus what we could not fill."""

    sections: dict[str, dict[str, Any]] = field(default_factory=dict)
    missing: tuple[tuple[str, str], ...] = ()
    ignored: tuple[str, ...] = ()

    def as_dict(self) -> dict[str, Any]:
        return {"sections": self.sections, "missing": [list(m) for m in self.missing], "ignored": list(self.ignored)}


def compile_element_fields(element: dict[str, Any], haeo_type: str | None) -> CompiledFields:
    """Build HAEO sections for one profile element of HAEO type ``haeo_type``.

    Returns the sections, the ``(section, field)`` pairs that are required but
    have no source in the profile, and the profile keys we dropped (reported,
    never silently forwarded).
    """
    specs = ELEMENT_FIELDS.get(haeo_type or "", ())
    sections: dict[str, dict[str, Any]] = {}
    missing: list[tuple[str, str]] = []
    for spec in specs:
        value = None
        if spec.profile_key is not None and spec.profile_key in element:
            value = element[spec.profile_key]
        elif spec.default is not None:
            value = spec.default
        if value is None:
            if spec.required:
                missing.append((spec.section, spec.field))
            continue
        sections.setdefault(spec.section, {})[spec.field] = tag_value(spec.kind, value)
    consumed = {spec.profile_key for spec in specs if spec.profile_key}
    ignored = tuple(sorted(key for key in element if key not in consumed and key not in PROFILE_ONLY_KEYS))
    return CompiledFields(sections=sections, missing=tuple(missing), ignored=ignored)


def section_names(haeo_type: str | None) -> tuple[str, ...]:
    """Sections HAEO's form for this element declares, in table order.

    HAEO wraps every *non-empty* section of an element's schema in
    ``vol.Required(section)``, so a form submission must carry the key even when
    the plan has nothing to put in it. A live apply failed with
    ``required key not provided at 'pricing'`` on a battery whose profile carried
    no salvage value (F-086).
    """
    seen: dict[str, None] = {}
    for spec in ELEMENT_FIELDS.get(haeo_type or "", ()):
        seen.setdefault(spec.section, None)
    return tuple(seen)


def element_payload(
    name: str,
    haeo_type: str,
    sections: dict[str, dict[str, Any]],
    connection: str | None,
    flat: Mapping[str, Any] | None = None,
    *,
    form: bool = False,
) -> dict[str, Any]:
    """Element data as HAEO's subentry flow/subentry stores it.

    ``sections`` become nested objects; ``flat`` keys are stored at the top level
    (a ``policy`` element keeps its ``rules`` list there, next to ``name``).

    ``form=True`` produces the *wire* shape a subentry form accepts instead of the
    stored shape: no ``element_type`` (the flow handler supplies it, F-075), a
    plain connection name rather than a tagged target, and every field as a
    choose-selector value. Use :func:`element_payload` for diffing against what
    HAEO reports and ``form=True`` for anything submitted to a flow.

    Every section the element type declares is present in both shapes, empty when
    the plan has nothing for it: HAEO's form requires the key, and its
    ``preprocess_sectioned_choose_input`` stores an empty section as ``{}``, so the
    stored shape has to match or every re-apply would look like a change (F-086).
    """
    payload: dict[str, Any] = {
        contracts.CONF_NAME: name,
        contracts.CONF_ELEMENT_TYPE: haeo_type,
    }
    if connection is not None:
        payload[CONNECTION_FIELD] = connection_target(connection)
    for section in section_names(haeo_type):
        payload[section] = dict(sections.get(section, {}))
    for section, values in sections.items():
        payload.setdefault(section, dict(values))
    for key, value in (flat or {}).items():
        payload[key] = value
    if not form:
        return payload
    # HAEO's element forms reject 'element_type': the flow handler owns the type
    # and writes it into subentry.data itself (flows/element_flow.py).
    payload.pop(contracts.CONF_ELEMENT_TYPE, None)
    if connection is not None:
        payload[CONNECTION_FIELD] = connection
    # Same declared sections, now in the choose-selector wire shape.
    for section in payload:
        values = payload[section]
        if isinstance(values, dict) and section not in (CONNECTION_FIELD,):
            payload[section] = {key: form_value(value) for key, value in values.items()}
    for key, value in (flat or {}).items():
        payload[key] = form_value(value)
    return payload
