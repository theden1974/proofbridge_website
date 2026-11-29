// Euro to sats at the moment of the invoice (his 2026-11-29 18:49: "3 euro for another 10 sessions for now in Sats").
// One public price source, no key, no user data sent; cached 10 minutes. If it cannot be read, no invoice is made
// (the caller says "try again in a minute"): a wrong price is worse than a short wait.
let cache = null, at = 0;
export async function eurPerBtc() {
  if (cache && Date.now() - at < 600_000) return cache;
  const r = await fetch('https://api.kraken.com/0/public/Ticker?pair=XBTEUR', { cf: { cacheTtl: 300 } });
  const j = await r.json();
  const k = j && j.result && Object.keys(j.result)[0];
  const p = k ? Number(j.result[k].c[0]) : NaN;
  if (!(p > 1000)) throw new Error('rate not readable');
  cache = p; at = Date.now(); return p;
}
export async function satsFor(eur) { return Math.max(1, Math.round(Number(eur) / await eurPerBtc() * 1e8)); }
