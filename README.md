# Agent Authorization Verification Gateway (MVP)

A verification layer that sits in front of MCP servers / APIs and checks an
agent's **delegation token** before any tool call executes. Identity systems
tell you *who* the agent is; this gateway proves the **delegation chain held**
at the moment of the call.

**Status: working MVP / prototype.** Built to explore the verification-side
gap in agent identity: issuers mint delegation tokens, but every service an
agent calls must verify the chain itself — and that is where mistakes happen
(scope widening, token rebind across audiences, revoked upstream agents).
No production users; local demo keys only.

## What it verifies (fail closed, in order)

1. **Signature** — token integrity (HS256 in this MVP).
2. **Audience binding** — a token minted for `payments-api` presented to
   `admin-api` is rejected as a **token rebind**, even with valid signatures.
3. **Chain structure** — chain present, depth within limit, each hop's actor
   matches the previous hop's delegate.
4. **Expiry per hop** — an expired intermediate hop blocks a valid leaf.
5. **Revocation per hop** — revoking any upstream hop/actor blocks the leaf
   (cascade revocation at verification time).
6. **Scope attenuation** — each hop's scope must be a subset of its parent;
   scope can only narrow, never widen.
7. **Required scope** — leaf scope must cover what the call needs.
8. **Tool + argument policy** — MCP tool allowlist and argument caps
   (e.g. `amount <= 10000`) enforced in code, not prompts.
9. **Proof-of-possession** — DPoP-style proof: presenter must hold the key
   the token is bound to (`cnf.kid`); nonce replay is blocked.

Every decision returns a machine-readable reason code plus chain depth,
actors and effective scope — the evidence a security team would log.

## Run it

```bash
python3 ui_server.py                             # visual dashboard (see below)
python3 demo.py                                  # allow vs block walkthrough
python3 -m unittest discover -s tests -v         # conformance + UI smoke tests
python3 conformance.py                           # same suite + JSON report
```

## Visual UI

```bash
python3 ui_server.py            # then open http://127.0.0.1:8765/
python3 ui_server.py --port 9000
```

A single-page security dashboard (dark, mobile-readable, no external
assets — works offline). Pick a scenario — legit 3-hop delegation, token
rebind, scope escalation, revoked upstream, argument cap, tool not on
allowlist, expired hop, proof replay — and it visualizes:

- the delegation chain (`user:durga -> agent:planner -> agent:executor`)
  with scope chips per hop, dropped scopes struck through so the
  narrowing is visible;
- the tool call being attempted (tool, amount, audience, required scope);
- the gateway decision: **ALLOW** (green) / **DENY** (red) with reason
  code, chain depth, actors and effective scope, plus the 9-step
  verification pipeline with the failed check highlighted.

Decisions are not hardcoded in the page: `ui_server.py` (stdlib
`http.server`) issues a fresh token per scenario and runs the real
`Gateway.verify` via `GET /api/verify?scenario=<id>`. The page itself
lives in `ui_page.py` so the MVP stays dependency-free.

Python 3.10+, standard library only — no installs, no external services.

## Conformance / attack suite (15 scenarios, all passing)

Valid 3-hop narrowing chain allowed · scope escalation at hop 3 blocked ·
revoked upstream blocks valid leaf · expired intermediate hop blocked ·
expired leaf blocked · token rebind to another audience blocked · missing
chain blocked · delegation depth exceeded · tampered token blocked · tool
outside allowlist blocked · argument cap exceeded blocked · proof replay
blocked · proof key mismatch blocked · insufficient scope blocked · broken
chain link blocked.

## Design decisions

- **Deterministic policy, no LLM in the decision path.** The model may
  propose a tool call; only code decides whether the chain authorizes it.
- **Fail closed.** Any check failure denies, with a reason code.
- **Per-hop checks, not leaf-only.** Most real bugs live in intermediate
  hops (expired, revoked, widened) while the leaf looks fine.
- **Stdlib-only MVP.** HS256 with a local key keeps the demo self-contained
  and the logic auditable in ~200 lines.

## Honest limitations / next steps

- HS256 shared-secret signing is demo-grade. Production: asymmetric
  RS256/ES256 with JWKS discovery, verifying tokens from a real issuer
  (e.g. ZeroID-style agent identity) instead of the bundled demo issuer.
- Revocation is an in-memory set here; production needs a status list /
  introspection endpoint with an explicit fail-open vs fail-closed policy.
- Proof-of-possession is DPoP-*style* (HMAC over audience+tool+nonce);
  full DPoP (RFC 9449) uses asymmetric keys and `htu`/`htm` claims.
- Next: HTTP reverse-proxy mode in front of a real MCP server, Java/Spring
  Boot port, decision-log export, larger attack corpus.
