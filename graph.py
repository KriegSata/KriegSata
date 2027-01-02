import hashlib,json,re,sys,urllib.request,os
from pathlib import Path
from html import escape
def request(path):
    headers = {'Accept': 'application/vnd.github+json', 'User-Agent': 'KriegSata-Profile'}
    if token := os.getenv('GITHUB_TOKEN'):
        headers['Authorization'] = 'Bearer ' + token
    req = urllib.request.Request('https://api.github.com' + path, headers=headers)
    with urllib.request.urlopen(req, timeout=25) as response:
        return json.load(response)

if len(sys.argv) > 1:
    rows = [e for e in json.load(open(sys.argv[1], encoding='utf8')) if e['type'] == 'PushEvent' and e['repo']['name'].lower() != 'kriegsata/kriegsata']
else:
    repos = request('/users/KriegSata/repos?sort=pushed&per_page=30')
    repos = [repo for repo in repos if not repo['fork'] and repo['name'].lower() != 'kriegsata']
    rows = []
    for repo in repos[:4]:
        path = '/repos/' + repo['full_name'] + '/commits?per_page=6'
        try:
            commits = request(path)
        except urllib.error.HTTPError as error:
            if error.code == 409:
                continue
            raise
        for commit in commits:
            rows.append({'repo': {'name': repo['full_name']},
                         'payload': {'head': commit['sha'], 'ref': repo['default_branch']},
                         'created_at': commit['commit']['committer']['date']})
rows = sorted(rows, key=lambda row: row['created_at'], reverse=True)[:6]
if not rows: raise SystemExit('No public commits')
for w,k,light in [(960,'',False),(480,'-small',False),(960,'-light',True)]:
 small=w==480
 dy=60 if small else 42
 h=74+dy*len(rows)
 line_len=dy*(len(rows)-1)
 y_end=78+line_len
 bg='#fffbfa' if light else '#0e0b0e'
 border='#e4d2d4' if light else '#39282b'
 fg='#1c1116' if light else '#fff3ef'
 red='#d63631' if light else '#ff6259'
 gray='#6b5159' if light else '#beafb4'
 base_line='#ecd6d8' if light else '#57262a'
 glow_core='#ffb3a8' if light else '#ffd0c7'
 sha_peak='#ff8a7a' if light else '#ffc4b8'
 def text(x,y,v,c=fg,cls=''):
  ca=f' class="{cls}"' if cls else ''
  return f'<text{ca} x="{x}" y="{y}" fill="{c}">{escape(v)}</text>'
 svg=f"""<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" font-family="Consolas,monospace" font-size="16">
 <defs><radialGradient id="sigGlow"><stop offset="0%" stop-color="{glow_core}"/><stop offset="55%" stop-color="{red}" stop-opacity=".85"/><stop offset="100%" stop-color="{red}" stop-opacity="0"/></radialGradient></defs>
 <style>@media(prefers-reduced-motion:no-preference){{.push{{animation:logIn .6s backwards}}@keyframes logIn{{from{{opacity:0;transform:translateY(-12px)}}}}.head-ring{{transform-box:fill-box;transform-origin:center;animation:headPing 2.4s cubic-bezier(.16,.84,.44,1) infinite}}@keyframes headPing{{0%{{opacity:.9;transform:scale(1)}}70%,100%{{opacity:0;transform:scale(2.3)}}}}.head-sha{{animation:shaGlow 3.2s ease-in-out infinite}}@keyframes shaGlow{{0%,100%{{fill:{red}}}50%{{fill:{sha_peak}}}}}.live-dot{{transform-box:fill-box;transform-origin:center;animation:dotBeat 2s ease-in-out infinite}}@keyframes dotBeat{{0%,100%{{opacity:.55;transform:scale(.85)}}50%{{opacity:1;transform:scale(1.18)}}}}.branch-dash{{stroke-dasharray:6 10;animation:dashFlow 2.6s linear infinite}}@keyframes dashFlow{{to{{stroke-dashoffset:-32}}}}}}</style>
 <rect width="100%" height="100%" fill="{bg}" rx="14" stroke="{border}"/>
 <rect class="live-dot" x="24" y="26" width="11" height="11" rx="2" fill="{red}"/>
 {text(46,38,'about').replace('<text ', '<text font-size="20" font-weight="700" ')}{text(132,38,'git log --graph',gray)}{text(w-158,38,'public commits',red)}
 <path d="M34 78v{line_len}" stroke="{base_line}" stroke-width="2"/>
 <path class="branch-dash" d="M34 78v{line_len}" stroke="{red}" stroke-width="2" opacity=".85"/>
 <circle cx="34" cy="78" r="7" fill="url(#sigGlow)"><animate attributeName="cy" values="78;{y_end};78" dur="4.2s" repeatCount="indefinite"/><animate attributeName="opacity" values="0;1;1;0" keyTimes="0;0.1;0.9;1" dur="4.2s" repeatCount="indefinite"/></circle>
 <rect class="head-ring" x="28" y="72" width="12" height="12" rx="2" fill="none" stroke="{red}" stroke-width="1.8"/>"""
 for i,e in enumerate(rows):
  y=78+i*dy
  repo=e['repo']['name']
  sha=e['payload']['head']
  branch=e['payload']['ref'].removeprefix('refs/heads/')
  svg+=f"""<a class="push" style="animation-delay:{i*140}ms" href="https://github.com/{escape(repo)}/commit/{sha}" target="_blank" rel="noopener"><rect x="21" y="{y-17}" width="{w-40}" height="{dy}" fill="transparent"/><rect x="28" y="{y-6}" width="12" height="12" rx="2" stroke="{red}" stroke-width="2" fill="{red if i else bg}"/>{text(58,y+5,sha[:7],red,'' if i else 'head-sha')}{text(150,y+5,repo.split('/')[1][:29])}{text(58 if small else 558,y+28 if small else y+5,'↳ '+branch[:20],gray)}{text(w-119,y+28 if small else y+5,e['created_at'][:10],gray)}</a>"""
 Path('assets/about'+k+'.svg').write_text(svg+'</svg>',encoding='utf8')

data_path = Path('data.js')
data_text = data_path.read_text(encoding='utf8')
assets, end = json.JSONDecoder().raw_decode(data_text[len('const assets='):])
for suffix in ['', '-small']:
    assets['about' + suffix] = Path('assets/about' + suffix + '.svg').read_text(encoding='utf8')
data_path.write_text('const assets=' + json.dumps(assets) + data_text[len('const assets=') + end:], encoding='utf8')

dark_tag = hashlib.sha256(Path('assets/about.svg').read_bytes()).hexdigest()[:12]
light_tag = hashlib.sha256(Path('assets/about-light.svg').read_bytes()).hexdigest()[:12]
dark_name = f'assets/about-{dark_tag}.svg'
light_name = f'assets/about-light-{light_tag}.svg'

for old in Path('assets').glob('about-*.svg'):
    if re.fullmatch(r'about-[a-f0-9]{12}\.svg', old.name) and old.name != Path(dark_name).name:
        old.unlink()
for old in Path('assets').glob('about-small-*.svg'):
    if re.fullmatch(r'about-small-[a-f0-9]{12}\.svg', old.name):
        old.unlink()
for old in Path('assets').glob('about-light-*.svg'):
    if re.fullmatch(r'about-light-[a-f0-9]{12}\.svg', old.name) and old.name != Path(light_name).name:
        old.unlink()

Path(dark_name).write_bytes(Path('assets/about.svg').read_bytes())
Path(light_name).write_bytes(Path('assets/about-light.svg').read_bytes())

readme = Path('README.md')
markdown = readme.read_text(encoding='utf8')
tag_html = (
    f'<picture>'
    f'<source media="(prefers-color-scheme: light)" srcset="{light_name}">'
    f'<source media="(prefers-color-scheme: dark)" srcset="{dark_name}">'
    f'<img width="100%" alt="Recent public commits by KriegSata" src="{dark_name}">'
    f'</picture>'
)
pattern = re.compile(r'<picture>[^<]*<source[^>]*assets/about-(?:small|light)[^<]*(?:<source[^>]*assets/about-[^<]*)?<img[^>]*assets/about[^>]*></picture>')
if pattern.search(markdown):
    markdown = pattern.sub(tag_html, markdown, count=1)
readme.write_text(markdown, encoding='utf8')


