"""Transfer ownership with HA's registry APIs while both platforms are unloaded."""

from homeassistant import config_entries, loader
from homeassistant.core import callback
from homeassistant.exceptions import ConfigEntryError, HomeAssistantError
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.entity import entity_sources

DOMAIN = "orbis"
LEGACY = "traber"


@callback
def inactive_legacy(hass):
    entries = hass.config_entries.async_entries(LEGACY, include_ignore=False)
    if (
        len(entries) > 1
        or LEGACY in hass.data
        or any(
            hass.services.has_service(LEGACY, name) for name in ("send_command", "register_context")
        )
        or any(
            not item.disabled_by or item.state != config_entries.ConfigEntryState.NOT_LOADED
            for item in entries
        )
    ):
        raise ConfigEntryError("Disable Traber and restart Home Assistant first")
    return entries[0] if entries else None


async def async_check_legacy(hass):
    # The old release cannot guard against a later manual re-enable. Do not
    # run while HA can still load it, even when its entry is disabled.
    if LEGACY in await loader.async_get_custom_components(hass):
        raise ConfigEntryError("Remove the Traber download and restart Home Assistant first")
    return inactive_legacy(hass)


@callback
def transfer(hass, source, target):
    """Preflight all identities, then move them without yielding to other setups."""
    entities = er.async_get(hass)
    devices = dr.async_get(hass)
    loaded = entity_sources(hass)
    rows = [
        row
        for row in er.async_entries_for_config_entry(entities, source.entry_id)
        if not (source.domain == DOMAIN and row.domain == "button")
    ]
    owned = dr.async_entries_for_config_entry(devices, source.entry_id)
    for row in rows:
        if (
            row.platform != source.domain
            or row.config_subentry_id
            or row.entity_id in loaded
            or entities.async_get_entity_id(row.domain, target.domain, row.unique_id)
        ):
            raise ConfigEntryError("Cannot safely transfer an occupied or loaded entity")
    for device in owned:
        if any(
            row.config_entry_id == source.entry_id and row not in rows
            for row in er.async_entries_for_device(
                entities, device.id, include_disabled_entities=True
            )
        ):
            raise ConfigEntryError("Cannot leave an entity on a transferred device")
        if device.config_subentry_id or dr.async_entries_for_parent_device(devices, device.id):
            raise ConfigEntryError("Unsupported device hierarchy")

    changed_devices = []
    changed_entities = []
    try:
        # Core removes any entities still owned by the previous entry when
        # their device moves. Transfer entities first in BOTH directions.
        for row in rows:
            entities.async_update_entity_platform(
                row.entity_id, target.domain, new_config_entry_id=target.entry_id
            )
            changed_entities.append(row)
        for device in owned:
            identifiers = {
                (target.domain if domain == source.domain else domain, value)
                for domain, value in device.identifiers
            }
            if len(identifiers) != len(device.identifiers):
                raise ConfigEntryError("Ambiguous device identifiers")
            devices.async_update_device(
                device.id, new_config_entry_id=target.entry_id, new_identifiers=identifiers
            )
            changed_devices.append(device)
    except Exception:
        for row in reversed(changed_entities):
            entities.async_update_entity_platform(
                row.entity_id, source.domain, new_config_entry_id=source.entry_id
            )
        for device in reversed(changed_devices):
            devices.async_update_device(
                device.id,
                new_config_entry_id=source.entry_id,
                new_identifiers=set(device.identifiers),
            )
        raise


async def async_take_over(hass, entry):
    old = await async_check_legacy(hass)
    if DOMAIN in hass.data:
        raise ConfigEntryError("Orbis is already running")
    if old is None:
        return False
    if entry.unique_id != old.entry_id:
        raise ConfigEntryError("Unexpected Traber entry")
    if er.async_entries_for_config_entry(er.async_get(hass), old.entry_id):
        hass.config_entries.async_update_entry(
            entry,
            pref_disable_new_entities=old.pref_disable_new_entities,
            pref_disable_polling=old.pref_disable_polling,
        )
    transfer(hass, old, entry)
    return True


async def async_return_to_legacy(hass, entry):
    old = inactive_legacy(hass)
    if old is None or entry.unique_id != old.entry_id:
        raise ConfigEntryError("No matching Traber entry")
    if not await hass.config_entries.async_set_disabled_by(
        entry.entry_id, config_entries.ConfigEntryDisabler.USER
    ):
        raise HomeAssistantError("Orbis could not be unloaded")
    if (
        entry.state != config_entries.ConfigEntryState.NOT_LOADED
        or DOMAIN in hass.data
        or inactive_legacy(hass) is not old
    ):
        raise ConfigEntryError("Both entries must be inactive")
    transfer(hass, entry, old)
