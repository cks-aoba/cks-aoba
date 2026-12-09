"""Generate a self-contained project pin. Use --offline for a no-metrics placeholder."""
import argparse, json, os, urllib.request
from pathlib import Path
from html import escape

p = argparse.ArgumentParser()
p.add_argument('--offline', action='store_true')
args = p.parse_args()
root = Path(__file__).resolve().parents[1]
repo = 'cks-aoba/ANAE_Studio'
metrics = 'Open source  ·  Agent-native audio'
if not args.offline:
    headers = {'Accept': 'application/vnd.github+json', 'User-Agent': 'aoba-profile-pin', 'X-GitHub-Api-Version': '2022-11-28'}
    if os.environ.get('GH_TOKEN'):
        headers['Authorization'] = 'Bearer ' + os.environ['GH_TOKEN']
    req = urllib.request.Request('https://api.github.com/repos/' + repo, headers=headers)
    with urllib.request.urlopen(req, timeout=30) as res:
        data = json.load(res)
    metrics = f"★ {data['stargazers_count']:,} stars   ·   {data['forks_count']:,} forks"
svg = f'''<svg xmlns="http://www.w3.org/2000/svg" width="1000" height="160" viewBox="0 0 1000 160" role="img" aria-labelledby="title desc">
<title id="title">ANAE Studio</title><desc id="desc">Open-source agent-native programmable audio engine. {escape(metrics)}</desc>
<rect x="0" y="0" width="1000" height="160" rx="68" fill="#EAA096"/>
<g fill="#74362F" font-family="Arial, sans-serif">
<text x="42" y="40" font-size="16" letter-spacing="2">OPEN SOURCE / 01</text>
<text x="42" y="82" font-size="36" font-weight="700">ANAE Studio</text>
<text x="44" y="111" font-size="19">Agent-Native Programmable Audio Engine</text>
<text x="44" y="136" font-size="15">{escape(metrics)}</text>
<path d="M692 83h19l12-22 13 43 14-62 15 83 14-63 13 36 12-15h28" fill="none" stroke="#74362F" stroke-width="4" stroke-linecap="round" stroke-linejoin="round"/>
<path d="M909 56h27v27m0-27-32 32" fill="none" stroke="#74362F" stroke-width="4" stroke-linecap="round" stroke-linejoin="round"/>
</g></svg>'''
(root / 'docs/assets/anae-pin.svg').write_text(svg+'\n', encoding='utf-8')
