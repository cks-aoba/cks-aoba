import argparse, base64, json, os, urllib.request
from html import escape
from pathlib import Path
p=argparse.ArgumentParser(); p.add_argument('--offline',action='store_true'); args=p.parse_args()
root=Path(__file__).resolve().parents[1]; cards=root/'assets/cards'; metrics='Open source · Agent-native audio'
if not args.offline:
    headers={'Accept':'application/vnd.github+json','User-Agent':'aoba-profile-pin','X-GitHub-Api-Version':'2022-11-28'}
    if os.getenv('GH_TOKEN'): headers['Authorization']='Bearer '+os.environ['GH_TOKEN']
    req=urllib.request.Request('https://api.github.com/repos/cks-aoba/ANAE_Studio',headers=headers)
    with urllib.request.urlopen(req,timeout=30) as response: d=json.load(response)
    metrics=f"★ {d['stargazers_count']:,} stars   ·   {d['forks_count']:,} forks   ·   {d.get('language') or 'Open source'}"
logo=base64.b64encode((cards/'anae-logo.png').read_bytes()).decode()
svg=f'''<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="1264" height="180" viewBox="0 0 1264 180" role="img"><title>ANAE Studio</title><rect width="1264" height="180" rx="70" fill="#E9A095"/><image x="34" y="31" width="300" height="118" xlink:href="data:image/png;base64,{logo}"/><path d="M365 33V147" stroke="#74362F" stroke-width="1.5"/><g font-family="Arial,sans-serif" fill="#74362F"><text x="400" y="43" font-size="17" letter-spacing="2">OPEN SOURCE / 01</text><text x="400" y="85" font-size="36" font-weight="bold">ANAE Studio</text><text x="400" y="115" font-size="21">Agent-Native Programmable Audio Engine</text><text x="400" y="145" font-size="18">{escape(metrics)}</text></g><path d="M1181 62h28v28m0-28-35 35" fill="none" stroke="#74362F" stroke-width="4" stroke-linecap="round" stroke-linejoin="round"/></svg>'''
(cards/'anae-pin.svg').write_text(svg+'\n',encoding='utf-8')
