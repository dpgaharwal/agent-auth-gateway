"""Smoke tests for the UI server's JSON endpoint (real Gateway.verify)."""
import json
import os
import sys
import threading
import unittest
import urllib.request
from http.server import ThreadingHTTPServer

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from ui_server import Handler, SCENARIOS, run_scenario


class ScenarioTests(unittest.TestCase):
    def test_legit_allowed(self):
        d = run_scenario("legit")["decision"]
        self.assertTrue(d["allowed"])
        self.assertEqual(d["reason"], "ok")
        self.assertEqual(d["effective_scope"], ["payments:write"])

    def test_every_attack_scenario_denied(self):
        expected = {
            "rebind": "audience_mismatch_token_rebind",
            "escalation": "scope_escalation",
            "revoked": "hop_revoked",
            "amount_cap": "argument_cap_exceeded:amount",
            "tool_not_allowed": "tool_not_allowed",
            "expired_hop": "hop_expired",
            "proof_replay": "proof_replay",
        }
        for scenario, reason in expected.items():
            with self.subTest(scenario=scenario):
                d = run_scenario(scenario)["decision"]
                self.assertFalse(d["allowed"])
                self.assertEqual(d["reason"], reason)

    def test_all_scenarios_covered(self):
        self.assertEqual(set(SCENARIOS),
                         {"legit", "rebind", "escalation", "revoked",
                          "amount_cap", "tool_not_allowed", "expired_hop",
                          "proof_replay"})


class HttpSmokeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        cls.port = cls.server.server_address[1]
        cls.thread = threading.Thread(target=cls.server.serve_forever,
                                      daemon=True)
        cls.thread.start()

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()

    def get(self, path):
        with urllib.request.urlopen(
                f"http://127.0.0.1:{self.port}{path}", timeout=5) as r:
            return r.status, r.read().decode()

    def test_page_served(self):
        status, body = self.get("/")
        self.assertEqual(status, 200)
        self.assertIn("Agent Authorization Verification Gateway", body)

    def test_verify_endpoint_allow_and_deny(self):
        _, body = self.get("/api/verify?scenario=legit")
        self.assertTrue(json.loads(body)["decision"]["allowed"])
        _, body = self.get("/api/verify?scenario=rebind")
        decision = json.loads(body)["decision"]
        self.assertFalse(decision["allowed"])
        self.assertEqual(decision["reason"],
                         "audience_mismatch_token_rebind")


if __name__ == "__main__":
    unittest.main()
