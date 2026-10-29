import asyncio
import inspect
import unittest
from datetime import date
from unittest.mock import patch

import httpx

from app import search, search_async, search_blocking

DAY = date(2026, 10, 29)


class AsyncTests(unittest.IsolatedAsyncioTestCase):
    async def test_retry_after_500(self):
        calls = 0

        async def handler(request):
            nonlocal calls
            calls += 1
            return httpx.Response(500 if calls == 1 else 200, json=[])

        async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
            result = await search_async.fetch_supplier(client, "http://supplier", DAY)
        self.assertEqual(result, [])
        self.assertEqual(calls, 2)

    async def test_timeout_includes_retry_pause(self):
        timeout = asyncio.timeout
        calls = 0

        async def handler(request):
            nonlocal calls
            calls += 1
            return httpx.Response(500)

        async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
            with patch("app.search_async.asyncio.timeout", side_effect=lambda seconds: timeout(.03)):
                result = await search_async.fetch_supplier(client, "http://supplier", DAY)
        self.assertIsNone(result)
        self.assertEqual(calls, 1)

    async def test_cancel_is_not_swallowed(self):
        async def handler(request):
            raise asyncio.CancelledError()

        async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
            with self.assertRaises(asyncio.CancelledError):
                await search_async.fetch_supplier(client, "http://supplier", DAY)

    async def test_sources_start_together_and_one_failure_does_not_cancel_others(self):
        started = 0
        ready = asyncio.Event()

        async def source(*args):
            nonlocal started
            started += 1
            if started == 4:
                ready.set()
            await asyncio.wait_for(ready.wait(), timeout=1)
            return []

        async def supplier(client, url, day):
            await source()
            return None if url == search.SUPPLIERS[0][1] else []

        app = search_async.app
        app.state.engine = object()
        app.state.client = object()
        with patch("app.search_async.read_local", side_effect=source), patch(
                "app.search_async.fetch_supplier", side_effect=supplier):
            async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as client:
                response = await client.get("/search", params={
                    "origin": "OVB", "destination": "SVO", "date": str(DAY)})
        self.assertEqual(started, 4)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["unavailable_suppliers"], ["P1"])

    async def test_blocking_version_reuses_sync_search(self):
        self.assertTrue(inspect.iscoroutinefunction(search_blocking.search))
        search_blocking.app.state.engine = object()
        with patch("app.search_blocking.search_sync", return_value={"routes": []}) as run:
            self.assertEqual(await search_blocking.search("OVB", "SVO", DAY), {"routes": []})
        run.assert_called_once()
