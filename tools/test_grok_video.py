#!/usr/bin/env python3
"""Proof of tools/grok-video.py without network and without costs. Run: python3 tools/test_grok_video.py"""
import base64
import importlib.util
import io
import pathlib
import re
import sys
import tempfile

HERE = pathlib.Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location('grok_video', HERE / 'grok-video.py')
gv = importlib.util.module_from_spec(spec)
spec.loader.exec_module(gv)

PNG_1x1 = 'iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR4nGNgYGD4DwABBAEAwS2OUAAAAABJRU5ErkJggg=='
FAKE_KEY = 'xai' + '-' + 'NEP' * 12
calls, polls = [], {'n': 0}


def fake_request(method, url, key, body=None):
    calls.append({'method': method, 'url': url, 'key': key, 'body': body})
    if method == 'POST':
        return {'request_id': 'req-123'}
    polls['n'] += 1
    if polls['n'] < 3:
        return {'status': 'pending', 'progress': 40}
    return {'status': 'done', 'video': {'url': 'https://example.invalid/v.mp4', 'duration': 6}, 'usage': {'cost_in_usd_ticks': 4_220_000_000}}


gv.request = fake_request
gv.download = lambda url: b'\x00\x00\x00\x18ftypmp42fake'
results = []


def check(name, ok):
    results.append((name, ok)); print(('ok    ' if ok else 'FOUT  ') + name)


with tempfile.TemporaryDirectory() as d:
    d = pathlib.Path(d)
    env = d / '.env.local'; env.write_text(f'XAI_API_KEY={FAKE_KEY}\n')
    still = d / 'hall.png'; still.write_bytes(base64.b64decode(PNG_1x1))
    log = io.StringIO(); say = lambda *x: print(*x, file=log)
    args = ['--prompt', 'Stof in het licht', '--beeld', str(still), '--env', str(env), '--uit', str(d / 'beeld')]

    r = gv.main(args, ask=lambda q: 'n', out=say, sleep=lambda s: None)
    check('antwoord n: geen aanroep', r is None and calls == [])
    check('schatting getoond: 6 s x $0.07 + startbeeld = $0.42', 'ongeveer $0.42' in log.getvalue())

    r = gv.main(args, ask=lambda q: 'j', out=say, sleep=lambda s: None)
    post = calls[0]
    check('POST /v1/videos/generations', post['method'] == 'POST' and post['url'].endswith('/v1/videos/generations'))
    check('velden: model, prompt, duration, resolution, image.url als data-URL',
          post['body']['model'] == 'grok-imagine-video' and post['body']['duration'] == 6 and post['body']['resolution'] == '720p'
          and post['body']['image']['url'].startswith('data:image/png;base64,'))
    check('pollt GET /v1/videos/req-123 tot done', [c['url'] for c in calls[1:]] == ['https://api.x.ai/v1/videos/req-123'] * 3)
    check('MP4 met datum-tijd-slug', r is not None and re.match(r'^\d{4}-\d{2}-\d{2}-\d{6}-stof-in-het-licht\.mp4$', r.name) is not None)
    check('prompt in .txt ernaast', r.with_suffix('.txt').read_text().startswith('prompt: Stof in het licht'))
    check('kosten uit usage gemeld', 'kosten: $0.4220 (volgens xAI)' in log.getvalue())
    check('sleutel komt uit .env.local en nergens in de uitvoer', all(c['key'] == FAKE_KEY for c in calls) and FAKE_KEY not in log.getvalue())

failed = [n for n, ok in results if not ok]
print(f'{len(results) - len(failed)} van {len(results)} controles goed')
sys.exit(1 if failed else 0)
