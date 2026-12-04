#!/usr/bin/env python3
"""grok-beeld: make images with Grok Imagine (xAI) for the look and feel of proofbridge.nl.

Run on your Mac, in Terminal:
  python3 tools/grok-beeld.py --prompt "..." [--model grok-imagine-image-2.0] [--aantal 1]
                              [--referentie pad/naar/beeld.png] [--uit beeld/]
                              [--verhouding 16:9] [--resolutie 2k] [--env pad/naar/.env.local]

The key is read only from a .env.local file (line XAI_API_KEY=...), never from the command line
or the environment, and is never printed. Looked for, in this order: --env, ./.env.local,
.env.local next to this repository, ~/proofbridge/.env.local.

Without --referentie: POST https://api.x.ai/v1/images/generations.
With --referentie:    POST https://api.x.ai/v1/images/edits (the image as a base64 data URL in image.url).
Fields as in the xAI API reference (docs.x.ai, read 2026-12-04): model, prompt, n, response_format,
aspect_ratio, resolution; image {url} for edits; the answer has data[].b64_json, data[].mime_type and
usage.cost_in_usd_ticks (1 USD = 10,000,000,000 ticks).

Every image is saved as PNG (date-time-slug.png) with the prompt in a .txt beside it.
Before the call it shows model, number and the estimated cost, and asks "doorgaan? (j/n)".
"""
import argparse
import base64
import datetime
import json
import os
import pathlib
import re
import shutil
import subprocess
import sys
import tempfile
import unicodedata
import urllib.error
import urllib.request

API = 'https://api.x.ai/v1'
PRICE_PER_IMAGE = 0.04          # estimate in USD; the real cost comes back in usage.cost_in_usd_ticks
TICKS_PER_USD = 10_000_000_000
MIME_BY_SUFFIX = {'.png': 'image/png', '.jpg': 'image/jpeg', '.jpeg': 'image/jpeg', '.webp': 'image/webp'}


class Stop(Exception):
    """A clear stop with a message for the person; never carries the key."""


def find_env(explicit):
    here = pathlib.Path(__file__).resolve().parent.parent
    candidates = [pathlib.Path(explicit).expanduser()] if explicit else [
        pathlib.Path.cwd() / '.env.local', here / '.env.local', pathlib.Path.home() / 'proofbridge' / '.env.local']
    for c in candidates:
        if c.is_file():
            return c
    raise Stop('Geen .env.local gevonden (gezocht: ' + ', '.join(str(c) for c in candidates) + ').')


def read_key(path):
    try:
        lines = path.read_text().splitlines()
    except OSError as e:
        raise Stop(f'{path} kan niet gelezen worden ({type(e).__name__}).')
    for line in lines:
        if line.startswith('XAI_API_KEY='):
            key = line.split('=', 1)[1].strip()
            if key:
                return key
    raise Stop(f'In {path} staat geen regel XAI_API_KEY=...')


def post_json(url, body, key):
    """POST JSON with the key as bearer; returns the decoded answer. Replaced by a fake in the test."""
    req = urllib.request.Request(url, data=json.dumps(body).encode(), method='POST', headers={
        'Authorization': 'Bearer ' + key, 'Content-Type': 'application/json', 'User-Agent': 'proofbridge-grok-beeld'})
    try:
        with urllib.request.urlopen(req, timeout=300) as r:
            return json.load(r)
    except urllib.error.HTTPError as e:
        try:
            detail = e.read().decode('utf-8', 'replace')[:400]
        except Exception:
            detail = ''
        hint = ' (sleutel geweigerd)' if e.code in (401, 403) else ''
        raise Stop(f'xAI antwoordt HTTP {e.code}{hint}: {detail}'.replace(key, '***'))
    except urllib.error.URLError as e:
        raise Stop(f'api.x.ai niet bereikbaar: {e.reason}'.replace(key, '***'))


def fetch_bytes(url):
    with urllib.request.urlopen(url, timeout=120) as r:
        return r.read()


def slug(text, n=40):
    t = unicodedata.normalize('NFKD', text).encode('ascii', 'ignore').decode().lower()
    t = re.sub(r'[^a-z0-9]+', '-', t).strip('-')
    return (t[:n].rstrip('-') or 'beeld')


def save_png(raw, mime, dest):
    """Write raw image bytes as PNG at dest. Returns the path written (and a note if not PNG)."""
    if mime in (None, '', 'image/png') or raw[:8] == b'\x89PNG\r\n\x1a\n':
        dest.write_bytes(raw)
        return dest, ''
    try:
        from PIL import Image
        import io
        Image.open(io.BytesIO(raw)).save(dest, 'PNG')
        return dest, ''
    except ImportError:
        pass
    if shutil.which('sips'):                       # built into macOS
        with tempfile.NamedTemporaryFile(suffix='.' + mime.split('/')[-1], delete=False) as t:
            t.write(raw)
        try:
            subprocess.run(['sips', '-s', 'format', 'png', t.name, '--out', str(dest)], check=True, capture_output=True)
            return dest, ''
        finally:
            os.unlink(t.name)
    alt = dest.with_suffix('.' + mime.split('/')[-1].replace('jpeg', 'jpg'))
    alt.write_bytes(raw)
    return alt, f'niet omgezet naar PNG (geen Pillow of sips), bewaard als {alt.name}'


def main(argv=None, ask=input, out=print):
    p = argparse.ArgumentParser(description='Beelden maken met Grok Imagine (xAI).')
    p.add_argument('--prompt', required=True)
    p.add_argument('--model', default='grok-imagine-image-2.0')
    p.add_argument('--aantal', type=int, default=1)
    p.add_argument('--referentie', help='pad naar een beeld (png, jpg, webp): dan het edits-endpoint')
    p.add_argument('--uit', default='beeld', help='map voor de beelden (standaard beeld/)')
    p.add_argument('--verhouding', help='aspect_ratio, bv. 16:9 (zonder: de standaard van xAI)')
    p.add_argument('--resolutie', choices=['1k', '1.5k', '2k'], help='resolution (zonder: de standaard van xAI)')
    p.add_argument('--env', help='pad naar .env.local')
    a = p.parse_args(argv)
    if not 1 <= a.aantal <= 10:
        raise Stop('--aantal moet tussen 1 en 10 liggen.')

    key = read_key(find_env(a.env))
    endpoint = API + ('/images/edits' if a.referentie else '/images/generations')
    body = {'model': a.model, 'prompt': a.prompt, 'n': a.aantal, 'response_format': 'b64_json'}
    if a.verhouding:
        body['aspect_ratio'] = a.verhouding
    if a.resolutie:
        body['resolution'] = a.resolutie
    ref = None
    if a.referentie:
        ref = pathlib.Path(a.referentie).expanduser()
        mime = MIME_BY_SUFFIX.get(ref.suffix.lower())
        if not ref.is_file() or not mime:
            raise Stop(f'Referentie {ref} bestaat niet of is geen png, jpg of webp.')
        body['image'] = {'url': f'data:{mime};base64,' + base64.b64encode(ref.read_bytes()).decode(), 'type': 'image_url'}

    out(f'model: {a.model}')
    out(f'aantal: {a.aantal}')
    out(f'endpoint: {endpoint.replace(API, "")}' + (f' (referentie {ref.name})' if ref else ''))
    out(f'geschatte kosten: ongeveer ${a.aantal * PRICE_PER_IMAGE:.2f} ({a.aantal} x ${PRICE_PER_IMAGE:.2f})'
        + (' plus de invoer van de referentie' if ref else ''))
    if ask('doorgaan? (j/n) ').strip().lower() not in ('j', 'ja', 'y', 'yes'):
        out('gestopt: geen aanroep gedaan, niets betaald.')
        return []

    answer = post_json(endpoint, body, key)
    items = answer.get('data') or []
    if not items:
        raise Stop('xAI gaf geen beelden terug.')
    folder = pathlib.Path(a.uit).expanduser()
    folder.mkdir(parents=True, exist_ok=True)
    stamp = datetime.datetime.now().strftime('%Y-%m-%d-%H%M%S')
    ticks = (answer.get('usage') or {}).get('cost_in_usd_ticks')
    cost = f'${ticks / TICKS_PER_USD:.4f} (volgens xAI)' if isinstance(ticks, int) else f'niet gemeld; schatting ${a.aantal * PRICE_PER_IMAGE:.2f}'
    written = []
    for i, item in enumerate(items, 1):
        if item.get('b64_json'):
            raw = base64.b64decode(item['b64_json'])
        elif item.get('url'):
            raw = fetch_bytes(item['url'])
        else:
            raise Stop(f'Beeld {i} heeft geen b64_json of url.')
        name = f'{stamp}-{slug(a.prompt)}' + (f'-{i}' if len(items) > 1 else '') + '.png'
        path, note = save_png(raw, item.get('mime_type'), folder / name)
        path.with_suffix('.txt').write_text(
            f'prompt: {a.prompt}\nmodel: {a.model}\nendpoint: {endpoint.replace(API, "")}\n'
            + (f'referentie: {ref.name}\n' if ref else '')
            + (f'verhouding: {a.verhouding}\n' if a.verhouding else '')
            + (f'resolutie: {a.resolutie}\n' if a.resolutie else '')
            + f'gemaakt: {stamp}\nbeeld {i} van {len(items)}\nkosten van deze aanroep: {cost}\n'
            + 'gemaakt met Grok Imagine (xAI) door Dennis Jansen\n')
        out(f'opgeslagen: {path}' + (f' ({note})' if note else ''))
        written.append(path)
    out(f'kosten: {cost}')
    return written


if __name__ == '__main__':
    try:
        main()
    except Stop as e:
        print('stop:', e, file=sys.stderr)
        sys.exit(1)
    except KeyboardInterrupt:
        print('\ngestopt.', file=sys.stderr)
        sys.exit(130)
