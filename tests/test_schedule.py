"""Tests for the Schedule equipment class."""

from __future__ import annotations

from unittest.mock import AsyncMock, Mock, patch
from xml.etree import ElementTree as ET

import pytest

from pyomnilogic_local.api.api import OmniLogicAPI
from pyomnilogic_local.api.constants import XML_NAMESPACE
from pyomnilogic_local.models.mspconfig import MSPSchedule
from pyomnilogic_local.omnitypes import MessageType
from pyomnilogic_local.schedule import Schedule


def _schedule(event: str) -> tuple[Schedule, OmniLogicAPI]:
    api = OmniLogicAPI("192.168.1.100")
    omni = Mock()
    omni._api = api
    config = MSPSchedule.model_validate(
        {
            "bow-system-id": 1,
            "equipment-id": 3,
            "schedule-system-id": 53,
            "event": event,
            "data": 60,
            "enabled": True,
            "start-minute": 0,
            "start-hour": 11,
            "end-minute": 45,
            "end-hour": 11,
            "days-active": 127,
            "recurring": True,
        },
    )
    schedule = Schedule(omni, config, Mock())
    return schedule, api


@pytest.mark.asyncio
@pytest.mark.parametrize("method", ["turn_on", "turn_off"])
@pytest.mark.parametrize("event", [MessageType.SET_SPILLOVER_CMD, MessageType.SET_EQUIPMENT])
async def test_schedule_toggle_sends_action_id_as_number(method: str, event: MessageType) -> None:
    """ActionID must be the event number: the controller doesn't recognise the name and saves the schedule as SetUIEquipmentCmd."""
    schedule, api = _schedule(str(int(event)))  # as parsed from the MSP config XML
    assert schedule.event is event  # parsed into the MessageType enum

    with patch.object(api, "async_send", new_callable=AsyncMock) as mock_send, patch.object(Schedule, "is_ready", True):
        await getattr(schedule, method)()

    root = ET.fromstring(mock_send.call_args[0][1])
    action = root.find(f".//{{{XML_NAMESPACE}}}Parameter[@name='ActionID']")
    assert action is not None
    assert action.text == str(int(event))


@pytest.mark.asyncio
async def test_edit_schedule_accepts_message_type_action_id() -> None:
    """async_edit_schedule sends the number when given a MessageType member."""
    api = OmniLogicAPI("192.168.1.100")
    with patch.object(api, "async_send", new_callable=AsyncMock) as mock_send:
        await api.async_edit_schedule(
            equipment_id=53,
            data=60,
            action_id=MessageType.SET_SPILLOVER_CMD,
            start_time_hours=11,
            start_time_minutes=0,
            end_time_hours=11,
            end_time_minutes=45,
            days_active=127,
            is_enabled=True,
            recurring=True,
        )
    root = ET.fromstring(mock_send.call_args[0][1])
    action = root.find(f".//{{{XML_NAMESPACE}}}Parameter[@name='ActionID']")
    assert action is not None
    assert action.text == "311"
