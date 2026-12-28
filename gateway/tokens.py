"""Minimal signed delegation tokens (HS256, stdlib only).

A delegation token is a chain of hops. Each hop is signed by the issuer
key and records: who delegated to whom, the scope granted at that hop,
expiry, a unique id (jti) for revocation, and the audience (resource)
the final token may be presented to.

This is an MVP for local demo/tests. Production would use asymmetric
keys (RS256/ES256) with JWKS discovery, e.g. tokens issued by an
identity provider such as ZeroID, and verify against published keys.
"""
import base64
import hashlib
import hmac
import json
import time
import uuid


def _b64url(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode()


def _b64url_decode(s: str) -> bytes:
    return base64.urlsafe_b64decode(s + "=" * (-len(s) % 4))


def sign(payload: dict, key: bytes) -> str:
    header = {"alg": "HS256", "typ": "DAG+jwt"}  # Delegation Agent Gateway
    signing_input = ".".join(
        _b64url(json.dumps(part, separators=(",", ":"), sort_keys=True).encode())
        for part in (header, payload)
    )
    sig = hmac.new(key, signing_input.encode(), hashlib.sha256).digest()
    return f"{signing_input}.{_b64url(sig)}"


def verify_signature(token: str, key: bytes):
    """Return payload dict if signature is valid, else None."""
    try:
        header_b64, payload_b64, sig_b64 = token.split(".")
    except ValueError:
        return None
    signing_input = f"{header_b64}.{payload_b64}"
    expected = hmac.new(key, signing_input.encode(), hashlib.sha256).digest()
    try:
        actual = _b64url_decode(sig_b64)
        payload = json.loads(_b64url_decode(payload_b64))
    except Exception:
        return None
    if not hmac.compare_digest(expected, actual):
        return None
    return payload


class Issuer:
    """Issues delegation chains. In production this role belongs to the
    identity provider; here it exists so the demo/tests are self-contained."""

    def __init__(self, key: bytes):
        self.key = key

    def issue(self, chain, audience, holder_kid="agent-key-1", now=None):
        """chain: list of dicts {actor, delegate, scope(list), ttl_seconds}.
        Hop 0 is the root grant; each later hop delegates further.
        Returns a signed token string."""
        now = int(now if now is not None else time.time())
        hops = []
        for i, hop in enumerate(chain):
            hops.append({
                "actor": hop["actor"],
                "delegate": hop["delegate"],
                "scope": sorted(hop["scope"]),
                "iat": now,
                "exp": now + int(hop.get("ttl_seconds", 3600)),
                "jti": hop.get("jti", uuid.uuid4().hex),
                "depth": i,
            })
        payload = {
            "iss": "demo-issuer",
            "aud": audience,
            "iat": now,
            "exp": hops[-1]["exp"] if hops else now,
            "jti": uuid.uuid4().hex,
            "cnf": {"kid": holder_kid},  # proof-of-possession key binding
            "chain": hops,
        }
        return sign(payload, self.key)


def make_proof(holder_secret: bytes, audience: str, tool: str, nonce: str) -> str:
    """Shared-secret proof (NOT DPoP): HMAC over audience+tool+nonce with
    a secret the gateway also holds, so the gateway could forge it.
    Real DPoP (RFC 9449) has the holder sign with a private key and the
    token carry the public key thumbprint in cnf.jkt."""
    msg = f"{audience}|{tool}|{nonce}".encode()
    return _b64url(hmac.new(holder_secret, msg, hashlib.sha256).digest())
