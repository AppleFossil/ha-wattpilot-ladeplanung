"""Sensor entities for the Fronius Wattpilot integration."""

from __future__ import annotations

import html
import logging
from math import isfinite
from types import SimpleNamespace
from typing import TYPE_CHECKING, Any, Final

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
)
from homeassistant.components.sensor.const import UNIT_CONVERTERS, SensorStateClass
from homeassistant.const import (
    CONF_FRIENDLY_NAME,
    CONF_IP_ADDRESS,
    STATE_UNKNOWN,
)
from homeassistant.core import HomeAssistant
from homeassistant.helpers.update_coordinator import CoordinatorEntity
from homeassistant.util import dt as dt_util

from .const import DEFAULT_NAME
from .coordinator import WattpilotCoordinator
from .descriptions import (
    SENSOR_DESCRIPTIONS,
    SOURCE_PROPERTY,
    WattpilotSensorEntityDescription,
)
from .entities import (
    ChargerPlatformEntity,
    async_delegate_entity_id_changed,
    filter_descriptions,
)
from .utils import register_push_entity

if TYPE_CHECKING:
    from collections.abc import Iterable

    from homeassistant.helpers.entity_platform import AddEntitiesCallback

    from .types import WattpilotConfigEntry

_LOGGER: Final = logging.getLogger(__name__)
PLATFORM = "sensor"
PARALLEL_UPDATES = 0


async def async_setup_entry(
    hass: HomeAssistant,
    entry: WattpilotConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up the sensor platform."""
    _LOGGER.debug("Setting up %s platform entry: %s", PLATFORM, entry.entry_id)

    charger = entry.runtime_data.charger
    async_add_entities([WattpilotSpotPrice(entry)])
    push_entities = entry.runtime_data.push_entities
    charger_id = str(
        entry.data.get(
            CONF_FRIENDLY_NAME, entry.data.get(CONF_IP_ADDRESS, DEFAULT_NAME)
        )
    )

    descriptions = filter_descriptions(SENSOR_DESCRIPTIONS, charger, entry, charger_id)

    entities: list[ChargerSensor] = []
    for desc in descriptions:
        entity = ChargerSensor(hass, entry, desc, charger)
        if getattr(entity, "_init_failed", True):
            continue
        entities.append(entity)
        if entity._source == SOURCE_PROPERTY:
            register_push_entity(push_entities, entity._identifier, entity)

    _LOGGER.info(
        "%s - async_setup_entry: setup %s %s entities",
        entry.entry_id,
        len(entities),
        PLATFORM,
    )
    if entities:
        async_add_entities(entities)


class ChargerSensor(ChargerPlatformEntity, SensorEntity):
    """Sensor class for Fronius Wattpilot integration."""

    _state_attr = "_attr_native_value"
    entity_description: WattpilotSensorEntityDescription

    def _init_platform_specific(self) -> None:
        """Platform specific init actions."""
        desc = self.entity_description

        # Set native unit of measurement from description
        self._attr_native_unit_of_measurement = desc.native_unit_of_measurement

        # Set suggested unit of measurement if valid for the device class
        if desc.device_class is not None:
            unit_converter = UNIT_CONVERTERS.get(desc.device_class)
            if (
                unit_converter is not None
                and self._attr_native_unit_of_measurement in unit_converter.VALID_UNITS
            ):
                self._attr_suggested_unit_of_measurement = (
                    desc.native_unit_of_measurement
                )

        # Enum mapping for display values
        if desc.enum is not None:
            self._state_enum = dict(desc.enum)
            if self._attr_native_value in self._state_enum:
                self._attr_native_value = self._state_enum[self._attr_native_value]

        # HTML unescape flag
        if desc.html_unescape:
            self._html_unescape = True

    async def _async_update_validate_platform_state(
        self, state: Any = None
    ) -> Any | None:
        """Async: Validate the given state for sensor specific requirements."""
        try:
            if self.entity_description.device_class == SensorDeviceClass.TIMESTAMP:
                # Timestamp sensors must provide a datetime object, never a
                # string ("2022-03-06 12:27:42.504 +01:00" from the charger).
                if state is None or state == "None":
                    return None
                if isinstance(state, str):
                    state = dt_util.parse_datetime(state) or dt_util.parse_datetime(
                        state.replace(" +", "+").replace(" -", "-")
                    )
                if state is not None:
                    # HA requires timezone-aware datetimes; assume HA's
                    # timezone if the charger value is naive.
                    state = dt_util.as_local(state)
                return state
            if (
                hasattr(self, "_html_unescape")
                and self._html_unescape
                and isinstance(state, str)
            ):
                state = html.unescape(state)

            if hasattr(self, "_state_enum"):
                if (
                    state is None or state == "None"
                ) and self._default_state is not None:
                    state = self._default_state
                if state in self._state_enum:
                    state = self._state_enum[state]
                elif state in self._state_enum.values():
                    pass
                elif state is None or state == "None":
                    state = STATE_UNKNOWN
                else:
                    _LOGGER.warning(
                        "%s - %s: _async_update_validate_platform_state failed: state %s not within enum values: %s",
                        self._charger_id,
                        self._identifier,
                        state,
                        self._state_enum,
                    )
            elif state is None or state == "None":
                # For sensors with a numeric device_class and unit, return None
                # so HA treats it as "unknown" without raising ValueError.
                # Only use STATE_UNKNOWN for text-based sensors.
                if self._attr_native_unit_of_measurement is not None:
                    return None
                state = STATE_UNKNOWN
            # For TOTAL_INCREASING sensors, clamp negative values, apply
            # precision rounding, and enforce monotonicity to prevent
            # floating-point noise from causing HA recorder warnings.
            if (
                self.entity_description.state_class == SensorStateClass.TOTAL_INCREASING
                and isinstance(state, int | float)
            ):
                state = max(0, state)
                precision = self.entity_description.suggested_display_precision
                if precision is not None:
                    state = round(state, precision)
                # Prevent tiny floating-point noise from causing HA recorder warnings
                # by enforcing monotonicity for small drops, but allow significant
                # drops (>= 1.0) to pass through so true resets (e.g. new session) work.
                if (
                    isinstance(self._attr_native_value, int | float)
                    and state < self._attr_native_value
                    and (self._attr_native_value - state) < 1.0
                ):
                    state = self._attr_native_value
            if self._attr_native_unit_of_measurement is not None:
                self._attr_native_value = state
            return state
        except Exception as e:
            _LOGGER.error(
                "%s - %s: _async_update_validate_platform_state failed: %s (%s.%s)",
                self._charger_id,
                self._identifier,
                str(e),
                e.__class__.__module__,
                type(e).__name__,
            )
            return None


# Bound untrusted firmware price collections.
MAX_PRICE_NODES: Final = 2048
MAX_PRICE_DEPTH: Final = 6
MAX_PRICE_INTERVAL: Final = 86400


class WattpilotSpotPrice(CoordinatorEntity[WattpilotCoordinator], SensorEntity):
    """Read and validate the charger market-price feed without update storms."""

    _attr_name = "Fronius Wattpilot Boersenpreis"
    _attr_native_unit_of_measurement = "ct/kWh"
    _attr_suggested_display_precision = 2
    _attr_icon = "mdi:chart-line"

    def __init__(self, entry: WattpilotConfigEntry) -> None:
        """Keep the installed spot-price identity and parsing cache."""
        super().__init__(entry.runtime_data.coordinator)
        self._attr_unique_id = f"{entry.entry_id}_spot_price"
        self._price_fingerprint: str | None = None
        self._written_fingerprint: str | None = None
        self._written_available: bool | None = None
        self._parsed_prices: list[dict[str, float]] = []
        self._current_period: dict[str, float] | None = None
        self._warned_shapes: set[tuple[str, tuple[str, ...]]] = set()

    def async_entity_id_changed(self, old_entity_id: str) -> None:
        """Delegate in-place entity renaming to Home Assistant."""
        async_delegate_entity_id_changed(super(), old_entity_id)

    @staticmethod
    def _mapping(value: Any) -> dict[str, Any]:
        if isinstance(value, dict):
            return value
        if isinstance(value, SimpleNamespace):
            return vars(value)
        return {}

    @classmethod
    def _period(cls, value: Any) -> dict[str, float] | None:
        data = cls._mapping(value)
        try:
            start, end, price = (
                float(data[key]) for key in ("start", "end", "marketprice")
            )
            if not all(isfinite(x) for x in (start, end, price)) or end <= start:
                return None
            return {
                "start": int(start),
                "end": int(end),
                "marketprice": round(price, 2),
            }
        except (KeyError, TypeError, ValueError, OverflowError):
            return None

    @classmethod
    def _periods(
        cls, raw: Any, current: dict[str, float] | None = None
    ) -> list[dict[str, float]]:
        """Accept lists, indexed objects and wrapped price collections."""
        result: dict[tuple[float, float], dict[str, float]] = {}
        pending = [(raw, 0)]
        seen = set()
        visited = 0
        while pending and visited < MAX_PRICE_NODES:
            value, depth = pending.pop()
            visited += 1
            if id(value) in seen:
                continue
            seen.add(id(value))
            mapping = cls._mapping(value)
            values = mapping.get("marketprice")
            if (
                isinstance(values, (list, tuple))
                and "start" in mapping
                and "interval" in mapping
            ):
                try:
                    start = float(mapping["start"])
                    interval = float(mapping["interval"])
                    if current and interval * 60 == current["end"] - current["start"]:
                        interval *= 60
                    if (
                        not isfinite(start)
                        or not isfinite(interval)
                        or interval <= 0
                        or interval > MAX_PRICE_INTERVAL
                    ):
                        continue
                    for index, price in enumerate(values[:MAX_PRICE_NODES]):
                        item = cls._period(
                            {
                                "start": start + index * interval,
                                "end": start + (index + 1) * interval,
                                "marketprice": price,
                            }
                        )
                        if item is not None:
                            result[(item["start"], item["end"])] = item
                except (TypeError, ValueError, OverflowError):
                    pass
                continue
            period = cls._period(value)
            if period is not None:
                result[(period["start"], period["end"])] = period
                continue
            if depth >= MAX_PRICE_DEPTH:
                continue
            children: Iterable[Any]
            if isinstance(value, (list, tuple)):
                children = value
            else:
                children = cls._mapping(value).values()
            pending.extend((child, depth + 1) for child in children)
        return sorted(result.values(), key=lambda item: (item["start"], item["end"]))

    def _fingerprint(self) -> str:
        data = self.coordinator.data or {}
        return repr((data.get("awcp"), data.get("awpl"), data.get("awc")))

    def _refresh_prices(self) -> None:
        fingerprint = self._fingerprint()
        if fingerprint == self._price_fingerprint:
            return
        data = self.coordinator.data or {}
        raw = data.get("awpl")
        self._current_period = self._period(data.get("awcp"))
        self._parsed_prices = self._periods(raw, self._current_period)
        self._price_fingerprint = fingerprint
        mapping = self._mapping(raw)
        shape = (type(raw).__name__, tuple(str(key) for key in mapping))
        if raw and not self._parsed_prices and shape not in self._warned_shapes:
            self._warned_shapes.add(shape)
            _LOGGER.warning(
                "Wattpilot price feed has no valid periods (type=%s, keys=%s)", *shape
            )

    def _handle_coordinator_update(self) -> None:
        fingerprint = self._fingerprint()
        available = self.available
        if (
            fingerprint == self._written_fingerprint
            and available == self._written_available
        ):
            return
        self._written_fingerprint = fingerprint
        self._written_available = available
        self.async_write_ha_state()

    @property
    def native_value(self) -> float | None:
        """Return the firmware current-period market price in ct/kWh."""
        self._refresh_prices()
        return self._current_period["marketprice"] if self._current_period else None

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        """Expose validated periods without adding tariff surcharges."""
        self._refresh_prices()
        data = self.coordinator.data or {}
        raw = data.get("awpl")
        return {
            "prices": self._parsed_prices,
            "current_period": self._current_period,
            "price_source": "Wattpilot market prices (without tariff surcharges)",
            "price_data_type": type(raw).__name__,
            "price_data_start": self._mapping(raw).get("start"),
            "price_data_interval": self._mapping(raw).get("interval"),
            "price_values_sample": repr(self._mapping(raw).get("marketprice"))[:160],
            "price_data_keys": [str(key) for key in self._mapping(raw)],
            "tariff_id": data.get("awc"),
            "price_feed_status": "ok" if self._parsed_prices else "no_valid_periods",
        }
