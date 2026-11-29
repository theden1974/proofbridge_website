// The agent door (his 2026-11-29 18:53-18:56, "proceed with the above as is"): an agent on its own pays first, per load,
// in the standard agent wallets speak (L402): EUR 0.30 per load, paid in sats at the day's rate, no free load.
//   GET /lens                              402 Payment Required, WWW-Authenticate: L402 macaroon="<token>", invoice="<bolt11>"
//   GET /lens  Authorization: L402 <token>:<preimage>   the lens text (JSON), once per payment; always the newest version
//   GET /lens/version                      free: the newest version, its fingerprint, date, change note, proof hash, and the price
// The preimage proves the payment (sha256(preimage) = the invoice's payment hash); the door needs no look-up for it.
// The token is signed with a key made once inside the ledger, never shown. Same lens, same fingerprint as the person door.
import { served, sha256, sourceLine, versionView } from './mcp.js';
import { makeInvoice } from './pay.js';
import { satsFor } from './rate.js';

const PITCH = 'Intelligence and reasoning are the platform. All the skills in the world can\'t make the AI aware of the real world. Put it through the UX lens before you build on it. If not guided, you are creating AI slob.';
const H = { 'content-type': 'application/json; charset=utf-8', 'cache-control': 'no-store', 'access-control-allow-origin': '*', 'access-control-expose-headers': 'www-authenticate' };
const json = (status, obj, extra = {}) => new Response(JSON.stringify(obj, null, 1), { status, headers: { ...H, ...extra } });
const b64u = (bytes) => btoa(String.fromCharCode(...bytes)).replace(/\+/g, '-').replace(/\//g, '_').replace(/=+$/, '');
const unb64u = (s) => Uint8Array.from(atob(s.replace(/-/g, '+').replace(/_/g, '/') + '==='.slice((s.length + 3) % 4)), c => c.charCodeAt(0));
const hexBytes = (h) => Uint8Array.from(h.match(/../g).map(x => parseInt(x, 16)));
const toHex = (buf) => [...new Uint8Array(buf)].map(b => b.toString(16).padStart(2, '0')).join('');

async function hmac(keyHex, data) {
  const k = await crypto.subtle.importKey('raw', hexBytes(keyHex), { name: 'HMAC', hash: 'SHA-256' }, false, ['sign']);
  return new Uint8Array(await crypto.subtle.sign('HMAC', k, new TextEncoder().encode(data)));
}
async function mint(keyHex, ph) {
  const body = b64u(new TextEncoder().encode(JSON.stringify({ v: 1, ph, exp: Date.now() + 86_400_000, what: 'proofbridge UX lens, one load' })));
  return body + '.' + b64u(await hmac(keyHex, body));
}
async function check(keyHex, token, preimage) {
  const [body, sig] = String(token).split('.');
  if (!body || !sig) return { bad: 'token' };
  const want = b64u(await hmac(keyHex, body));
  if (want.length !== sig.length || want !== sig) return { bad: 'token' };
  let p; try { p = JSON.parse(new TextDecoder().decode(unb64u(body))); } catch { return { bad: 'token' }; }
  if (!(p.exp > Date.now())) return { bad: 'expired' };
  if (toHex(await crypto.subtle.digest('SHA-256', hexBytes(preimage))) !== p.ph) return { bad: 'preimage' };
  return { ph: p.ph };
}

export async function agentDoor(request, env, sub) {
  if (sub === 'version') {
    if (request.method === 'OPTIONS') return new Response(null, { status: 204, headers: { ...H, 'access-control-allow-methods': 'GET, OPTIONS' } });
    const v = await versionView(env);
    return json(200, { ok: true, newest: v.newest, held: v.held, price_eur: Number(env.AGENT_PRICE_EUR || 0), pay: 'GET /lens (L402). A paid load is always the newest version; compare its fingerprint with the one you hold and buy only when it changed.' });
  }
  if (sub) return json(404, { ok: false, error: 'path' });
  if (request.method === 'OPTIONS') return new Response(null, { status: 204, headers: { ...H, 'access-control-allow-methods': 'GET, OPTIONS', 'access-control-allow-headers': 'authorization' } });
  if (request.method !== 'GET') return json(405, { ok: false, error: 'method' });
  const EUR = Number(env.AGENT_PRICE_EUR || 0);
  if (env.LENS_FRAME_OPEN !== '1' || !EUR) return json(503, { ok: false, error: 'closed', detail: 'The agent door is closed; no invoice is made.' });
  if (!env.LEDGER) return json(503, { ok: false, error: 'not_available' });
  const L = env.LEDGER.getByName('ledger');
  const key = await L.l402Key();

  const a = (request.headers.get('authorization') || '').match(/^(?:L402|LSAT)\s+([A-Za-z0-9_\-]+\.[A-Za-z0-9_\-]+):([0-9a-fA-F]{64})$/);
  if (a) {
    const c = await check(key, a[1], a[2].toLowerCase());
    if (c.bad) return json(401, { ok: false, error: c.bad, detail: 'Ask again without Authorization for a new invoice.' });
    const r = await L.redeemAgent(c.ph);
    if (!r.ok) return json(401, { ok: false, error: r.error, detail: r.error === 'used' ? 'This payment was used for a load already. One payment, one load.' : 'This invoice was not issued by this door.' });
    const cd = await served(env, 'newest');
    return json(200, { ok: true, version: cd.version, fingerprint: cd.fingerprint, committed: cd.committed, version_note: cd.note, proof_sha256: cd.proof_sha256, source_line: sourceLine(cd),
      use: 'Read the material through this text and give the reading in the form it specifies; end it with the source_line as given.',
      verify: 'sha256 of text = fingerprint; the fingerprints of all versions are listed at https://proofbridge.nl/agents/',
      responsibility: 'Interpret at your own risk: interpretation is the responsibility of the one creating the network or app.',
      text: cd.text });
  }

  if (env.AGENT_LIMIT) {
    const { success } = await env.AGENT_LIMIT.limit({ key: 'lens:' + (request.headers.get('cf-connecting-ip') || 'unknown') });
    if (!success) return json(429, { ok: false, error: 'rate', detail: 'Two invoices a minute per caller.' }, { 'retry-after': '60' });
  }
  if (!env.NWC_INVOICE_URL) return json(503, { ok: false, error: 'payment_rail', detail: 'The payment rail is not configured; no invoice is made.' });
  let sats, inv;
  try { sats = await satsFor(EUR); inv = await makeInvoice(env, sats, 'proofbridge UX lens, one load ' + (await sha256('l402:' + Date.now())).slice(0, 10)); }
  catch { return json(503, { ok: false, error: 'payment_rail', detail: 'The rate or the payment rail did not answer. Try again in a minute.' }, { 'retry-after': '60' }); }
  await L.invoice('l402', inv.payment_hash, sats, inv.invoice, inv.expires_at || 0);
  const token = await mint(key, inv.payment_hash);
  return json(402, { ok: false, status: 'payment_required', price_eur: EUR, price_sats: sats, what: 'One load of the UX lens of Dennis Jansen: patterns from field work with their tests and the text they came from, and the form of a reading. Same text and fingerprint as the person door.',
    version: (await versionView(env)).newest, pitch: PITCH, how: 'Pay the invoice, then GET this URL again with Authorization: L402 <macaroon>:<preimage>. One payment, one load.', invoice: inv.invoice, macaroon: token },
    { 'www-authenticate': 'L402 macaroon="' + token + '", invoice="' + inv.invoice + '"' });
}
