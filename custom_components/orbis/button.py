"""Stateless command buttons described by the current Prisma snapshot."""

from homeassistant.components.button import ButtonEntity
from homeassistant.core import callback
from homeassistant.exceptions import HomeAssistantError
from homeassistant.util import slugify

from .migration import DOMAIN
from .projection import Projection


async def async_setup_entry(hass, entry, async_add_entities):
    projection: Projection = hass.data["orbis_projection"]
    known = set()

    @callback
    def update():
        additions = []
        for key in projection.buttons:
            identity = (projection.installation_id, key)
            if identity not in known:
                known.add(identity)
                additions.append(CommandButton(projection, *identity))
        if additions:
            async_add_entities(additions)

    projection.button_listeners.add(update)
    entry.async_on_unload(lambda: projection.button_listeners.discard(update))
    update()


class CommandButton(ButtonEntity):
    _attr_should_poll = False

    def __init__(self, projection, installation_id, key):
        self.projection = projection
        self.installation_id = installation_id
        self.key = key
        self._attr_unique_id = f"{installation_id}:button:{key}"
        self.entity_id = f"button.orbis_{slugify(key)}"
        self._attr_name = projection.buttons[key]["name"]

    @property
    def row(self):
        if self.installation_id == self.projection.installation_id:
            return self.projection.buttons.get(self.key)
        return None

    @property
    def available(self):
        ingress = self.projection.ingress
        return (
            self.projection.fresh
            and ingress is not None
            and ingress.owner is self.projection.owner
            and ingress.installation == self.installation_id
            and self.row is not None
            and self.row["available"]
        )

    async def async_added_to_hass(self):
        await super().async_added_to_hass()

        @callback
        def update():
            if self.row:
                self._attr_name = self.row["name"]
            self.async_write_ha_state()

        self.projection.button_listeners.add(update)
        self.async_on_remove(lambda: self.projection.button_listeners.discard(update))

    async def async_press(self):
        row = self.row
        if not self.available or not row:
            raise HomeAssistantError("Der Knopf ist derzeit nicht verfügbar.")
        receipt = await self.hass.services.async_call(
            DOMAIN,
            "send_command",
            {field: row[field] for field in ("contract_id", "command", "arguments")},
            blocking=True,
            return_response=True,
            context=self._context,
        )
        if not receipt or receipt.get("status") != "accepted":
            raise HomeAssistantError("Prisma hat den Befehl nicht bestätigt.")
