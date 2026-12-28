"""Verification gateway core.

Sits in front of an MCP server / API. Before a tool call executes it
checks, in order (fail closed on any failure):
  1. signature
  2. audience binding        -> token-rebind detection
  3. chain present, depth within limit, actors link hop-to-hop
  4. every hop unexpired     -> expired intermediate hop blocks leaf
  5. token/hops not revoked  -> revoked leaf or upstream blocks the call
  6. scope only narrows      -> per-hop attenuation; escalation blocked
  7. leaf scope covers the requested scope
  8. tool on allowlist, argument caps (e.g. amount) respected
  9. proof-of-possession     -> presenter holds bound key; replay blocked

Every decision returns a machine-readable reason code so the caller can
log evidence: who delegated, chain depth, why allowed/denied.
"""
import hmac
import math
import time
from dataclasses import dataclass, field

from .tokens import make_proof, verify_signature


@dataclass
class Decision:
    allowed: bool
    reason: str
    chain_depth: int = 0
    actors: list = field(default_factory=list)
    effective_scope: list = field(default_factory=list)

    def __str__(self):
        verdict = "ALLOW" if self.allowed else "DENY "
        return f"{verdict} reason={self.reason} depth={self.chain_depth} actors={'->'.join(self.actors)} scope={self.effective_scope}"


class Gateway:
    def __init__(self, issuer_key: bytes, holder_secrets=None,
                 revoked_jtis=None, revoked_actors=None,
                 max_depth=5, tool_allowlist=None, argument_caps=None):
        self.issuer_key = issuer_key
        self.holder_secrets = holder_secrets or {}   # kid -> secret bytes
        self.revoked_jtis = set(revoked_jtis or [])
        self.revoked_actors = set(revoked_actors or [])
        self.max_depth = max_depth
        self.tool_allowlist = tool_allowlist          # None = any tool
        self.argument_caps = argument_caps or {}      # arg name -> max value
        self._seen_nonces = set()                     # replay cache

    def revoke(self, jti=None, actor=None):
        if jti:
            self.revoked_jtis.add(jti)
        if actor:
            self.revoked_actors.add(actor)

    def verify(self, token, audience, required_scope=None, tool=None,
               arguments=None, proof=None, nonce=None, now=None) -> Decision:
        now = int(now if now is not None else time.time())
        payload = verify_signature(token, self.issuer_key) if token else None
        if payload is None:
            return Decision(False, "invalid_signature")

        chain = payload.get("chain") or []
        actors = [h.get("actor", "?") for h in chain]
        depth = len(chain)

        # The presented (leaf) token itself is revocable by its own jti,
        # not only via its chain hops. In an incident this is usually the
        # first thing revoked, so check it before anything else trusts it.
        if payload.get("jti") in self.revoked_jtis:
            return Decision(False, "token_revoked", depth, actors)

        # Audience binding: a token minted for API-A presented to API-B
        # is a rebind, even if every signature is valid.
        if payload.get("aud") != audience:
            return Decision(False, "audience_mismatch_token_rebind", depth, actors)

        if not chain:
            return Decision(False, "missing_delegation_chain", depth, actors)
        if depth > self.max_depth:
            return Decision(False, "delegation_depth_exceeded", depth, actors)
        if payload.get("exp", 0) <= now:
            return Decision(False, "token_expired", depth, actors)

        parent_scope = None
        parent_delegate = None
        for hop in chain:
            if hop.get("exp", 0) <= now:
                return Decision(False, "hop_expired", depth, actors)
            if hop.get("jti") in self.revoked_jtis or hop.get("actor") in self.revoked_actors:
                return Decision(False, "hop_revoked", depth, actors)
            if parent_delegate is not None and hop.get("actor") != parent_delegate:
                return Decision(False, "chain_link_broken", depth, actors)
            scope = set(hop.get("scope") or [])
            # Attenuation: a child hop may only narrow, never widen.
            if parent_scope is not None and not scope.issubset(parent_scope):
                return Decision(False, "scope_escalation", depth, actors)
            parent_scope = scope
            parent_delegate = hop.get("delegate")

        effective = sorted(parent_scope or [])
        if required_scope and not set(required_scope).issubset(parent_scope or set()):
            return Decision(False, "insufficient_scope", depth, actors, effective)

        if tool is not None and self.tool_allowlist is not None \
                and tool not in self.tool_allowlist:
            return Decision(False, "tool_not_allowed", depth, actors, effective)

        for name, cap in self.argument_caps.items():
            if name not in (arguments or {}):
                continue
            value = (arguments or {}).get(name)
            # Fail closed on type tricks: booleans are not amounts (bool is
            # an int subclass), numeric strings are coerced so "50000"
            # cannot slip past the cap, anything non-numeric is rejected,
            # and the cap applies to magnitude so -50000 cannot pass either.
            if isinstance(value, bool):
                return Decision(False, f"argument_invalid:{name}", depth, actors, effective)
            if isinstance(value, str):
                try:
                    value = float(value.strip())
                except ValueError:
                    return Decision(False, f"argument_invalid:{name}", depth, actors, effective)
            if not isinstance(value, (int, float)) or not math.isfinite(value):
                return Decision(False, f"argument_invalid:{name}", depth, actors, effective)
            if abs(value) > cap:
                return Decision(False, f"argument_cap_exceeded:{name}", depth, actors, effective)

        # Proof-of-possession: token is bound to a holder key via cnf.kid.
        # If holder secrets are configured, proof is REQUIRED and this
        # fails closed: a missing cnf/kid or an unregistered kid denies
        # instead of silently skipping the check. Only when no holder
        # secrets are configured at all is proof not required (explicit
        # no-proof mode, e.g. a deployment relying on mTLS instead) --
        # that choice is the operator's, never the token presenter's.
        if self.holder_secrets:
            kid = (payload.get("cnf") or {}).get("kid")
            if not kid:
                return Decision(False, "proof_binding_missing", depth, actors, effective)
            if kid not in self.holder_secrets:
                return Decision(False, "proof_key_unknown", depth, actors, effective)
            if not proof or not nonce:
                return Decision(False, "proof_missing", depth, actors, effective)
            if nonce in self._seen_nonces:
                return Decision(False, "proof_replay", depth, actors, effective)
            expected = make_proof(self.holder_secrets[kid], audience, tool or "", nonce)
            if not hmac.compare_digest(expected, proof):
                return Decision(False, "proof_key_mismatch", depth, actors, effective)
            self._seen_nonces.add(nonce)

        return Decision(True, "ok", depth, actors, effective)
