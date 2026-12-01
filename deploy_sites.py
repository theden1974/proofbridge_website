#!/usr/bin/env python3
"""Put interactiondesign.nl and proofbridge.nl live from GitHub, in one command. REFLECT chair, 2026-12-01.

His words (14:05): "Can you create a commit script for both?" With his deploy route (option 1, 2026-11-30): GitHub is the record,
this script on his Mac is the only way anything goes live. Nothing runs unless he runs it.

  python3 ~/proofbridge/deploy_sites.py            both sites
  python3 ~/proofbridge/deploy_sites.py interactiondesign
  python3 ~/proofbridge/deploy_sites.py proofbridge
  python3 ~/proofbridge/deploy_sites.py --dry      show what would go up, upload nothing
  python3 ~/proofbridge/deploy_sites.py --door     also deploy the door (worker proofbridge-send) from the proofbridge repository

Each run: fetches the newest commit of each repository from GitHub (public, no login), shows which commit it is,
builds a clean copy without scripts, sources or repository files, uploads it to its Cloudflare Pages project, and reads the site back.
The Cloudflare key is read from ~/proofbridge/cf-token.txt inside the command and never printed.
"""
import os, shutil, subprocess, sys, urllib.request

HOME = os.path.expanduser('~/proofbridge')
TOKEN = os.path.join(HOME, 'cf-token.txt')
SITES = {
    'interactiondesign': {'repo': 'https://github.com/theden1974/interactiondesign', 'project': 'interactiondesign', 'url': 'https://interactiondesign.nl/'},
    'proofbridge': {'repo': 'https://github.com/theden1974/proofbridge_website', 'project': 'proofbridge', 'url': 'https://proofbridge.nl/'},
}
SKIP_DIRS = {'.git', '.github', 'src', 'worker', 'build', 'node_modules'}
SKIP_FILES = {'.gitignore', '.DS_Store'}
def skip_file(n): return n in SKIP_FILES or n.endswith(('.py', '.sh')) or n.startswith(('BRANDBOOK', 'README'))

def run(cmd, **kw): return subprocess.run(cmd, check=True, **kw)
def say(*a): print(*a, flush=True)

def fetch(name, s):
    path = os.path.join(HOME, 'sites', name)
    if not os.path.isdir(os.path.join(path, '.git')):
        os.makedirs(os.path.dirname(path), exist_ok=True)
        run(['git', 'clone', '-q', s['repo'], path])
    else:
        run(['git', '-C', path, 'fetch', '-q', 'origin'])
        run(['git', '-C', path, 'reset', '-q', '--hard', 'origin/HEAD'])
    head = subprocess.run(['git', '-C', path, 'log', '-1', '--format=%h  %ci  %s'], capture_output=True, text=True).stdout.strip()
    return path, head

def stage(name, path):
    out = os.path.join(HOME, 'build', name)
    shutil.rmtree(out, ignore_errors=True); os.makedirs(out)
    files = 0
    for root, dirs, fs in os.walk(path):
        rel = os.path.relpath(root, path)
        dirs[:] = [d for d in dirs if not (rel == '.' and d in SKIP_DIRS) and d not in {'.git', 'node_modules'}]
        for f in fs:
            if skip_file(f): continue
            dst = os.path.join(out, rel, f); os.makedirs(os.path.dirname(dst), exist_ok=True)
            shutil.copy2(os.path.join(root, f), dst); files += 1
    return out, files

def env():
    if not os.path.exists(TOKEN): sys.exit('STOP: no key at ~/proofbridge/cf-token.txt')
    e = dict(os.environ); e['CLOUDFLARE_API_TOKEN'] = open(TOKEN).read().strip(); return e

def check(url):
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers={'Cache-Control': 'no-cache'}), timeout=20) as r: return r.status
    except Exception as x: return str(x)

def main():
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    dry, door = '--dry' in sys.argv, '--door' in sys.argv
    names = args or list(SITES)
    for n in names:
        if n not in SITES: sys.exit(f'STOP: unknown site {n} (interactiondesign or proofbridge)')
    e = None if dry else env()
    for n in names:
        s = SITES[n]
        path, head = fetch(n, s)
        out, files = stage(n, path)
        say(f'\n{n}: GitHub commit {head}\n  clean copy: {files} files in {out}')
        if dry: continue
        run(['npx', '--yes', 'wrangler@4', 'pages', 'deploy', out, '--project-name', s['project'], '--commit-dirty=true'], env=e)
        say(f"  live check {s['url']}: {check(s['url'])}")
    if door and not dry:
        w = os.path.join(HOME, 'sites', 'proofbridge', 'worker')
        if not os.path.isdir(w): fetch('proofbridge', SITES['proofbridge'])
        say('\ndoor: deploying the worker from the proofbridge repository ...')
        run(['npm', 'ci', '--silent'], cwd=w)
        run(['npx', 'wrangler', 'deploy'], cwd=w, env=e)
        say('  door status: https://proofbridge-send.dennis-f79.workers.dev/mcp/status')
    say('\nDone.' if not dry else '\nDry run: nothing was uploaded.')

main()
