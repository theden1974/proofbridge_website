// The sandbox (his 2026-11-29 14:11: "I need to be able to test it in my own sandbox without payment restrictions.
// interactiondesign.nl/mcpsandbox with login"; 14:15: email code, the same lens version as the public door).
//   GET  /mcpsandbox           the page: one button, the three steps.
//   POST /mcpsandbox/address   gives the logged-in person their sandbox address (one per person, the same one each visit).
// Who gets in is decided by Cloudflare Access in front of this path (email code, the list he keeps, up to 50 people).
// This worker does not trust a header alone: it answers only on interactiondesign.nl and only with Access's signed token,
// checked against Access's public keys (ACCESS_TEAM_DOMAIN, ACCESS_AUD, both set by him in the dashboard).
// A sandbox address is an ordinary door address with the sandbox mark in the ledger: never counted, never an invoice.
// It is given only here. If one leaks, he switches it off in the ledger; that person's next visit gives a new one.
// The DTAP lanes (his 2026-12-03 14:35; lanes.js): the same page and the same login also serve /sandbox (lane T, the candidate
// under test) and /sandbox_acceptation (lane A, the accepted candidate). Each lane's page hands out that lane's own address;
// a lane address gets only that lane's candidate. /mcpsandbox stays as it is: production's newest, uncounted.
import { LANES, laneHeld } from './lanes.js';

const HOST = 'interactiondesign.nl';
const DOOR = 'https://proofbridge-send.dennis-f79.workers.dev/mcp/k/';
const H = { 'cache-control': 'no-store', 'x-robots-tag': 'noindex, nofollow', 'referrer-policy': 'no-referrer' };
const json = (status, obj) => new Response(JSON.stringify(obj), { status, headers: { ...H, 'content-type': 'application/json; charset=utf-8' } });

let certs = null, certsAt = 0;
const b64url = (s) => Uint8Array.from(atob(s.replace(/-/g, '+').replace(/_/g, '/') + '==='.slice((s.length + 3) % 4)), c => c.charCodeAt(0));
const part = (s) => JSON.parse(new TextDecoder().decode(b64url(s)));

// the email of the person Access let in, or null
async function who(request, env) {
  if (new URL(request.url).hostname !== HOST) return null;
  const team = (env.ACCESS_TEAM_DOMAIN || '').replace(/^https?:\/\//, '').replace(/\/+$/, ''), aud = env.ACCESS_AUD || '';
  const jwt = request.headers.get('cf-access-jwt-assertion') || '';
  if (!team || !aud || jwt.split('.').length !== 3) return null;
  try {
    const [h, p, s] = jwt.split('.'), head = part(h), body = part(p);
    if (head.alg !== 'RS256') return null;
    if (!certs || Date.now() - certsAt > 3_600_000) { certs = (await (await fetch('https://' + team + '/cdn-cgi/access/certs')).json()).keys || []; certsAt = Date.now(); }
    const jwk = certs.find(k => k.kid === head.kid); if (!jwk) { certs = null; return null; }
    const key = await crypto.subtle.importKey('jwk', jwk, { name: 'RSASSA-PKCS1-v1_5', hash: 'SHA-256' }, false, ['verify']);
    const ok = await crypto.subtle.verify('RSASSA-PKCS1-v1_5', key, b64url(s), new TextEncoder().encode(h + '.' + p));
    const auds = Array.isArray(body.aud) ? body.aud : [body.aud];
    if (!ok || !auds.includes(aud) || body.iss !== 'https://' + team || !(body.exp * 1000 > Date.now()) || !body.email) return null;
    return String(body.email).toLowerCase();
  } catch { return null; }
}

export async function sandboxDoor(request, env, parts, lane = '') {
  const L = LANES[lane] || null, base = '/' + (L ? L.path : 'mcpsandbox');
  const email = await who(request, env);
  if (!email) return new Response('Not found', { status: 404, headers: { ...H, 'content-type': 'text/plain; charset=utf-8' } });
  const sub = parts[0] || '';
  if (sub === 'address') {
    if (request.method !== 'POST') return json(405, { ok: false, error: 'method' });
    if (request.headers.get('origin') !== 'https://' + HOST) return json(403, { ok: false, error: 'origin' });
    if (!env.LEDGER) return json(503, { ok: false, error: 'not_available' });
    try { const r = await env.LEDGER.getByName('ledger').mintSandbox(email, L ? L.lane : ''); return json(200, { ok: true, address: DOOR + r.key, reused: !!r.reused, lane: L ? L.label : null }); }
    catch { return json(503, { ok: false, error: 'not_available' }); }
  }
  if (sub) return json(404, { ok: false, error: 'path' });
  if (request.method !== 'GET') return json(405, { ok: false, error: 'method' });
  let page = PAGE.replace('{{who}}', email.replace(/[<>&"]/g, '')).replaceAll('{{base}}', base);
  if (L) {
    const h = await laneHeld(env, L.lane);
    page = page.replace('<title>UX lens sandbox</title>', '<title>' + L.title + '</title>').replace('<h1>UX lens sandbox</h1>', '<h1>' + L.title + '</h1>')
      .replace('No count, no payment. Always the newest version of the lens.', 'No count, no payment. Lane ' + L.label + ': ' + L.what + '. ' + (h ? 'Now: fingerprint ' + h.fingerprint + (h.placed ? ', placed ' + h.placed : '') + '.' : 'Now: no candidate on this lane.') + ' Never a production version.')
      .replace('The lens names the reading "sandbox".', 'The reading ends with a source line that names lane ' + L.label + ' and the fingerprint.');
  }
  return new Response(page, { headers: { ...H, 'content-type': 'text/html; charset=utf-8' } });
}

const PAGE = `<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<meta name="robots" content="noindex, nofollow">
<title>UX lens sandbox</title>
<style>
:root{--s0:1.0625rem;--bg:#0f0f0f;--fg:#f0ece4;--muted:#9a958c;--line:#2a2826}
*{box-sizing:border-box}html{background:var(--bg);color:var(--fg);font-family:system-ui,-apple-system,sans-serif;font-size:var(--s0);line-height:1.55}
body{max-width:40rem;margin:0 auto;padding:12vh 1.5rem 6rem}
h1{font-size:calc(var(--s0)*1.618);font-weight:600;margin:0 0 .4rem}
.who{color:var(--muted);font-size:calc(var(--s0)/1.272);margin:0 0 2.6rem}
ol{list-style:none;padding:0;margin:0;counter-reset:s}
li{counter-increment:s;padding:1.4rem 0;border-top:1px solid var(--line)}
li::before{content:counter(s);color:var(--muted);font-size:calc(var(--s0)/1.272);display:block;margin-bottom:.4rem}
h2{font-size:var(--s0);font-weight:600;margin:0 0 .7rem}
button{font:inherit;color:var(--bg);background:var(--fg);border:0;border-radius:.4rem;padding:.6rem 1.1rem;cursor:pointer}
button.t{background:none;color:var(--muted);border:1px solid var(--line);padding:.35rem .8rem;margin:0 .3rem .6rem 0}
button.t[aria-selected=true]{color:var(--fg);border-color:var(--fg)}
code{display:block;word-break:break-all;background:#1a1918;padding:.7rem .8rem;border-radius:.4rem;margin:.8rem 0 .4rem;font-size:calc(var(--s0)/1.272)}
.m{color:var(--muted);font-size:calc(var(--s0)/1.272);margin:.5rem 0 0}
[hidden]{display:none}
</style>
</head>
<body>
<h1>UX lens sandbox</h1>
<p class="who">Logged in as {{who}}. No count, no payment. Always the newest version of the lens.</p>
<ol>
<li><h2>Get your sandbox address</h2>
<button id="get">Get my sandbox address</button>
<div id="out" hidden><code id="addr"></code><button class="t" id="copy">Copy</button></div>
<p class="m" id="note">The same address each visit. Keep it to yourself: it is yours.</p></li>
<li><h2>Add it to your AI chat</h2>
<div role="tablist"><button class="t" role="tab" aria-selected="true" data-t="grok">Grok</button><button class="t" role="tab" aria-selected="false" data-t="gpt">ChatGPT</button><button class="t" role="tab" aria-selected="false" data-t="claude">Claude</button></div>
<p data-p="grok">grok.com/connectors → New Connector → Custom → paste the address.</p>
<p data-p="gpt" hidden>Apps → Add → Add custom MCP server → paste the address → Authentication: No authentication → Create.</p>
<p data-p="claude" hidden>Customize → Connectors → Add custom connector → paste the address.</p></li>
<li><h2>In your chat, say: use the UX lens</h2>
<p class="m">Nothing from your chat is sent to this door. The lens names the reading "sandbox".</p></li>
</ol>
<script>
const $=s=>document.querySelector(s);
$('#get').onclick=async()=>{$('#get').disabled=true;try{const r=await fetch('{{base}}/address',{method:'POST',headers:{'content-type':'application/json'},body:'{}'});const d=await r.json();if(!d.ok)throw 0;$('#addr').textContent=d.address;$('#out').hidden=false;$('#get').hidden=true}catch(e){$('#note').textContent='The door did not answer. Reload the page and try again.';$('#get').disabled=false}};
$('#copy').onclick=()=>{navigator.clipboard.writeText($('#addr').textContent).then(()=>{$('#copy').textContent='Copied'})};
document.querySelectorAll('[role=tab]').forEach(b=>b.onclick=()=>{document.querySelectorAll('[role=tab]').forEach(x=>x.setAttribute('aria-selected',x===b));document.querySelectorAll('[data-p]').forEach(p=>p.hidden=p.dataset.p!==b.dataset.t)});
</script>
</body>
</html>`;
