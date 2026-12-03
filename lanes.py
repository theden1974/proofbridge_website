#!/usr/bin/env python3
"""The DTAP lanes of the door: put a candidate on T, accept it to A, read what each lane serves. REFLECT desk, 2026-12-03.

His words (14:35): "I need a DTAP street. Development (artifact and this session). Testing (/sandbox) Acceptation
(/sandbox_acceptation) ... only production versions are pushed to free and paid." (14:47): "Proceed step for step and stop per
step." Each command below is one move, and each move is his word (HANDOVER-REASON-to-REFLECT-2026-12-03, point 3g).

Run on his Mac, from this folder (the proofbridge kit):

  python3 lanes.py test --text <candidate.md> [--note "<one line>"]
      puts the candidate on lane T (/sandbox): the text and its sha256 in the door's sealed place under 'lane:t'.
      Production is not touched. Reads the door back.
  python3 lanes.py accept --fingerprint <sha256 you tested on T>
      copies what lane T holds to lane A (/sandbox_acceptation), only when T holds exactly that fingerprint: the text you
      tested is the text accepted, byte for byte. Reads the door back.
  python3 lanes.py clear t|a
      empties a lane (it then serves nothing). The candidate's own file stays where it is.
  python3 lanes.py status
      what each lane serves (fingerprint, when placed), read from the door; no text.

To production stays release.py: its `prepare` refuses a text whose fingerprint is not the one on lane A.
Secrets: the Cloudflare key is read from ~/proofbridge/cf-token.txt inside the command and never printed.
"""
import argparse, datetime, hashlib, json, os, re, subprocess, sys, tempfile, time, urllib.request

KIT = os.path.dirname(os.path.abspath(__file__)); WORKER = os.path.join(KIT, 'worker')
DOOR = 'https://proofbridge-send.dennis-f79.workers.dev'
TOKEN = os.path.expanduser('~/proofbridge/cf-token.txt')
NAMES = {'t': 'test', 'a': 'acceptance'}

def say(*a): print(*a, flush=True)
def stop(msg): say('STOP: ' + msg); sys.exit(1)
def sha(b): return hashlib.sha256(b).hexdigest()
def now(): return datetime.datetime.now(datetime.timezone.utc).isoformat(timespec='seconds')

def cf_env():
    if not os.path.exists(TOKEN): stop('no key at ~/proofbridge/cf-token.txt')
    e = dict(os.environ); e['CLOUDFLARE_API_TOKEN'] = open(TOKEN).read().strip(); return e

def get(url):
    try:
        req = urllib.request.Request(url, headers={'User-Agent': 'proofbridge-lanes/1', 'Cache-Control': 'no-cache'})
        with urllib.request.urlopen(req, timeout=20) as r: return json.loads(r.read().decode())
    except Exception as first:
        r = subprocess.run(['curl', '-sS', '--fail', '-m', '20', url], capture_output=True, text=True)
        if r.returncode == 0: return json.loads(r.stdout)
        raise RuntimeError(f'python: {first}; curl: {r.stderr.strip()}')

def sealed_place(env):
    """the door's sealed place (the same namespace release.py uses): id from ~/proofbridge/agent-layer-id.txt, or by name"""
    f = os.path.expanduser('~/proofbridge/agent-layer-id.txt')
    if os.path.exists(f):
        x = open(f).read().strip()
        if re.fullmatch(r'[0-9a-f]{32}', x): return x
    lst = subprocess.run(['npx', 'wrangler', 'kv', 'namespace', 'list'], cwd=WORKER, env=env, check=True, capture_output=True, text=True).stdout
    allns = json.loads(lst[lst.index('['):]); key = lambda t: re.sub(r'[^a-z]', '', t.lower())
    ns = [n for n in allns if 'agentlayer' in key(n.get('title', ''))]
    if len(ns) > 1: ns = [n for n in ns if 'proofbridge' in key(n.get('title', ''))] or ns
    if len(ns) != 1: stop('could not tell which namespace is the door\'s sealed place; put its id in ~/proofbridge/agent-layer-id.txt')
    return ns[0]['id']

def npm(env):
    if not os.path.isdir(os.path.join(WORKER, 'node_modules')): subprocess.run(['npm', 'ci', '--silent'], cwd=WORKER, check=True)

def put(env, nsid, key, value):
    p = os.path.join(tempfile.mkdtemp(), 'lane.json')
    json.dump(value, open(p, 'w', encoding='utf-8'), ensure_ascii=False)
    subprocess.run(['npx', 'wrangler', 'kv', 'key', 'put', key, '--path', p, '--namespace-id', nsid, '--remote'], cwd=WORKER, env=env, check=True)
    os.remove(p)

def lanes_now():
    try: return get(DOOR + '/mcp/status?t=' + str(int(time.time()))).get('lanes')
    except Exception as x: say('   (reading the door: ' + str(x)[:300] + ')'); return None

def read_back(lane, fp):
    say('reading the door back (it refreshes within a minute) ...'); time.sleep(65)
    L = lanes_now()
    if L is None: say('   could not read the door: run  python3 lanes.py status  in a minute'); return
    s = (L.get(NAMES[lane]) or {}).get('serves') or {}
    got = s.get('fingerprint')
    say(f"   lane {lane.upper()} serves: {got or 'nothing'}  {'OK' if got == fp else 'NOT YET (or the door is not 0.9.0): run  python3 lanes.py status  again in a minute'}")

def test(a):
    text = open(a.text, 'rb').read()
    try: s = text.decode('utf-8')
    except UnicodeDecodeError: stop('the candidate is not UTF-8 text')
    fp = sha(text); env = cf_env(); npm(env); nsid = sealed_place(env)
    say(f'placing the candidate on lane T: fingerprint {fp} ({len(text)} bytes) ...')
    put(env, nsid, 'lane:t', {'lane': 't', 'fingerprint': fp, 'text': s, 'placed': now(), 'note': (a.note or '').strip()})
    read_back('t', fp)

def accept(a):
    fp = a.fingerprint.strip().lower()
    if not re.fullmatch(r'[0-9a-f]{64}', fp): stop('--fingerprint is the 64 hex characters you tested on T')
    env = cf_env(); npm(env); nsid = sealed_place(env)
    r = subprocess.run(['npx', 'wrangler', 'kv', 'key', 'get', 'lane:t', '--namespace-id', nsid, '--remote'], cwd=WORKER, env=env, capture_output=True, text=True)
    if r.returncode: stop('could not read lane T from the sealed place; nothing was moved')
    try: v = json.loads(r.stdout)
    except Exception: stop('lane T holds no candidate; nothing was moved')
    if not isinstance(v.get('text'), str): stop('lane T holds no candidate; nothing was moved')
    real = sha(v['text'].encode('utf-8'))
    if v.get('fingerprint') != fp or real != fp:
        stop(f'lane T holds {real[:12]}, not the {fp[:12]} you name; nothing was moved (a text that differs by one byte is a new candidate and starts at T)')
    say(f'accepting {fp} from lane T to lane A ...')
    put(env, nsid, 'lane:a', {'lane': 'a', 'fingerprint': fp, 'text': v['text'], 'placed': now(), 'note': v.get('note', ''), 'tested_on_t': v.get('placed')})
    read_back('a', fp)

def clear(a):
    lane = a.lane
    env = cf_env(); npm(env); nsid = sealed_place(env)
    say(f'emptying lane {lane.upper()} ...')
    put(env, nsid, 'lane:' + lane, {'lane': lane, 'cleared': now()})
    say('   done; the lane serves nothing within a minute.')

def status(a):
    L = lanes_now()
    if L is None: stop('could not read the door status')
    for k in ('test', 'acceptance'):
        x = L.get(k) or {}; s = x.get('serves')
        say(f"lane {x.get('lane', '?')} ({k}, {x.get('path', '')}): " + (f"{s['fingerprint']}  placed {s.get('placed')}" + (f"  tested on T {s['tested_on_t']}" if s.get('tested_on_t') else '') if s else 'nothing'))

p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
sp = p.add_subparsers(dest='cmd', required=True)
x = sp.add_parser('test'); x.add_argument('--text', required=True); x.add_argument('--note')
x = sp.add_parser('accept'); x.add_argument('--fingerprint', required=True)
x = sp.add_parser('clear'); x.add_argument('lane', choices=['t', 'a'])
sp.add_parser('status')
if __name__ == '__main__':
    a = p.parse_args()
    {'test': test, 'accept': accept, 'clear': clear, 'status': status}[a.cmd](a)
