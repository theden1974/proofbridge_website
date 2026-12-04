#!/usr/bin/env python3
"""Proof of tools/grok-beeld.py without network and without costs: the call to xAI is replaced by a fake.
Run: python3 tools/test_grok_beeld.py"""
import base64
import importlib.util
import io
import pathlib
import re
import sys
import tempfile

HERE = pathlib.Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location('grok_beeld', HERE / 'grok-beeld.py')
gb = importlib.util.module_from_spec(spec)
spec.loader.exec_module(gb)

PNG_1x1 = ('iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR4nGNgYGD4DwABBAEAwS2OUAAAAABJRU5ErkJggg==')
FAKE_KEY = 'xai' + '-' + 'NEP' * 12          # built at runtime, so the repository holds no key-shaped string
calls = []


def fake_post(url, body, key):
    calls.append({'url': url, 'body': body, 'key': key})
    return {'data': [{'b64_json': PNG_1x1, 'mime_type': 'image/png'} for _ in range(body['n'])],
            'usage': {'cost_in_usd_ticks': 400_000_000 * body['n']}}


def boom(*a, **k):
    raise AssertionError('network was called')


gb.post_json = fake_post
gb.fetch_bytes = boom
results = []


def check(name, ok):
    results.append((name, ok))
    print(('ok    ' if ok else 'FOUT  ') + name)


with tempfile.TemporaryDirectory() as d:
    d = pathlib.Path(d)
    env = d / '.env.local'
    env.write_text(f'XAI_API_KEY={FAKE_KEY}\n')
    log = io.StringIO()
    say = lambda *x: print(*x, file=log)

    # 1. answer "n": no call, nothing written
    w = gb.main(['--prompt', 'proef nee', '--env', str(env), '--uit', str(d / 'beeld')], ask=lambda q: 'n', out=say)
    check('antwoord n: geen aanroep', calls == [])
    check('antwoord n: niets opgeslagen', w == [] and not (d / 'beeld').exists())

    # 2. answer "j", two images, no reference: generations endpoint, PNG + TXT per image
    w = gb.main(['--prompt', 'Donkere lagen, geluidsgolven!', '--aantal', '2', '--verhouding', '16:9',
                 '--env', str(env), '--uit', str(d / 'beeld')], ask=lambda q: 'j', out=say)
    c = calls[-1]
    check('generations-endpoint zonder referentie', c['url'].endswith('/v1/images/generations') and 'image' not in c['body'])
    check('velden: model, prompt, n, response_format, aspect_ratio',
          c['body'] == {'model': 'grok-imagine-image-2.0', 'prompt': 'Donkere lagen, geluidsgolven!', 'n': 2,
                        'response_format': 'b64_json', 'aspect_ratio': '16:9'})
    check('sleutel komt uit .env.local', c['key'] == FAKE_KEY)
    pat = re.compile(r'^\d{4}-\d{2}-\d{2}-\d{6}-donkere-lagen-geluidsgolven-[12]\.png$')
    check('twee PNG met datum-tijd-slug', len(w) == 2 and all(pat.match(p.name) for p in w))
    check('echte PNG-bestanden', all(p.read_bytes()[:8] == b'\x89PNG\r\n\x1a\n' for p in w))
    txt = [p.with_suffix('.txt') for p in w]
    check('prompt in .txt ernaast', all(t.is_file() and 'prompt: Donkere lagen, geluidsgolven!' in t.read_text() for t in txt))
    check('kosten uit usage gemeld', 'kosten: $0.0800 (volgens xAI)' in log.getvalue())

    # 3. with a reference: edits endpoint, image as data URL
    ref = d / 'ref.png'
    ref.write_bytes(base64.b64decode(PNG_1x1))
    gb.main(['--prompt', 'zelfde lagen', '--referentie', str(ref), '--env', str(env), '--uit', str(d / 'beeld')],
            ask=lambda q: 'j', out=say)
    c = calls[-1]
    check('edits-endpoint met referentie', c['url'].endswith('/v1/images/edits'))
    check('referentie als data-URL in image.url', c['body']['image']['url'].startswith('data:image/png;base64,'))

    # 4. the key never appears in what the script prints
    check('sleutel nergens in de uitvoer', FAKE_KEY not in log.getvalue())
    print('\n--- uitvoer van het script tijdens de proef ---\n' + log.getvalue().replace(str(d), '<tmp>'))

failed = [n for n, ok in results if not ok]
print(f'{len(results) - len(failed)} van {len(results)} controles goed')
sys.exit(1 if failed else 0)
