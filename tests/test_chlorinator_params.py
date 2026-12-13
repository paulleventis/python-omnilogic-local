"""Tests that chlorinator parameter changes keep the chlorinator's on/off state."""

from __future__ import annotations

from unittest.mock import AsyncMock, Mock, patch
from xml.etree import ElementTree as ET

import pytest

from pyomnilogic_local.api.api import OmniLogicAPI
from pyomnilogic_local.api.constants import XML_NAMESPACE
from pyomnilogic_local.chlorinator import Chlorinator
from pyomnilogic_local.omnitypes import ChlorinatorMode


def _chlorinator(*, is_on: bool) -> tuple[Mock, OmniLogicAPI]:
    """A stand-in for a ready pool chlorinator, with a real API whose send is patched."""
    api = OmniLogicAPI("192.168.1.100")
    chlor = Mock()
    chlor.is_ready = True
    chlor.is_on = is_on
    chlor.bow_id = 1
    chlor.system_id = 5
    chlor._api = api
    chlor._omni.backyard.bow.get.return_value = Mock(equip_type="BOW_POOL")
    chlor.mspconfig.cell_type.value = 3
    chlor.operating_mode.value = 1
    chlor.superchlor_timeout = 24
    chlor.orp_timeout = 12
    chlor.timed_percent_telemetry = 50
    return chlor, api


def _cfg_state(mock_send: AsyncMock) -> str | None:
    root = ET.fromstring(mock_send.call_args[0][1])
    param = root.find(f".//{{{XML_NAMESPACE}}}Parameter[@name='CfgState']")
    assert param is not None
    return param.text


@pytest.mark.asyncio
@pytest.mark.parametrize(("is_on", "expected"), [(True, "3"), (False, "2")])
async def test_set_timed_percent_keeps_on_off_state(is_on: bool, expected: str) -> None:
    """Setting the timed percent of an off chlorinator must not turn it on."""
    chlor, api = _chlorinator(is_on=is_on)
    with patch.object(api, "async_send", new_callable=AsyncMock) as mock_send:
        await Chlorinator.set_timed_percent(chlor, 40)
    assert _cfg_state(mock_send) == expected


@pytest.mark.asyncio
@pytest.mark.parametrize(("is_on", "expected"), [(True, "3"), (False, "2")])
async def test_set_op_mode_keeps_on_off_state(is_on: bool, expected: str) -> None:
    """Changing the operating mode of an off chlorinator must not turn it on."""
    chlor, api = _chlorinator(is_on=is_on)
    with patch.object(api, "async_send", new_callable=AsyncMock) as mock_send:
        await Chlorinator.set_op_mode(chlor, ChlorinatorMode.TIMED)
    assert _cfg_state(mock_send) == expected
