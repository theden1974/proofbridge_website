#!/usr/bin/env python3
"""grok-video: make a short video (e.g. a cinemagraph from a still) with Grok Imagine (xAI).

  python3 tools/grok-video.py --prompt "..." --beeld pad/naar/still.png
                              [--model grok-imagine-video] [--duur 6] [--resolutie 720p]
                              [--uit beeld/] [--env pad/naar/.env.local]

Same rules as tools/grok-beeld.py: the key only from .env.local (XAI_API_KEY=...), never printed;
model, length and estimated cost shown first, then "doorgaan? (j/n)".
API as in the xAI reference (docs.x.ai, read 2026-12-04): POST /v1/videos/generations with model, prompt,
duration (1-15), resolution (480p/720p/1080p) and image {url} (a base64 data URL is accepted; the
video then takes the still's aspect ratio); answer {request_id}; poll GET /v1/videos/{request_id}
until status is done or failed; video.url is temporary; usage.cost_in_usd_ticks gives the cost.
Saved as MP4 (date-time-slug.mp4) with the prompt in a .txt beside it.
"""
import argparse
import base64
import datetime
import importlib.util
import json
import pathlib
import sys
import time
import urllib.error
import urllib.request

HERE = pathlib.Path(__file__).resolve().parent
_spec = importlib.util.spec_from_file_location('grok_beeld', HERE / 'grok-beeld.py')
gb = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(gb)
Stop, find_env, read_key, slug, MIME_BY_SUFFIX, TICKS = gb.Stop, gb.find_env, gb.read_key, gb.slug, gb.MIME_BY_SUFFIX, gb.TICKS_PER_USD
API = 'https://api.x.ai/v1'
# USD per second of output by model and resolution, and per input image (xAI model pages, read 2026-12-04)
PRICES = {'grok-imagine-video': ({'480p': .05, '720p': .07}, .002),
          'grok-imagine-video-1.5': ({'480p': .08, '720p': .14, '1080p': .25}, .01)}


def request(method, url, key, body=None):
    """One HTTP call with the key as bearer; replaced by a fake in the test."""
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(url, data=data, method=method, headers={
        'Authorization': 'Bearer ' + key, 'Content-Type': 'application/json', 'User-Agent': 'proofbridge-grok-video'})
    try:
        with urllib.request.urlopen(req, timeout=120) as r:
            return json.load(r)
    except urllib.error.HTTPError as e:
        try:
            detail = e.read().decode('utf-8', 'replace')[:400]
        except Exception:
            detail = ''
        raise Stop(f'xAI antwoordt HTTP {e.code}{" (sleutel geweigerd)" if e.code in (401, 403) else ""}: {detail}'.replace(key, '***'))
    except urllib.error.URLError as e:
        raise Stop(f'api.x.ai niet bereikbaar: {e.reason}'.replace(key, '***'))


def download(url):
    with urllib.request.urlopen(url, timeout=300) as r:
        return r.read()


def main(argv=None, ask=input, out=print, sleep=time.sleep):
    p = argparse.ArgumentParser(description='Een korte video maken met Grok Imagine (xAI).')
    p.add_argument('--prompt', required=True)
    p.add_argument('--beeld', help='startbeeld (png, jpg, webp); de video neemt zijn verhouding over')
    p.add_argument('--model', default='grok-imagine-video')
    p.add_argument('--duur', type=int, default=6, help='seconden, 1 tot 15 (standaard 6)')
    p.add_argument('--resolutie', default='720p', choices=['480p', '720p', '1080p'])
    p.add_argument('--uit', default='beeld')
    p.add_argument('--env')
    p.add_argument('--max-wacht', type=int, default=900, help='hoe lang wachten op de video (s)')
    a = p.parse_args(argv)
    if not 1 <= a.duur <= 15:
        raise Stop('--duur moet tussen 1 en 15 seconden liggen.')
    key = read_key(find_env(a.env))
    body = {'model': a.model, 'prompt': a.prompt, 'duration': a.duur, 'resolution': a.resolutie}
    src = None
    if a.beeld:
        src = pathlib.Path(a.beeld).expanduser()
        mime = MIME_BY_SUFFIX.get(src.suffix.lower())
        if not src.is_file() or not mime:
            raise Stop(f'Startbeeld {src} bestaat niet of is geen png, jpg of webp.')
        body['image'] = {'url': f'data:{mime};base64,' + base64.b64encode(src.read_bytes()).decode()}
    per_s, per_img = PRICES.get(a.model, ({}, 0))
    rate = per_s.get(a.resolutie)
    est = (f'ongeveer ${a.duur * rate + (per_img if src else 0):.2f} ({a.duur} s x ${rate:.2f}'
           + (f' + ${per_img:.3f} voor het startbeeld' if src else '') + ')') if rate else 'onbekend voor dit model of deze resolutie'
    out(f'model: {a.model}')
    out(f'duur: {a.duur} s, resolutie: {a.resolutie}' + (f', startbeeld: {src.name}' if src else ''))
    out(f'geschatte kosten: {est}')
    if ask('doorgaan? (j/n) ').strip().lower() not in ('j', 'ja', 'y', 'yes'):
        out('gestopt: geen aanroep gedaan, niets betaald.')
        return None

    rid = request('POST', API + '/videos/generations', key, body).get('request_id')
    if not rid:
        raise Stop('xAI gaf geen request_id terug.')
    out('aangevraagd; wachten op de video…')
    waited, ans = 0, {}
    while waited <= a.max_wacht:
        ans = request('GET', f'{API}/videos/{rid}', key)
        st = ans.get('status')
        if st == 'done':
            break
        if st == 'failed':
            err = ans.get('error') or {}
            raise Stop(f'video mislukt: {err.get("code")}: {err.get("message")}')
        sleep(5); waited += 5
    else:
        raise Stop(f'na {a.max_wacht} s nog niet klaar (request {rid}); later opnieuw opvragen.')
    url = (ans.get('video') or {}).get('url')
    if not url:
        raise Stop('klaar, maar zonder video-url.')
    raw = download(url)
    folder = pathlib.Path(a.uit).expanduser(); folder.mkdir(parents=True, exist_ok=True)
    stamp = datetime.datetime.now().strftime('%Y-%m-%d-%H%M%S')
    path = folder / f'{stamp}-{slug(a.prompt)}.mp4'
    path.write_bytes(raw)
    ticks = (ans.get('usage') or {}).get('cost_in_usd_ticks')
    cost = f'${ticks / TICKS:.4f} (volgens xAI)' if isinstance(ticks, int) else f'niet gemeld; schatting {est}'
    path.with_suffix('.txt').write_text(
        f'prompt: {a.prompt}\nmodel: {a.model}\nduur: {a.duur} s\nresolutie: {a.resolutie}\n'
        + (f'startbeeld: {src.name}\n' if src else '') + f'gemaakt: {stamp}\nkosten: {cost}\n'
        + 'gemaakt met Grok Imagine (xAI) door Dennis Jansen\n')
    out(f'opgeslagen: {path}')
    out(f'kosten: {cost}')
    return path


if __name__ == '__main__':
    try:
        main()
    except Stop as e:
        print('stop:', e, file=sys.stderr); sys.exit(1)
    except KeyboardInterrupt:
        print('\ngestopt.', file=sys.stderr); sys.exit(130)
