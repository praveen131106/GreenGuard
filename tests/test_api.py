"""Backend checks that need no MongoDB, broker or AI key: the database and MQTT are faked."""
import asyncio
import os
import sys

import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "backend"))
import server  # noqa: E402


class FakeCollection:
    def __init__(self):
        self.rows = []

    async def insert_one(self, row):
        self.rows.append(dict(row))

    async def update_one(self, *args, **kwargs):
        pass

    async def find_one(self, query, *args, **kwargs):
        return next((r for r in self.rows if all(r.get(k) == v for k, v in query.items())), None)


class FakeDB:
    def __init__(self):
        self.telemetry, self.devices = FakeCollection(), FakeCollection()
        self.thresholds, self.alerts = FakeCollection(), FakeCollection()


class FakeMQTT:
    def __init__(self):
        self.sent = []

    def publish(self, topic, payload):
        self.sent.append((topic, server.json.loads(payload)))


@pytest.fixture
def fakes(monkeypatch):
    db, broker = FakeDB(), FakeMQTT()
    monkeypatch.setattr(server, "db", db)
    monkeypatch.setattr(server, "mqtt_client", broker)
    return db, broker


def reading(**changes):
    return {"device_id": "D1", "soil_moisture": 50, "temperature": 25, "humidity": 60, "light": 9000, **changes}


def test_normal_reading_is_stored_without_alerts(fakes):
    db, broker = fakes
    asyncio.run(server.process_telemetry(reading()))
    assert len(db.telemetry.rows) == 1
    assert db.alerts.rows == [] and broker.sent == []


def test_dry_soil_alerts_and_sends_the_command_format_the_firmware_reads(fakes):
    db, broker = fakes
    asyncio.run(server.process_telemetry(reading(soil_moisture=12)))
    assert [a["alert_type"] for a in db.alerts.rows] == ["low_moisture"]
    assert broker.sent[0][1] == {"device_id": "D1", "action": "irrigate", "parameters": {"duration": 5}}


def test_failed_dht22_reading_is_kept_as_missing_not_zero(fakes):
    db, _ = fakes
    asyncio.run(server.process_telemetry(reading(temperature=None, humidity=None)))
    assert db.telemetry.rows[0]["temperature"] is None
    assert db.alerts.rows == []


def test_mqtt_message_is_processed_on_the_main_loop(fakes, monkeypatch):
    db, _ = fakes

    class Msg:
        payload = server.json.dumps(reading()).encode()

    async def main():
        monkeypatch.setattr(server, "main_loop", asyncio.get_running_loop())
        await asyncio.to_thread(server.on_message, None, None, Msg)
        await asyncio.sleep(0.05)

    asyncio.run(main())
    assert len(db.telemetry.rows) == 1


def test_ai_analysis_without_a_key_says_so(monkeypatch):
    monkeypatch.setattr(server, "EMERGENT_LLM_KEY", None)
    with pytest.raises(server.HTTPException) as err:
        asyncio.run(server.get_ai_analysis("D1", server.AIAnalysisRequest(device_id="D1")))
    assert err.value.status_code == 503
