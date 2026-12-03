#!/usr/bin/env python3
"""Release a new UX lens version, from text to signed knowledge record. REFLECT chair, 2026-11-29.

His words (23:17): "Write down this process, record it, optimise it, and if possible automate it when a new lens is available."
His rulings it follows: free sessions get the version one behind, paid and agents the newest (20:30); a change note and a
proof-of-fact fingerprint per version (20:30); not your keys, not your knowledge: the Nostr signature is made by him, with his
key, in his own app; nothing here touches his nsec.

Run on his Mac, from this folder (the proofbridge kit). Four commands, each one his word:

  python3 release.py prepare v5 --text <lens.txt> --note "<change note>" [--proof <proof file> | --proof-sha256 <hex>]
      (or --text-sha256 <hex> in place of --text: the public part only, without the text; the REFLECT chair uses this in the
      GitHub copy, so the text never leaves his Mac; then `seal` places the text)
      fingerprints the text, writes the door's commitment, the sealed value, the knowledge record, the knowledge list,
      the agent files, stamps the record in Bitcoin (when the `ots` tool is installed), builds the site. Changes nothing online.
  python3 release.py go v5 [--site]
      puts it online in the only safe order: door first (commitment), then the text in the sealed place; reads the door back.
      --site also deploys the site (needs Pages permission on the key; otherwise upload the zip by hand).
  python3 release.py seal v5 --text <lens.txt>
      after the door with the commitment is live (deploy_sites.py --door): checks the text against the committed fingerprint,
      puts it in the sealed place, reads the door back. (Route of 2026-12-03: GitHub is the record.)
  python3 release.py signed v5 --naddr <naddr1...>
      after he posted the record as an article from his own Nostr app: fills the article into the knowledge list, rebuilds the site.
  python3 release.py upgrade
      a few hours later: upgrades every pending Bitcoin timestamp (needs `ots`), rebuilds the site.

Since 2026-12-03 (the DTAP street): `prepare` releases only the text on lane A (/sandbox_acceptation), the candidate he tested on
lane T and accepted with lanes.py; any other text stops there.

Secrets: the Cloudflare key is read from ~/proofbridge/cf-token.txt inside the command and never printed. Nothing else secret is used.
"""
import argparse, hashlib, json, os, re, shutil, subprocess, sys, urllib.request, zipfile, datetime

KIT = os.path.dirname(os.path.abspath(__file__))
WORKER = os.path.join(KIT, 'worker'); MCP = os.path.join(WORKER, 'src', 'mcp.js')
KNOW = os.path.join(KIT, 'knowledge.json'); PROOF = os.path.join(KIT, 'proof'); CONTRACT = os.path.join(KIT, 'src', 'contract.json')
BUILD = os.path.join(KIT, 'build'); ZIP_OUT = os.path.expanduser('~/capture-inbox/site-copies/proofbridge_website-site.zip')
DOOR = 'https://proofbridge-send.dennis-f79.workers.dev'
TOKEN = os.path.expanduser('~/proofbridge/cf-token.txt')
EXCLUDE_TOP = {'.git', 'src', 'worker', 'build', '.github', 'node_modules'}

def sha(b): return hashlib.sha256(b).hexdigest()
def say(*a): print(*a, flush=True)
def stop(msg): say('STOP: ' + msg); sys.exit(1)
def today(): return datetime.date.today().isoformat()

def commitments():
    s = open(MCP, encoding='utf-8').read()
    block = s[s.index('const COMMITMENTS = ['):s.index('];', s.index('const COMMITMENTS = ['))]
    return s, [(m.group(1), m.group(2)) for m in re.finditer(r"version: '([^']+)', sha256: '([0-9a-f]{64})'", block)]

def door_version():
    return re.search(r"const DOOR_VERSION = '([^']+)'", open(MCP, encoding='utf-8').read()).group(1)

def js(s): return s.replace('\\', '\\\\').replace("'", "\\'")

def record_text(v, fp, prev_v, prev_fp, note, proof):
    return f"""# Knowledge record: UX lens {v}

What: the UX lens of Dennis Jansen, version {v}. The text the door at proofbridge.nl serves to people's AIs and to agents. The text itself is not public; this record is.

Fingerprint (SHA-256 of the text): {fp}
Previous version: {prev_v}, SHA-256 {prev_fp}
Committed: {today()}
Change note: {note}
Proof of fact: {('SHA-256 ' + proof + ' (the proof itself stays in the back end)') if proof else 'not given for this version.'}

Where it is served: {DOOR} (people: /mcp, agents: /lens). Free version check: /lens/version.

How to check, without trusting anyone:
1. The SHA-256 of the text the door serves equals the fingerprint above (every load names its fingerprint).
2. This record is signed by the Nostr key that proofbridge.nl names for dennis@proofbridge.nl.
3. This record carries a Bitcoin timestamp (OpenTimestamps): proof it existed at that moment, secured by Bitcoin's proof of work.

Not your keys, not your knowledge.
"""

def build_site():
    subprocess.run([sys.executable, os.path.join(KIT, 'src', 'build.py')], check=True, stdout=subprocess.DEVNULL)
    stage = os.path.join(BUILD, 'site')
    shutil.rmtree(stage, ignore_errors=True); os.makedirs(stage)
    for name in os.listdir(KIT):
        if name in EXCLUDE_TOP or name.endswith('.py') or name.startswith('BRANDBOOK') or name.startswith('README'): continue
        src = os.path.join(KIT, name)
        (shutil.copytree if os.path.isdir(src) else shutil.copy2)(src, os.path.join(stage, name))
    os.makedirs(os.path.dirname(ZIP_OUT), exist_ok=True)
    with zipfile.ZipFile(ZIP_OUT, 'w', zipfile.ZIP_DEFLATED) as z:
        for root, _, files in os.walk(stage):
            for f in files:
                p = os.path.join(root, f); z.write(p, os.path.relpath(p, stage))
    return stage

def ots(path):
    if not shutil.which('ots'): return False
    subprocess.run(['ots', 'stamp', path], check=True)
    return os.path.exists(path + '.ots')

def cf_env():
    if not os.path.exists(TOKEN): stop('no key at ~/proofbridge/cf-token.txt (make one: My Profile > API Tokens > Edit Cloudflare Workers, zone interactiondesign.nl).')
    e = dict(os.environ); e['CLOUDFLARE_API_TOKEN'] = open(TOKEN).read().strip(); return e

def get(url):
    # Python on a Mac often lacks the certificate store, and some sites refuse Python's default name: try with a plain
    # browser-like name first, then fall back to the Mac's own curl (system certificates). Says why when both fail.
    try:
        req = urllib.request.Request(url, headers={'User-Agent': 'proofbridge-release/1 (+https://proofbridge.nl/proof/)', 'Cache-Control': 'no-cache'})
        with urllib.request.urlopen(req, timeout=20) as r: return json.loads(r.read().decode())
    except Exception as first:
        r = subprocess.run(['curl', '-sS', '--fail', '-m', '20', url], capture_output=True, text=True)
        if r.returncode == 0: return json.loads(r.stdout)
        raise RuntimeError(f'python: {first}; curl: {r.stderr.strip()}')

def agent_layer(env):
    """The door's sealed place. wrangler made it on the first deploy and named it itself (e.g. proofbridge-send-agent-layer),
    so match the name loosely; the id can also be given in ~/proofbridge/agent-layer-id.txt. Stops, naming what it saw, when unsure."""
    f = os.path.expanduser('~/proofbridge/agent-layer-id.txt')
    if os.path.exists(f):
        x = open(f).read().strip()
        if re.fullmatch(r'[0-9a-f]{32}', x): return x
    lst = subprocess.run(['npx', 'wrangler', 'kv', 'namespace', 'list'], cwd=WORKER, env=env, check=True, capture_output=True, text=True).stdout
    allns = json.loads(lst[lst.index('['):])
    key = lambda t: re.sub(r'[^a-z]', '', t.lower())
    ns = [n for n in allns if 'agentlayer' in key(n.get('title', ''))]
    if len(ns) > 1: ns = [n for n in ns if 'proofbridge' in key(n.get('title', ''))] or ns
    if len(ns) != 1:
        say('   namespaces seen: ' + ', '.join(f"{n.get('title')} ({n.get('id', '')[:8]})" for n in allns))
        stop('could not tell which namespace is the door\'s sealed place; nothing was placed. Put its id (Workers KV in the dashboard) in ~/proofbridge/agent-layer-id.txt and run again.')
    say(f"   sealed place: {ns[0]['title']} ({ns[0]['id'][:8]})")
    return ns[0]['id']

# ---------------------------------------------------------------- prepare
def prepare(a):
    v = a.version
    if not re.fullmatch(r'v\d+', v): stop('a version is v and a number, e.g. v5')
    if a.text:
        text = open(a.text, 'rb').read()
        try: text.decode('utf-8')
        except UnicodeDecodeError: stop('the lens text is not UTF-8 text')
        fp = sha(text)
    else:
        if not re.fullmatch(r'[0-9a-f]{64}', a.text_sha256): stop('--text-sha256 is 64 hex characters')
        text, fp = None, a.text_sha256
    # the DTAP street (his 2026-12-03 14:35, "only production versions are pushed to free and paid"): only the text on lane A
    # (/sandbox_acceptation), the one he tested on T and accepted, can be released; one byte different is a new candidate at T
    try: acc = (((get(DOOR + '/mcp/status').get('lanes') or {}).get('acceptance') or {}).get('serves') or {}).get('fingerprint')
    except Exception as x: stop('could not read lane A from the door (' + str(x)[:200] + '); nothing was prepared')
    if acc != fp: stop(f'this text ({fp[:12]}) is not the candidate on lane A ({(acc or "nothing")[:12]}): a release goes through T and A first (lanes.py); nothing was prepared')
    src, have = commitments()
    if any(x == v for x, _ in have): stop(f'{v} is already committed in the door')
    if any(f == fp for _, f in have): stop('this exact text is already committed under another version')
    real = [(x, f) for x, f in have if x != 'v0']; prev_v, prev_fp = (real or have)[-1]
    proof = None
    if a.proof: proof = sha(open(a.proof, 'rb').read())
    elif a.proof_sha256:
        if not re.fullmatch(r'[0-9a-f]{64}', a.proof_sha256): stop('--proof-sha256 is 64 hex characters')
        proof = a.proof_sha256
    note = a.note.strip()
    if not note: stop('a change note is required (his ruling 2026-11-29 20:30)')

    # 1. the door's public commitment (served only after deploy)
    line = f"  {{ version: '{v}', sha256: '{fp}', committed: '{today()}', where: 'the door\\'s sealed place; the text is not public', note: '{js(note)}', proof_sha256: {repr(proof) if proof else 'null'} }},\n"
    i = src.index('];', src.index('const COMMITMENTS = ['))
    open(MCP, 'w', encoding='utf-8').write(src[:i] + line + src[i:])
    # 2. the sealed value (goes to KV key cd:<v> in `go`)
    if text is not None:
        os.makedirs(os.path.join(BUILD, v), exist_ok=True)
        json.dump({'version': v, 'text': text.decode('utf-8')}, open(os.path.join(BUILD, v, 'kv-value.json'), 'w', encoding='utf-8'), ensure_ascii=False)
    # 3. the knowledge record, in the site and next to the release
    rec = record_text(v, fp, prev_v, prev_fp, note, proof)
    os.makedirs(PROOF, exist_ok=True)
    rp = os.path.join(PROOF, f'record-ux-lens-{v}.md'); open(rp, 'w', encoding='utf-8').write(rec)
    stamped = ots(rp)
    # 4. the knowledge list
    K = json.load(open(KNOW, encoding='utf-8'))
    K['records'] = [r for r in K['records'] if r['id'] != f'ux-lens-{v}']
    K['records'].append({'id': f'ux-lens-{v}', 'title': f'Knowledge record: UX lens {v}', 'about_sha256': fp, 'previous_sha256': prev_fp,
        'committed': today(), 'note': note, 'proof_sha256': proof,
        'record_file': f'https://proofbridge.nl/proof/record-ux-lens-{v}.md', 'record_file_sha256': sha(rec.encode('utf-8')),
        'nostr_article': 'pending: to be posted from the key above',
        'bitcoin_timestamp': ({'ots': f'https://proofbridge.nl/proof/record-ux-lens-{v}.md.ots', 'stamped_sha256': sha(rec.encode('utf-8')), 'made': today(), 'state': 'submitted to OpenTimestamps calendars; upgrade with: python3 release.py upgrade'} if stamped else 'pending: OpenTimestamps proof of the record file')})
    json.dump(K, open(KNOW, 'w', encoding='utf-8'), indent=2, ensure_ascii=False)
    # 5. agent files: the version served
    C = json.load(open(CONTRACT, encoding='utf-8'))
    C['exists'][0]['served_now'] = {'door': door_version(), 'package': v, 'sha256': fp, 'read_on': today()}
    json.dump(C, open(CONTRACT, 'w', encoding='utf-8'), indent=2, ensure_ascii=False)
    build_site()
    # copy the record to the release folder for posting
    out = os.path.expanduser(f'~/capture-inbox/lens-releases/{v}'); os.makedirs(out, exist_ok=True)
    shutil.copy2(rp, out)
    if stamped: shutil.copy2(rp + '.ots', out)
    try: subprocess.run(['pbcopy'], input=rec.encode('utf-8'), check=True); clip = ' (its text is on your clipboard)'
    except Exception: clip = ''
    say(f'\nPrepared {v}. Fingerprint {fp}. Previous {prev_v}. Nothing is online yet.')
    say(f'Record: {out}/record-ux-lens-{v}.md{clip}')
    say('Bitcoin timestamp: ' + ('made (record-ux-lens-%s.md.ots).' % v if stamped else 'drag the record file onto opentimestamps.org and save the .ots next to it in proof/ and in the release folder.'))
    if text is None: say(f'\nNext (GitHub route): commit and push; then on his Mac  python3 ~/proofbridge/deploy_sites.py --door  and  python3 release.py seal {v} --text <lens file>')
    else: say(f'\nNext:  python3 release.py go {v}')

# ---------------------------------------------------------------- go
def go(a):
    v = a.version; kv = os.path.join(BUILD, v, 'kv-value.json')
    if not os.path.exists(kv): stop(f'run prepare {v} first')
    _, have = commitments()
    if not any(x == v for x, _ in have): stop(f'{v} is not committed in the door file')
    env = cf_env()
    if not os.path.isdir(os.path.join(WORKER, 'node_modules')): subprocess.run(['npm', 'ci'], cwd=WORKER, check=True)
    say('1/3 deploying the door (the commitment goes public first) ...')
    subprocess.run(['npx', 'wrangler', 'deploy'], cwd=WORKER, env=env, check=True)
    say('2/3 placing the text in the sealed place ...')
    nsid = agent_layer(env)
    subprocess.run(['npx', 'wrangler', 'kv', 'key', 'put', f'cd:{v}', '--path', kv, '--namespace-id', nsid, '--remote'], cwd=WORKER, env=env, check=True)
    if a.site:
        say('   deploying the site ...')
        r = subprocess.run(['npx', 'wrangler', 'pages', 'deploy', os.path.join(BUILD, 'site'), '--project-name', 'proofbridge', '--commit-dirty=true'], cwd=WORKER, env=env)
        if r.returncode: say('   the site was not deployed (the key may lack Pages permission): upload %s by hand.' % ZIP_OUT)
    say('3/3 reading the door back (it refreshes within a minute) ...')
    import time; time.sleep(65)
    s = get(DOOR + '/lens/version?t=' + str(int(time.time())))
    n = s['newest']; ok = n['version'] == v
    say(f"   newest served: {n['version']} {n['fingerprint'][:12]}  {'OK' if ok else 'NOT YET: check the status again in a minute'}")
    if not a.site: say(f'\nUpload the site: {ZIP_OUT}')
    say(f'Then post the record as an article from your Nostr app (title "Knowledge record: UX lens {v}", topics knowledgesignature, uxlens, proofbridge),')
    say(f'copy its link and run:  python3 release.py signed {v} --naddr <naddr1...>')

# ---------------------------------------------------------------- seal
def seal(a):
    v = a.version
    text = open(a.text, 'rb').read()
    try: text.decode('utf-8')
    except UnicodeDecodeError: stop('the lens text is not UTF-8 text')
    fp = sha(text)
    _, have = commitments()
    c = dict(have).get(v)
    if not c: stop(f'{v} is not committed in the door file of this copy')
    if c != fp: stop(f'this text is not the committed {v}: it has fingerprint {fp[:12]}, the commitment says {c[:12]}')
    live = DOOR_COMMITTED(v)
    if live is None: stop('could not read the door status (' + DOOR + '/mcp/status); nothing was placed')
    if not live: stop(f'the live door does not list {v} yet: run  python3 ~/proofbridge/deploy_sites.py --door  first; nothing was placed')
    env = cf_env()
    if not os.path.isdir(os.path.join(WORKER, 'node_modules')): subprocess.run(['npm', 'ci', '--silent'], cwd=WORKER, check=True)
    import tempfile, time
    kv = os.path.join(tempfile.mkdtemp(), 'kv-value.json')
    json.dump({'version': v, 'text': text.decode('utf-8')}, open(kv, 'w', encoding='utf-8'), ensure_ascii=False)
    say(f'1/2 placing {v} ({fp[:12]}) in the sealed place ...')
    nsid = agent_layer(env)
    subprocess.run(['npx', 'wrangler', 'kv', 'key', 'put', f'cd:{v}', '--path', kv, '--namespace-id', nsid, '--remote'], cwd=WORKER, env=env, check=True)
    os.remove(kv)
    say('2/2 reading the door back (it refreshes within a minute) ...')
    time.sleep(65)
    s = get(DOOR + '/lens/version?t=' + str(int(time.time())))
    n, f = s['newest'], s.get('free_sessions_get') or {}
    ok = n['version'] == v and n['fingerprint'] == fp
    say(f"   newest: {n['version']} {n['fingerprint'][:12]}   free sessions get: {f.get('version')} {str(f.get('fingerprint',''))[:12]}   {'OK' if ok else 'NOT YET: run  curl -s ' + DOOR + '/lens/version  again in a minute'}")

def DOOR_COMMITTED(v):
    try: return any(c.get('version') == v for c in get(DOOR + '/mcp/status').get('commitments', []))
    except Exception as x: say('   (reading the door: ' + str(x)[:300] + ')'); return None

# ---------------------------------------------------------------- signed
def signed(a):
    if not a.naddr.startswith('naddr1'): stop('the article link starts with naddr1')
    K = json.load(open(KNOW, encoding='utf-8'))
    r = next((r for r in K['records'] if r['id'] == f'ux-lens-{a.version}'), None)
    if not r: stop(f'no record for {a.version}')
    r['nostr_article'] = {'naddr': a.naddr, 'view': 'https://njump.me/' + a.naddr, 'recorded': today(), 'kind': 30023}
    json.dump(K, open(KNOW, 'w', encoding='utf-8'), indent=2, ensure_ascii=False)
    build_site(); say(f'Filled. Upload the site again: {ZIP_OUT}')

# ---------------------------------------------------------------- upgrade
def upgrade(a):
    if not shutil.which('ots'): stop('the ots tool is not installed: drop each record and its .ots on opentimestamps.org and save the upgraded .ots over the old one, in proof/.')
    for f in sorted(os.listdir(PROOF)):
        if f.endswith('.ots'): subprocess.run(['ots', 'upgrade', os.path.join(PROOF, f)])
    build_site(); say(f'Upgraded where Bitcoin has anchored them. Upload the site: {ZIP_OUT}')

p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
sp = p.add_subparsers(dest='cmd', required=True)
x = sp.add_parser('prepare'); x.add_argument('version'); t = x.add_mutually_exclusive_group(required=True); t.add_argument('--text'); t.add_argument('--text-sha256'); x.add_argument('--note', required=True)
g = x.add_mutually_exclusive_group(); g.add_argument('--proof'); g.add_argument('--proof-sha256')
x = sp.add_parser('go'); x.add_argument('version'); x.add_argument('--site', action='store_true')
x = sp.add_parser('seal'); x.add_argument('version'); x.add_argument('--text', required=True)
x = sp.add_parser('signed'); x.add_argument('version'); x.add_argument('--naddr', required=True)
sp.add_parser('upgrade')
a = p.parse_args()
{'prepare': prepare, 'go': go, 'seal': seal, 'signed': signed, 'upgrade': upgrade}[a.cmd](a)
