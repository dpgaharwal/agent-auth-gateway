"""Visual UI for the Agent Authorization Verification Gateway.

Run:  python3 ui_server.py [--port 8765]
Then open the printed URL in a browser.

Standard library only. Serves the dashboard page (ui_page.py) and a JSON endpoint
(/api/verify?scenario=<id>) that issues a real delegation token for the
chosen scenario and runs it through Gateway.verify - decisions are never
hardcoded in the page.
"""
import argparse
import json
import os
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

from gateway import Gateway, Issuer, make_proof
from ui_page import PAGE

ISSUER_KEY = b"demo-issuer-key-change-me"
HOLDER = b"agent-holder-secret"
AUD = "payments-api"
HERE = os.path.dirname(os.path.abspath(__file__))


def base_chain():
    return [
        {"actor": "user:durga", "delegate": "agent:planner",
         "scope": ["payments:read", "payments:write", "refunds:write"],
         "ttl_seconds": 3600},
        {"actor": "agent:planner", "delegate": "agent:executor",
         "scope": ["payments:read", "payments:write"], "ttl_seconds": 1800},
        {"actor": "agent:executor", "delegate": "agent:executor",
         "scope": ["payments:write"], "ttl_seconds": 600},
    ]


# Each scenario mutates the token, the request, or the gateway state.
# The decision always comes from Gateway.verify.
SCENARIOS = {
    "legit": {
        "title": "Legit 3-hop delegation",
        "blurb": "Scope narrows at every hop; the executor calls "
                 "create_payment for 500 on payments-api.",
    },
    "rebind": {
        "title": "Token rebind",
        "blurb": "A valid token minted for payments-api is presented to "
                 "admin-api instead.",
    },
    "escalation": {
        "title": "Scope escalation at hop 3",
        "blurb": "The executor widens its scope back to include "
                 "refunds:write, which its parent had dropped.",
    },
    "revoked": {
        "title": "Revoked upstream agent",
        "blurb": "agent:planner is revoked after issuing; the leaf token "
                 "still looks valid on its own.",
    },
    "amount_cap": {
        "title": "Argument cap exceeded",
        "blurb": "Legit chain, but amount 999999 exceeds the policy cap "
                 "of 10000 enforced in code.",
    },
    "tool_not_allowed": {
        "title": "Tool not on allowlist",
        "blurb": "Legit chain, but the agent tries delete_account, which "
                 "is not on the MCP tool allowlist.",
    },
    "expired_hop": {
        "title": "Expired intermediate hop",
        "blurb": "The planner hop has already expired while the leaf "
                 "token is still within its own lifetime.",
    },
    "proof_replay": {
        "title": "Proof replay",
        "blurb": "The same proof-of-possession nonce is presented twice; "
                 "the second call is a replay.",
    },
}


def run_scenario(scenario_id, now=None):
    """Issue a token for the scenario and verify it. Returns a dict
    ready to JSON-encode for the UI."""
    if scenario_id not in SCENARIOS:
        raise KeyError(scenario_id)
    now = int(now if now is not None else time.time())
    issuer = Issuer(ISSUER_KEY)
    gw = Gateway(ISSUER_KEY, holder_secrets={"agent-key-1": HOLDER},
                 tool_allowlist={"create_payment", "get_payment"},
                 argument_caps={"amount": 10_000})
    chain = base_chain()
    audience, tool, amount = AUD, "create_payment", 500

    if scenario_id == "escalation":
        chain[2] = {**chain[2], "scope": ["payments:write", "refunds:write"]}
    elif scenario_id == "expired_hop":
        chain[1] = {**chain[1], "ttl_seconds": -10}
    elif scenario_id == "rebind":
        audience = "admin-api"
    elif scenario_id == "amount_cap":
        amount = 999_999
    elif scenario_id == "tool_not_allowed":
        tool = "delete_account"

    token = issuer.issue(chain, AUD, now=now)

    if scenario_id == "revoked":
        gw.revoke(actor="agent:planner")

    nonce = f"ui-{scenario_id}-{now}"
    proof = make_proof(HOLDER, audience, tool, nonce)

    def verify():
        return gw.verify(token, audience, required_scope=["payments:write"],
                         tool=tool, arguments={"amount": amount},
                         proof=proof, nonce=nonce, now=now)

    first = None
    if scenario_id == "proof_replay":
        first = verify()          # legitimate first use
        decision = verify()       # same nonce again -> replay
    else:
        decision = verify()

    result = {
        "scenario": scenario_id,
        "title": SCENARIOS[scenario_id]["title"],
        "blurb": SCENARIOS[scenario_id]["blurb"],
        "chain": [
            {"actor": h["actor"], "delegate": h["delegate"],
             "scope": sorted(h["scope"]), "ttl_seconds": h["ttl_seconds"]}
            for h in chain
        ],
        "request": {"audience": audience, "tool": tool,
                    "arguments": {"amount": amount},
                    "required_scope": ["payments:write"]},
        "decision": {
            "allowed": decision.allowed,
            "reason": decision.reason,
            "chain_depth": decision.chain_depth,
            "actors": decision.actors,
            "effective_scope": decision.effective_scope,
        },
    }
    if first is not None:
        result["first_call"] = {"allowed": first.allowed,
                                "reason": first.reason}
    return result


class Handler(BaseHTTPRequestHandler):
    def _send(self, code, body, content_type):
        data = body.encode() if isinstance(body, str) else body
        self.send_response(code)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        parsed = urlparse(self.path)
        if parsed.path in ("/", "/index.html"):
            self._send(200, PAGE, "text/html; charset=utf-8")
        elif parsed.path == "/api/scenarios":
            self._send(200, json.dumps(
                [{"id": k, "title": v["title"], "blurb": v["blurb"]}
                 for k, v in SCENARIOS.items()]),
                "application/json")
        elif parsed.path == "/api/verify":
            scenario = parse_qs(parsed.query).get("scenario", ["legit"])[0]
            try:
                self._send(200, json.dumps(run_scenario(scenario)),
                           "application/json")
            except KeyError:
                self._send(404, json.dumps(
                    {"error": f"unknown scenario: {scenario}"}),
                    "application/json")
        else:
            self._send(404, json.dumps({"error": "not found"}),
                       "application/json")

    def log_message(self, *args):  # keep the demo terminal clean
        pass


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=8765)
    parser.add_argument("--host", default="127.0.0.1")
    args = parser.parse_args()
    server = ThreadingHTTPServer((args.host, args.port), Handler)
    print(f"Agent Authorization Verification Gateway UI: "
          f"http://{args.host}:{args.port}/")
    print("Press Ctrl+C to stop.")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
