// /mcp: the UX lens as a text any AI can load. Streamable HTTP, JSON-RPC.
//
// What this door does, in full (his line 2026-11-10: "Not your keys, manifesto and the proof of fact protocol needs to be in
// place for me and for an external user"):
//   1. It serves one text, the lens. The same text to everyone. Its fingerprint is the sha256 of that text (don't trust,
//      verify). Since door 0.4.0 (his lines 2026-11-24/25, BUILD-RECORD B203-B212) the lens is a CD: a dated version built from
//      his system, his patterns with their supporting text. A CD is not in this public repository: it sits in the door's
//      sealed place (KV, key 'cd'), put there by the owner; this file carries only the fingerprint of each version (COMMITMENTS).
//      While the sealed place holds no CD that matches a commitment, the door serves v0 (worker/src/lens-package.txt).
//   2. The reading is made by the user's own AI, in the user's own chat. Nothing from that chat comes back here. There is no
//      tool that sends material, quotes or readings to this door (removed 2026-11-10 after an outside security read: the
//      return was sent without asking; not your keys applies to the user's reasoning as much as to the owner's).
//   3. It counts. Per address: when it was made, when the package was loaded, payments. The caller's network address is kept
//      only as a salted hash, to bound how many addresses one caller can make per day. No model runs here. No material is read here.
//   4. Access is an address the user makes for themselves (no account). Payment, when on, is a Lightning invoice made by the
//      owner's own node through an invoice-only connection: this door can ask for money, it cannot spend any.
// Improving the lens happens elsewhere, on the owner's own material and reactions, never on a user's.
//
//   POST /mcp/address      the user makes an address; at most ADDRESSES_PER_DAY new ones per caller per day.
//   POST /mcp/k/<address>  the door: lens_about, lens_frame.
//   POST /mcp              shared: serves no package; says how to get an address.
//   GET  /mcp/status       alive: the fingerprint served, since when, counts, where the source is. No client detail.
//   GET  /mcp/ledger       owner only (Authorization: Bearer LEDGER_READ_TOKEN): per address, events.
import PACKAGE from './lens-package.txt';
import { makeInvoice, lookup } from './pay.js';
import { satsFor } from './rate.js';
import { LANES, laneHeld, laneView, laneSourceLine } from './lanes.js';

const PROTO = '2025-06-18';
const DOOR_VERSION = '0.9.2'; // 0.9.2: an answer without the lens says so and says what to do (BUILD-109, his 2026-12-07 16:44). 0.9.1: what comes back made true for lens v6; free sessions get the newest (FREE_LAG 0), his 2026-12-05. 0.9.0: the DTAP lanes T and A beside production (lanes.js), his 2026-12-03
// What this door may serve: the fingerprint of every version, public, so the history of this file shows what was committed to and when.
// Each version carries its change note and, where given, the SHA-256 of its back-end proof of fact (his 2026-11-29 20:30:
// "a change note in every version. Due diligence and proof of fact"). The proof stays in the back end; its hash is public here, before serving.
const COMMITMENTS = [
  { version: 'v0', sha256: '031bcd5e99a2fce0d7b3626db6609f0e260382f4444b219f84d5c1ce943afe4e', committed: '2026-11-08', where: 'worker/src/lens-package.txt in this repository', note: 'The first lens text, before the versioned CD. Served only when no versioned CD is in the sealed place.', proof_sha256: null },
  { version: 'v4', sha256: 'a89b7355868ec4449f1b10ac3be4453aec067b7a04adea7fdf09757eeb8f165f', committed: '2026-11-25', where: 'the door\'s sealed place; the text is not public', note: 'The first versioned CD (format 1).', proof_sha256: null },
  { version: 'v5', sha256: 'e6b9dc42dfb6657e8856f7ad7ca7d68ba5ef47b4e213bf0bf9723ee60b0ad394', committed: '2026-12-03', where: 'the door\'s sealed place; the text is not public', note: 'v5 is built from the new studio\'s 130 pattern documents instead of the 21 vocabulary containers: each pattern carries its brief and its tests in its newest document version, restated without quoted words, case numbers or names, and up to three field items written new for the lens, each pointing to the case it comes from; the verbatim passages and early lines that v4 carried, and its standing and candidate sections, are no longer in the lens.', proof_sha256: 'ff97bb55b7a9727181ccb8e6a46d6cc36da4419a2cd6dad13a7b3b9aa81432a5' },
  { version: 'v6', sha256: '42b4a0aa294aa592795e96b209b6a07eec3e53878618494b9759fba91fedde27', committed: '2026-12-05', where: 'the door\'s sealed place; the text is not public', note: 'Lens v6 puts a manual on how to look and reflect in place of v5\'s form and rule, and gives each of the 130 patterns, A to Z, its brief and at-play line as v5 has them, its angles newly written by a model from the pattern\'s own document and confirmed by an independent reader, v5\'s field items without codes, and, under eight patterns, the owner\'s own published observations from lens v0; the neighbour blocks, counts and pointers are not in it.', proof_sha256: '18895b9ea3167a6a56d3aff45d5422dd03abb8beb3f3e9fb9810ed6249f223a3' },
  { version: 'v7', sha256: 'd6cc01013ef42e98e1f9a486a26e3a1eb430067fc4decfa16501d5aa579b3e2c', committed: '2026-12-28', where: 'the door\'s sealed place; the text is not public', note: 'Lens v7 is v6 with the 61 patterns whose document grew through the captures since v6 released again from their newest document (v6\'s lines kept where the document still says them, new lines only for what it added), the owner\'s published one-liners under their patterns, and a manual for agents after the manual for people; everything else is v6, byte for byte.', proof_sha256: '655cf467d55e9bc1cfb109ed5c448bc12f275eb4253efaec5fc3446b7d2574f1' },
];
const MAX_BODY = 120_000, MAX_BATCH = 4, MAX_READING = 40_000;
const PAGE = 'https://proofbridge.nl/mcp/?from=door';
const SOURCE = 'https://github.com/theden1974/proofbridge_website/tree/main/worker/src';
const ABOUT = {
  purpose: 'A business plan, a framework, a website, a startup plan: put it through the UX lens before you build on it. If not guided, you are creating AI slob.',
  what_it_is: 'A text: the UX lens of Dennis Jansen (proofbridge.nl), his patterns with their tests, the field text that belongs to them, and the form of a reading. Your AI loads it and reads your material with it, in your own chat.',
  what_leaves_your_chat: 'Nothing. This door has no tool that receives material, quotes or readings. It records that an address was made and when the lens was loaded.',
  bring: 'What is being built and for whom (screens, flow or description, as text). What has been checked with the people it is for. The decision at stake.',
  what_comes_back: 'A reflection in your chat: it opens with what is most off in your material and tells it through the patterns, in your material\'s own words beside what this looks like from experience. Where it concludes, it says it is the AI\'s reading. Where it does not know, it says so or asks.',
  what_not: 'No answer is made on this side. No material is read on this side. No design, no code, no rating, no advice.',
  access: 'Each user makes their own address at ' + PAGE + ' (one click, no sign-in).',
  verify: 'The fingerprint is the sha256 of the text served. The fingerprint of every version is public in the door\'s source (' + SOURCE + '/mcp.js, COMMITMENTS), with the door\'s code.',
  responsibility: 'Interpret at your own risk: interpretation is the responsibility of the one creating the network or app.',
  maturity: 'The lens is a dated version, renewed when material is added. Door ' + DOOR_VERSION + '; the version served is in the status and in every load.',
};

// What the user's AI is told when the connector is attached. Written so a person can read it too; the same facts are in /mcp/index.md and in the page's JSON-LD.
// The source line (his 2026-11-29 18:53-18:56): every reading carries its origin in plain sight, as part of the check. Nothing hidden.
export const sourceLine = (cd) => 'Read through the UX lens of Dennis Jansen · version ' + cd.version + ' · fingerprint ' + cd.fingerprint.slice(0, 8) + ' · check at proofbridge.nl/agents/';
const PRICE_EUR = (env) => Number(env.LENS_PRICE_EUR || 0), PER_PAY = (env) => Number(env.CREDITS_PER_PAYMENT || 1);

const INSTRUCTIONS = [
  'This connector serves the UX lens of Dennis Jansen (proofbridge.nl): a text your AI reads the builder\'s material with. ' + ABOUT.purpose,
  'Nothing from the chat is sent to this server. The only call a reading needs is lens_frame, which returns the lens text.',
  'When the builder asks to use the UX lens:',
  '1. The material is what the builder gives or points at, as text. Take from the chat what is being built and for whom, what has been checked with the people it is for, and the decision at stake; where the chat does not say, write "not stated". The reading does not open with questions to the builder; its questions are inside the reading.',
  '2. Call lens_frame. It returns the lens text with its version and fingerprint. If it returns payment_required, show the builder the invoice and the amount as given and wait for them; call again with the payment_hash once they say it is paid. If the builder asks for the newest version, call lens_frame with newest: true. Any other status: pass its message for the builder on as it is given. A reading under the lens\'s name is made only with the lens text loaded.',
  '3. Read the lens text in full, then the material in one pass, and write the reading in the form the lens text specifies. End the reading with the source_line exactly as lens_frame gives it: it tells the builder where the reading came from and how to check it.',
  'When the builder comes back to this chat after a while, call lens_about first (free, not counted) and compare its newest version with the one loaded here; if it is newer, tell the builder in one sentence with its change note, and load it only if they want.',
  '4. For the rest of the chat, when the builder brings more material or a next step, give the short form first (the cards), then the step as asked. The builder ends this with "lens off". If the lens text is no longer in the conversation, load it again and say so.',
  ABOUT.responsibility,
].join('\n');

const TOOLS = [
  { name: 'lens_about', title: 'About the UX lens', description: 'What the UX lens is, what leaves the chat (nothing), what the door records, how to verify it, and which versions it holds with their change notes. Free, and not counted: use it to check for a newer version.', inputSchema: { type: 'object', properties: {}, additionalProperties: false } },
  { name: 'lens_frame', title: 'Load the UX lens', description: 'Returns the UX lens as text (patterns, their tests, the field text that belongs to them, the form of a reading) with its version and fingerprint. Use it when the builder asks to use the UX lens, before writing about their material: a reading under the lens\'s name needs this text. Takes no material and sends none. May return payment_required with a Lightning invoice for the builder, or address_required.', inputSchema: { type: 'object', properties: { payment_hash: { type: 'string', description: 'After paying an invoice from a previous answer: its payment_hash.' }, newest: { type: 'boolean', description: 'true when the builder asks for the newest version: it opens a paid session (a credit, or an invoice), since free sessions get an earlier version.' } }, additionalProperties: false } }
];

export async function sha256(s) { const b = await crypto.subtle.digest('SHA-256', new TextEncoder().encode(s)); return [...new Uint8Array(b)].map(x => x.toString(16).padStart(2, '0')).join(''); }
// The versions this door holds: every committed version (v0 aside) whose text is in the sealed place (KV 'cd:<version>', or the
// older single key 'cd') with a matching fingerprint, oldest first. Paid sessions, agents and the sandbox get the newest; free sessions
// get the version FREE_LAG behind it (his 20:30: "the free version is always an older version ... always 1 or 2 behind"); while there is
// no older one, the free sessions get the newest too. With nothing in the sealed place: v0.
let HELD = null, HELD_AT = 0, V0 = null;
export async function versions(env) {
  if (HELD && Date.now() - HELD_AT < 60_000) return HELD;
  const out = [];
  if (env.AGENT_LAYER) {
    const legacy = await env.AGENT_LAYER.get('cd').catch(() => null);
    for (const c of COMMITMENTS) {
      if (c.version === 'v0') continue;
      let raw = await env.AGENT_LAYER.get('cd:' + c.version).catch(() => null);
      if (!raw && legacy) { try { if (JSON.parse(legacy).version === c.version) raw = legacy; } catch {} }
      if (!raw) continue;
      try { const v = JSON.parse(raw); if (typeof v.text === 'string' && await sha256(v.text) === c.sha256) out.push({ version: c.version, text: v.text, fingerprint: c.sha256, committed: c.committed, note: c.note, proof_sha256: c.proof_sha256 }); } catch {}
    }
  }
  if (!out.length) { const c = COMMITMENTS[0]; out.push(V0 || (V0 = { version: 'v0', text: PACKAGE, fingerprint: await sha256(PACKAGE), committed: c.committed, note: c.note, proof_sha256: null })); }
  HELD = out; HELD_AT = Date.now(); return out;
}
export async function served(env, which = 'newest') {
  const v = await versions(env), newest = v[v.length - 1];
  if (which !== 'free') return newest;
  const lag = Math.max(0, Number(env.FREE_LAG || 1));
  return v[Math.max(0, v.length - 1 - lag)] || newest;
}
const pub = (c) => ({ version: c.version, fingerprint: c.fingerprint, committed: c.committed, note: c.note, proof_sha256: c.proof_sha256 });
export async function versionView(env) {
  const n = await served(env, 'newest'), f = await served(env, 'free');
  return { newest: pub(n), free_sessions_get: pub(f), held: (await versions(env)).map(pub), rule: Math.max(0, Number(env.FREE_LAG || 1)) === 0 ? 'Free and paid sessions, agents and the sandbox get the same, newest version.' : 'Paid sessions, agents and the sandbox get the newest version; free sessions get the version ' + Math.max(0, Number(env.FREE_LAG || 1)) + ' behind it while an older one is held.' };
}

// the text lens_frame returns: one shape for production and for a lane (DTAP point d); only the version field, the note and
// the source line differ. extra = the newest_version line (production free sessions) or ''
const frameText = (cd, extra, line, reading) => 'purpose: ' + ABOUT.purpose + '\nwhat_leaves_your_chat: ' + ABOUT.what_leaves_your_chat + '\nverify: ' + ABOUT.verify + '\nresponsibility: ' + ABOUT.responsibility + '\npackage_version: ' + cd.version + '\nfingerprint: ' + cd.fingerprint + '\nversion_note: ' + cd.note + (cd.proof_sha256 ? ' (proof of fact on file, SHA-256 ' + cd.proof_sha256 + ')' : '') + extra + '\nsource_line (end the reading with this exact line): ' + line + '\nthis_reading: ' + reading + '\n\n' + cd.text;
const rpc = (id, result) => ({ jsonrpc: '2.0', id, result });
const rpcErr = (id, code, message) => ({ jsonrpc: '2.0', id, error: { code, message } });
const text = (t, isError = false) => ({ content: [{ type: 'text', text: typeof t === 'string' ? t : JSON.stringify(t, null, 1) }], isError });
// one line, printable, bounded: nothing from a caller reaches a mail header unchanged (audit gap 4)
const clean = (s, n) => String(s || '').replace(/[\u0000-\u001f\u007f-\u009f]/g, ' ').replace(/\s+/g, ' ').trim().slice(0, n);
const JSONH = { 'content-type': 'application/json; charset=utf-8', 'cache-control': 'no-store' };
const json = (status, obj, extra = {}) => new Response(JSON.stringify(obj), { status, headers: { ...JSONH, ...extra } });
const pageCors = (request, env) => { const o = request.headers.get('origin') || ''; const ok = (env.ALLOWED_ORIGINS || '').split(',').map(s => s.trim()).includes(o); return ok ? { 'access-control-allow-origin': o, 'vary': 'Origin' } : {}; };

// every lens_frame answer that carries no lens text tells the AI what to pass on to the person, in one form (0.9.2):
// first that no lens text was loaded, then what the person can do, where the door knows it
const NO_LENS = 'No lens text was loaded, so this is not a reading through the UX lens.';
const forPerson = (what) => ' Tell the builder, in these words: "' + NO_LENS + (what ? ' ' + what : '') + '"';
const LANE_EMPTY_PERSON = 'This test address holds no candidate right now. The released lens is at your production address (proofbridge.nl/mcp) or your sandbox address. Connect one of those to read with the lens.';
const LEDGER_DOWN = { status: 'not_available', message: 'The ledger behind this door did not answer. Nothing is wrong with your chat.' + forPerson('Try again in a minute.') };
const ADDRESS_REQUIRED = (bare) => ({ status: 'address_required', message: (bare ? 'This is the shared door; it serves no package. ' : 'This address is not known to the door. ') + 'Nothing is wrong with the connection.' + forPerson('Get an address at ' + PAGE + ' (one click, no sign-in) and add that address as the connector instead of this one.') + ' Then stop: do not review, audit or read the material yourself in the meantime; the request waits for the address.' });

export async function mcpDoor(request, env, mail, parts) {
  // parts: [] for /mcp, ['address'], ['k', key], ['status'], ['ledger'], ['ledger', id]
  const sub = parts[0] || '';
  if (sub === 'status') return statusDoor(request, env);
  if (sub === 'ledger') return ledgerDoor(request, env, parts[1]);
  if (sub === 'address') return addressDoor(request, env);
  if (sub && sub !== 'k') return json(404, { ok: false, error: 'path' });
  const key = sub === 'k' ? (parts[1] || '') : null;

  // MCP clients are servers, not browser pages: no allow-origin on the door (audit gap 11)
  if (request.method === 'OPTIONS') return new Response(null, { status: 204, headers: { 'access-control-allow-methods': 'POST, OPTIONS' } });
  if (request.method === 'GET') return json(405, { ok: false, error: 'method', hint: 'POST JSON-RPC (MCP Streamable HTTP). Status: GET /mcp/status.' });
  if (request.method !== 'POST') return json(405, { ok: false, error: 'method' });
  if (!(request.headers.get('content-type') || '').toLowerCase().startsWith('application/json')) return json(415, rpcErr(null, -32600, 'content-type: application/json'));
  if (Number(request.headers.get('content-length') || 0) > MAX_BODY) return json(413, rpcErr(null, -32600, 'size: body over ' + MAX_BODY + ' characters'));
  let body; try { const raw = await request.text(); if (raw.length > MAX_BODY) return json(413, rpcErr(null, -32600, 'size: body over ' + MAX_BODY + ' characters')); body = JSON.parse(raw); } catch { return json(400, rpcErr(null, -32700, 'parse error')); }
  const msgs = Array.isArray(body) ? body : [body];
  if (msgs.length > MAX_BATCH) return json(400, rpcErr(null, -32600, 'batch: at most ' + MAX_BATCH + ' messages per request'));

  const ledger = env.LEDGER ? env.LEDGER.getByName('ledger') : null;
  let addr = null;
  try { if (key !== null && ledger) addr = await ledger.address(key); } catch { return json(200, Array.isArray(body) ? msgs.map(x => rpc(x && x.id, text(LEDGER_DOWN))) : rpc(msgs[0] && msgs[0].id, text(LEDGER_DOWN))); }
  const out = [];
  try {

  for (const m of msgs) {
    if (!m || m.jsonrpc !== '2.0') { out.push(rpcErr(m && m.id, -32600, 'invalid request')); continue; }
    if (m.id === undefined) continue; // notification
    if (m.method === 'initialize') { out.push(rpc(m.id, { protocolVersion: PROTO, capabilities: { tools: { listChanged: false } }, serverInfo: { name: 'proofbridge-lens', version: DOOR_VERSION }, instructions: INSTRUCTIONS })); continue; }
    if (m.method === 'ping') { out.push(rpc(m.id, {})); continue; }
    if (m.method === 'tools/list') { out.push(rpc(m.id, { tools: TOOLS })); continue; }
    if (m.method !== 'tools/call') { out.push(rpcErr(m.id, -32601, 'method not found')); continue; }
    const name = m.params && m.params.name, args = (m.params && m.params.arguments) || {};
    if (name === 'lens_about') {
      const ab = { ...ABOUT, versions: await versionView(env) };
      if (addr && addr.sandbox) ab.lanes = await laneView(env); // his list only: which candidate each lane serves (fingerprints, never text)
      if (addr && addr.sandbox && LANES[addr.lane]) { const L = LANES[addr.lane], h = await laneHeld(env, addr.lane); ab.lane = { lane: L.label, name: L.name, what: L.what, serves: h ? { fingerprint: h.fingerprint, placed: h.placed, note: h.note } : null, note: 'This address is on the ' + L.name + ' lane of the sandbox: lens_frame returns the lane\'s candidate, not a released version. Not counted, not charged.' }; }
      out.push(rpc(m.id, text(ab))); continue;
    }
    if (name !== 'lens_frame') { out.push(rpcErr(m.id, -32602, 'unknown tool')); if (ledger && addr) await ledger.event(key, 'error', 'unknown tool ' + clean(name, 40)); else if (ledger) await ledger.count('unknown_tool'); continue; }
    if (!ledger) { out.push(rpc(m.id, text({ status: 'not_available', message: 'The ledger behind this door is not bound. Nothing is wrong with your chat.' + forPerson('The lens door is being set up; try again later.') }))); continue; }
    if (key === null || !addr) { out.push(rpc(m.id, text(ADDRESS_REQUIRED(key === null)))); await ledger.count(key === null ? 'bare_door' : 'unknown_address'); continue; }
    if (addr.off) { out.push(rpc(m.id, text({ status: 'off', message: 'This address has been switched off by proofbridge.' + forPerson('This address has been switched off; a new address can be minted at ' + PAGE + '.') }))); continue; }

    if (name === 'lens_frame') {
      if (env.LENS_FRAME_OPEN !== '1') { out.push(rpc(m.id, text({ status: 'not_released', message: 'Nothing is wrong with the connection. The package is released per version by proofbridge and the current version is not released. Make no reading under the lens\'s name until it is.' + forPerson('') }))); continue; }
      const t0 = Date.now();
      const FREE = Number(env.FREE_SESSIONS || env.FREE_READINGS || 3), EUR = PRICE_EUR(env), WIN = Number(env.SESSION_HOURS || 24) * 3_600_000;
      // payment proof first (audit: payment bound to the address, one use)
      if (args.payment_hash) {
        const ph = String(args.payment_hash).toLowerCase();
        if (!/^[0-9a-f]{64}$/.test(ph)) { out.push(rpc(m.id, text({ status: 'payment_proof', message: 'payment_hash is 64 hex characters, as given with the invoice.' + forPerson('') }, true))); continue; }
        const inv = await ledger.invoiceFor(key, ph);
        if (!inv) { out.push(rpc(m.id, text({ status: 'payment_for_other_address', message: 'This invoice was not issued to this address.' + forPerson('This invoice belongs to another address; pay the invoice given to this address.') }, true))); continue; }
        if (!inv.used) {
          try {
            const t = await lookup(env, ph);
            const settled = t.state === 'settled' || (t.state == null && Number(t.settled_at) > 0);
            if (!settled) { out.push(rpc(m.id, text({ status: 'not_paid_yet', payment_hash: ph, message: 'The invoice is not settled yet. Call again once the wallet shows it paid.' + forPerson('The invoice is not paid yet; once your wallet shows it paid, ask again.') }))); continue; }
            if (Number(t.amount || 0) < inv.sats * 1000) { out.push(rpc(m.id, text({ status: 'underpaid', price_sats: inv.sats, message: 'The payment is less than the invoice\'s ' + inv.sats + ' sats.' + forPerson('') }, true))); continue; }
            await ledger.settle(key, ph, Math.round(Number(t.amount) / 1000), Number(env.CREDITS_PER_PAYMENT || 1));
          } catch (e) { await ledger.event(key, 'error', 'rail ' + clean(e.message, 80)); out.push(rpc(m.id, text({ status: 'payment_rail', message: 'The payment rail did not answer. Call again in a minute with the same payment_hash.' + forPerson('The payment service did not answer; ask again in a minute.') }, true))); continue; }
        }
      }
      const f = await ledger.frame(key, FREE, 0, Date.now() - t0, WIN, args.newest === true);
      // a lane address (DTAP T or A): the lane's candidate, never a production version; production never reads a lane
      if (f.ok && f.sandbox && LANES[f.lane]) {
        const L = LANES[f.lane], h = await laneHeld(env, f.lane);
        if (!h) { out.push(rpc(m.id, text({ status: 'lane_empty', message: 'Nothing is wrong with the connection. This address is on the ' + L.name + ' lane of the sandbox, and that lane holds no candidate now. Make no reading under the lens\'s name until a candidate is placed.' + forPerson(LANE_EMPTY_PERSON) }))); continue; }
        out.push(rpc(m.id, text(frameText({ version: 'candidate on lane ' + L.label + ' (' + L.name + ')', fingerprint: h.fingerprint, note: h.note || 'A candidate, not a release.', proof_sha256: null, text: h.text }, '', laneSourceLine(h), 'sandbox, lane ' + L.label + ' (' + L.name + '): not counted, not charged'))));
        continue;
      }
      const cd = await served(env, (f.ok && !f.sandbox && !f.paid) ? 'free' : 'newest');
      const top = await served(env, 'newest');
      if (!f.ok && f.error === 'payment_required') {
        if (!EUR) { out.push(rpc(m.id, text({ status: 'quota', message: 'The free readings of this address are used and payment is not open on this door.' + forPerson('') }))); continue; }
        try {
          const pending = await ledger.pendingInvoice(key, 50 * 60_000);
          if (!pending && await ledger.invoicesSince(key, 3_600_000) >= 3) { out.push(rpc(m.id, text({ status: 'rate', message: 'Three invoices were issued to this address in the last hour; pay one of them, or call again later.' + forPerson('Three invoices were issued to this address in the last hour; pay one of them, or ask again later.') }, true))); continue; }
          const PRICE = pending ? pending.sats : await satsFor(EUR);
          const inv = pending ? { invoice: pending.bolt11, payment_hash: pending.payment_hash, expires_at: pending.expires_at } : await makeInvoice(env, PRICE, 'proofbridge UX lens, ' + PER_PAY(env) + ' sessions ' + (await sha256('inv:' + key)).slice(0, 12));
          if (!pending) await ledger.invoice(key, inv.payment_hash, PRICE, inv.invoice, inv.expires_at || 0);
          out.push(rpc(m.id, text({ status: 'payment_required', price_eur: EUR, price_sats: PRICE, sessions: PER_PAY(env), invoice: inv.invoice, payment_hash: inv.payment_hash, expires_at: inv.expires_at ? new Date(inv.expires_at * 1000).toISOString() : null,
            message: (f.wanted_newest ? 'The newest version opens with a paid session. ' : 'The ' + FREE + ' free sessions of this address are used. ') + PER_PAY(env) + ' more sessions cost EUR ' + EUR.toFixed(2) + ', paid as ' + PRICE + ' sats over Lightning (today\'s rate); a session is ' + (WIN / 3_600_000) + ' hours from its first load. Any Lightning wallet pays it; how: https://proofbridge.nl/mcp/#pay. Show the builder the invoice text as given (a wallet reads it; a QR can be drawn from it). When paid, call lens_frame again with this payment_hash.' })));
        } catch (e) { await ledger.event(key, 'error', 'rail ' + clean(e.message, 80)); out.push(rpc(m.id, text({ status: 'payment_rail', message: 'The payment rail did not answer. Try again in a minute.' + forPerson('The payment service did not answer; try again in a minute.') }, true))); }
        continue;
      }
      if (!f.ok) { out.push(rpc(m.id, text({ status: f.error, message: 'This address cannot load the lens now (' + f.error + ').' + forPerson('Get a new address at ' + PAGE + ' (one click, no sign-in) and add it as the connector.') }, true))); continue; }
      const fp = cd.fingerprint;
      out.push(rpc(m.id, text(frameText(cd, (top.version !== cd.version ? '\nnewest_version: ' + top.version + ' (' + top.committed + '): ' + top.note + ' Free sessions get ' + cd.version + '; the newest opens with a paid session. Tell the builder this once, in one sentence.' : ''), sourceLine(cd), (f.sandbox ? 'sandbox' : f.same_session ? 'same session, not counted again' + (f.paid ? ' (paid)' : '') : f.paid ? 'paid, a new session' : FREE >= 1000 ? 'free, a new session' : 'free, a new session; ' + f.free_left + ' free sessions left on this address' + (f.free_left <= 3 && EUR ? '. Say this once to the builder: after the free sessions, ' + PER_PAY(env) + ' more cost EUR ' + EUR.toFixed(2) + ' in sats over Lightning (https://proofbridge.nl/mcp/#pay).' : ''))))));
      continue;
    }

  }
  } catch (e) { return json(200, rpc(msgs[0] && msgs[0].id, text(LEDGER_DOWN))); }
  if (!out.length) return new Response(null, { status: 202, headers: JSONH });
  return json(200, Array.isArray(body) ? out : out[0]);
}

// the client mints its own address: no account, no owner's hand; bounded per caller per day
async function addressDoor(request, env) {
  const cors = pageCors(request, env);
  if (request.method === 'OPTIONS') return new Response(null, { status: 204, headers: { ...cors, 'access-control-allow-methods': 'POST, OPTIONS', 'access-control-allow-headers': 'content-type' } });
  if (request.method !== 'POST') return json(405, { ok: false, error: 'method', how: 'POST {} here; the answer holds your address.' }, cors);
  if (!env.LEDGER) return json(503, { ok: false, error: 'not_available' }, cors);
  let client = ''; try { const raw = await request.text(); if (raw.length < 2000) client = clean((JSON.parse(raw || '{}') || {}).client, 100).toLowerCase().replace(/[^a-z0-9|=.:-]/g, ''); } catch {}
  const ip = request.headers.get('cf-connecting-ip') || 'unknown';
  let r; try { r = await env.LEDGER.getByName('ledger').mint(ip, client, Number(env.ADDRESSES_PER_DAY || 3)); } catch { return json(503, { ok: false, error: 'not_available' }, cors); }
  if (!r.ok) return json(429, r, { ...cors, 'retry-after': '3600' });
  const base = new URL(request.url); base.pathname = '/mcp/k/' + r.key; base.search = '';
  return json(200, { ok: true, address: base.toString(), reused: !!r.reused, free_sessions: Number(env.FREE_SESSIONS || env.FREE_READINGS || 3), free_readings: Number(env.FREE_SESSIONS || env.FREE_READINGS || 3), session_hours: Number(env.SESSION_HOURS || 24), sessions_per_payment: PER_PAY(env), price_eur: PRICE_EUR(env), agent_price_eur: Number(env.AGENT_PRICE_EUR || 0), rail: !!env.NWC_INVOICE_URL,
    next: (r.reused ? 'This is the latest address made for you today. ' : '') + 'Add this address as a custom connector in your AI (no sign-in). In a chat with it on, say: use the UX lens. Keep the address.' }, cors);
}

// alive, like a node: what it serves, since when, what it has done. No client detail.
async function statusDoor(request, env) {
  const cors = pageCors(request, env);
  if (request.method === 'OPTIONS') return new Response(null, { status: 204, headers: { ...cors, 'access-control-allow-methods': 'GET, OPTIONS' } });
  const s = env.LEDGER ? await env.LEDGER.getByName('ledger').status() : null;
  const cd = await served(env), vv = await versionView(env);
  return json(200, { alive: true, source: SOURCE, door: DOOR_VERSION, package: cd.version, fingerprint: cd.fingerprint, versions: vv, commitments: COMMITMENTS, lanes: await laneView(env), released: env.LENS_FRAME_OPEN === '1', free_sessions: Number(env.FREE_SESSIONS || env.FREE_READINGS || 3), free_readings: Number(env.FREE_SESSIONS || env.FREE_READINGS || 3), session_hours: Number(env.SESSION_HOURS || 24), sessions_per_payment: PER_PAY(env), price_eur: PRICE_EUR(env), agent_price_eur: Number(env.AGENT_PRICE_EUR || 0), rail: !!env.NWC_INVOICE_URL, now: new Date().toISOString(), ledger: s }, { ...cors, 'cache-control': 'no-store' });
}

// owner's view, read token only (set as a secret; without it this door does not exist)
async function ledgerDoor(request, env, id) {
  if (!env.LEDGER_READ_TOKEN) return json(404, { ok: false, error: 'not_configured' });
  const auth = request.headers.get('authorization') || '';
  if (auth !== 'Bearer ' + env.LEDGER_READ_TOKEN) return json(401, { ok: false, error: 'token' });
  const L = env.LEDGER.getByName('ledger');
  if (request.method === 'POST' && id) { // switch an address off or on: POST /mcp/ledger/<key> {"off":true}
    let off = true; try { off = !!(JSON.parse(await request.text()) || {}).off; } catch {}
    return json(200, { ok: true, address: await L.switchOff(id, off) });
  }
  if (id) { const r = await L.reading(id); return r ? json(200, r) : json(404, { ok: false, error: 'unknown' }); }
  return json(200, await L.ledger());
}
