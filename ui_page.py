"""Static dashboard page for ui_server.py (embedded so the MVP stays
dependency-free and works offline; no external assets)."""

PAGE = r"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Agent Authorization Verification Gateway</title>
<style>
  :root{
    --bg:#0b1220; --panel:#111a2e; --panel2:#16223c; --line:#243355;
    --text:#e8eefc; --muted:#93a4c4; --accent:#5ea8ff;
    --allow:#2fbf71; --allow-bg:rgba(47,191,113,.12);
    --deny:#ff5c5c; --deny-bg:rgba(255,92,92,.12);
    --chip:#1b2a4a; --radius:14px;
  }
  *{box-sizing:border-box}
  body{margin:0;background:var(--bg);color:var(--text);
    font:16px/1.55 -apple-system,"Segoe UI",Roboto,Helvetica,Arial,sans-serif}
  .wrap{max-width:1080px;margin:0 auto;padding:28px 18px 48px}
  header h1{font-size:26px;margin:0 0 6px;letter-spacing:-.02em}
  header p{color:var(--muted);margin:0;max-width:760px}
  .tag{display:inline-block;margin-top:12px;padding:3px 10px;border:1px solid var(--line);
    border-radius:999px;color:var(--muted);font-size:13px}
  h2{font-size:15px;text-transform:uppercase;letter-spacing:.09em;color:var(--muted);
    margin:30px 0 12px}
  .scenarios{display:flex;flex-wrap:wrap;gap:8px}
  .scenarios button{background:var(--panel);color:var(--text);border:1px solid var(--line);
    border-radius:999px;padding:8px 14px;font-size:14px;cursor:pointer}
  .scenarios button:hover{border-color:var(--accent)}
  .scenarios button.active{background:var(--accent);border-color:var(--accent);
    color:#06101f;font-weight:600}
  .blurb{color:var(--muted);margin:14px 2px 0;max-width:760px}
  .grid{display:grid;grid-template-columns:1.5fr 1fr;gap:16px;margin-top:16px}
  @media(max-width:820px){.grid{grid-template-columns:1fr}}
  .card{background:var(--panel);border:1px solid var(--line);
    border-radius:var(--radius);padding:18px}
  .card h3{margin:0 0 14px;font-size:15px;color:var(--muted);
    text-transform:uppercase;letter-spacing:.08em}
  .hop{background:var(--panel2);border:1px solid var(--line);
    border-radius:10px;padding:12px 14px}
  .hop .who{font-weight:600}
  .hop .who .arrow{color:var(--accent);font-weight:400}
  .hop .meta{color:var(--muted);font-size:13px;margin-top:2px}
  .chips{margin-top:8px;display:flex;flex-wrap:wrap;gap:6px}
  .chip{background:var(--chip);border:1px solid var(--line);border-radius:6px;
    padding:2px 8px;font-size:13px;font-family:ui-monospace,Menlo,Consolas,monospace}
  .chip.dropped{opacity:.45;text-decoration:line-through}
  .connector{text-align:center;color:var(--accent);font-size:18px;line-height:1.4}
  .request{margin-top:14px;border-top:1px dashed var(--line);padding-top:12px;
    font-family:ui-monospace,Menlo,Consolas,monospace;font-size:14px;color:var(--muted)}
  .request b{color:var(--text);font-weight:600}
  .verdict{border-radius:10px;padding:16px;text-align:center;margin-bottom:14px}
  .verdict.allow{background:var(--allow-bg);border:1px solid var(--allow)}
  .verdict.deny{background:var(--deny-bg);border:1px solid var(--deny)}
  .verdict .big{font-size:30px;font-weight:800;letter-spacing:.04em}
  .verdict.allow .big{color:var(--allow)}
  .verdict.deny .big{color:var(--deny)}
  .verdict .reason{font-family:ui-monospace,Menlo,Consolas,monospace;font-size:14px;
    color:var(--text);word-break:break-all}
  dl{margin:0;display:grid;grid-template-columns:auto 1fr;gap:6px 14px;font-size:14px}
  dt{color:var(--muted)} dd{margin:0;font-family:ui-monospace,Menlo,Consolas,monospace;
    word-break:break-word}
  .checks{list-style:none;margin:16px 0 0;padding:0;font-size:14px}
  .checks li{padding:5px 0 5px 26px;position:relative;color:var(--muted)}
  .checks li::before{content:"";position:absolute;left:4px;top:11px;width:9px;height:9px;
    border-radius:50%;background:var(--line)}
  .checks li.pass{color:var(--text)}
  .checks li.pass::before{background:var(--allow)}
  .checks li.fail{color:var(--deny);font-weight:600}
  .checks li.fail::before{background:var(--deny)}
  footer{color:var(--muted);font-size:13px;margin-top:34px;max-width:760px}
  .error{color:var(--deny)}
</style>
</head>
<body>
<div class="wrap">
  <header>
    <h1>Agent Authorization Verification Gateway</h1>
    <p>Identity tells you <em>who</em> the agent is. This gateway sits in front of
       MCP servers and APIs and proves the <em>delegation chain held</em> at the
       moment of the tool call &mdash; scope can only narrow, revocation cascades,
       and a token rebound to another audience is rejected.</p>
    <span class="tag">Working MVP &middot; decisions computed live by Gateway.verify</span>
  </header>

  <h2>Pick a scenario</h2>
  <div class="scenarios" id="scenarios"></div>
  <p class="blurb" id="blurb"></p>

  <div class="grid">
    <section class="card">
      <h3>Delegation chain</h3>
      <div id="chain"></div>
      <div class="request" id="request"></div>
    </section>

    <section class="card">
      <h3>Gateway decision</h3>
      <div id="decision"><p class="blurb">Loading&hellip;</p></div>
      <ul class="checks" id="checks"></ul>
    </section>
  </div>

  <footer>
    Every decision above is produced by the real gateway code in
    <code>gateway/verifier.py</code> for a freshly issued token &mdash; nothing is
    hardcoded in this page. Checks run fail-closed, in order; the first failure
    denies the call with a machine-readable reason code.
  </footer>
</div>

<script>
"use strict";
// Verification pipeline, in the order Gateway.verify runs it. The failed
// step is derived from the reason code the gateway returned.
const CHECKS = [
  ["Signature",            ["invalid_signature"]],
  ["Audience binding (token-rebind check)", ["audience_mismatch_token_rebind"]],
  ["Chain structure & depth", ["missing_delegation_chain","delegation_depth_exceeded","chain_link_broken"]],
  ["Expiry, per hop",      ["token_expired","hop_expired"]],
  ["Revocation, per hop",  ["hop_revoked"]],
  ["Scope attenuation (only narrows)", ["scope_escalation"]],
  ["Required scope",       ["insufficient_scope"]],
  ["Tool allowlist & argument caps", ["tool_not_allowed","argument_cap_exceeded"]],
  ["Proof-of-possession",  ["proof_missing","proof_replay","proof_key_mismatch"]],
];

const $ = id => document.getElementById(id);
const esc = s => String(s).replace(/[&<>"']/g,
  c => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));

async function loadScenarios() {
  const list = await (await fetch("/api/scenarios")).json();
  $("scenarios").innerHTML = list.map(s =>
    `<button data-id="${esc(s.id)}">${esc(s.title)}</button>`).join("");
  document.querySelectorAll("#scenarios button").forEach(b =>
    b.addEventListener("click", () => run(b.dataset.id)));
  run("legit");
}

async function run(id) {
  document.querySelectorAll("#scenarios button").forEach(b =>
    b.classList.toggle("active", b.dataset.id === id));
  let data;
  try {
    data = await (await fetch("/api/verify?scenario=" + encodeURIComponent(id))).json();
  } catch (e) {
    $("decision").innerHTML =
      `<p class="error">Could not reach the gateway endpoint. Is ui_server.py running?</p>`;
    return;
  }
  render(data);
}

function render(d) {
  $("blurb").textContent = d.blurb;

  // Chain: scope chips per hop; a scope dropped at a hop is shown
  // struck-through there so the narrowing is visible.
  let previous = null;
  $("chain").innerHTML = d.chain.map((hop, i) => {
    const dropped = previous ? previous.filter(s => !hop.scope.includes(s)) : [];
    previous = hop.scope;
    const chips = hop.scope.map(s => `<span class="chip">${esc(s)}</span>`).join("")
      + dropped.map(s => `<span class="chip dropped">${esc(s)}</span>`).join("");
    const ttl = hop.ttl_seconds < 0 ? "already expired"
      : "expires in " + Math.round(hop.ttl_seconds / 60) + " min";
    return (i ? `<div class="connector">&#8595;</div>` : "") +
      `<div class="hop">
         <div class="who">${esc(hop.actor)}
           <span class="arrow">&rarr;</span> ${esc(hop.delegate)}</div>
         <div class="meta">Hop ${i + 1} &middot; ${ttl}</div>
         <div class="chips">${chips}</div>
       </div>`;
  }).join("");

  const r = d.request;
  $("request").innerHTML =
    `Tool call: <b>${esc(r.tool)}</b>(amount=${esc(r.arguments.amount)})` +
    `<br>Audience: <b>${esc(r.audience)}</b>` +
    `<br>Required scope: <b>${esc(r.required_scope.join(", "))}</b>`;

  const v = d.decision;
  const first = d.first_call
    ? `<dt>First call</dt><dd>${d.first_call.allowed ? "ALLOW" : "DENY"} (${esc(d.first_call.reason)})</dd>`
    : "";
  $("decision").innerHTML =
    `<div class="verdict ${v.allowed ? "allow" : "deny"}">
       <div class="big">${v.allowed ? "ALLOW" : "DENY"}</div>
       <div class="reason">reason = ${esc(v.reason)}</div>
     </div>
     <dl>
       ${first}
       <dt>Chain depth</dt><dd>${esc(v.chain_depth)}</dd>
       <dt>Actors</dt><dd>${esc(v.actors.join(" -> ") || "-")}</dd>
       <dt>Effective scope</dt><dd>${esc(v.effective_scope.join(", ") || "-")}</dd>
     </dl>`;

  const failAt = v.allowed ? -1 : CHECKS.findIndex(([, reasons]) =>
    reasons.some(r => v.reason === r || v.reason.startsWith(r + ":")));
  $("checks").innerHTML = CHECKS.map(([label], i) => {
    const cls = v.allowed || i < failAt ? "pass" : (i === failAt ? "fail" : "");
    return `<li class="${cls}">${esc(label)}</li>`;
  }).join("");
}

loadScenarios();
</script>
</body>
</html>
"""
