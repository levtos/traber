"""Real HA buttons through the negotiated admin socket and send_command."""

import asyncio
from types import SimpleNamespace
from uuid import uuid4

import pytest
from homeassistant.components.button import DATA_COMPONENT
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import entity_registry as er

from custom_components.orbis.projection import Projection
from tests.test_migration import core

pytestmark = pytest.mark.ha


def descriptors(source="example"):
    return [
        {
            "key": f"{source}:{key}",
            "name": f"{source} · {name}",
            "available": True,
            "contract_id": "fixture.sleep",
            "command": "button_gesture",
            "arguments": {"source": source, "button": button, "gesture": gesture},
        }
        for key, name, button, gesture in [
            ("light_on", "Licht an", "on_key", "short"),
            ("light_off", "Licht aus", "off_key", "short"),
            ("work_light", "Arbeitslicht", "on_key", "long"),
        ]
    ]


def test_rejected_button_snapshot_does_not_change_live_commands():
    projection = Projection()
    owner, installation = object(), str(uuid4())
    data = {
        "installation_id": installation,
        "epoch_id": str(uuid4()),
        "publication_seq": 1,
        "contracts": [],
        "buttons": descriptors(),
    }
    assert projection.accept(owner, installation, data)
    valid = descriptors()[0]
    for invalid in [
        [valid, valid],
        [dict(valid, command="other")],
        [dict(valid, request_id="fixed")],
        [dict(valid, arguments={})],
        [dict(valid, available=1)],
        [valid] * 385,
    ]:
        with pytest.raises(ValueError):
            projection.accept(
                owner, installation, {**data, "buttons": invalid, "publication_seq": 2}
            )
        assert list(projection.buttons.values()) == descriptors()
        assert projection.sequence == 1


async def test_real_buttons_two_sources_same_service_unique_presses_and_disconnect(tmp_path):
    hass = await core(tmp_path)
    hass.config.components.add("websocket_api")
    await hass.async_start()
    try:
        flow = hass.config_entries.flow
        form = await flow.async_init("orbis", context={"source": "user"})
        created = await flow.async_configure(form["flow_id"], {})
        entry = created["result"]
        registry = er.async_get(hass)
        installation = str(uuid4())
        events, results, errors = asyncio.Queue(), {}, []
        socket = SimpleNamespace(
            user=SimpleNamespace(is_admin=True),
            subscriptions={},
            send_result=lambda number, result=None: results.update({number: result}),
            send_event=lambda number, event: events.put_nowait(event),
            send_error=lambda *args: errors.append(args),
        )

        def call(number, kind, **data):
            handler, schema = hass.data["websocket_api"][kind]
            msg = {"id": number, "type": kind, **data}
            handler(hass, socket, schema(msg) if schema else msg)
            assert not errors

        # Pinned Prisma can still negotiate on the legacy socket. No HA service alias.
        call(1, "traber/negotiate", supported_versions=[2], installation_id=installation)
        assert results[1]["protocol_selected"] == 2
        call(2, "orbis/negotiate", supported_versions=[2], installation_id=installation)
        assert "command_buttons_v1" in results[2]["features"]
        call(3, "orbis/command_subscribe", installation_id=installation)
        snapshot = {
            "installation_id": installation,
            "epoch_id": str(uuid4()),
            "publication_seq": 1,
            "contracts": [],
        }
        call(4, "orbis/project_contracts", **snapshot)
        await hass.async_block_till_done()
        assert not er.async_entries_for_config_entry(registry, entry.entry_id)
        rows = descriptors() + descriptors("second")
        for number in [5, 6]:
            call(number, "orbis/project_contracts", buttons=rows, **snapshot)
            await hass.async_block_till_done()
        assert len(er.async_entries_for_config_entry(registry, entry.entry_id)) == 6

        def entity(row):
            return registry.async_get_entity_id(
                "button", "orbis", f"{installation}:button:{row['key']}"
            )

        async def press(row):
            await hass.services.async_call(
                "button", "press", {"entity_id": entity(row)}, blocking=True
            )

        seen = set()
        for number, row in enumerate([*rows, rows[0]], 7):
            assert hass.states.get(entity(row)).name == row["name"]
            task = asyncio.create_task(press(row))
            event = await asyncio.wait_for(events.get(), 3)
            assert event["kind"] == "command_request"
            assert event["request_id"] not in seen
            seen.add(event["request_id"])
            assert event["arguments"] == row["arguments"]
            assert event["contract_id"] == "fixture.sleep" and event["command"] == "button_gesture"
            call(
                number,
                "orbis/command_result",
                request_id=event["request_id"],
                result={"status": "accepted"},
            )
            await task
        original = entity(rows[0])
        call(14, "orbis/project_contracts", buttons=[dict(rows[1], available=False)], **snapshot)
        assert hass.states.get(original).state == "unavailable"
        assert hass.states.get(entity(rows[1])).state == "unavailable"
        call(15, "orbis/project_contracts", buttons=rows, **snapshot)
        assert entity(rows[0]) == original and hass.states.get(original).state != "unavailable"
        task = asyncio.create_task(press(rows[0]))
        event = await asyncio.wait_for(events.get(), 3)
        call(
            16,
            "orbis/command_result",
            request_id=event["request_id"],
            result={"status": "rejected"},
        )
        with pytest.raises(HomeAssistantError, match="nicht bestätigt"):
            await task
        socket.subscriptions[3]()
        assert hass.states.get(original).state == "unavailable"
        # HA filters unavailable service targets before dispatch. Direct calls
        # must also fail closed if availability changes during dispatch.
        await press(rows[0])
        with pytest.raises(HomeAssistantError, match="nicht verfügbar"):
            await hass.data[DATA_COMPONENT].get_entity(original).async_press()
        assert events.empty()
        call(17, "orbis/command_subscribe", installation_id=installation)
        assert events.empty()
        projection = hass.data["orbis_projection"]
        projection.now = lambda: projection.received_at + 121
        projection.notify()
        assert hass.states.get(original).state == "unavailable"
        assert not hass.services.has_service("traber", "send_command")
    finally:
        await hass.async_stop()
