// The DTAP street's two lanes beside production (his 2026-12-03 14:35: "I need a DTAP street. Development (artifact and
// this session). Testing (/sandbox) Acceptation (/sandbox_acceptation) ... only production versions are pushed to free and
// paid"; HANDOVER-REASON-to-REFLECT-2026-12-03-dtap-street-two-doors.md, point 3).
//
//   T  lane 't'  /sandbox              the candidate under TEST        sealed place key 'lane:t'
//   A  lane 'a'  /sandbox_acceptation  the ACCEPTED candidate          sealed place key 'lane:a'
//
// What holds, and where:
//   a. A lane's text is read only for an address that carries that lane's mark (sandbox addresses minted on that lane's
//      page, behind Cloudflare Access). Production reads only the committed versions (mcp.js versions(): keys 'cd:<v>');
//      it never reads a 'lane:' key. So a candidate reaches nobody on production: not free, not paid, not agents.
//   b. A lane address is an ordinary connector address: "use the UX lens", the door's own instructions, lens_frame.
//   c. One text, unchanged: the lane value carries the text and its fingerprint; the door serves it only when the sha256 of
//      the text equals that fingerprint. The owner's command 'accept' copies T to A only when T holds exactly the
//      fingerprint he names (the one he tested); release.py prepare refuses a text whose fingerprint is not the one on A.
//   d. The same instructions, tools and answer shape as production; only the version field and the source line name the lane.
//   e. Lane addresses are sandbox addresses: never counted, never charged (ledger.js frame()).
//   f. The source line names the lane and the fingerprint.
//   g. Each move is his command (lanes.py in the kit): to T, to A; to production stays release.py. Nothing moves by itself.
// A lane is not a release: nothing about a lane is in COMMITMENTS. Its fingerprint is shown (never its text) in /mcp/status
// under 'lanes', so the REASON desk can read which candidate each lane serves.
// its own sha256 (the same as mcp.js's), so mcp.js can import this file without a cycle
async function sha256(s) { const b = await crypto.subtle.digest('SHA-256', new TextEncoder().encode(s)); return [...new Uint8Array(b)].map(x => x.toString(16).padStart(2, '0')).join(''); }

export const LANES = {
  t: { lane: 't', path: 'sandbox', key: 'lane:t', label: 'T', name: 'test', title: 'UX lens sandbox: test lane', what: 'the candidate under test' },
  a: { lane: 'a', path: 'sandbox_acceptation', key: 'lane:a', label: 'A', name: 'acceptance', title: 'UX lens sandbox: acceptance lane', what: 'the accepted candidate: the exact text that will be released' },
};

let CACHE = {}, CACHE_AT = {};
// the candidate a lane holds, checked: { lane, fingerprint, text, placed, note, tested_on_t } or null (empty, or text and
// fingerprint do not match: then the lane serves nothing)
export async function laneHeld(env, lane) {
  const L = LANES[lane]; if (!L || !env.AGENT_LAYER) return null;
  if (CACHE[lane] !== undefined && Date.now() - (CACHE_AT[lane] || 0) < 60_000) return CACHE[lane];
  let out = null;
  try {
    const raw = await env.AGENT_LAYER.get(L.key);
    if (raw) {
      const v = JSON.parse(raw);
      if (typeof v.text === 'string' && /^[0-9a-f]{64}$/.test(v.fingerprint || '') && await sha256(v.text) === v.fingerprint)
        out = { lane, fingerprint: v.fingerprint, text: v.text, placed: v.placed || null, note: v.note || '', tested_on_t: v.tested_on_t || null };
    }
  } catch { out = null; }
  CACHE[lane] = out; CACHE_AT[lane] = Date.now(); return out;
}

// what each lane serves, without the text
export async function laneView(env) {
  const o = {};
  for (const k of Object.keys(LANES)) {
    const h = await laneHeld(env, k), L = LANES[k];
    o[L.name] = { lane: L.label, path: 'interactiondesign.nl/' + L.path, serves: h ? { fingerprint: h.fingerprint, placed: h.placed, note: h.note, tested_on_t: h.tested_on_t } : null,
      reaches: 'only addresses minted on its own page behind the login; never production, never counted or charged' };
  }
  return o;
}

// the source line of a lane reading (production's: mcp.js sourceLine): same shape, the version field names the lane
export const laneSourceLine = (h) => 'Read through the UX lens of Dennis Jansen · lane ' + LANES[h.lane].label + ' (' + LANES[h.lane].name + ') · fingerprint ' + h.fingerprint.slice(0, 8) + ' · candidate, not a release';
