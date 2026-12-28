"""Optional contract values; unknown values never reuse the last state."""

from homeassistant.components.sensor import SensorEntity
from homeassistant.core import callback
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er
from homeassistant.util import slugify

from .projection import Projection

KEY = "orbis_projection"
DISPLAY_PRECISION = {
    "%": 0,
    "°C": 1,
    "°F": 1,
    "K": 1,
    "W": 1,
    "kW": 2,
    "Wh": 1,
    "kWh": 3,
    "lx": 0,
    "lm": 0,
    "m": 0,
    "km": 2,
    "s": 0,
    "min": 0,
    "h": 1,
    "m/s": 1,
    "km/h": 1,
    "mm": 1,
    "hPa": 1,
    "Pa": 0,
    "°": 0,
    "dB": 1,
}


async def async_setup_entry(hass, entry, async_add_entities):
    projection: Projection = hass.data[KEY]
    known = set()

    @callback
    def update():
        additions = []
        for contract_id in projection.rows:
            identity = (projection.installation_id, contract_id)
            if identity not in known:
                known.add(identity)
                sensor = ContractSensor(projection, *identity)
                assert sensor.unique_id is not None
                registry = er.async_get(hass)
                registered = registry.async_get_entity_id("sensor", "orbis", sensor.unique_id)
                row = registry.async_get(registered) if registered else None
                if row and row.device_id:
                    sensor.device_entry = dr.async_get(hass).async_get(row.device_id)
                additions.append(sensor)
        if additions:
            async_add_entities(additions)

    projection.listeners.add(update)
    entry.async_on_unload(lambda: projection.listeners.discard(update))
    update()


class ContractSensor(SensorEntity):
    _attr_should_poll = False

    def __init__(self, projection, installation_id, contract_id):
        self.projection = projection
        self.installation_id = installation_id
        self.contract_id = contract_id
        self._attr_unique_id = f"{installation_id}:{contract_id}"
        # HA 2026.10: an entity suggests its ID by presetting entity_id (unique_id keeps it stable).
        self.entity_id = f"sensor.{projection.entity_prefix}_{slugify(contract_id)}"

    @property
    def row(self):
        return (
            self.projection.rows.get(self.contract_id, {})
            if self.projection.installation_id == self.installation_id
            else {}
        )

    @property
    def name(self):
        return self.row.get("name", self.contract_id)

    @property
    def available(self):
        return self.projection.available and bool(self.row)

    @property
    def native_value(self):
        if self.projection.connected and not self.projection.fresh:
            return None
        if self.row.get("status") == "not_applicable":
            return "not_applicable"
        value = self.row.get("value")
        if type(value) is bool:
            value = "on" if value else "off"
        return (
            value
            if self.row.get("status") in {"valid", "held"}
            and (not isinstance(value, str) or len(value) <= 255)
            else None
        )

    @property
    def native_unit_of_measurement(self):
        return self.row.get("unit") if self.row.get("status") != "not_applicable" else None

    @property
    def suggested_display_precision(self):
        return DISPLAY_PRECISION.get(self.native_unit_of_measurement)

    @property
    def extra_state_attributes(self):
        return {
            "contract_id": self.contract_id,
            "status": self.row.get("status", "unknown") if self.projection.fresh else "stale",
            "quality": self.row.get("quality", "degraded") if self.projection.fresh else "degraded",
            "since_at": self.row.get("since_at"),
            "raw_value": self.row.get("value"),
            **(
                {
                    "primary_field": self.row["primary_field"],
                    "fields": self.row["fields"]
                    if self.projection.fresh
                    else {
                        name: {**field, "status": "stale", "quality": "degraded"}
                        for name, field in self.row["fields"].items()
                    },
                }
                if "fields" in self.row
                else {}
            ),
        }

    async def async_added_to_hass(self):
        listeners = self.projection.sensor_listeners.setdefault(self.contract_id, set())
        listeners.add(self.async_write_ha_state)

        @callback
        def unsubscribe():
            listeners.discard(self.async_write_ha_state)
            if not listeners:
                self.projection.sensor_listeners.pop(self.contract_id, None)

        self.async_on_remove(unsubscribe)
