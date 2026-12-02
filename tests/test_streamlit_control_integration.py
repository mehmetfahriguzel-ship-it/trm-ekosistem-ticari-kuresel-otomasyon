import unittest
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from kontrol_merkezi import create_app
from trm_agents.CoreNexus import CoreNexus


class DummyController:
    def __init__(self):
        self.running = False
        self.start_calls = 0
        self.stop_calls = 0

    def start(self):
        self.start_calls += 1
        self.running = True
        self.running = False
        return {"status": "completed"}

    def stop(self):
        self.stop_calls += 1
        return {"status": "stop_requested"}


class ControlIntegrationTests(unittest.TestCase):
    def setUp(self):
        self.controller = DummyController()
        self.app = create_app(get_controller=lambda: self.controller)
        self.client = self.app.test_client()

    def test_panel_and_metrics_routes_are_available(self):
        panel = self.client.get("/panel")
        health = self.client.get("/health")
        metrics = self.client.get("/metrics/realtime")

        self.assertEqual(panel.status_code, 200)
        self.assertIn(b"<!DOCTYPE html", panel.data[:200])
        self.assertEqual(health.status_code, 200)
        self.assertEqual(metrics.status_code, 200)
        self.assertIn("cross_delay", metrics.get_json())
        self.assertIn("errors", metrics.get_json())
        panel.close()

    def test_system_routes_call_controller(self):
        started = self.client.post("/api/system/start")
        stopped = self.client.post("/api/system/stop")

        self.assertEqual(started.status_code, 200)
        self.assertEqual(started.get_json()["result"]["status"], "completed")
        self.assertEqual(stopped.status_code, 200)
        self.assertEqual(self.controller.start_calls, 1)
        self.assertEqual(self.controller.stop_calls, 1)

    def test_socketio_metrics_event_reaches_panel_client(self):
        socketio = self.app.extensions["control_socketio"]
        client = socketio.test_client(self.app)
        socketio.emit("metrics_update", {"metrics": {"cpu": 25}})

        events = client.get_received()
        self.assertEqual(events[0]["name"], "metrics_update")
        self.assertEqual(events[0]["args"][0]["metrics"]["cpu"], 25)
        client.disconnect()

    def test_core_nexus_stops_before_next_agent(self):
        nexus = CoreNexus()
        calls = []

        class StopAgent:
            def sync(self, context):
                calls.append("first")
                nexus.request_stop()
                return "stopped"

        class NextAgent:
            def sync(self, context):
                calls.append("second")
                return "unexpected"

        nexus.connect_agent("First", StopAgent())
        nexus.connect_agent("Second", NextAgent())
        results = nexus.run_system_sync()

        self.assertEqual(calls, ["first"])
        self.assertEqual(results, {"First": "stopped"})


if __name__ == "__main__":
    unittest.main()