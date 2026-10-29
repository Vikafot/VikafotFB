import unittest
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal
from unittest.mock import MagicMock, patch

import requests
from fastapi.testclient import TestClient

from app import search, supplier
from app.flights import AIRPORTS, Flight, build_routes, generate_flights
from load_test import stats

DAY = date(2026, 10, 29)


def flight(origin, destination, hour, price=100, duration=1, number="TEST"):
    departure = datetime(2026, 10, 29, tzinfo=timezone.utc) + timedelta(hours=hour)
    return Flight(carrier="TEST", flight_number=number, origin=origin,
                  destination=destination, departure=departure,
                  arrival=departure + timedelta(hours=duration), price=Decimal(price))


class RoutesTests(unittest.TestCase):
    def test_reproducible_generation(self):
        a = generate_flights(DAY, "OWN", 1500)
        self.assertEqual(a, generate_flights(DAY, "OWN", 1500))
        self.assertNotEqual(a, generate_flights(DAY, "P1", 1500))
        self.assertEqual(len({f.flight_number for f in a}), 1500)
        self.assertEqual({f.origin for f in a} | {f.destination for f in a}, set(AIRPORTS))
        for f in a:
            self.assertEqual(f.departure.date(), DAY)
            self.assertTrue(timedelta(hours=1) <= f.arrival - f.departure <= timedelta(hours=6))

    def test_top20(self):
        flights = [flight("OVB", "SVO", 1, price=i, number=str(i)) for i in range(30, 0, -1)]
        routes = build_routes(flights, "OVB", "SVO", DAY)
        self.assertEqual([r["total_price"] for r in routes], list(range(1, 21)))

    def test_transfer_boundaries(self):
        first = flight("OVB", "SVX", 0)
        for hour, expected in [(1.99, 0), (2, 1), (7, 1), (7.01, 0)]:
            with self.subTest(hour=hour):
                routes = build_routes([first, flight("SVX", "SVO", hour)], "OVB", "SVO", DAY)
                self.assertEqual(len(routes), expected)

    def test_max_two_transfers_and_no_cycles(self):
        legs = [flight("OVB", "SVX", 0), flight("SVX", "KZN", 2),
                flight("KZN", "SVO", 4), flight("SVO", "LED", 6),
                flight("SVX", "OVB", 2), flight("OVB", "SVO", 4)]
        routes = build_routes(legs, "OVB", "SVO", DAY)
        self.assertEqual(len(routes), 2)
        self.assertTrue(all(len(r["flights"]) <= 3 for r in routes))
        self.assertEqual(build_routes(legs, "OVB", "LED", DAY)[0]["total_price"], 200)

    def test_excludes_other_dates(self):
        self.assertEqual(build_routes([flight("OVB", "SVO", 24)], "OVB", "SVO", DAY), [])


class SupplierClientTests(unittest.TestCase):
    @patch("app.search.time.sleep")
    @patch("app.search.requests.Session")
    def test_retry_once(self, session_class, sleep):
        session = session_class.return_value.__enter__.return_value
        response = MagicMock(status_code=200)
        response.json.return_value = []
        response.__enter__.return_value = response
        session.get.side_effect = [requests.ConnectionError(), response]
        self.assertEqual(search.fetch_supplier("http://test", DAY), [])
        self.assertEqual(session.get.call_count, 2)
        sleep.assert_called_once_with(.2)

    @patch("app.search.time.perf_counter", side_effect=[0, 0, .5, .7, 1])
    @patch("app.search.time.sleep")
    @patch("app.search.requests.Session")
    def test_retry_uses_remaining_budget(self, session_class, sleep, clock):
        session = session_class.return_value.__enter__.return_value
        response = MagicMock(status_code=200)
        response.json.return_value = []
        response.__enter__.return_value = response
        session.get.side_effect = [requests.ConnectionError(), response]
        self.assertEqual(search.fetch_supplier("http://test", DAY), [])
        self.assertEqual(session.get.call_args_list[0].kwargs["timeout"].total, 2)
        self.assertEqual(session.get.call_args_list[1].kwargs["timeout"].total, 1.3)

    @patch("app.search.time.sleep")
    @patch("app.search.requests.Session")
    def test_timeout_no_retry(self, session_class, sleep):
        session = session_class.return_value.__enter__.return_value
        session.get.side_effect = requests.Timeout()
        self.assertIsNone(search.fetch_supplier("http://test", DAY))
        self.assertEqual(session.get.call_count, 1)
        sleep.assert_not_called()

    @patch("app.search.time.sleep")
    @patch("app.search.requests.Session")
    def test_two_failures(self, session_class, sleep):
        session = session_class.return_value.__enter__.return_value
        session.get.side_effect = requests.ConnectionError()
        self.assertIsNone(search.fetch_supplier("http://test", DAY))
        self.assertEqual(session.get.call_count, 2)


class EndpointTests(unittest.TestCase):
    def setUp(self):
        # Lifespan не запускаем: в этих проверках БД заменена тестовым чтением.
        search.app.state.engine = object()
        self.client = TestClient(search.app)
        self.params = {"origin": "OVB", "destination": "SVO", "date": str(DAY)}

    @patch("app.search.read_flights", return_value=[])
    @patch("app.search.fetch_supplier", return_value=None)
    def test_unavailable(self, fetch, read):
        response = self.client.get("/search", params=self.params)
        self.assertEqual(response.status_code, 503)
        self.assertEqual(response.json()["unavailable_suppliers"], ["P1", "P2", "P3"])

    @patch("app.search.read_flights", return_value=[])
    @patch("app.search.fetch_supplier", side_effect=[[], None, None])
    def test_empty_success_is_not_unavailable(self, fetch, read):
        response = self.client.get("/search", params=self.params)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["routes"], [])

    @patch("app.search.read_flights")
    @patch("app.search.fetch_supplier", return_value=None)
    def test_local_fallback(self, fetch, read):
        read.return_value = [flight("OVB", "SVO", 1).model_dump()]
        response = self.client.get("/search", params=self.params)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.json()["routes"]), 1)

    def test_validation_and_health(self):
        self.assertEqual(self.client.get("/health").status_code, 200)
        for changes in [{"date": "bad"}, {"origin": "x"}, {"destination": "OVB"}]:
            self.assertEqual(self.client.get("/search", params=self.params | changes).status_code, 422)

    @patch("app.supplier.asyncio.sleep")
    @patch("app.supplier.random.random", return_value=.99)
    def test_supplier_reproducible(self, random, sleep):
        client = TestClient(supplier.app)
        a = client.get("/flights", params={"date": str(DAY)})
        b = client.get("/flights", params={"date": str(DAY)})
        self.assertEqual(a.status_code, 200)
        self.assertEqual(a.json(), b.json())
        self.assertEqual(len(a.json()), 500)

    def test_stats_include_errors(self):
        result = stats([(100, False), (1000, True)], 2)
        self.assertEqual(result["rps"], 1)
        self.assertEqual(result["errors_pct"], 50)
        self.assertEqual(result["p95_ms"], 1000)


if __name__ == "__main__":
    unittest.main()
