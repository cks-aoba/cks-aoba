"""Build local README artwork. Run with --offline for no-data preview."""
import argparse, base64, io, json, os, re
from collections import Counter
from pathlib import Path
from html import escape
from urllib.request import Request, urlopen
from urllib.parse import quote
import xml.etree.ElementTree as ET
from PIL import Image, ImageOps

ROOT = Path(__file__).resolve().parents[1]
CARDS = ROOT / 'assets/cards'
PROJECT = ROOT / 'assets/projects/anae'
OWNER = os.environ.get('PROFILE_OWNER', 'cks-aoba')
PALETTE = ['#D991AC','#83B8AC','#8CAFD0','#D9B968','#A899CB','#E69A86','#A4ADB9','#C1C2C8']

def api(path, payload=None):
    headers = {'Accept':'application/vnd.github+json','User-Agent':'aoba-profile','X-GitHub-Api-Version':'2022-11-28'}
    if os.getenv('GH_TOKEN'): headers['Authorization']='Bearer '+os.environ['GH_TOKEN']
    if payload is not None: headers['Content-Type']='application/json'
    req = Request('https://api.github.com'+path, headers=headers, data=json.dumps(payload).encode() if payload is not None else None)
    with urlopen(req, timeout=35) as r: return json.load(r)

def collect():
    repos=[]; page=1; user=quote(OWNER,safe='')
    while True:
        batch=api(f'/users/{user}/repos?type=owner&per_page=100&page={page}')
        repos.extend(r for r in batch if not r['fork'] and not r['private'] and r['name'].lower()!=OWNER.lower())
        if len(batch)<100: break
        page+=1
    langs=Counter()
    for r in repos:
        langs.update(api(f'/repos/{user}/{quote(r["name"],safe="")}/languages'))
    query='query($login:String!){user(login:$login){contributionsCollection{totalPullRequestContributions contributionCalendar{totalContributions}}}}'
    try:
        result=api('/graphql', {'query':query,'variables':{'login':OWNER}})
        c=result['data']['user']['contributionsCollection']
        contributions=c['contributionCalendar']['totalContributions']; prs=c['totalPullRequestContributions']
    except (KeyError,TypeError,OSError,ValueError) as e:
        print(f'Contribution metrics unavailable: {e}'); contributions=prs=None
    return {'repos':len(repos),'stars':sum(r['stargazers_count'] for r in repos),'contributions':contributions,'prs':prs}, langs, api(f'/repos/{user}/ANAE_Studio')

def svg_start(w,h,label):
    return f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img" aria-label="{escape(label,quote=True)}"><title>{escape(label)}</title>'

def txt(x,y,s,size=16,fill='#333',weight=400,extra=''):
    return f'<text x="{x}" y="{y}" font-family="Arial, Helvetica, sans-serif" font-size="{size}" font-weight="{weight}" fill="{fill}" {extra}>{escape(str(s))}</text>'

def overview(metrics, langs, dark=False):
    bg,fg,muted,line,track=('#171a20','#e6e8ed','#a4aab5','#30343c','#323640') if dark else ('#ffffff','#27313d','#687480','#e9eaf0','#edf0f4')
    w,h=1000,300
    out=[svg_start(w,h,'GitHub overview'),f'<rect x="1" y="1" width="998" height="298" rx="20" fill="{bg}" stroke="{line}"/>',txt(30,42,'Overview',25,fg,700),txt(970,40,'GITHUB / PUBLIC ACTIVITY',11,muted,600,'text-anchor="end" letter-spacing="1.5"')]
    for i,(label,key) in enumerate([('Repositories','repos'),('Stars earned','stars'),('Contributions · 1y','contributions'),('Pull requests · 1y','prs')]):
        x=30+i*242; value=metrics.get(key)
        out.extend([txt(x,82,label,15,muted),txt(x,121,'—' if value is None else f'{value:,}',32,fg,700)])
        if i<3: out.append(f'<path d="M{x+214} 65V125" stroke="{line}"/>')
    out.extend([f'<path d="M30 145H970" stroke="{line}"/>',txt(30,178,'Languages',17,fg,700),txt(970,178,'Owned public repositories · code bytes · no forks',12,muted,400,'text-anchor="end"'),f'<rect x="30" y="194" width="940" height="10" rx="5" fill="{track}"/>','<defs><clipPath id="bar"><rect x="30" y="194" width="940" height="10" rx="5"/></clipPath></defs>'])
    total=sum(langs.values()); entries=langs.most_common(7); rest=total-sum(v for _,v in entries)
    if rest: entries.append(('Other',rest))
    if total:
        x=30; out.append('<g clip-path="url(#bar)">')
        for i,(name,val) in enumerate(entries):
            width=940*val/total; out.append(f'<rect x="{x:.4f}" y="194" width="{width:.4f}" height="10" fill="{PALETTE[i]}"/>'); x+=width
        out.append('</g>')
        for i,(name,val) in enumerate(entries):
            x=30+(i%4)*242;y=235+(i//4)*29
            out.extend([f'<circle cx="{x+5}" cy="{y-5}" r="5" fill="{PALETTE[i]}"/>',txt(x+17,y,name,14,fg),txt(x+212,y,f'{val/total:.1%}',14,muted,400,'text-anchor="end"')])
    else: out.append(txt(30,238,'Language data will appear after the first refresh.' if not metrics else 'No language data available.',14,muted))
    return '\n'.join(out+['</svg>'])

def screenshots():
    files=[p for p in (PROJECT/'screenshots').iterdir() if p.suffix.lower() in {'.png','.jpg','.jpeg','.webp'}]
    files.sort(key=lambda p:[(0,int(t)) if t.isdigit() else (1,t.lower()) for t in re.split(r'(\d+)',p.name)])
    result=[]
    for p in files[:8]:
        with Image.open(p) as im:
            im=ImageOps.exif_transpose(im).convert('RGBA'); im.thumbnail((1400,900), Image.Resampling.LANCZOS)
            bg=Image.new('RGB',im.size,'#181b22'); bg.paste(im,mask=im.getchannel('A'))
            buffer=io.BytesIO(); bg.save(buffer,format='JPEG',quality=90,optimize=True)
        result.append('data:image/jpeg;base64,'+base64.b64encode(buffer.getvalue()).decode())
    return result

def project_card(data, images):
    # Preserve exact vector paths; change only fill colors on the card.
    root=ET.parse(PROJECT/'logo.svg').getroot()
    logo=[]
    for path in root.findall('{http://www.w3.org/2000/svg}path'):
        color={'ANAE':'#F0A89B','Studio':'#F4E9E8'}[path.attrib['id']]
        logo.append(f'<path d="{escape(path.attrib["d"],quote=True)}" fill="{color}" fill-rule="{path.attrib.get("fill-rule","nonzero")}"/>')
    out=[svg_start(1000,300,'ANAE Studio — Agent-native programmable audio engine'),'''<defs>
    <linearGradient id="bg"><stop stop-color="#30262d"/><stop offset="1" stop-color="#191d26"/></linearGradient>
    <radialGradient id="glow"><stop stop-color="#db8e85" stop-opacity=".22"/><stop offset="1" stop-color="#db8e85" stop-opacity="0"/></radialGradient>
    <clipPath id="outer"><rect x="1" y="1" width="998" height="298" rx="22"/></clipPath>
    <clipPath id="viewport"><rect x="400" y="20" width="580" height="260" rx="14"/></clipPath>
    <clipPath id="screen"><rect width="490" height="226" rx="10"/></clipPath>
    <linearGradient id="fade"><stop stop-color="#201e27" stop-opacity="0"/><stop offset="1" stop-color="#201e27" stop-opacity=".9"/></linearGradient>
    </defs><rect x="1" y="1" width="998" height="298" rx="22" fill="url(#bg)" stroke="#49414a"/><g clip-path="url(#outer)"><ellipse cx="170" cy="50" rx="330" ry="250" fill="url(#glow)"/></g>''',txt(30,37,'OPEN SOURCE  /  01',12,'#C6A7A9',600,'letter-spacing="2"'),'<g transform="translate(30 58) scale(.237)">',*logo,'</g>',txt(30,164,'Agent-native programmable',18,'#F0E9EA',600),txt(30,187,'audio engine & sound design studio.',16,'#D0C5CC'),txt(30,218,'DSP  ·  SoundGraph  ·  AI Agent',13,'#D2A7A5')]
    if data:
        meta=f'{data["stargazers_count"]:,} stars  ·  {data["forks_count"]:,} forks  ·  {data.get("language") or "Open source"}'
    else: meta='Open source · GitHub'
    out.append(txt(30,265,meta,13,'#D6CDD3'))
    if images:
        n=len(images); step=506
        out.append('<g clip-path="url(#viewport)"><g transform="translate(400 28)"><g>')
        if n>1:
            # duplicated first frame for a seamless wrap; hold ~3s between slides
            values=['0 0']; times=[0.0]
            for i in range(n):
                times += [(i+.80)/n,(i+1)/n]; values += [f'{-i*step} 0',f'{-(i+1)*step} 0']
            out.append(f'<animateTransform attributeName="transform" type="translate" values="{";".join(values)}" keyTimes="{";".join(f"{v:.8f}" for v in times)}" dur="{n*4}s" repeatCount="indefinite"/>')
        for i,uri in enumerate(images+(images[:1] if n>1 else [])):
            x=i*step
            out.append(
                f'<g transform="translate({x} 0)">'
                f'<image width="416" height="234" '
                f'preserveAspectRatio="xMidYMid slice" '
                f'clip-path="url(#screen)" '
                f'xlink:href="{uri}"/>'
                f'</g>'
            )
        out.append('</g></g><rect x="958" y="28" width="22" height="226" fill="url(#fade)"/></g>')
        if n>1:
            for i in range(n):
                x=400+290-(n-1)*8+i*16
                out.append(f'<circle cx="{x}" cy="272" r="3.3" fill="#70636f"><animate attributeName="fill" values="{";".join(["#F0A89B" if j==i else "#70636f" for j in range(n)]+["#F0A89B" if i==0 else "#70636f"])}" keyTimes="{";".join(f"{j/n:.8f}" for j in range(n+1))}" calcMode="discrete" dur="{n*4}s" repeatCount="indefinite"/></circle>')
    else:
        # No fabricated screenshots. Simple typography until real assets arrive.
        out.extend(['<path d="M415 48V252" stroke="#53444e"/>',txt(460,112,'From sound synthesis',30,'#F1E6E8',600),txt(460,151,'to intelligent sound design.',30,'#F1E6E8',600),txt(460,210,'View project on GitHub',16,'#E7AC9F'),'<path d="M946 48h18v18m0-18-24 24" fill="none" stroke="#E7AC9F" stroke-width="2" stroke-linecap="round"/>'])
    return '\n'.join(out+['</svg>'])

def main():
    p=argparse.ArgumentParser();p.add_argument('--offline',action='store_true');args=p.parse_args()
    metrics,langs,project=({},Counter(),{}) if args.offline else collect()
    images=screenshots()
    CARDS.mkdir(parents=True,exist_ok=True)
    files={'overview-light.svg':overview(metrics,langs),'overview-dark.svg':overview(metrics,langs,True),'anae-pin.svg':project_card(project,images),'anae-pin-static.svg':project_card(project,images[:1])}
    for name,svg in files.items():
        ET.fromstring(svg); (CARDS/name).write_text(svg+'\n',encoding='utf-8')
    print(f'Generated {len(files)} cards from {len(images)} screenshots.')
if __name__=='__main__': main()
