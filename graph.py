import json,sys,urllib.request,os
from pathlib import Path
from html import escape
api='https://api.github.com/users/KriegSata/events/public?per_page=100'
events=json.load(open(sys.argv[1])) if len(sys.argv)>1 else json.load(urllib.request.urlopen(urllib.request.Request(api,headers={'Authorization':'Bearer '+os.environ['GITHUB_TOKEN']}),timeout=25))
events.sort(key=lambda e:e['created_at'],reverse=True)
rows=[e for e in events if e['type']=='PushEvent' and e['repo']['name'].lower()!='kriegsata/kriegsata'][:6]
if not rows: raise SystemExit('No public pushes')
for w,k in [(960,''),(480,'-small')]:
 small=w==480
 dy=60 if small else 42
 h=74+dy*len(rows)
 def text(x,y,v,c='#fff3ef'):
  return f'<text x="{x}" y="{y}" fill="{c}">{escape(v)}</text>'
 red='#ff6259'
 gray='#beafb4'
 svg=f"""<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" font-family="Consolas,monospace" font-size="16">
 <style>@media(prefers-reduced-motion:no-preference){{.push{{animation:logIn .6s backwards}}@keyframes logIn{{from{{opacity:0;transform:translateY(-12px)}}}}}}</style>
 <rect width="100%" height="100%" fill="#0e0b0e" rx="14" stroke="#39282b"/>
 <rect x="24" y="26" width="11" height="11" fill="{red}"/>
 {text(46,38,'about').replace('<text ', '<text font-size="20" font-weight="700" ')}{text(132,38,'git log --graph',gray)}{text(w-158,38,'public pushes',red)}
 <path d="M34 78v{dy*(len(rows)-1)}" stroke="{red}" stroke-width="2"/>"""
 for i,e in enumerate(rows):
  y=78+i*dy
  repo=e['repo']['name']
  sha=e['payload']['head']
  branch=e['payload']['ref'].removeprefix('refs/heads/')
  svg+=f"""<a class="push" style="animation-delay:{i*180}ms" href="https://github.com/{escape(repo)}/commit/{sha}" target="_blank" rel="noopener"><rect x="21" y="{y-17}" width="{w-40}" height="{dy}" fill="transparent"/><rect x="28" y="{y-6}" width="12" height="12" rx="2" stroke="{red}" stroke-width="2" fill="{red if i else '#0e0b0e'}"/>{text(58,y+5,sha[:7],red)}{text(150,y+5,repo.split('/')[1][:29])}{text(58 if small else 558,y+28 if small else y+5,'↳ '+branch[:20],gray)}{text(w-119,y+28 if small else y+5,e['created_at'][:10],gray)}</a>"""
 Path('assets/about'+k+'.svg').write_text(svg+'</svg>',encoding='utf8')
