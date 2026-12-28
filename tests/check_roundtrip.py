"""Run a synthetic Core instance per boot, with only one component on its path."""

import asyncio
import sys
from datetime import timedelta
from pathlib import Path
from uuid import UUID, uuid4

from homeassistant import bootstrap, config_entries, loader
from homeassistant.components.recorder import get_instance, history
from homeassistant.core import HomeAssistant
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.recorder import async_initialize_recorder
from homeassistant.setup import async_setup_component
from homeassistant.util import dt as dt_util

INSTALLATION = str(UUID(int=1))
CONTRACT = "fixture.restart"


async def boot(directory, component, step):
    # The parent uses isolated Python processes, like restarting Core after
    # switching the installed HACS download. No imports from the other release.
    sys.path.insert(0, str(component))
    domain = "traber" if step in (1, 4) else "orbis"
    other = "orbis" if domain == "traber" else "traber"
    hass = HomeAssistant(str(directory))
    loader.async_setup(hass)
    hass.config_entries = config_entries.ConfigEntries(hass, {})
    assert await bootstrap.async_load_base_functionality(hass)
    async_initialize_recorder(hass)
    assert await async_setup_component(hass, "recorder", {"recorder": {}})
    hass.config.components.add("websocket_api")
    await hass.async_start()
    try:
        entries = hass.config_entries
        if step <= 2:
            form = await entries.flow.async_init(domain, context={"source": "user"})
            entry = (await entries.flow.async_configure(form["flow_id"], {}))["result"]
        else:
            (entry,) = entries.async_entries(domain)
            if step == 3:
                assert await entries.async_setup(entry.entry_id)
            else:
                assert await entries.async_set_disabled_by(entry.entry_id, None)
        assert entry.state == config_entries.ConfigEntryState.LOADED
        assert hass.services.has_service(domain, "send_command")
        assert not hass.services.has_service(other, "send_command")
        projection = hass.data[f"{domain}_projection"]
        projection.entity_prefix = "prisma"
        projection.accept(
            object(),
            INSTALLATION,
            {
                "installation_id": INSTALLATION,
                "epoch_id": str(uuid4()),
                "publication_seq": 1,
                "contracts": [
                    {
                        "contract_id": CONTRACT,
                        "name": "Fixture",
                        "value": f"boot-{step}",
                        "status": "valid",
                        "quality": "healthy",
                        "since_at": None,
                        "unit": None,
                    }
                ],
            },
        )
        await hass.async_block_till_done()
        registry = er.async_get(hass)
        uid = f"{INSTALLATION}:{CONTRACT}"
        (row,) = [item for item in registry.entities.values() if item.unique_id == uid]
        if step == 1:
            row = registry.async_update_entity(
                row.entity_id, new_entity_id="sensor.example_renamed", name="Custom"
            )
            await hass.async_block_till_done()
            (directory / "expected").write_text(row.id)
        assert row.id == (directory / "expected").read_text()
        assert row.name == "Custom" and row.entity_id == "sensor.example_renamed"
        assert row.platform == domain and row.config_entry_id == entry.entry_id
        assert hass.states.get(row.entity_id).state == f"boot-{step}"
        recorder = get_instance(hass)
        await recorder.async_block_till_done()
        if step == 1:
            assert await entries.async_set_disabled_by(
                entry.entry_id, config_entries.ConfigEntryDisabler.USER
            )
        elif step == 3:
            form = await entries.options.async_init(entry.entry_id)
            result = await entries.options.async_configure(form["flow_id"], {})
            assert result["reason"] == "returned"
        elif step == 4:
            records = await recorder.async_add_executor_job(
                history.state_changes_during_period,
                hass,
                dt_util.utcnow() - timedelta(days=1),
                dt_util.utcnow(),
                row.entity_id,
            )
            assert {f"boot-{i}" for i in range(1, 5)} <= {s.state for s in records[row.entity_id]}
        print(f"Boot {step} verified with {domain}")
    finally:
        await hass.async_stop()


if __name__ == "__main__":
    asyncio.run(boot(Path(sys.argv[1]), Path(sys.argv[2]), int(sys.argv[3])))
