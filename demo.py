"""5-minute demo: allow vs block decisions. Run: python3 demo.py"""
import time

from gateway import Gateway, Issuer, make_proof

ISSUER_KEY = b"demo-issuer-key-change-me"
HOLDER = b"agent-holder-secret"
AUD = "payments-api"
now = int(time.time())

issuer = Issuer(ISSUER_KEY)
gw = Gateway(ISSUER_KEY, holder_secrets={"agent-key-1": HOLDER},
             tool_allowlist={"create_payment", "get_payment"},
             argument_caps={"amount": 10_000})

chain = [
    {"actor": "user:durga", "delegate": "agent:planner",
     "scope": ["payments:read", "payments:write", "refunds:write"], "ttl_seconds": 3600},
    {"actor": "agent:planner", "delegate": "agent:executor",
     "scope": ["payments:read", "payments:write"], "ttl_seconds": 1800},
    {"actor": "agent:executor", "delegate": "agent:executor",
     "scope": ["payments:write"], "ttl_seconds": 600, "jti": "leaf-1"},
]
token = issuer.issue(chain, AUD, now=now)


def attempt(label, tok, audience=AUD, amount=500, nonce=None, tool="create_payment"):
    nonce = nonce or label
    proof = make_proof(HOLDER, audience, tool, nonce)
    d = gw.verify(tok, audience, required_scope=["payments:write"], tool=tool,
                  arguments={"amount": amount}, proof=proof, nonce=nonce, now=now)
    print(f"{label:42s} -> {d}")
    return d


print("Agent Authorization Verification Gateway - demo\n")
attempt("1. Legit 3-hop narrowing delegation", token)
attempt("2. Same token rebound to admin-api", token, audience="admin-api")
attempt("3. Amount above policy cap (999999)", token, amount=999_999)
attempt("4. Tool outside allowlist", token, tool="delete_account")

escalated = [dict(h) for h in chain]
escalated[2] = {**chain[2], "scope": ["payments:write", "refunds:write"]}
attempt("5. Hop 3 widens scope back", issuer.issue(escalated, AUD, now=now))

gw.revoke(actor="agent:planner")
attempt("6. After upstream agent revoked", token)

print("\nIdentity tells you who the agent is. The gateway proves the chain held.")
