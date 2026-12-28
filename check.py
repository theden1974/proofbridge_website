#!/usr/bin/env python3
"""check.py -- don't trust, verify: one read-only check of the whole knowledge signature process.

Written by the REFLECT chair (2026-12-06, his word 14:05). Run by anyone: on his Mac (CC or him) and on every push
(GitHub Actions, tests only, never deploys). Read cold by the REASON chair. He decides.

It changes nothing, anywhere. It reads: this repository (the GitHub copy), the live site, the door's public status,
the official MCP Registry, a Bitcoin block source (mempool.space, or his own node with --mempool), and njump for the
Nostr articles. Optional: one lens load through a sandbox address (--address-file), to hash what the door really serves.

  python3 check.py                       all checks, report to ./check-report/ (or --out DIR)
  python3 check.py --out ~/capture-inbox/CHECKS
  python3 check.py --ci                  in GitHub Actions: a live file that differs from the repo counts as
                                         "not deployed yet" (WARN), not as a failure
  python3 check.py --offline             repository checks only
  python3 check.py --selftest            proves the checks fail on purpose-made drift (a check that never fails proves nothing)

Result per check: PASS, WARN (process debt, nothing untrue in public), FAIL (something untrue or broken), SKIP (source not
reachable or not given). Exit code 1 when any FAIL. The setup and the reasoning: capture-inbox
2026-10-20-REFLECT-build-sites/research/check/SETUP-check-multi-chair.md.
"""
import argparse, datetime, hashlib, json, os, re, shutil, subprocess, sys, tempfile, urllib.error, urllib.request

SITE = 'https://proofbridge.nl'
DOOR = 'https://proofbridge-send.dennis-f79.workers.dev'
REGISTRY = 'https://registry.modelcontextprotocol.io/v0/servers?search=nl.proofbridge'
LIVE_FILES = ['index.html', 'knowledge.json', 'protocol/index.html', 'protocol/index.md', 'proof/index.html', 'mcp/index.html',
              'agents/index.md', 'agents/index.html', 'offer.json', 'llms.txt', '.well-known/nostr.json']
BTC_TAG, PENDING_TAG = bytes.fromhex('0588960d73d71901'), bytes.fromhex('83dfe30d2ef90c8e')
OTS_MAGIC = b'\x00OpenTimestamps\x00\x00Proof\x00\xbf\x89\xe2\xe8\x84\xe8\x92\x94'

def sha(b): return hashlib.sha256(b).hexdigest()

# ---------------------------------------------------------------- fetching (read only)
def fetch(url, binary=False, data=None, headers=None):
    h = {'User-Agent': 'proofbridge-check/1 (+https://proofbridge.nl/protocol/)', 'Cache-Control': 'no-cache'}
    h.update(headers or {})
    try:
        req = urllib.request.Request(url, data=data, headers=h)
        with urllib.request.urlopen(req, timeout=25) as r: b = r.read()
    except Exception as first:
        cmd = ['curl', '-sS', '--fail', '-m', '25', '-A', h['User-Agent']] + sum([['-H', f'{k}: {v}'] for k, v in (headers or {}).items()], [])
        if data is not None: cmd += ['--data-binary', '@-']
        r = subprocess.run(cmd + [url], input=data, capture_output=True)
        if r.returncode != 0: raise RuntimeError(f'{url}: {first}; curl: {r.stderr.decode(errors="replace").strip()[:200]}')
        b = r.stdout
    return b if binary else b.decode('utf-8', errors='replace')

def head_no_follow(url):
    """Status and Location of a URL without following a redirect (urllib, then curl)."""
    class NoRedirect(urllib.request.HTTPRedirectHandler):
        def redirect_request(self, *a, **k): return None
    try:
        op = urllib.request.build_opener(NoRedirect)
        r = op.open(urllib.request.Request(url, headers={'User-Agent': 'proofbridge-check/1 (+https://proofbridge.nl/protocol/)'}), timeout=25)
        return r.status, r.headers.get('Location')
    except urllib.error.HTTPError as e:
        if e.code in (301, 302, 307, 308): return e.code, e.headers.get('Location')
        if e.code != 403: return e.code, None
    r = subprocess.run(['curl', '-sS', '-o', '/dev/null', '-m', '25', '-A', 'proofbridge-check/1', '-w', '%{http_code} %{redirect_url}', url], capture_output=True, text=True)
    code, _, loc = r.stdout.partition(' ')
    return int(code or 0), loc or None

# ---------------------------------------------------------------- repository readers
def read_repo(repo):
    R = {'root': repo}
    rd = lambda p, b=False: open(os.path.join(repo, p), 'rb' if b else 'r', **({} if b else {'encoding': 'utf-8'})).read()
    R['rd'] = rd
    R['knowledge'] = json.loads(rd('knowledge.json'))
    mcp = rd('worker/src/mcp.js')
    R['door_version'] = re.search(r"const DOOR_VERSION = '([^']+)'", mcp).group(1)
    R['commitments'] = [{'version': v, 'sha256': h, 'committed': d} for v, h, d in
                        re.findall(r"\{ version: '(v\d+)', sha256: '([0-9a-f]{64})', committed: '([\d-]+)'", mcp)]
    toml = rd('worker/wrangler.toml')
    R['vars'] = dict(re.findall(r'^\s*([A-Z_]+)\s*=\s*"([^"]*)"', toml, re.M))
    R['contract'] = json.loads(rd('src/contract.json'))
    R['nostr'] = json.loads(rd('.well-known/nostr.json'))
    return R

def find_key(o, key):
    if isinstance(o, dict):
        if key in o: return o[key]
        for v in o.values():
            r = find_key(v, key)
            if r is not None: return r
    if isinstance(o, list):
        for v in o:
            r = find_key(v, key)
            if r is not None: return r
    return None

# ---------------------------------------------------------------- OpenTimestamps (parse and replay, no library)
class Ots:
    def __init__(self, b):
        if not b.startswith(OTS_MAGIC): raise ValueError('not an OpenTimestamps proof')
        self.b, self.i = b, len(OTS_MAGIC)
        self.version = self.varuint()
        if self.byte() != 0x08: raise ValueError('file hash is not SHA-256')
        self.digest = self.take(32)
        self.attest = []            # (kind, value, message at that point)
        self.walk(self.digest)
    def byte(self): x = self.b[self.i]; self.i += 1; return x
    def take(self, n): x = self.b[self.i:self.i + n]; self.i += n; return x
    def varuint(self):
        v = s = 0
        while True:
            x = self.byte(); v |= (x & 0x7f) << s; s += 7
            if not x & 0x80: return v
    def varbytes(self): return self.take(self.varuint())
    def op(self, tag, msg):
        if tag == 0x08: return hashlib.sha256(msg).digest()
        if tag == 0x02: return hashlib.sha1(msg).digest()
        if tag == 0x03: return hashlib.new('ripemd160', msg).digest()
        if tag == 0xf0: return msg + self.varbytes()
        if tag == 0xf1: return self.varbytes() + msg
        if tag == 0xf2: return msg[::-1]
        if tag == 0xf3: return msg.hex().encode()
        raise ValueError(f'unknown operation 0x{tag:02x}')
    def item(self, tag, msg):
        if tag == 0x00:
            t = self.take(8); payload = self.varbytes()
            if t == BTC_TAG:
                h = 0; s = 0
                for x in payload:
                    h |= (x & 0x7f) << s; s += 7
                    if not x & 0x80: break
                self.attest.append(('bitcoin', h, msg))
            elif t == PENDING_TAG: self.attest.append(('pending', payload[1:].decode(errors='replace'), msg))
            else: self.attest.append(('other', t.hex(), msg))
        else:
            self.walk(self.op(tag, msg))
    def walk(self, msg):
        tag = self.byte()
        while tag == 0xff:
            self.item(self.byte(), msg); tag = self.byte()
        self.item(tag, msg)

# ---------------------------------------------------------------- bech32 (naddr)
CH = 'qpzry9x8gf2tvdw0s3jn54khce6mua7l'
def naddr_decode(s):
    hrp, data = s.rsplit('1', 1)
    v = [CH.index(c) for c in data]
    def pm(values):
        G = [0x3b6a57b2, 0x26508e6d, 0x1ea119fa, 0x3d4233dd, 0x2a1462b3]; c = 1
        for x in values:
            b = c >> 25; c = (c & 0x1ffffff) << 5 ^ x
            for i in range(5): c ^= G[i] if (b >> i) & 1 else 0
        return c
    if pm([ord(c) >> 5 for c in hrp] + [0] + [ord(c) & 31 for c in hrp] + v) != 1: raise ValueError('checksum')
    bits = acc = 0; out = []
    for x in v[:-6]:
        acc = (acc << 5) | x; bits += 5
        while bits >= 8: bits -= 8; out.append((acc >> bits) & 255)
    b, i, tl = bytes(out), 0, {}
    while i < len(b):
        t, l = b[i], b[i + 1]; tl.setdefault(t, b[i + 2:i + 2 + l]); i += 2 + l
    return {'d': tl.get(0, b'').decode(errors='replace'), 'author': tl.get(2, b'').hex(), 'kind': int.from_bytes(tl.get(3, b'\0'), 'big')}

# ---------------------------------------------------------------- the checks
class Report:
    def __init__(self): self.rows = []
    def add(self, cid, owner, what, result, evidence): self.rows.append({'id': cid, 'owner': owner, 'what': what, 'result': result, 'evidence': evidence})
    def worst(self): return 'FAIL' if any(r['result'] == 'FAIL' for r in self.rows) else 'WARN' if any(r['result'] == 'WARN' for r in self.rows) else 'PASS'

def lens_records(R):
    return {r['id'].replace('ux-lens-', ''): r for r in R['knowledge'].get('records', [])}

def check_repo(R, rep, mempool=None, live=None):
    K, recs, com = R['knowledge'], lens_records(R), R['commitments']
    # C01 every released version (v1 and later; v0 is public in the repository) has a record with the same fingerprint, chained
    bad = []; prev = None
    for c in com:
        if c['version'] == 'v0': prev = c['sha256']; continue
        r = recs.get(c['version'])
        if not r: bad.append(f"{c['version']}: no record"); prev = c['sha256']; continue
        if r.get('about_sha256') != c['sha256']: bad.append(f"{c['version']}: record fingerprint {str(r.get('about_sha256'))[:8]} != committed {c['sha256'][:8]}")
        if prev and c['version'] != 'v4' and r.get('previous_sha256') != prev: bad.append(f"{c['version']}: previous {str(r.get('previous_sha256'))[:8]} != {prev[:8]}")
        prev = c['sha256']
    rep.add('C01', 'REFLECT', 'every committed version has its record, same fingerprint, chained to the one before', 'FAIL' if bad else 'PASS',
            '; '.join(bad) or ', '.join(f"{c['version']} {c['sha256'][:8]}" for c in com))
    # C02-C05 per record
    signer = (K.get('signer') or {}).get('pubkey_hex')
    for v, r in sorted(recs.items()):
        p = 'proof/record-ux-lens-' + v + '.md'
        try: rb = R['rd'](p, True)
        except FileNotFoundError: rep.add('C02', 'REFLECT', f'{v}: record file', 'FAIL', f'{p} missing'); continue
        ok = sha(rb) == r.get('record_file_sha256')
        rep.add('C02', 'REFLECT', f'{v}: record file matches its SHA-256 in knowledge.json', 'PASS' if ok else 'FAIL', f'{sha(rb)[:8]} vs {str(r.get("record_file_sha256"))[:8]}')
        if r['about_sha256'] not in rb.decode(errors='replace'):
            rep.add('C02', 'REFLECT', f'{v}: record file names the version fingerprint', 'FAIL', 'fingerprint not in the record text')
        bt = r.get('bitcoin_timestamp')
        if not isinstance(bt, dict):
            rep.add('C03', 'Dennis', f'{v}: Bitcoin timestamp', 'WARN', 'not stamped yet'); ots = None
        else:
            try:
                ots = Ots(R['rd'](p + '.ots', True))
                ok = ots.digest.hex() == sha(rb) and bt.get('stamped_sha256', sha(rb)) == sha(rb)
                rep.add('C03', 'REFLECT', f'{v}: the .ots stamps this record', 'PASS' if ok else 'FAIL', f'digest {ots.digest.hex()[:8]}, record {sha(rb)[:8]}')
            except Exception as x:
                ots = None; rep.add('C03', 'REFLECT', f'{v}: the .ots stamps this record', 'FAIL', str(x))
        if ots:
            blocks = sorted({h for k, h, _ in ots.attest if k == 'bitcoin'})
            claimed = re.search(r'Bitcoin block (\d+)', bt.get('state', ''))
            if claimed and int(claimed.group(1)) not in blocks:
                rep.add('C04', 'REFLECT', f'{v}: anchored as knowledge.json says', 'FAIL', f'claims block {claimed.group(1)}, proof has {blocks or "none"}')
            elif not blocks:
                rep.add('C04', 'Dennis', f'{v}: anchored in Bitcoin', 'WARN', 'first form only: upgrade at opentimestamps.org (drop the .ots first, then the record)')
            elif not claimed:
                rep.add('C04', 'REFLECT', f'{v}: anchored in Bitcoin', 'WARN', f'proof is anchored ({blocks}) but knowledge.json does not say so')
            elif mempool is None:
                rep.add('C04', 'REFLECT', f'{v}: anchored in Bitcoin', 'PASS', f'blocks {blocks} in the proof (not checked against Bitcoin: offline)')
            else:
                res = []
                for k, h, msg in ots.attest:
                    if k != 'bitcoin': continue
                    try:
                        bh = fetch(f'{mempool}/block-height/{h}').strip()
                        mr = json.loads(fetch(f'{mempool}/block/{bh}'))['merkle_root']
                        res.append((h, msg[::-1].hex() == mr))
                    except Exception as x: res.append((h, None))
                good = [h for h, ok in res if ok]; badb = [h for h, ok in res if ok is False]
                rep.add('C04', 'REFLECT', f'{v}: anchored in Bitcoin, replayed against the block headers', 'FAIL' if badb else 'PASS' if good else 'SKIP',
                        f'merkle root matches in block(s) {good}' + (f'; MISMATCH in {badb}' if badb else '') + ('' if good or badb else '; block source not reachable'))
        na = r.get('nostr_article')
        if not isinstance(na, dict):
            rep.add('C05', 'Dennis', f'{v}: signed (Nostr)', 'WARN', 'not signed yet')
        else:
            try:
                d = naddr_decode(na['naddr'])
                ok = d['author'] == signer and d['kind'] == 30023
                ev = f"author {d['author'][:8]} (signer {str(signer)[:8]}), kind {d['kind']}"
                if ok and live is not None:
                    try:
                        page = fetch('https://njump.me/' + na['naddr'])
                        has = r['about_sha256'] in page
                        # the viewer sometimes answers with an empty shell (seen from GitHub's runner, 2026-12-28): only a page that shows the article can fail this
                        if has or 'Knowledge record' in page: ok = ok and has; ev += ', article ' + ('holds' if has else 'does NOT hold') + ' the fingerprint'
                        else: ev += ', article not shown by the viewer this time (not checked)'
                    except Exception as x: ev += f', article not readable ({str(x)[:60]})'
                rep.add('C05', 'REFLECT', f'{v}: signed by his key, kind 30023', 'PASS' if ok else 'FAIL', ev)
            except Exception as x: rep.add('C05', 'REFLECT', f'{v}: signed', 'FAIL', f'naddr: {x}')
    # C06 nostr.json names the signer
    n = (R['nostr'].get('names') or {}).get('dennis')
    rep.add('C06', 'REFLECT', 'nostr.json names the signer key for dennis@proofbridge.nl', 'PASS' if n == signer else 'FAIL', f'{str(n)[:8]} vs {str(signer)[:8]}')
    # C11 rule sentences agree with the door's settings (one source: worker/wrangler.toml)
    V = R['vars']; lag = int(V.get('FREE_LAG', '1') or 1); bad = []
    mcp_page = R['rd']('mcp/index.html')
    if lag == 0 and 'version before the newest' in mcp_page: bad.append('/mcp/ says free use the version before the newest; FREE_LAG is 0')
    if lag >= 1 and 'Free sessions use the newest version' in mcp_page: bad.append('/mcp/ says free use the newest; FREE_LAG is ' + str(lag))
    pay = find_key(R['contract'], 'payment') or ''
    if lag == 0 and 'same, newest version' not in pay: bad.append('contract.json payment does not say free get the same, newest version')
    fs = V.get('FREE_SESSIONS')
    if fs and f'first {fs} sessions' not in pay and f'{fs} sessions' not in mcp_page: bad.append(f'FREE_SESSIONS {fs} not stated on /mcp/ or in contract.json')
    eur, per = V.get('LENS_PRICE_EUR'), V.get('CREDITS_PER_PAYMENT')
    if eur and per and not re.search(rf'{per} [^.]*?(?:€|EUR )\s?{eur}', mcp_page) and not re.search(rf'(?:€|EUR )\s?{eur}[^.]*?{per}', mcp_page):
        bad.append(f'/mcp/ does not state {per} sessions for EUR {eur}')
    rep.add('C11', 'REFLECT', 'sentences about free sessions, lag and price agree with the door settings', 'FAIL' if bad else 'PASS', '; '.join(bad) or f'FREE_LAG {lag}, FREE_SESSIONS {fs}, {per} for EUR {eur}')
    # C13 a fresh build gives the committed pages (dates aside)
    try:
        tmp = tempfile.mkdtemp(); dst = os.path.join(tmp, 'r')
        shutil.copytree(R['root'], dst, ignore=shutil.ignore_patterns('.git', 'node_modules', 'check-report'))
        b = subprocess.run([sys.executable, os.path.join(dst, 'src', 'build.py')], capture_output=True, text=True, cwd=dst)
        if b.returncode != 0: raise RuntimeError(b.stderr.strip()[-300:])
        norm = lambda s: re.sub(r'20\d\d-\d\d-\d\d', 'DATE', s)
        diff = []
        for f in ['index.html', 'index.md', 'agents/index.html', 'agents/index.md', 'offer.json', 'llms.txt', 'protocol/index.html', 'protocol/index.md']:
            a, c = os.path.join(R['root'], f), os.path.join(dst, f)
            if not os.path.exists(a): diff.append(f + ' (not committed)'); continue
            if norm(open(a, encoding='utf-8').read()) != norm(open(c, encoding='utf-8').read()): diff.append(f)
        shutil.rmtree(tmp, ignore_errors=True)
        rep.add('C13', 'REFLECT', 'a fresh build gives the committed pages (dates aside)', 'FAIL' if diff else 'PASS', ('differs: ' + ', '.join(diff)) if diff else '8 generated files equal')
    except Exception as x: rep.add('C13', 'REFLECT', 'a fresh build gives the committed pages', 'FAIL', f'build failed: {x}')
    # C15 no keys, no lens text in the repository
    hits = []
    try: files = subprocess.run(['git', 'ls-files'], cwd=R['root'], capture_output=True, text=True).stdout.split()
    except Exception: files = []
    for f in files:
        if f.endswith(('.webp', '.png', '.jpg', '.ots', '.zip', '.ico')) or f == 'check.py': continue
        try: t = open(os.path.join(R['root'], f), encoding='utf-8', errors='replace').read()
        except Exception: continue
        for name, pat in [('private key', r'-----BEGIN [A-Z ]*PRIVATE KEY-----'), ('nostr secret', r'\bnsec1[02-9ac-hj-np-z]{50,}'),
                          ('lens field marker', r'^\s*(at_play_when|not_when_and_neighbours|field_items):'), ('api token', r'\b(cf|CF)_?[A-Za-z0-9]{37,}\b')]:
            if re.search(pat, t, re.M): hits.append(f'{f}: {name}')
    rep.add('C15', 'REFLECT', 'no keys, secrets or lens text in the repository', 'FAIL' if hits else 'PASS', '; '.join(hits) or f'{len(files)} tracked files scanned')

def check_live(R, rep, ci=False, address=None):
    com = R['commitments']
    try: S = json.loads(fetch(DOOR + '/mcp/status?t=' + datetime.datetime.now().strftime('%H%M%S')))
    except Exception as x:
        rep.add('C07', 'REFLECT', 'door status readable', 'SKIP', str(x)[:200]); S = None
    if S:
        # C07 the deployed door is the door on GitHub
        live_com = [(c.get('version'), c.get('sha256')) for c in S.get('commitments', [])]
        repo_com = [(c['version'], c['sha256']) for c in com]
        same = S.get('door') == R['door_version'] and live_com == repo_com
        rep.add('C07', 'REFLECT', 'the live door runs the code on GitHub main (version and commitments)', 'PASS' if same else ('WARN' if ci else 'FAIL'),
                f"live {S.get('door')} with {len(live_com)} commitments, repo {R['door_version']} with {len(repo_com)}" + ('' if same else ' (not deployed yet?)'))
        # C08 every committed version is held; the newest committed is served
        vv = S.get('versions', {}); held = {h['version']: h['fingerprint'] for h in vv.get('held', [])}
        notheld = [c['version'] for c in com if c['version'] != 'v0' and held.get(c['version']) != c['sha256']]
        newest = (vv.get('newest') or {}); last = com[-1] if com else {}
        res = 'PASS' if not notheld and newest.get('fingerprint') == last.get('sha256') else 'WARN' if notheld == [last.get('version')] else 'FAIL'
        rep.add('C08', 'Dennis', 'every committed version is sealed and the newest is served', res,
                f"newest served {newest.get('version')} {str(newest.get('fingerprint'))[:8]}; committed but not sealed: {notheld or 'none'}")
        # C09 what the site says is served
        sn = find_key(R['contract'], 'served_now') or {}
        ok = sn.get('sha256') == newest.get('fingerprint')
        # between the commitment and the seal the site already names the new version while the door still serves the one before: a release under way, not an untruth that stays
        under_way = (not ok) and sn.get('sha256') == last.get('sha256') and notheld == [last.get('version')]
        rep.add('C09', 'REFLECT', 'served_now on the site equals what the door serves', 'PASS' if ok else 'WARN' if under_way else 'FAIL',
                f"site {sn.get('package')} {str(sn.get('sha256'))[:8]}, door {newest.get('version')} {str(newest.get('fingerprint'))[:8]}" + (' (release under way: committed, not sealed yet)' if under_way else ''))
        # C11b the door's own rule sentence follows its lag
        lag = int(R['vars'].get('FREE_LAG', '1') or 1)
        rule = vv.get('rule', '')
        ok = ('same, newest version' in rule) == (lag == 0)
        rep.add('C11', 'REFLECT', 'the door states the lag it runs', 'PASS' if ok else 'FAIL', rule[:120])
        # C10 lanes: a lane holding a released text must say so (derive, not declare)
        com_fp = {c['sha256']: c['version'] for c in com}; notes = []
        for name, L in (S.get('lanes') or {}).items():
            fp = (L.get('serves') or {}).get('fingerprint')
            if fp in com_fp and fp in held.values(): notes.append(f"{name}: holds {com_fp[fp]} (released) and is shown as a candidate")
        rep.add('C10', 'door desk', 'lanes show their true state', 'WARN' if notes else 'PASS', '; '.join(notes) or 'no released text shown as a candidate')
        # C17 hash what the door really serves (one load through a sandbox address; uncounted)
        if address:
            try:
                body = json.dumps({'jsonrpc': '2.0', 'id': 1, 'method': 'tools/call', 'params': {'name': 'lens_frame', 'arguments': {'newest': True}}}).encode()
                out = json.loads(fetch(f'{DOOR}/mcp/k/{address}', data=body, headers={'content-type': 'application/json', 'accept': 'application/json, text/event-stream'}))
                txt = out['result']['content'][0]['text']
                text = txt[txt.index('\n\n', txt.index('\nthis_reading: ')) + 2:]
                fpm = re.search(r'\nfingerprint: ([0-9a-f]{64})', txt).group(1)
                ok = sha(text.encode('utf-8')) == fpm == newest.get('fingerprint')
                rep.add('C17', 'REFLECT', 'the text the door serves hashes to its public fingerprint', 'PASS' if ok else 'FAIL', f'hash {sha(text.encode())[:8]}, named {fpm[:8]}')
            except Exception as x: rep.add('C17', 'REFLECT', 'the text the door serves hashes to its public fingerprint', 'SKIP', f'load failed: {str(x)[:120]}')
        else: rep.add('C17', 'REFLECT', 'the text the door serves hashes to its public fingerprint', 'SKIP', 'no sandbox address given (--address-file)')
    # C12 the live site is the site on GitHub
    diff, miss = [], []
    for f in LIVE_FILES:
        try:
            a = R['rd'](f, True); b = fetch(f'{SITE}/{f}'.replace('/index.html', '/'), binary=True)
            if sha(a) != sha(b):
                inj = [name for mark, name in [(b'/cdn-cgi/l/email-protection', 'Cloudflare email obfuscation'),
                                               (b'cloudflareinsights.com/beacon', 'Cloudflare Web Analytics beacon'),
                                               (b'/cdn-cgi/challenge-platform', 'Cloudflare bot script')] if mark in b and mark not in a]
                al, bl = a.decode(errors='replace').splitlines(), b.decode(errors='replace').splitlines()
                n = next((i for i, (x, y) in enumerate(zip(al, bl)) if x != y), min(len(al), len(bl)))
                live_line = re.sub(r'\s+', ' ', bl[n] if n < len(bl) else '(end)')[:90]
                why = f' (injected by {" and ".join(inj)})' if inj else f' (first difference at line {n + 1}, live: "{live_line}")'
                diff.append(f + why)
        except FileNotFoundError: pass
        except Exception as x: miss.append(f)
    res = 'PASS' if not diff and not miss else ('WARN' if ci or not diff else 'FAIL') if not miss or diff else 'SKIP'
    rep.add('C12', 'Dennis', 'the live site equals GitHub main (deployed)', res, ('differs: ' + ', '.join(diff) if diff else f'{len(LIVE_FILES) - len(miss)} files equal') + (f'; not readable: {", ".join(miss)}' if miss else ''))
    # C18 production has one page: interactiondesign.nl/mcp sends to proofbridge.nl/mcp/ (his 2026-12-07 12:11)
    try:
        code, loc = head_no_follow('https://interactiondesign.nl/mcp')
        ok = code in (301, 308) and (loc or '').startswith('https://proofbridge.nl/mcp/')
        rep.add('C18', 'Dennis', 'interactiondesign.nl/mcp is the same production page as proofbridge.nl/mcp (permanent redirect)',
                'PASS' if ok else ('WARN' if ci else 'FAIL'), f'{code} {loc or ""}'.strip() + ('' if ok else ' (interactiondesign not deployed yet?)'))
    except Exception as x: rep.add('C18', 'Dennis', 'interactiondesign.nl/mcp redirects to proofbridge.nl/mcp', 'SKIP', str(x)[:160])
    # C16 registry follows the door
    try:
        J = json.loads(fetch(REGISTRY)); latest = None
        for s in J.get('servers', []):
            srv = s.get('server', s); meta = json.dumps(s.get('_meta', {}))
            if srv.get('name') == 'nl.proofbridge/ux-lens' and '"isLatest": true' in meta: latest = srv.get('version')
        rep.add('C16', 'Dennis', 'the MCP Registry lists the door version as latest', 'PASS' if latest == R['door_version'] else 'WARN', f'registry {latest}, door {R["door_version"]}')
    except Exception as x: rep.add('C16', 'Dennis', 'the MCP Registry lists the door version', 'SKIP', str(x)[:160])

# ---------------------------------------------------------------- selftest: drift must be caught
def selftest(repo):
    R = read_repo(repo); fails = []
    def run(mut, expect_id):
        R2 = json.loads(json.dumps({k: v for k, v in R.items() if k not in ('rd',)}))
        R2['rd'] = R['rd']; mut(R2); rep = Report(); check_repo(R2, rep)
        got = [r for r in rep.rows if r['id'] == expect_id and r['result'] == 'FAIL']
        return bool(got)
    base = Report(); check_repo(R, base)
    pre = [r for r in base.rows if r['result'] == 'FAIL']
    print(('clean     ' if not pre else 'NOT CLEAN ') + 'the unchanged repository fails nothing' + ('' if not pre else ': ' + ', '.join(r['id'] for r in pre)))
    if pre: fails.append('baseline not clean, so a caught drift proves nothing')
    def m1(R2): R2['knowledge']['records'][-1]['about_sha256'] = '0' * 64
    def m2(R2): R2['knowledge']['records'][-1]['record_file_sha256'] = '0' * 64
    def m3(R2): R2['nostr']['names']['dennis'] = '0' * 64
    def m4(R2): R2['vars']['FREE_LAG'] = '1'
    def m5(R2):
        r = R2['knowledge']['records'][0]
        if isinstance(r.get('bitcoin_timestamp'), dict): r['bitcoin_timestamp']['state'] = 'anchored: Bitcoin block 1 attests the record'
    def m6(R2):
        for r in R2['knowledge']['records']:
            if isinstance(r.get('nostr_article'), dict): r['nostr_article']['naddr'] = r['nostr_article']['naddr'][:-1] + ('q' if r['nostr_article']['naddr'][-1] != 'q' else 'p'); break
    cases = [('C01 a record with a wrong fingerprint', m1, 'C01'), ('C02 a record file that does not match', m2, 'C02'),
             ('C06 nostr.json naming another key', m3, 'C06'), ('C11 a page sentence that contradicts the lag', m4, 'C11'),
             ('C04 an anchor claimed in a block the proof does not have', m5, 'C04'), ('C05 a broken signature address', m6, 'C05')]
    for name, mut, cid in cases:
        ok = run(mut, cid); print(('caught    ' if ok else 'MISSED    ') + name)
        if not ok: fails.append(name)
    # the OTS replay must reach the same digest it starts from, and a flipped byte must break the parse or the digest
    p = [f for f in os.listdir(os.path.join(repo, 'proof')) if f.endswith('.ots')]
    if p:
        b = open(os.path.join(repo, 'proof', p[0]), 'rb').read(); o = Ots(b)
        print(('caught    ' if o.attest else 'MISSED    ') + 'OTS parse finds attestations in ' + p[0])
        bb = bytearray(b); bb[len(OTS_MAGIC) + 2] ^= 0xff
        try: o2 = Ots(bytes(bb)); flip = o2.digest != o.digest
        except Exception: flip = True
        print(('caught    ' if flip else 'MISSED    ') + 'a flipped byte in the .ots digest')
        if not o.attest: fails.append('ots parse')
        if not flip: fails.append('ots flip')
    print('SELFTEST', 'PASS' if not fails else 'FAIL: ' + ', '.join(fails))
    return 0 if not fails else 1

# ---------------------------------------------------------------- report
def write(rep, out, R, args):
    os.makedirs(out, exist_ok=True)
    now = datetime.datetime.now(datetime.timezone.utc)
    head = subprocess.run(['git', 'rev-parse', 'HEAD'], cwd=R['root'], capture_output=True, text=True).stdout.strip()
    meta = {'when_utc': now.isoformat(timespec='seconds'), 'repo_commit': head, 'mode': 'ci' if args.ci else 'offline' if args.offline else 'full',
            'runner': os.environ.get('GITHUB_ACTIONS') and 'GitHub Actions' or os.uname().nodename, 'result': rep.worst()}
    stem = os.path.join(out, 'check-' + now.strftime('%Y%m%dT%H%M%SZ'))
    json.dump({'meta': meta, 'checks': rep.rows}, open(stem + '.json', 'w'), indent=2)
    L = [f"# Check of the knowledge signature process, {meta['when_utc']}", '',
         f"Result: **{meta['result']}** · repo commit {head[:7]} · mode {meta['mode']} · run on {meta['runner']}", '',
         'Read cold by a chair that did not build it (REASON). PASS true, WARN process debt, FAIL untrue or broken, SKIP not reachable.', '',
         '| | Check | Owner | Result | Evidence |', '|---|---|---|---|---|']
    L += [f"| {r['id']} | {r['what']} | {r['owner']} | {r['result']} | {r['evidence']} |" for r in rep.rows]
    open(stem + '.md', 'w').write('\n'.join(L) + '\n')
    if os.environ.get('GITHUB_ACTIONS'):   # the result readable in GitHub's own page and through its annotations, by any chair
        for r in rep.rows:
            if r['result'] in ('WARN', 'FAIL', 'SKIP'):
                lvl = 'error' if r['result'] == 'FAIL' else 'warning' if r['result'] == 'WARN' else 'notice'
                msg = (r['result'] + ' ' + r['what'] + ' :: ' + r['evidence']).replace('%', '%25').replace('\n', ' ')
                print(f"::{lvl} title={r['id']}::{msg}")
        print(f"::notice title=passed::" + ', '.join(sorted({r['id'] for r in rep.rows if r['result'] == 'PASS'})))
        print(f"::notice title=result::{meta['result']} on {head[:7]} ({len(rep.rows)} checks)")
        if os.environ.get('GITHUB_STEP_SUMMARY'): open(os.environ['GITHUB_STEP_SUMMARY'], 'a').write('\n'.join(L) + '\n')
    return stem + '.md', meta

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--repo', default=os.path.dirname(os.path.abspath(__file__)))
    ap.add_argument('--out', default=None); ap.add_argument('--ci', action='store_true'); ap.add_argument('--offline', action='store_true')
    ap.add_argument('--selftest', action='store_true'); ap.add_argument('--mempool', default='https://mempool.space/api')
    ap.add_argument('--address-file', default=os.path.expanduser('~/proofbridge/sandbox-address.txt'))
    a = ap.parse_args()
    if a.selftest: sys.exit(selftest(a.repo))
    R = read_repo(a.repo); rep = Report()
    check_repo(R, rep, mempool=None if a.offline else a.mempool, live=None if a.offline else True)
    if not a.offline:
        addr = open(a.address_file).read().strip() if os.path.exists(a.address_file) else None
        check_live(R, rep, ci=a.ci, address=addr)
    rep.rows.sort(key=lambda r: r['id'])
    path, meta = write(rep, a.out or os.path.join(a.repo, 'check-report'), R, a)
    for r in rep.rows: print(f"{r['result']:5} {r['id']} {r['what']} :: {r['evidence']}")
    print(f"\n{meta['result']}  report: {path}")
    sys.exit(1 if meta['result'] == 'FAIL' else 0)

if __name__ == '__main__': main()
