"""Conformance / attack scenarios. Run: python3 -m unittest discover -s tests -v"""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from gateway import Gateway, Issuer, make_proof

ISSUER_KEY = b"demo-issuer-key-change-me"
HOLDER_SECRET = b"agent-holder-secret"
AUD = "payments-api"
NOW = 1_800_000_000  # fixed clock for deterministic tests


def valid_chain():
    return [
        {"actor": "user:durga", "delegate": "agent:planner",
         "scope": ["payments:read", "payments:write", "refunds:write"], "ttl_seconds": 3600},
        {"actor": "agent:planner", "delegate": "agent:executor",
         "scope": ["payments:read", "payments:write"], "ttl_seconds": 1800},
        {"actor": "agent:executor", "delegate": "agent:executor",
         "scope": ["payments:write"], "ttl_seconds": 600},
    ]


class GatewayTests(unittest.TestCase):
    def setUp(self):
        self.issuer = Issuer(ISSUER_KEY)
        self.gw = Gateway(
            ISSUER_KEY,
            holder_secrets={"agent-key-1": HOLDER_SECRET},
            tool_allowlist={"create_payment", "get_payment"},
            argument_caps={"amount": 10_000},
        )

    def call(self, token, nonce="n1", tool="create_payment", amount=500,
             audience=AUD, required=("payments:write",), proof_secret=HOLDER_SECRET):
        proof = make_proof(proof_secret, audience, tool, nonce) if proof_secret else None
        return self.gw.verify(token, audience, required_scope=list(required),
                              tool=tool, arguments={"amount": amount},
                              proof=proof, nonce=nonce, now=NOW)

    def test_01_valid_3hop_narrowing_chain_allowed(self):
        token = self.issuer.issue(valid_chain(), AUD, now=NOW)
        d = self.call(token)
        self.assertTrue(d.allowed, d)
        self.assertEqual(d.effective_scope, ["payments:write"])

    def test_02_scope_escalation_at_hop3_blocked(self):
        chain = valid_chain()
        chain[2]["scope"] = ["payments:write", "refunds:write"]  # widened back
        token = self.issuer.issue(chain, AUD, now=NOW)
        d = self.call(token)
        self.assertFalse(d.allowed)
        self.assertEqual(d.reason, "scope_escalation")

    def test_03_revoked_upstream_blocks_valid_leaf(self):
        chain = valid_chain()
        chain[0]["jti"] = "root-grant-1"
        token = self.issuer.issue(chain, AUD, now=NOW)
        self.gw.revoke(jti="root-grant-1")
        d = self.call(token)
        self.assertFalse(d.allowed)
        self.assertEqual(d.reason, "hop_revoked")

    def test_04_expired_intermediate_hop_blocked(self):
        chain = valid_chain()
        chain[1]["ttl_seconds"] = -10  # middle hop already expired
        token = self.issuer.issue(chain, AUD, now=NOW)
        d = self.call(token)
        self.assertFalse(d.allowed)
        self.assertEqual(d.reason, "hop_expired")

    def test_05_expired_leaf_token_blocked(self):
        chain = valid_chain()
        chain[2]["ttl_seconds"] = -1
        token = self.issuer.issue(chain, AUD, now=NOW)
        self.assertFalse(self.call(token).allowed)

    def test_06_token_rebind_to_other_audience_blocked(self):
        token = self.issuer.issue(valid_chain(), AUD, now=NOW)
        d = self.call(token, audience="admin-api")  # presented elsewhere
        self.assertFalse(d.allowed)
        self.assertEqual(d.reason, "audience_mismatch_token_rebind")

    def test_07_missing_chain_blocked(self):
        token = self.issuer.issue([], AUD, now=NOW)
        d = self.call(token)
        self.assertFalse(d.allowed)
        self.assertEqual(d.reason, "missing_delegation_chain")

    def test_08_delegation_depth_exceeded_blocked(self):
        chain = [{"actor": "user:durga", "delegate": "agent:a",
                  "scope": ["payments:write"], "ttl_seconds": 3600}]
        prev = "agent:a"
        for i in range(6):
            nxt = f"agent:{chr(98 + i)}"
            chain.append({"actor": prev, "delegate": nxt,
                          "scope": ["payments:write"], "ttl_seconds": 3600})
            prev = nxt
        token = self.issuer.issue(chain, AUD, now=NOW)
        d = self.call(token)
        self.assertFalse(d.allowed)
        self.assertEqual(d.reason, "delegation_depth_exceeded")

    def test_09_tampered_token_blocked(self):
        token = self.issuer.issue(valid_chain(), AUD, now=NOW)
        head, payload, sig = token.split(".")
        forged = f"{head}.{payload[:-2]}AA.{sig}"
        d = self.call(forged)
        self.assertFalse(d.allowed)
        self.assertEqual(d.reason, "invalid_signature")

    def test_10_tool_outside_allowlist_blocked(self):
        token = self.issuer.issue(valid_chain(), AUD, now=NOW)
        d = self.call(token, tool="delete_account")
        self.assertFalse(d.allowed)
        self.assertEqual(d.reason, "tool_not_allowed")

    def test_11_argument_cap_exceeded_blocked(self):
        token = self.issuer.issue(valid_chain(), AUD, now=NOW)
        d = self.call(token, amount=999_999)
        self.assertFalse(d.allowed)
        self.assertTrue(d.reason.startswith("argument_cap_exceeded"))

    def test_12_proof_replay_blocked(self):
        token = self.issuer.issue(valid_chain(), AUD, now=NOW)
        self.assertTrue(self.call(token, nonce="same-nonce").allowed)
        d = self.call(token, nonce="same-nonce")  # replayed proof
        self.assertFalse(d.allowed)
        self.assertEqual(d.reason, "proof_replay")

    def test_13_proof_key_mismatch_blocked(self):
        token = self.issuer.issue(valid_chain(), AUD, now=NOW)
        d = self.call(token, proof_secret=b"attacker-key")
        self.assertFalse(d.allowed)
        self.assertEqual(d.reason, "proof_key_mismatch")

    def test_14_insufficient_scope_blocked(self):
        token = self.issuer.issue(valid_chain(), AUD, now=NOW)
        d = self.call(token, required=("refunds:write",))  # narrowed away
        self.assertFalse(d.allowed)
        self.assertEqual(d.reason, "insufficient_scope")

    def test_15_broken_chain_link_blocked(self):
        chain = valid_chain()
        chain[1]["actor"] = "agent:intruder"  # not who hop 0 delegated to
        token = self.issuer.issue(chain, AUD, now=NOW)
        d = self.call(token)
        self.assertFalse(d.allowed)
        self.assertEqual(d.reason, "chain_link_broken")


if __name__ == "__main__":
    unittest.main()
