import json
from datetime import date, timedelta
from pathlib import Path
from xml.sax.saxutils import escape
import argparse
import os
import urllib.request

root = Path(__file__).resolve().parents[1]
# Data and generated assets live in the profile repository.

def load(name):
    return json.loads((root / 'data' / f'{name}.json').read_text())

def save(name, data):
    (root / 'data' / f'{name}.json').write_text(json.dumps(data, indent=2, sort_keys=True) + '\n')

def refresh():
    query = 'query($login:String!){user(login:$login){contributionsCollection{contributionCalendar{totalContributions weeks{contributionDays{date contributionCount}}}}}}'
    request = urllib.request.Request('https://api.github.com/graphql', data=json.dumps({'query':query,'variables':{'login':'Abhi-2812'}}).encode(), headers={'Authorization':'Bearer '+os.environ['PROFILE_TOKEN'],'Content-Type':'application/json','User-Agent':'profile-contribution-graph'})
    with urllib.request.urlopen(request, timeout=30) as response:
        result = json.load(response)
    if result.get('errors'):
        raise RuntimeError(str(result['errors']))
    calendar = result['data']['user']['contributionsCollection']['contributionCalendar']
    counts = {d['date']:d['contributionCount'] for w in calendar['weeks'] for d in w['contributionDays']}
    if sum(counts.values()) != calendar['totalContributions']:
        raise ValueError('Calendar totals do not match')
    personal = load('personal')
    personal.update(counts)
    save('personal', personal)

parser=argparse.ArgumentParser()
parser.add_argument('--refresh',action='store_true')
args=parser.parse_args()
if args.refresh: refresh()
personal, company = load('personal'), load('company')
end=date.fromisoformat(max(personal))
start=end-timedelta(days=364)
days=[start+timedelta(days=i) for i in range(365)]
anchor=start-timedelta(days=(start.weekday()+1)%7)
p=[personal.get(str(d),0) for d in days]; c=[company.get(str(d),0) for d in days]
for theme, bg, fg, muted, border, palette in [
 ('dark','#0d1117','#e6edf3','#8b949e','#30363d',['#212033','#443070','#7952c9','#448bc9','#58dff5']),
 ('light','#ffffff','#24292f','#57606a','#d0d7de',['#eceef3','#d9c8fa','#a58ae8','#547ac5','#087f9c'])]:
    out=[f'<svg xmlns="http://www.w3.org/2000/svg" width="800" height="228" viewBox="0 0 800 228" role="img" aria-label="Combined contribution activity: {sum(p)+sum(c)} contributions">',f'<rect x="0.5" y="0.5" width="799" height="227" rx="10" fill="{bg}" stroke="{border}"/>']
    out.append("""<style>
  @keyframes wave {
    0%, 100% {
      opacity: 1;
      filter: brightness(1);
    }
    8% {
      opacity: .85;
      filter: brightness(1.65);
    }
    16%, 90% {
      opacity: 1;
      filter: brightness(1);
    }
  }

  .active, .peak {
    animation: wave 12s ease-in-out infinite;
    animation-delay: var(--delay);
  }

  @media (prefers-reduced-motion: reduce) {
    .active, .peak {
      animation: none;
      opacity: 1;
      filter: none;
    }
  }
</style>""")
    def label(x,y,s,size=12,color=fg,weight=400):
        out.append(f'<text x="{x}" y="{y}" fill="{color}" font-family="Arial, sans-serif" font-size="{size}" font-weight="{weight}">{escape(str(s))}</text>')
    label(22,29,f'{sum(p)+sum(c)} combined contributions',19,fg,600)
    label(22,48,f'{start:%d %b %Y} – {end:%d %b %Y} · Personal + professional',11,muted)
    for i,d in enumerate(days):
        offset=(d-anchor).days; x=52+offset//7*13.5; y=77+offset%7*13.5
        if i==0 or (d.day==1 and (d-start).days>14): label(x,69,d.strftime('%b'),10,muted)
        n=p[i]+c[i]; level=0 if n==0 else 1 if n<=3 else 2 if n<=7 else 3 if n<=12 else 4
        motion = f' class="{"peak" if level == 4 else "active"}" style="--delay:{offset//7*0.18:.3f}s"' if n else ''
        out.append(f'<rect x="{x}" y="{y}" width="11" height="11" rx="2" fill="{palette[level]}"{motion}><title>{d}: {n} contributions ({p[i]} personal, {c[i]} professional)</title></rect>')
    for row,name in [(1,'Mon'),(3,'Wed'),(5,'Fri')]: label(16,86+row*13.5,name,10,muted)
    label(22,191,f'Personal: {sum(p)}    Professional: {sum(c)}',12,fg,600)
    label(614,191,'Less',10,muted)
    for i,color in enumerate(palette):out.append(f'<rect x="{643+i*14}" y="182" width="11" height="11" rx="2" fill="{color}"/>')
    label(716,191,'More',10,muted)
    label(22,212,f'Professional snapshot through {max(company)} · Custom combined calendar',10,muted)
    out.append('</svg>')
    (root/'assets'/f'contributions-{theme}.svg').write_text('\n'.join(out)+'\n', encoding='utf-8')
print(f'Personal: {sum(p)} | Professional: {sum(c)} | Combined: {sum(p)+sum(c)}')
