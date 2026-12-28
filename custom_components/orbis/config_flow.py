"""One bridge. Only an explicit user action can hand its rows back."""

from homeassistant import config_entries
from homeassistant.core import callback
from homeassistant.exceptions import ConfigEntryError, HomeAssistantError

from .migration import DOMAIN, async_check_legacy, async_return_to_legacy, inactive_legacy


class BridgeFlow(config_entries.ConfigFlow, domain=DOMAIN):
    VERSION = 1

    async def async_step_user(self, user_input=None):
        if self._async_current_entries():
            return self.async_abort(reason="single_instance_allowed")
        try:
            old = await async_check_legacy(self.hass)
        except ConfigEntryError:
            return self.async_abort(reason="legacy_active")
        if user_input is None:
            return self.async_show_form(step_id="user")
        if old is None:
            return self.async_create_entry(title="Orbis", data={})
        await self.async_set_unique_id(old.entry_id)
        self._abort_if_unique_id_configured()
        return self.async_create_entry(
            title="Orbis" if old.title == "Traber" else old.title,
            data=dict(old.data),
            options=dict(old.options),
        )

    @staticmethod
    @callback
    def async_get_options_flow(config_entry):
        return ReturnFlow()


class ReturnFlow(config_entries.OptionsFlow):
    async def async_step_init(self, user_input=None):
        try:
            old = inactive_legacy(self.hass)
            if old is None or old.entry_id != self.config_entry.unique_id:
                return self.async_abort(reason="no_legacy")
            if user_input is None:
                return self.async_show_form(step_id="init")
            await async_return_to_legacy(self.hass, self.config_entry)
        except HomeAssistantError, ValueError:
            return self.async_abort(reason="rollback_failed")
        return self.async_abort(reason="returned")
