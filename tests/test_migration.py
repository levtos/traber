"""Exercise ownership and rollback with real Core registries, platforms and recorder."""

from types import MappingProxyType
from unittest.mock import AsyncMock, patch
from uuid import uuid4

import pytest
from homeassistant import bootstrap, config_entries, loader
from homeassistant.components.recorder import get_instance, history
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ConfigEntryError
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.entity import entity_sources
from homeassistant.helpers.recorder import async_initialize_recorder
from homeassistant.setup import async_setup_component
from homeassistant.util import dt as dt_util

from custom_components.orbis.migration import async_check_legacy, transfer

pytestmark = pytest.mark.ha


async def core(tmp_path):
    hass = HomeAssistant(str(tmp_path))
    loader.async_setup(hass)
    hass.config_entries = config_entries.ConfigEntries(hass, {})
    assert await bootstrap.async_load_base_functionality(hass)
    return hass


async def seed(hass, domain="traber", disabled=True):
    entry = config_entries.ConfigEntry(
        domain=domain,
        title="Example",
        source="user",
        version=1,
        minor_version=1,
        data={"sample": True},
        options={"test": 1},
        unique_id=None,
        discovery_keys=MappingProxyType({}),
        subentries_data=None,
        disabled_by=config_entries.ConfigEntryDisabler.USER if disabled else None,
        pref_disable_polling=True,
    )
    # Seed a persisted entry without installing the legacy integration.
    with patch.object(hass.config_entries, "async_setup", AsyncMock()):
        await hass.config_entries.async_add(entry)
    return entry


async def test_real_flow_registry_sensor_recorder_and_return(tmp_path):
    hass = await core(tmp_path)
    async_initialize_recorder(hass)
    assert await async_setup_component(hass, "recorder", {"recorder": {}})
    # The integration registers real websocket commands, no HTTP server is needed.
    hass.config.components.add("websocket_api")
    await hass.async_start()
    try:
        old = await seed(hass)
        registry, devices = er.async_get(hass), dr.async_get(hass)
        device = devices.async_get_or_create(
            config_entry_id=old.entry_id, identifiers={("traber", "sample")}, name="Example"
        )
        devices.async_update_device(device.id, name_by_user="Alias")
        installation = str(uuid4())
        uid = f"{installation}:fixture.history"
        row = registry.async_get_or_create(
            "sensor",
            "traber",
            uid,
            config_entry=old,
            device_id=device.id,
            suggested_object_id="example_history",
        )
        registry.async_update_entity(row.entity_id, name="Custom")
        registry.async_update_entity_options(row.entity_id, "sensor", {"display_precision": 2})
        disabled = registry.async_get_or_create(
            "sensor", "traber", "other", config_entry=old, disabled_by=er.RegistryEntryDisabler.USER
        )
        recorder = get_instance(hass)
        start = dt_util.utcnow()
        hass.states.async_set(row.entity_id, "before")
        await recorder.async_block_till_done()
        hass.states.async_remove(row.entity_id)

        flow = hass.config_entries.flow
        form = await flow.async_init("orbis", context={"source": "user"})
        assert form["type"] == "form"
        result = await flow.async_configure(form["flow_id"], {})
        entry = result["result"]
        assert entry.state == config_entries.ConfigEntryState.LOADED
        assert entry.title == old.title and entry.data == old.data and entry.options == old.options
        assert entry.pref_disable_polling
        assert old.disabled_by and not hass.services.has_service("traber", "send_command")
        assert hass.services.has_service("orbis", "send_command")
        assert hass.services.has_service("orbis", "register_context")
        assert devices.async_get(device.id).identifiers == {("orbis", "sample")}
        assert devices.async_get(device.id).config_entry_id == entry.entry_id
        assert devices.async_get(device.id).disabled_by is None
        assert devices.async_get(device.id).name_by_user == "Alias"

        def verify(owner):
            current = registry.async_get(row.entity_id)
            assert current.id == row.id and current.unique_id == uid
            assert current.platform == owner.domain and current.config_entry_id == owner.entry_id
            assert current.name == "Custom" and current.device_id == device.id
            assert current.options["sensor"]["display_precision"] == 2
            assert (
                registry.async_get(disabled.entity_id).disabled_by == er.RegistryEntryDisabler.USER
            )
            assert [e.entity_id for e in registry.entities.values() if e.unique_id == uid] == [
                row.entity_id
            ]

        verify(entry)
        projection = hass.data["orbis_projection"]
        projection.accept(
            object(),
            installation,
            {
                "installation_id": installation,
                "epoch_id": str(uuid4()),
                "publication_seq": 1,
                "contracts": [
                    {
                        "contract_id": "fixture.history",
                        "name": "Reading",
                        "value": "during",
                        "status": "valid",
                        "quality": "healthy",
                        "since_at": None,
                        "unit": None,
                    }
                ],
            },
        )
        await hass.async_block_till_done()
        await recorder.async_block_till_done()
        assert hass.states.get(row.entity_id).state == "during"
        verify(entry)
        with pytest.raises(ValueError, match="loaded"):
            registry.async_update_entity_platform(
                row.entity_id, "traber", new_config_entry_id=old.entry_id
            )

        options = hass.config_entries.options
        form = await options.async_init(entry.entry_id)
        assert form["type"] == "form" and entry.state == config_entries.ConfigEntryState.LOADED
        result = await options.async_configure(form["flow_id"], {})
        assert result["reason"] == "returned"
        assert entry.disabled_by and not hass.services.has_service("orbis", "send_command")
        assert not hass.services.has_service("orbis", "register_context")
        verify(old)
        assert devices.async_get(device.id).config_entry_id == old.entry_id
        assert devices.async_get(device.id).identifiers == {("traber", "sample")}
        hass.states.async_set(row.entity_id, "after")
        await recorder.async_block_till_done()
        records = await recorder.async_add_executor_job(
            history.state_changes_during_period, hass, start, dt_util.utcnow(), row.entity_id
        )
        assert {"before", "during", "after"} <= {s.state for s in records[row.entity_id]}
    finally:
        await hass.async_stop()


async def test_no_parallel_platform_or_installed_legacy(tmp_path):
    hass = await core(tmp_path)
    with patch.object(
        loader, "async_get_custom_components", AsyncMock(return_value={"traber": object()})
    ):
        with pytest.raises(ConfigEntryError):
            await async_check_legacy(hass)
    await seed(hass, disabled=False)
    with pytest.raises(ConfigEntryError):
        await async_check_legacy(hass)


async def test_preflight_and_rollback_on_partial_error(tmp_path, monkeypatch):
    hass = await core(tmp_path)
    source = await seed(hass)
    target = await seed(hass, "orbis", False)
    registry = er.async_get(hass)
    device = dr.async_get(hass).async_get_or_create(
        config_entry_id=source.entry_id, identifiers={("traber", "sample")}
    )
    first, second = [
        registry.async_get_or_create("sensor", "traber", uid, config_entry=source)
        for uid in ("one", "two")
    ]
    loaded = entity_sources(hass)
    loaded[second.entity_id] = {}
    with pytest.raises(ConfigEntryError):
        transfer(hass, source, target)
    loaded.pop(second.entity_id)
    update = registry.async_update_entity_platform
    calls = []

    def error_on_second(entity_id, platform, **kwargs):
        calls.append(platform)
        if len(calls) == 2:
            raise ValueError("synthetic")
        return update(entity_id, platform, **kwargs)

    monkeypatch.setattr(registry, "async_update_entity_platform", error_on_second)
    with pytest.raises(ValueError, match="synthetic"):
        transfer(hass, source, target)
    assert calls == ["orbis", "orbis", "traber"]
    assert dr.async_get(hass).async_get(device.id).config_entry_id == source.entry_id
    assert registry.async_get(first.entity_id).platform == "traber"
    registry.async_get_or_create("sensor", "orbis", second.unique_id, config_entry=target)
    with pytest.raises(ConfigEntryError):
        transfer(hass, source, target)
    assert registry.async_get(first.entity_id).platform == "traber"
