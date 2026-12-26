import sys
import unittest
from datetime import datetime
from pathlib import Path

API_DIR = "/app" if Path("/app/noaa_producer.py").exists() else str(Path(__file__).resolve().parents[1] / "services" / "api")
if API_DIR not in sys.path:
    sys.path.insert(0, API_DIR)

from noaa_consumer import persist_before_commit
from noaa_producer import parse, publish_new


class Future:
    def __init__(self, error=None):
        self.error = error

    def get(self, timeout=None):
        if self.error:
            raise self.error
        return "ack"


class FakeProducer:
    def __init__(self, error=None):
        self.error = error
        self.sent = []
        self.flushed = False

    def send(self, topic, key, value):
        self.sent.append((topic, key, value))
        return Future(self.error)

    def flush(self, timeout=None):
        self.flushed = True


class FakeSession:
    def __init__(self, error=None, order=None):
        self.error = error
        self.order = order if order is not None else []

    def execute(self, statement, params):
        self.order.append("cassandra")
        if self.error:
            raise self.error


class FakeConsumer:
    def __init__(self, order=None):
        self.order = order if order is not None else []
        self.committed = None

    def commit(self, offsets):
        self.order.append("commit")
        self.committed = offsets


class KafkaDeliveryTests(unittest.TestCase):
    def test_parse_supports_four_digit_year_and_missing_values(self):
        rows = parse("#YY MM DD hh mm WTMP\n2026 12 26 13 40 25.0\n")
        self.assertEqual(rows[0]["timestamp"], "2026-12-26T13:40")
        self.assertEqual(rows[0]["WTMP"], "25.0")

    def test_parse_supports_two_digit_year(self):
        rows = parse("#YY MM DD hh mm WTMP\n26 12 26 13 40 MM\n")
        self.assertEqual(rows[0]["timestamp"], "2026-12-26T13:40")

    def test_highwater_advances_only_after_every_delivery_ack(self):
        producer = FakeProducer()
        row = {"timestamp": "2026-12-26T13:40", "station_id": "42001"}
        result = publish_new(producer, [row], datetime.fromisoformat("2026-12-26T13:30"))
        self.assertEqual(result, datetime.fromisoformat("2026-12-26T13:40"))
        self.assertTrue(producer.flushed)
        self.assertEqual(producer.sent[0][1], "42001|2026-12-26T13:40")

    def test_failed_delivery_raises_before_caller_can_advance_highwater(self):
        producer = FakeProducer(RuntimeError("broker unavailable"))
        row = {"timestamp": "2026-12-26T13:40", "station_id": "42001"}
        with self.assertRaisesRegex(RuntimeError, "broker unavailable"):
            publish_new(producer, [row], datetime.fromisoformat("2026-12-26T13:30"))

    def test_consumer_persists_before_committing_exact_offset(self):
        order = []
        session, consumer = FakeSession(order=order), FakeConsumer(order=order)
        message = type("Message", (), {"value": {"station_id": "42001", "timestamp": "2026-12-26T13:40"},
                                       "topic": "noaa-42001-observations", "partition": 0, "offset": 27})()
        persist_before_commit(session, "prepared", consumer, message)
        self.assertEqual(order, ["cassandra", "commit"])
        self.assertEqual(consumer.committed[next(iter(consumer.committed))].offset, 28)

    def test_cassandra_failure_does_not_commit(self):
        order = []
        session, consumer = FakeSession(RuntimeError("write failed"), order), FakeConsumer(order)
        message = type("Message", (), {"value": {"station_id": "42001", "timestamp": "2026-12-26T13:40"},
                                       "topic": "noaa-42001-observations", "partition": 0, "offset": 27})()
        with self.assertRaisesRegex(RuntimeError, "write failed"):
            persist_before_commit(session, "prepared", consumer, message)
        self.assertEqual(order, ["cassandra"])
        self.assertIsNone(consumer.committed)


if __name__ == "__main__":
    unittest.main()
