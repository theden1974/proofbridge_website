"""Animation check for the lens on proofbridge.nl (v7). Runs the real page in a headless browser.
   Run from the repository root: python3 -m http.server 8765 & python3 tools/test_lens.py   (needs playwright, pillow, numpy)
   Measures: the 2 s hold over repeated stops (middle, area edges, near the button, corners), header stability in pixels during the hold,
   the slow in and out, a swap between areas, the golden geometry of the rings, the scale range, frame time and errors."""
import asyncio, math, statistics, io
from playwright.async_api import async_playwright
from PIL import Image, ImageChops, ImageStat

PHI = (1 + 5 ** .5) / 2; Q = PHI ** .25
URL = 'http://127.0.0.1:8765/#lenscheck'
results = []
def check(name, ok, detail=''):
    results.append(ok); print(('ok    ' if ok else 'FOUT  ') + name + (f'  [{detail}]' if detail else ''))

async def state(pg): return await pg.evaluate('window.__lens.state()')

async def circle(pg, cx, cy, secs, r=50):
    steps = int(secs / .03)
    for i in range(steps):
        a = i / 6; await pg.mouse.move(cx + r * math.cos(a), cy + r * .7 * math.sin(a)); await pg.wait_for_timeout(30)

async def shot(pg, box):
    b = await pg.screenshot(clip=box); return Image.open(io.BytesIO(b)).convert('L')

async def hold_trial(pg, cx, cy, label):
    # move until the header is complete (as a visitor does), go on for 0.3 s, then stop
    full_before = False
    for i in range(int(7 / .03)):
        a = i / 6; await pg.mouse.move(cx + 50 * math.cos(a), cy + 35 * math.sin(a)); await pg.wait_for_timeout(30)
        if i % 4 == 0 and (await state(pg))['phase'] == 'full': full_before = True; break
    await circle(pg, cx, cy, .3)
    samples = []; img_a = img_b = None; t_hold = None
    for i in range(130):                       # ~6.5 s
        s = await state(pg); now = await pg.evaluate('performance.now()')
        samples.append((now, s['phase'], s['ph'], s['head'], s['holdAt'], s['outAt']))
        if s['phase'] == 'hold' and s['geo']:
            side = s['geo'][0]['half'] * 1.2 + 24
            if img_a is None:
                box = {'x': max(0, s['x'] - side / 2), 'y': max(0, s['y'] - side / 2), 'width': side, 'height': side}
                img_a = await shot(pg, box); t_hold = now; box_a = box
            elif img_b is None and now - t_hold > 1500: img_b = await shot(pg, box_a)
        await pg.wait_for_timeout(50)
    if img_a is not None and img_b is not None:
        # align the two captures (the lens may glide its last pixels), then count letter pixels that still differ
        import numpy as np
        A = np.asarray(img_a, dtype=float); B = np.asarray(img_b, dtype=float); best = None
        for dy in range(-8, 9):
            for dx in range(-8, 9):
                a = A[12 + dy:A.shape[0] - 12 + dy, 12 + dx:A.shape[1] - 12 + dx]; b2 = B[12:B.shape[0] - 12, 12:B.shape[1] - 12]
                d = np.abs(a - b2).mean()
                if best is None or d < best[0]: best = (d, dx, dy, a, b2)
        d, dx, dy, a, b2 = best
        letters = (a > 110) | (b2 > 110); changed = (np.abs(a - b2) > 60) & letters
        frac = changed.sum() / max(1, letters.sum())
        check(f'{label}: header letters unchanged during the hold (0.0 s vs 1.5 s, aligned)', frac < .03, f'{frac * 100:.1f}% of letter pixels changed, lens glided {dx},{dy} px')
    hold_at = next((x[4] for x in samples if x[1] == 'hold'), None)
    out_at = next((x[5] for x in samples if x[1] == 'out' and x[5] and hold_at and x[5] >= hold_at), None)
    out_start = next((x[0] for x in samples if x[1] == 'out'), None)
    idle_at = next((x[0] for x in samples if x[1] == 'idle' and out_start and x[0] > out_start), None)
    heads = {x[3] for x in samples if x[1] in ('hold', 'out')}
    ph_hold = [x[2] for x in samples if x[1] == 'hold']
    held = (out_at - hold_at) / 1000 if hold_at and out_at else None   # the page's own clock
    fell = (idle_at - out_start) / 1000 if idle_at and out_start else None
    check(f'{label}: complete before stopping', full_before)
    check(f'{label}: holds 2 s', held is not None and held >= 1.95, f'{held:.2f} s' if held else 'no hold')
    check(f'{label}: header complete through the hold', bool(ph_hold) and min(ph_hold) == 1)
    check(f'{label}: same header through hold and fall', len(heads) == 1, f'{len(heads)} header(s)')
    check(f'{label}: falls apart slowly', fell is not None and 1.6 <= fell <= 2.2, f'{fell:.2f} s' if fell else '-')
    return held, fell

async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch()
        pg = await b.new_page(viewport={'width': 1440, 'height': 900}); errs = []
        pg.on('console', lambda m: errs.append(m.text) if m.type == 'error' else None); pg.on('pageerror', lambda e: errs.append(str(e)))
        await pg.goto(URL); await pg.wait_for_timeout(1500)
        btn = await pg.evaluate("(()=>{const r=document.querySelector('.ways .btn').getBoundingClientRect();return [r.left+r.width/2,r.top+r.height/2]})()")
        W, H = 1440, 900
        spots = [('middle', W * .6, H * .5), ('area edge x=1/3', W / 3 + 4, H * .55), ('area edge x=2/3', W * 2 / 3 - 4, H * .45),
                 ('area edge y=1/3', W * .7, H / 3 + 3), ('near the button', btn[0] + 160, btn[1]), ('top-right corner', W * .9, H * .12),
                 ('bottom-right corner', W * .9, H * .9), ('right edge', W * .97, H * .5)]
        holds = []
        for label, x, y in spots:
            h, f = await hold_trial(pg, x, y, label); holds.append(h or 0)

        # a short move: under half formed when it stops, so no hold; it leaves calmly
        await pg.mouse.move(W * .55 + 50, H * .55); await pg.wait_for_timeout(8000)   # the lens comes to rest first and its sequence ends
        ph_stop = None; seen = []
        for i in range(12):
            a = i / 6; await pg.mouse.move(W * .55 + 50 * math.cos(a), H * .55 + 35 * math.sin(a)); await pg.wait_for_timeout(20)
        was_moving = False
        for i in range(70):
            s = await state(pg); seen.append(s['phase'])
            if s['moving']: was_moving = True
            elif was_moving and ph_stop is None: ph_stop = s['ph']
            await pg.wait_for_timeout(50)
        check('short move (under half at the stop): no hold, it leaves calmly', ph_stop is not None and ph_stop < .5 and 'hold' not in seen, f"ph at stop {ph_stop if ph_stop is None else round(ph_stop, 2)}, phases {sorted(set(seen))}")

        # stop when the header is past half formed: it finishes, then holds
        await pg.wait_for_timeout(2500)
        ph_at_stop = 0
        for i in range(200):
            a = i / 6; await pg.mouse.move(W * .58 + 50 * math.cos(a), H * .5 + 35 * math.sin(a)); await pg.wait_for_timeout(30)
            s = await state(pg)
            if s['phase'] == 'in' and s['ph'] >= .6: ph_at_stop = s['ph']; break
        seen = []
        for i in range(80):
            s = await state(pg); seen.append((s['phase'], s['holdAt'], s['outAt'])); await pg.wait_for_timeout(50)
        hold_at = next((h for ph, h, o in seen if ph == 'hold'), None); out_at = next((o for ph, h, o in seen if ph == 'out' and hold_at and o >= hold_at), None)
        check('stopped past half: finishes and holds 2 s', hold_at is not None and out_at is not None and (out_at - hold_at) >= 1950, f'stopped at {ph_at_stop:.2f}, held {(out_at - hold_at) / 1000:.2f} s' if hold_at and out_at else f'stopped at {ph_at_stop:.2f}, phases {sorted({x[0] for x in seen})}')

        # timing of the slow in: from the start of moving to complete
        await pg.wait_for_timeout(3000)
        t_start = await pg.evaluate('performance.now()'); t_full = None
        for i in range(120):
            a = i / 6; await pg.mouse.move(W * .62 + 50 * math.cos(a), H * .5 + 35 * math.sin(a)); await pg.wait_for_timeout(30)
            s = await state(pg)
            if s['phase'] == 'full' and t_full is None: t_full = await pg.evaluate('performance.now()')
        tin = (t_full - t_start) / 1000 if t_full else None
        check('slow in: header complete after about 1.6 s of moving', tin is not None and 1.5 <= tin <= 2.4, f'{tin:.2f} s' if tin else '-')

        # a swap while moving across areas: the old header leaves, the next one comes in, no jump
        phs = []; heads = []
        for i in range(160):
            x = W * .2 + (W * .6) * i / 160; await pg.mouse.move(x, H * .3 + 30 * math.sin(i / 5)); await pg.wait_for_timeout(30)
            s = await state(pg); phs.append(s['ph']); heads.append(s['head'])
        sw = [(phs[i], heads[i + 1]) for i in range(len(heads) - 1) if heads[i + 1] != heads[i]]
        check('swap between areas: header changes', len(set(heads)) >= 2, f'{len(set(heads))} headers')
        check('swap between areas: a header only changes once the old one has left', all(ph < .1 for ph, _ in sw), f'ph at change: {[round(ph, 3) for ph, _ in sw]}')

        # geometry: golden ratio
        s = await state(pg); g = s['geo']
        ratios = [g[i + 1]['rad'] / g[i]['rad'] for i in range(len(g) - 1)]
        check('rings: each baseline phi^(1/4) times the one inside', all(abs(r - Q) < 1e-6 for r in ratios), f'{len(g)} rings, Q={Q:.6f}')
        check('rings: cap height : free space = phi : 1', all(abs(x['cap'] / x['free'] - PHI) < 1e-6 for x in g), f"{g[0]['cap'] / g[0]['free']:.6f}")
        check('rings: letters set at their cap height', all(abs(x['fs'] * s['CAP'] - x['cap']) < 1e-6 for x in g), f"CAP {s['CAP']:.3f}")
        check('rings: every line closes on itself (no seam)', all(x['closure'] < .5 for x in g), f"max {max(x['closure'] for x in g):.4f} px")
        check('rings: letters never overlap (tracking at least zero)', all(x['track'] >= 0 for x in g), f"min {min(x['track'] for x in g):.2f} px")
        first = g[0]; gap_head = first['rad'] - first['half']
        check('header: same free space to the first ring as each ring has under its baseline', abs(gap_head - first['below']) < .5, f"{gap_head:.2f} vs {first['below']:.2f} px")

        # scale range
        for i in range(60):
            await pg.mouse.move(btn[0] + 10 * math.cos(i / 5), btn[1] + 6 * math.sin(i / 5)); await pg.wait_for_timeout(40)
        await pg.wait_for_timeout(1500); s_btn = (await state(pg))['scale']
        for i in range(60):
            await pg.mouse.move(W - 20 - 10 * math.cos(i / 5), 20 + 6 * math.sin(i / 5)); await pg.wait_for_timeout(40)
        await pg.wait_for_timeout(1500); s_cor = (await state(pg))['scale']
        check('scale at the button about 1.2', abs(s_btn - 1.2) < .08, f'{s_btn:.3f}')
        check('scale in the corner about phi^2', abs(s_cor - PHI ** 2) < .12, f'{s_cor:.3f} (phi^2 = {PHI ** 2:.3f})')

        # frame time
        ft = await pg.evaluate("""new Promise(res => { const t = []; let last = performance.now(); let n = 0;
            function f(now) { t.push(now - last); last = now; if (++n < 180) requestAnimationFrame(f); else res(t); } requestAnimationFrame(f); })""")
        ft = sorted(ft[5:]); p95 = ft[int(len(ft) * .95)]
        check('frame time (headless, software rendering)', statistics.mean(ft) < 34, f'mean {statistics.mean(ft):.1f} ms, p95 {p95:.1f} ms')
        check('no errors in the page', not errs, '; '.join(errs)[:200])

        # mobile stays off
        ctx = await b.new_context(viewport={'width': 390, 'height': 844}, is_mobile=True, has_touch=True); m = await ctx.new_page()
        await m.goto(URL); await m.wait_for_timeout(600)
        off = await m.evaluate("[...document.querySelectorAll('canvas.lens-field')].every(c => getComputedStyle(c).display === 'none') && !window.__lens")
        check('mobile: off', off)
        await b.close()
    print(f'\n{sum(results)} of {len(results)} checks passed')

asyncio.run(main())
