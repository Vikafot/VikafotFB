import asyncio
import contextlib
import io
import unittest
from argparse import Namespace
from unittest.mock import patch

import httpx

from load_test import run


class LoadTests(unittest.IsolatedAsyncioTestCase):
    async def exercise(self, mode):
        active = peak = 0

        async def handler(request):
            nonlocal active, peak
            if request.url.path == "/search":
                active += 1
                peak = max(peak, active)
                await asyncio.sleep(.06)
                active -= 1
            return httpx.Response(200, json={"status": "ok"})

        transport = httpx.MockTransport(handler)
        client_class = httpx.AsyncClient

        def factory(**kwargs):
            return client_class(**kwargs, transport=transport)

        args = Namespace(mode=mode, seed=42, url="http://test", timeout=1,
                         warmup=.05, duration=.3, clients=2, rate=100,
                         origin="OVB", destination="SVO", date="2026-10-29", output=None)
        with patch("load_test.httpx.AsyncClient", side_effect=factory), contextlib.redirect_stdout(io.StringIO()):
            result = await run(args)
        self.assertGreater(result["search"]["requests"], 0)
        self.assertGreaterEqual(result["health"]["requests"], 2)
        self.assertEqual(result["search"]["errors_pct"], 0)
        return peak

    async def test_closed_limits_concurrency(self):
        self.assertEqual(await self.exercise("closed"), 2)

    async def test_open_does_not_wait_for_response(self):
        self.assertGreater(await self.exercise("open"), 2)
