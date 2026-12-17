"""Tests for local API communication metrics."""

from datetime import datetime

import pytest

from custom_components.tplink_re200_v4.api import READ_FORMS, TPLinkExtenderApi


@pytest.mark.asyncio
async def test_successful_poll_records_latency_and_timestamp():
    api = TPLinkExtenderApi("192.0.2.10", "")

    async def read_one(_module, _form):
        return {}

    api._read_one = read_one
    data = await api.async_get_data()

    assert data["api_latency_ms"] >= 0
    assert isinstance(data["last_successful_communication"], datetime)
    assert data["last_successful_communication"].tzinfo is not None
    assert len(READ_FORMS) == 11
