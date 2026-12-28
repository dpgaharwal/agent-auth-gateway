"""Static dashboard page for ui_server.py (embedded so the MVP stays
dependency-free and works offline; no external assets).

Animated edition: token packet travels the delegation chain, scope chips
narrow hop by hop, the 9-step verification pipeline checks in sequence,
and the ALLOW/DENY verdict reveals with a glow. All decisions still come
live from Gateway.verify via /api/verify - nothing is hardcoded here.
"""

PAGE = r"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Agent Authorization Verification Gateway</title>
<style>
:root{
  --bg:#070d1a;--panel:rgba(17,26,46,.72);--panel2:rgba(22,34,60,.85);
  --line:rgba(94,168,255,.18);--text:#eaf1ff;--muted:#93a4c4;
  --accent:#5ea8ff;--accent2:#9b6bff;--cyan:#2ee6c8;
  --allow:#2fbf71;--allow-bg:rgba(47,191,113,.13);
  --deny:#ff5c6c;--deny-bg:rgba(255,92,108,.13);
  --chip:#1b2a4a;--radius:18px;
  --ease:cubic-bezier(.22,1,.36,1);
}
*{box-sizing:border-box}
html{scroll-behavior:smooth}
body{margin:0;background:var(--bg);color:var(--text);overflow-x:hidden;
  font:16px/1.55 -apple-system,"Segoe UI",Roboto,Helvetica,Arial,sans-serif}
/* animated backdrop: drifting aurora orbs + moving grid */
.backdrop{position:fixed;inset:0;z-index:-1;overflow:hidden;background:
  radial-gradient(900px 500px at 15% -10%,rgba(94,168,255,.20),transparent 60%),
  radial-gradient(800px 500px at 90% 0%,rgba(155,107,255,.16),transparent 60%),
  radial-gradient(700px 600px at 50% 115%,rgba(46,230,200,.10),transparent 60%),var(--bg)}
.backdrop::before{content:"";position:absolute;inset:-60px;
  background:linear-gradient(rgba(94,168,255,.055) 1px,transparent 1px),
             linear-gradient(90deg,rgba(94,168,255,.055) 1px,transparent 1px);
  background-size:44px 44px;animation:gridDrift 22s linear infinite;
  -webkit-mask-image:radial-gradient(ellipse 90% 70% at 50% 20%,#000 30%,transparent 100%);
          mask-image:radial-gradient(ellipse 90% 70% at 50% 20%,#000 30%,transparent 100%)}
@keyframes gridDrift{to{transform:translate(44px,44px)}}
.orb{position:absolute;border-radius:50%;filter:blur(70px);opacity:.5;will-change:transform}
.orb.a{width:420px;height:420px;left:-120px;top:-140px;background:#2563eb;animation:float1 16s ease-in-out infinite alternate}
.orb.b{width:360px;height:360px;right:-100px;top:6%;background:#7c3aed;animation:float2 20s ease-in-out infinite alternate}
.orb.c{width:300px;height:300px;left:38%;bottom:-160px;background:#0d9488;animation:float1 24s ease-in-out infinite alternate-reverse}
@keyframes float1{to{transform:translate(90px,60px) scale(1.15)}}
@keyframes float2{to{transform:translate(-80px,90px) scale(.9)}}

.wrap{max-width:1120px;margin:0 auto;padding:34px 18px 52px}
header{animation:rise .8s var(--ease) both}
@keyframes rise{from{opacity:0;transform:translateY(22px)}to{opacity:1;transform:none}}
.eyebrow{display:inline-flex;align-items:center;gap:8px;font-size:12px;letter-spacing:.22em;
  text-transform:uppercase;color:var(--cyan);font-weight:700}
.eyebrow .dot{width:8px;height:8px;border-radius:50%;background:var(--cyan);
  box-shadow:0 0 0 0 rgba(46,230,200,.6);animation:ping 1.8s ease-out infinite}
@keyframes ping{70%{box-shadow:0 0 0 10px rgba(46,230,200,0)}100%{box-shadow:0 0 0 0 rgba(46,230,200,0)}}
h1{font-size:clamp(30px,5vw,46px);line-height:1.08;margin:12px 0 12px;letter-spacing:-.03em;font-weight:850}
h1 .grad{background:linear-gradient(92deg,var(--accent),var(--accent2) 55%,var(--cyan));
  background-size:200% 100%;-webkit-background-clip:text;background-clip:text;color:transparent;
  animation:gradSlide 6s ease-in-out infinite alternate}
@keyframes gradSlide{to{background-position:100% 0}}
header p{color:var(--muted);margin:0;max-width:780px;font-size:17px}
header p em{color:var(--text);font-style:normal;font-weight:600}
.stats{display:grid;grid-template-columns:repeat(4,1fr);gap:12px;margin:26px 0 4px}
@media(max-width:720px){.stats{grid-template-columns:repeat(2,1fr)}}
.stat{background:var(--panel);border:1px solid var(--line);border-radius:var(--radius);
  padding:16px 18px;backdrop-filter:blur(14px);animation:rise .8s var(--ease) both;
  transition:transform .35s var(--ease),border-color .35s}
.stat:hover{transform:translateY(-4px);border-color:rgba(94,168,255,.5)}
.stat:nth-child(2){animation-delay:.08s}.stat:nth-child(3){animation-delay:.16s}.stat:nth-child(4){animation-delay:.24s}
.stat .num{font-size:32px;font-weight:850;letter-spacing:-.02em;
  background:linear-gradient(92deg,#fff,var(--accent));-webkit-background-clip:text;background-clip:text;color:transparent}
.stat .lbl{color:var(--muted);font-size:13px;margin-top:2px}
h2{font-size:13px;text-transform:uppercase;letter-spacing:.18em;color:var(--muted);margin:34px 0 14px;
  display:flex;align-items:center;gap:12px}
h2::after{content:"";flex:1;height:1px;background:linear-gradient(90deg,var(--line),transparent)}
.scenarios{display:flex;flex-wrap:wrap;gap:9px}
.scenarios button{position:relative;background:var(--panel);color:var(--text);border:1px solid var(--line);
  border-radius:999px;padding:9px 16px;font-size:14px;cursor:pointer;backdrop-filter:blur(10px);
  transition:transform .25s var(--ease),border-color .25s,background .25s,color .25s,box-shadow .25s}
.scenarios button:hover{transform:translateY(-2px);border-color:var(--accent);
  box-shadow:0 8px 24px rgba(94,168,255,.22)}
.scenarios button:active{transform:translateY(0) scale(.97)}
.scenarios button.active{background:linear-gradient(92deg,var(--accent),var(--accent2));
  border-color:transparent;color:#fff;font-weight:700;box-shadow:0 10px 28px rgba(120,110,255,.4)}
.blurb{color:var(--muted);margin:16px 2px 0;max-width:780px;min-height:26px;transition:opacity .3s}
.grid{display:grid;grid-template-columns:1.45fr 1fr;gap:16px;margin-top:16px;align-items:start}
@media(max-width:860px){.grid{grid-template-columns:1fr}}
.card{background:var(--panel);border:1px solid var(--line);border-radius:var(--radius);
  padding:20px;backdrop-filter:blur(16px);box-shadow:0 24px 60px rgba(0,0,0,.35);
  animation:rise .8s var(--ease) both}
.card.decision-card{animation-delay:.12s}
.card h3{margin:0 0 16px;font-size:13px;color:var(--muted);text-transform:uppercase;letter-spacing:.16em;
  display:flex;justify-content:space-between;align-items:center;gap:10px}
.replay{background:transparent;border:1px solid var(--line);color:var(--muted);border-radius:999px;
  padding:4px 12px;font-size:12px;cursor:pointer;text-transform:none;letter-spacing:0;
  transition:all .25s var(--ease)}
.replay:hover{color:var(--text);border-color:var(--accent);transform:translateY(-1px)}

/* --- delegation graph --- */
.graph{position:relative;padding-left:34px}
.graph::before{content:"";position:absolute;left:13px;top:14px;bottom:14px;width:2px;border-radius:2px;
  background:linear-gradient(180deg,var(--accent),var(--accent2),var(--cyan));opacity:.35}
.packet{position:absolute;left:6px;top:0;width:16px;height:16px;border-radius:50%;z-index:3;
  background:radial-gradient(circle at 35% 35%,#fff,var(--cyan) 55%,#0d9488);
  box-shadow:0 0 18px 4px rgba(46,230,200,.65),0 0 44px 10px rgba(46,230,200,.25);
  opacity:0;transition:top .85s var(--ease),opacity .3s;pointer-events:none}
.packet::after{content:"";position:absolute;inset:-9px;border-radius:50%;
  border:1.5px solid rgba(46,230,200,.55);animation:ping2 1.1s ease-out infinite}
@keyframes ping2{from{transform:scale(.55);opacity:1}to{transform:scale(1.25);opacity:0}}
.hop{position:relative;background:var(--panel2);border:1px solid var(--line);border-radius:14px;
  padding:14px 16px;margin-bottom:14px;opacity:.35;transform:translateX(14px) scale(.985);
  transition:opacity .55s var(--ease),transform .55s var(--ease),border-color .4s,box-shadow .4s}
.hop.lit{opacity:1;transform:none;border-color:rgba(94,168,255,.55);
  box-shadow:0 14px 34px rgba(37,99,235,.22)}
.hop::before{content:"";position:absolute;left:-28px;top:22px;width:12px;height:12px;border-radius:50%;
  background:#0b1526;border:2.5px solid var(--muted);transition:all .4s;z-index:2}
.hop.lit::before{background:var(--cyan);border-color:var(--cyan);box-shadow:0 0 14px rgba(46,230,200,.8)}
.hop .who{font-weight:700;font-size:16px;display:flex;flex-wrap:wrap;gap:7px;align-items:center}
.hop .who .arrow{color:var(--accent)}
.hop .actor{font-family:ui-monospace,Menlo,Consolas,monospace;font-size:14.5px}
.hop .meta{color:var(--muted);font-size:13px;margin-top:3px}
.scopebar{height:7px;border-radius:99px;background:rgba(255,255,255,.07);margin:12px 0 4px;overflow:hidden}
.scopebar i{display:block;height:100%;border-radius:99px;width:0;
  background:linear-gradient(90deg,var(--accent),var(--accent2),var(--cyan));
  transition:width 1s var(--ease) .15s;box-shadow:0 0 12px rgba(94,168,255,.55)}
.hop.lit .scopebar i{width:var(--w)}
.chips{margin-top:9px;display:flex;flex-wrap:wrap;gap:6px}
.chip{background:var(--chip);border:1px solid var(--line);border-radius:7px;padding:2.5px 9px;
  font-size:13px;font-family:ui-monospace,Menlo,Consolas,monospace;
  transform:scale(.6);opacity:0;transition:all .45s var(--ease)}
.hop.lit .chip{transform:scale(1);opacity:1}
.chip.dropped{color:#ff9aa5;border-color:rgba(255,92,108,.4);position:relative}
.chip.dropped::after{content:"";position:absolute;left:5px;right:5px;top:50%;height:1.6px;
  background:var(--deny);transform:scaleX(0);transform-origin:left;transition:transform .5s var(--ease) .45s}
.hop.lit .chip.dropped{opacity:.75}
.hop.lit .chip.dropped::after{transform:scaleX(1)}
.chip.gained{color:#ffd28a;border-color:rgba(255,190,80,.55);box-shadow:0 0 12px rgba(255,190,80,.25)}
.request{margin-top:6px;border:1px dashed rgba(94,168,255,.35);border-radius:12px;padding:13px 15px;
  font-family:ui-monospace,Menlo,Consolas,monospace;font-size:14px;color:var(--muted);
  background:rgba(94,168,255,.05);opacity:0;transform:translateY(10px);transition:all .55s var(--ease)}
.request.show{opacity:1;transform:none}
.request b{color:var(--text)}
.request .call{color:var(--cyan);font-weight:700}

/* --- decision hero --- */
.verdict{position:relative;overflow:hidden;border-radius:14px;padding:26px 16px 20px;text-align:center;
  margin-bottom:16px;border:1px solid var(--line);background:rgba(255,255,255,.03)}
.verdict .shield{width:54px;height:54px;margin:0 auto 8px;display:block}
.verdict .shield path{fill:none;stroke:var(--muted);stroke-width:2.4;stroke-linejoin:round;
  stroke-dasharray:220;stroke-dashoffset:220;transition:stroke .4s}
.verdict.revealed .shield path{animation:draw .9s var(--ease) forwards}
@keyframes draw{to{stroke-dashoffset:0}}
.verdict .big{font-size:44px;font-weight:900;letter-spacing:.06em;line-height:1;opacity:.25}
.verdict .reason{font-family:ui-monospace,Menlo,Consolas,monospace;font-size:14px;margin-top:8px;
  color:var(--muted);word-break:break-all;opacity:0;transition:opacity .5s .25s}
.verdict.revealed .reason{opacity:1;color:var(--text)}
.verdict.allow{border-color:var(--allow);background:var(--allow-bg)}
.verdict.deny{border-color:var(--deny);background:var(--deny-bg)}
.verdict.revealed{animation:verdictPop .7s var(--ease) both}
.verdict.allow.revealed{box-shadow:0 0 0 1px var(--allow),0 18px 50px rgba(47,191,113,.30),
  inset 0 0 60px rgba(47,191,113,.12)}
.verdict.deny.revealed{box-shadow:0 0 0 1px var(--deny),0 18px 50px rgba(255,92,108,.30),
  inset 0 0 60px rgba(255,92,108,.12);animation:verdictPop .7s var(--ease) both,alertPulse 1.6s ease-in-out .7s 3}
@keyframes verdictPop{0%{transform:scale(.92);opacity:.4}55%{transform:scale(1.035)}100%{transform:scale(1);opacity:1}}
@keyframes alertPulse{50%{box-shadow:0 0 0 5px rgba(255,92,108,.18),0 18px 50px rgba(255,92,108,.4)}}
.verdict.allow .big{color:var(--allow);text-shadow:0 0 34px rgba(47,191,113,.55)}
.verdict.deny .big{color:var(--deny);text-shadow:0 0 34px rgba(255,92,108,.55)}
.verdict.revealed .big{opacity:1;animation:bigIn .65s var(--ease) both}
@keyframes bigIn{from{transform:translateY(12px) scale(.85);letter-spacing:.3em}to{transform:none}}
.verdict.allow .shield path{stroke:var(--allow)}
.verdict.deny .shield path{stroke:var(--deny)}
.particle{position:absolute;width:7px;height:7px;border-radius:2px;pointer-events:none;z-index:4;
  animation:burst 1.15s var(--ease) forwards}
@keyframes burst{to{transform:translate(var(--tx),var(--ty)) rotate(var(--rot));opacity:0}}
dl{margin:0;display:grid;grid-template-columns:auto 1fr;gap:7px 14px;font-size:14px}
dt{color:var(--muted)}dd{margin:0;font-family:ui-monospace,Menlo,Consolas,monospace;word-break:break-word}

/* --- pipeline timeline --- */
.progress{height:8px;border-radius:99px;background:rgba(255,255,255,.07);overflow:hidden;margin:18px 0 6px}
.progress i{display:block;height:100%;width:0;border-radius:99px;
  background:linear-gradient(90deg,var(--accent),var(--cyan));transition:width .5s var(--ease);
  box-shadow:0 0 14px rgba(46,230,200,.5)}
.progress i.bad{background:linear-gradient(90deg,var(--accent),var(--deny));box-shadow:0 0 14px rgba(255,92,108,.5)}
.checks{list-style:none;margin:8px 0 0;padding:0;font-size:14.5px;position:relative}
.checks::before{content:"";position:absolute;left:10px;top:12px;bottom:12px;width:2px;
  background:linear-gradient(180deg,var(--line),transparent)}
.checks li{padding:7px 0 7px 38px;position:relative;color:var(--muted);opacity:.45;
  transform:translateX(8px);transition:all .45s var(--ease)}
.checks li .node{position:absolute;left:2px;top:7px;width:18px;height:18px;border-radius:50%;
  border:2px solid var(--line);background:#0b1526;display:grid;place-items:center;
  font-size:11px;font-weight:800;color:transparent;transition:all .35s}
.checks li.active{opacity:1;transform:none;color:var(--text)}
.checks li.active .node{border-color:var(--accent);border-top-color:transparent;animation:spin .7s linear infinite}
@keyframes spin{to{transform:rotate(360deg)}}
.checks li.pass{opacity:1;transform:none;color:var(--text)}
.checks li.pass .node{background:var(--allow);border-color:var(--allow);color:#04150b;
  box-shadow:0 0 12px rgba(47,191,113,.6);animation:nodePop .45s var(--ease)}
.checks li.fail{opacity:1;transform:none;color:var(--deny);font-weight:700}
.checks li.fail .node{background:var(--deny);border-color:var(--deny);color:#1a0508;
  box-shadow:0 0 16px rgba(255,92,108,.75)}
.checks li.fail .lbl{display:inline-block;animation:shake .55s var(--ease)}
@keyframes nodePop{0%{transform:scale(.4)}60%{transform:scale(1.35)}100%{transform:scale(1)}}
@keyframes shake{0%,100%{transform:translateX(0)}20%{transform:translateX(-5px)}40%{transform:translateX(5px)}
  60%{transform:translateX(-3px)}80%{transform:translateX(3px)}}
.checks li.skipped{opacity:.32}
footer{color:var(--muted);font-size:13.5px;margin-top:36px;max-width:800px}
footer code{color:var(--cyan)}
.error{color:var(--deny)}
@media (prefers-reduced-motion: reduce){
  *,*::before,*::after{animation-duration:.001s!important;animation-iteration-count:1!important;
    transition-duration:.001s!important}
  html{scroll-behavior:auto}
}
</style>
</head>
<body>
<div class="backdrop"><div class="orb a"></div><div class="orb b"></div><div class="orb c"></div></div>
<div class="wrap">
  <header>
    <span class="eyebrow"><span class="dot"></span>Live verification &middot; fail-closed</span>
    <h1>Agent Authorization<br><span class="grad">Verification Gateway</span></h1>
    <p>Identity tells you <em>who</em> the agent is. This gateway sits in front of
       MCP servers and APIs and proves the <em>delegation chain held</em> at the
       moment of the tool call &mdash; scope can only narrow, revocation cascades,
       and a token rebound to another audience is rejected.</p>
    <div class="stats">
      <div class="stat"><div class="num" data-count="9">0</div><div class="lbl">verification checks, in order</div></div>
      <div class="stat"><div class="num" data-count="8">0</div><div class="lbl">live attack scenarios</div></div>
      <div class="stat"><div class="num" data-count="23">0</div><div class="lbl">conformance tests passing</div></div>
      <div class="stat"><div class="num" data-count="0">0</div><div class="lbl">hardcoded decisions</div></div>
    </div>
  </header>

  <h2>Pick a scenario</h2>
  <div class="scenarios" id="scenarios"></div>
  <p class="blurb" id="blurb"></p>

  <div class="grid">
    <section class="card">
      <h3>Delegation chain &mdash; token journey
        <button class="replay" id="replay" type="button">&#8635; Replay</button></h3>
      <div class="graph" id="graph">
        <div class="packet" id="packet"></div>
        <div id="chain"></div>
      </div>
      <div class="request" id="request"></div>
    </section>

    <section class="card decision-card">
      <h3>Gateway decision</h3>
      <div id="decision"><p class="blurb">Loading&hellip;</p></div>
      <div class="progress"><i id="progressBar"></i></div>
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
const CHECKS = [
  ["Signature",            ["invalid_signature"]],
  ["Audience binding (token-rebind check)", ["audience_mismatch_token_rebind"]],
  ["Chain structure & depth", ["missing_delegation_chain","delegation_depth_exceeded","chain_link_broken"]],
  ["Expiry, per hop",      ["token_expired","hop_expired"]],
  ["Revocation (leaf token + per hop)",  ["token_revoked","hop_revoked"]],
  ["Scope attenuation (only narrows)", ["scope_escalation"]],
  ["Required scope",       ["insufficient_scope"]],
  ["Tool allowlist & argument caps", ["tool_not_allowed","argument_cap_exceeded","argument_invalid"]],
  ["Proof-of-possession",  ["proof_binding_missing","proof_key_unknown","proof_missing","proof_replay","proof_key_mismatch"]],
];
const $ = id => document.getElementById(id);
const esc = s => String(s).replace(/[&<>"']/g,
  c => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
const REDUCED = matchMedia("(prefers-reduced-motion: reduce)").matches;
const sleep = ms => new Promise(r => setTimeout(r, REDUCED ? 0 : ms));
let runToken = 0, currentId = "legit", lastData = null;

/* animated stat counters */
document.querySelectorAll(".stat .num").forEach(el => {
  const target = +el.dataset.count, t0 = performance.now(), dur = REDUCED ? 0 : 1300;
  (function tick(t){
    const p = dur ? Math.min(1,(t-t0)/dur) : 1;
    el.textContent = Math.round(target * (1-Math.pow(1-p,3)));
    if (p < 1) requestAnimationFrame(tick);
  })(t0);
});

async function loadScenarios() {
  const list = await (await fetch("/api/scenarios")).json();
  $("scenarios").innerHTML = list.map(s =>
    `<button data-id="${esc(s.id)}">${esc(s.title)}</button>`).join("");
  document.querySelectorAll("#scenarios button").forEach(b =>
    b.addEventListener("click", () => run(b.dataset.id)));
  $("replay").addEventListener("click", () => { if (lastData) animate(lastData); });
  run("legit");
}

async function run(id) {
  currentId = id;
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
  lastData = data;
  animate(data);
}

function buildStatic(d) {
  $("blurb").textContent = d.blurb;
  const maxScope = Math.max(...d.chain.map(h => h.scope.length), 1);
  let previous = null;
  $("chain").innerHTML = d.chain.map((hop, i) => {
    const dropped = previous ? previous.filter(s => !hop.scope.includes(s)) : [];
    const gained  = previous ? hop.scope.filter(s => !previous.includes(s)) : [];
    previous = hop.scope;
    const chips = hop.scope.map((s,j) =>
        `<span class="chip${gained.includes(s) ? " gained" : ""}" style="transition-delay:${j*90}ms">${esc(s)}</span>`).join("")
      + dropped.map((s,j) =>
        `<span class="chip dropped" style="transition-delay:${(hop.scope.length+j)*90}ms">${esc(s)}</span>`).join("");
    const ttl = hop.ttl_seconds < 0 ? "already expired"
      : "expires in " + Math.round(hop.ttl_seconds / 60) + " min";
    const pct = Math.round(hop.scope.length / maxScope * 100);
    return `<div class="hop" data-hop="${i}">
         <div class="who"><span class="actor">${esc(hop.actor)}</span>
           <span class="arrow">&rarr;</span><span class="actor">${esc(hop.delegate)}</span></div>
         <div class="meta">Hop ${i + 1} &middot; scope ${hop.scope.length} &middot; ${ttl}</div>
         <div class="scopebar"><i style="--w:${pct}%"></i></div>
         <div class="chips">${chips}</div>
       </div>`;
  }).join("");
  const r = d.request;
  $("request").className = "request";
  $("request").innerHTML =
    `<span class="call">${esc(r.tool)}</span>(amount=${esc(r.arguments.amount)})` +
    `<br>Audience: <b>${esc(r.audience)}</b>` +
    `<br>Required scope: <b>${esc(r.required_scope.join(", "))}</b>`;
  const v = d.decision;
  const first = d.first_call
    ? `<dt>First call</dt><dd>${d.first_call.allowed ? "ALLOW" : "DENY"} (${esc(d.first_call.reason)})</dd>` : "";
  $("decision").innerHTML =
    `<div class="verdict ${v.allowed ? "allow" : "deny"}" id="verdict">
       <svg class="shield" viewBox="0 0 64 64" aria-hidden="true">
         <path d="M32 5 L54 13 V30 C54 45 44 54 32 59 C20 54 10 45 10 30 V13 Z"/>
         <path d="${v.allowed ? "M22 32 L29 39 L43 24" : "M24 24 L40 40 M40 24 L24 40"}"/>
       </svg>
       <div class="big">${v.allowed ? "ALLOW" : "DENY"}</div>
       <div class="reason">reason = ${esc(v.reason)}</div>
     </div>
     <dl>${first}
       <dt>Chain depth</dt><dd>${esc(v.chain_depth)}</dd>
       <dt>Actors</dt><dd>${esc(v.actors.join(" -> ") || "-")}</dd>
       <dt>Effective scope</dt><dd>${esc(v.effective_scope.join(", ") || "-")}</dd>
     </dl>`;
  $("checks").innerHTML = CHECKS.map(([label]) =>
    `<li><span class="node"></span><span class="lbl">${esc(label)}</span></li>`).join("");
  const bar = $("progressBar");
  bar.style.width = "0"; bar.className = "";
}

function burst(allowed) {
  if (REDUCED) return;
  const box = $("verdict"); if (!box) return;
  const colors = allowed ? ["#2fbf71","#2ee6c8","#5ea8ff","#ffffff"]
                         : ["#ff5c6c","#ff9aa5","#ffb35c"];
  for (let i = 0; i < (allowed ? 42 : 20); i++) {
    const p = document.createElement("span");
    p.className = "particle";
    const ang = Math.random() * Math.PI * 2, dist = 70 + Math.random() * 150;
    p.style.left = "50%"; p.style.top = "42%";
    p.style.background = colors[i % colors.length];
    p.style.setProperty("--tx", Math.cos(ang) * dist + "px");
    p.style.setProperty("--ty", (Math.sin(ang) * dist - 40) + "px");
    p.style.setProperty("--rot", (Math.random() * 540 - 270) + "deg");
    if (Math.random() < .5) p.style.borderRadius = "50%";
    box.appendChild(p);
    setTimeout(() => p.remove(), 1250);
  }
}

async function animate(d) {
  const my = ++runToken;
  buildStatic(d);
  const v = d.decision;
  const failAt = v.allowed ? -1 : CHECKS.findIndex(([, reasons]) =>
    reasons.some(r => v.reason === r || v.reason.startsWith(r + ":")));
  const hops = [...document.querySelectorAll(".hop")];
  const packet = $("packet"), graph = $("graph");

  /* token journey: packet travels hop to hop, each hop lights up */
  packet.style.opacity = "0";
  await sleep(120); if (my !== runToken) return;
  for (const hop of hops) {
    const y = hop.offsetTop + 16;
    packet.style.opacity = "1";
    packet.style.top = y + "px";
    await sleep(REDUCED ? 0 : 620); if (my !== runToken) return;
    hop.classList.add("lit");
    await sleep(REDUCED ? 0 : 420); if (my !== runToken) return;
  }
  packet.style.top = (graph.offsetHeight - 8) + "px";
  await sleep(REDUCED ? 0 : 480); if (my !== runToken) return;
  packet.style.opacity = "0";
  $("request").classList.add("show");
  await sleep(REDUCED ? 0 : 380); if (my !== runToken) return;

  /* pipeline: checks run one by one, progress fills, failure shakes */
  const items = [...document.querySelectorAll("#checks li")];
  const bar = $("progressBar");
  const last = v.allowed ? items.length - 1 : failAt;
  for (let i = 0; i <= last; i++) {
    items[i].classList.add("active");
    bar.style.width = Math.round((i + 0.5) / items.length * 100) + "%";
    await sleep(REDUCED ? 0 : 300); if (my !== runToken) return;
    items[i].classList.remove("active");
    if (!v.allowed && i === failAt) {
      items[i].classList.add("fail");
      items[i].querySelector(".node").textContent = "✕";
      bar.classList.add("bad");
      bar.style.width = Math.round((i + 1) / items.length * 100) + "%";
      items.forEach((li, j) => { if (j > i) li.classList.add("skipped"); });
    } else {
      items[i].classList.add("pass");
      items[i].querySelector(".node").textContent = "✓";
      bar.style.width = Math.round((i + 1) / items.length * 100) + "%";
    }
    await sleep(REDUCED ? 0 : 130); if (my !== runToken) return;
  }

  /* verdict reveal */
  await sleep(REDUCED ? 0 : 220); if (my !== runToken) return;
  $("verdict").classList.add("revealed");
  burst(v.allowed);
}

loadScenarios();
</script>
</body>
</html>
"""
