import argparse, json, os, subprocess, tempfile, urllib.request
from pathlib import Path
from datetime import date, timedelta
from xml.etree import ElementTree
root = Path(__file__).resolve().parents[1]

def load(name):
    data = json.loads((root/'data'/f'{name}.json').read_text(encoding='utf-8-sig'))
    if not data or not all(type(v) is int and v >= 0 and date.fromisoformat(k) for k,v in data.items()):
        raise ValueError(f'Invalid daily counts: {name}')
    return data

def refresh(personal):
    query='query { viewer { login contributionsCollection { contributionCalendar { totalContributions weeks { contributionDays { date contributionCount } } } } } }'
    req=urllib.request.Request('https://api.github.com/graphql',data=json.dumps({'query':query}).encode(),headers={'Authorization':'Bearer '+os.environ['PROFILE_TOKEN'],'Content-Type':'application/json','User-Agent':'combined-calendar'})
    with urllib.request.urlopen(req,timeout=40) as res: result=json.load(res)
    if result.get('errors'): raise RuntimeError(str(result['errors']))
    user=result['data']['viewer']
    if user['login'].lower()!='abhi-2812': raise ValueError('PROFILE_TOKEN must belong to personal account')
    cal=user['contributionsCollection']['contributionCalendar']
    counts={d['date']:d['contributionCount'] for w in cal['weeks'] for d in w['contributionDays']}
    if sum(counts.values())!=cal['totalContributions']: raise ValueError('Calendar totals mismatch')
    personal.update(counts)
    return personal

parser=argparse.ArgumentParser(); parser.add_argument('--refresh',action='store_true'); parser.add_argument('--renderer',required=True); args=parser.parse_args()
p,c=load('personal'),load('company')
if args.refresh: p=refresh(p)
end=date.fromisoformat(max(p)); start=end-timedelta(days=364)
days=[]; run=longest=0
for i in range(365):
    key=str(start+timedelta(days=i)); a,b=p.get(key,0),c.get(key,0); n=a+b
    days.append(dict(date=key,personal=a,company=b,total=n)); run=run+1 if n else 0; longest=max(longest,run)
pt=sum(d['personal'] for d in days); ct=sum(d['company'] for d in days)
meta=dict(days=days,personal=pt,company=ct,total=pt+ct,peak=max(days,key=lambda d:d['total']),longest=longest,companyEnd=max(c))
# Render to temporary staging directory; publish only after XML validation.
with tempfile.TemporaryDirectory() as tmp:
    stage=Path(tmp); (stage/'data').mkdir(); (stage/'assets').mkdir()
    (stage/'data'/'combined-render.json').write_text(json.dumps(meta),encoding='utf-8')
    subprocess.run(['node',str(Path(args.renderer).resolve()),str(stage)],check=True)
    for theme in ('dark','light'):
        f=stage/'assets'/f'contributions-{theme}.svg'; ElementTree.parse(f)
    for theme in ('dark','light'):
        f=stage/'assets'/f'contributions-{theme}.svg'; (root/'assets'/f.name).write_bytes(f.read_bytes())
if args.refresh: (root/'data'/'personal.json').write_text(json.dumps(p,indent=2,sort_keys=True)+'\n',encoding='utf-8')
print(f'Personal: {pt} | Professional: {ct} | Combined: {pt+ct}')
