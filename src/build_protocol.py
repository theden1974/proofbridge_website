# The page /protocol/ (the knowledge signature), built from src/protocol.json and knowledge.json.
# build.py calls build(OUT) on every run, so the status table follows each release step (prepare, signed, upgrade)
# without anyone editing the page. Change the words in protocol.json, not in the output files.
import html, json, os, re

E = lambda s: html.escape(str(s), quote=True)
SRC = os.path.dirname(os.path.abspath(__file__))


def _status(K, C):
    # served_now sits in the contract's lens group; find it wherever it is
    def find(o):
        if isinstance(o, dict):
            if 'served_now' in o: return o['served_now']
            for v in o.values():
                r = find(v)
                if r: return r
        elif isinstance(o, list):
            for v in o:
                r = find(v)
                if r: return r
        return None
    served = find(C) or {}
    rows = []
    for r in K.get('records', []):
        v = r['id'].replace('ux-lens-', '')
        na = r.get('nostr_article')
        bt = r.get('bitcoin_timestamp')
        if isinstance(bt, dict):
            m = re.search(r'Bitcoin block (\d+)', bt.get('state', ''))
            ts = ('anchored', f"Bitcoin block {m.group(1)}", bt.get('ots')) if m else ('waiting', 'stamped, waiting for its Bitcoin block', bt.get('ots'))
        else:
            ts = ('open', 'not yet', None)
        sg = ('signed', (na.get('published') or '')[:10], na.get('view')) if isinstance(na, dict) else ('open', 'not yet', None)
        rows.append({
            'version': v, 'committed': r.get('committed', ''), 'fp': r.get('about_sha256', ''),
            'record': r.get('record_file'), 'served': served.get('package') == v,
            'signed': sg, 'stamp': ts, 'note': r.get('note', '')})
    return rows, served


def build(OUT):
    P = json.load(open(os.path.join(SRC, 'protocol.json'), encoding='utf-8'))
    K = json.load(open(os.path.join(OUT, 'knowledge.json'), encoding='utf-8'))
    C = json.load(open(os.path.join(SRC, 'contract.json'), encoding='utf-8'))
    rows, served = _status(K, C)
    it = P['iterations'][-1]
    LOGO = open(os.path.join(SRC, 'logo.svg'), encoding='utf-8').read().strip()
    pg = P['page']
    link = lambda s: re.sub(r'(https?://[^\s<]+[^\s<.,;:])', r'<a href="\1">\1</a>', E(s))
    paths = lambda s: re.sub(r'(?<![\w/])(/(?:knowledge\.json|proof/|\.well-known/nostr\.json))', r'<a href="\1">\1</a>', s)

    # ---------- markdown twin ----------
    md = [f"# {P['title'][0]}{P['title'][1]}", '', P['lead'], '',
          f"Iteration {it['n']}, {it['date']}. The status below is rebuilt from https://proofbridge.nl/knowledge.json at every release step.", '',
          '## Why', ''] + sum([[p, ''] for p in P['why']], []) + [
          '## Side by side', '', '| ' + ' | '.join(P['mapping']['columns']) + ' |', '|---|---|---|'] + [
          '| ' + ' | '.join(r) + ' |' for r in P['mapping']['rows']] + ['', '## A release, step by step', '']
    for i, s in enumerate(P['steps'], 1):
        md += [f"{i}. **{s['name']}**: {s['what']} Why: {s['why']} It stands for: {s['stands_for']}."]
    md += ['', '## Where it stands now', '', '| Version | Committed | Fingerprint | Served | Signed | Bitcoin timestamp |', '|---|---|---|---|---|---|']
    for r in rows:
        md.append(f"| {r['version']} | {r['committed']} | `{r['fp']}` | {'served now' if r['served'] else 'held'} | {r['signed'][1]} | {r['stamp'][1]} |")
    md += ['', '## Where the comparison stops', ''] + [f'- {x}' for x in P['limits']] + ['', '## Check it yourself', '']
    md += [f'{i}. {x}' for i, x in enumerate(P['check'], 1)]
    md += ['', '## Iterations', ''] + [f"- {x['n']}, {x['date']}: {x['what']}" for x in P['iterations']]
    md += ['', 'Records: https://proofbridge.nl/knowledge.json · How to check: https://proofbridge.nl/proof/ · For agents: https://proofbridge.nl/agents/', '']
    os.makedirs(os.path.join(OUT, 'protocol'), exist_ok=True)
    open(os.path.join(OUT, 'protocol', 'index.md'), 'w', encoding='utf-8').write('\n'.join(md))

    # ---------- the page ----------
    mrows = ''.join(
        '<div class="row">' + ''.join(f'<div class="cell" data-col="{E(P["mapping"]["columns"][j])}">{E(c)}</div>' for j, c in enumerate(r)) + '</div>'
        for r in P['mapping']['rows'])
    steps = ''.join(
        f'<li><h3>{E(s["name"])}</h3><p>{E(s["what"])}</p><p class="why"><span class="k">Why</span> {E(s["why"])}</p>'
        f'<p class="for"><span class="k">Stands for</span> {E(s["stands_for"])}</p></li>' for s in P['steps'])

    def cellv(r):
        a = lambda t, u: f'<a href="{E(u)}">{E(t)}</a>' if u else E(t)
        st = r['stamp']; sg = r['signed']
        return (f'<div class="row"><div class="cell" data-col="Version"><b>{E(r["version"])}</b></div>'
                f'<div class="cell" data-col="Committed">{E(r["committed"])}</div>'
                f'<div class="cell fp" data-col="Fingerprint" title="{E(r["fp"])}">{a(r["fp"][:8], r["record"])}</div>'
                f'<div class="cell" data-col="Served">{"<span class=on>served now</span>" if r["served"] else "held"}</div>'
                f'<div class="cell" data-col="Signed">{a(sg[1], sg[2]) if sg[0] == "signed" else "<span class=open>not yet</span>"}</div>'
                f'<div class="cell" data-col="Bitcoin timestamp">{a(st[1], st[2]) if st[0] != "open" else "<span class=open>not yet</span>"}</div></div>')
    status = ''.join(cellv(r) for r in rows)
    robots = '' if pg.get('indexed') else '<meta name="robots" content="noindex, nofollow">\n'
    page = f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{E(pg['name'])} · proofbridge</title>
<meta name="description" content="{E(pg['description'])}">
{robots}<link rel="canonical" href="https://proofbridge.nl{E(pg['path'])}">
<link rel="alternate" type="text/markdown" href="/protocol/index.md">
<link href="https://fonts.googleapis.com/css2?family=Libre+Franklin:ital,wght@0,300;0,400;0,500;0,900;1,900&display=swap" rel="stylesheet">
<style>
  *, *::before, *::after {{ box-sizing: border-box; margin: 0; padding: 0; }}
  :root {{ --paper: #111014; --ink: #ECECEC; --grey: #9B9B9B; --line: #3A3A3A; --turn: #FF6A00; --kicker: #FFAD66; color-scheme: dark;
    --s-1: clamp(0.8rem, 0.76rem + 0.2vw, 0.9rem); --s0: clamp(1rem, 0.95rem + 0.25vw, 1.15rem); --s1: clamp(1.25rem, 1.19rem + 0.31vw, 1.5rem); --s3: clamp(1.95rem, 1.6rem + 1.2vw, 2.6rem); }}
  html {{ background: var(--paper); color: var(--ink); }}
  body {{ font-family: "Libre Franklin", system-ui, sans-serif; font-weight: 300; font-size: var(--s0); line-height: 1.55; overflow-wrap: anywhere; }}
  .wrap {{ max-width: 62rem; margin: 0 auto; padding: 2rem clamp(1rem, 4vw, 3rem) 6rem; }}
  a {{ color: var(--ink); }}
  .bar a.logo, a.logo {{ display: inline-flex; align-items: center; min-height: 44px; text-decoration: none; }} a.logo svg {{ display: block; height: 2rem; width: auto; max-width: 100%; }}
  .label {{ font-size: var(--s-1); letter-spacing: .06em; text-transform: uppercase; color: var(--kicker); margin-top: clamp(2.5rem, 8vh, 5rem); }}
  h1 {{ font-weight: 900; font-size: var(--s3); line-height: 1.1; letter-spacing: -.02em; margin: .6rem 0 1.2rem; max-width: 24ch; }}
  h1 .turn {{ color: var(--turn); }}
  .lead {{ font-size: var(--s1); color: var(--grey); max-width: 42ch; }}
  h2 {{ font-size: var(--s-1); font-weight: 500; letter-spacing: .06em; text-transform: uppercase; color: var(--kicker); margin: 3.2rem 0 1rem; padding-top: 1rem; border-top: 1px solid var(--line); }}
  p {{ max-width: 62ch; }} .prose p + p {{ margin-top: .8rem; }}
  .grid {{ border-top: 1px solid var(--line); }}
  .row {{ display: grid; gap: 1rem; padding: .8rem 0; border-bottom: 1px solid var(--line); }}
  .map .row {{ grid-template-columns: 1fr 1fr 1fr; }}
  .status .row {{ grid-template-columns: 4rem 6.5rem 6rem 7rem 1fr 1.4fr; }}
  .head {{ font-size: var(--s-1); letter-spacing: .06em; text-transform: uppercase; color: var(--grey); }}
  .map .cell:nth-child(2) {{ color: var(--ink); font-weight: 400; }} .map .cell:nth-child(1), .map .cell:nth-child(3) {{ color: var(--grey); }}
  .on {{ color: var(--turn); }} .open {{ color: var(--grey); }}
  .fp a {{ font-variant-numeric: tabular-nums; }}
  ol.steps {{ list-style: none; counter-reset: s; border-top: 1px solid var(--line); display: grid; grid-template-columns: repeat(auto-fill, minmax(17rem, 1fr)); gap: 0 2rem; }}
  ol.steps li {{ counter-increment: s; padding: 1.2rem 0; border-bottom: 1px solid var(--line); }}
  ol.steps li::before {{ content: counter(s); font-size: var(--s-1); color: var(--grey); display: block; margin-bottom: .3rem; }}
  h3 {{ font-size: var(--s0); font-weight: 500; margin-bottom: .4rem; }}
  .why, .for {{ margin-top: .4rem; color: var(--grey); font-size: var(--s-1); }}
  .k {{ color: var(--kicker); text-transform: uppercase; letter-spacing: .06em; margin-right: .3rem; }}
  ul.limits, ol.check {{ border-top: 1px solid var(--line); list-style: none; counter-reset: c; }}
  ul.limits li, ol.check li {{ padding: .9rem 0; border-bottom: 1px solid var(--line); max-width: 62ch; }}
  ol.check li {{ counter-increment: c; }} ol.check li::before {{ content: counter(c) "  "; color: var(--grey); }}
  .foot {{ margin-top: 3rem; color: var(--grey); font-size: var(--s-1); }}
  @media (max-width: 760px) {{
    .map .row, .status .row {{ grid-template-columns: 1fr; gap: .2rem; }}
    .head {{ display: none !important; }}
    .cell::before {{ content: attr(data-col); display: block; font-size: var(--s-1); letter-spacing: .06em; text-transform: uppercase; color: var(--grey); }}
  }}
</style>
</head>
<body>
<div class="wrap">
<a class="logo" href="/">{LOGO}</a>
<p class="label">{E(pg['name'])} · iteration {it['n']} · {E(it['date'])}</p>
<h1>{E(P['title'][0])}<span class="turn">{E(P['title'][1])}</span></h1>
<p class="lead">{E(P['lead'])}</p>

<h2>Why</h2>
<div class="prose">{''.join(f'<p>{E(p)}</p>' for p in P['why'])}</div>

<h2>Side by side</h2>
<div class="grid map"><div class="row head">{''.join(f'<div>{E(c)}</div>' for c in P['mapping']['columns'])}</div>{mrows}</div>

<h2>A release, step by step</h2>
<ol class="steps">{steps}</ol>

<h2>Where it stands now</h2>
<p>Rebuilt from <a href="/knowledge.json">/knowledge.json</a> at every release step. The door's own status names what it serves at this moment: <a href="https://proofbridge-send.dennis-f79.workers.dev/mcp/status">/mcp/status</a>.</p>
<div class="grid status" style="margin-top:1rem"><div class="row head"><div>Version</div><div>Committed</div><div>Fingerprint</div><div>Served</div><div>Signed</div><div>Bitcoin timestamp</div></div>{status}</div>

<h2>Where the comparison stops</h2>
<ul class="limits">{''.join(f'<li>{E(x)}</li>' for x in P['limits'])}</ul>

<h2>Check it yourself</h2>
<ol class="check">{''.join(f'<li>{paths(link(x))}</li>' for x in P['check'])}</ol>

<h2>Iterations</h2>
<ul class="limits">{''.join(f'<li>{x["n"]} · {E(x["date"])} · {E(x["what"])}</li>' for x in reversed(P['iterations']))}</ul>

<p class="foot"><a href="/proof/">How to check</a> · <a href="/knowledge.json">knowledge.json</a> · <a href="/protocol/index.md">this page as markdown</a> · <a href="/agents/">for agents</a></p>
</div>
</body>
</html>
"""
    open(os.path.join(OUT, 'protocol', 'index.html'), 'w', encoding='utf-8').write(page)
    return pg.get('indexed', False)
