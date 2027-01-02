import hashlib, json, os, re, urllib.request
from datetime import date, datetime
from pathlib import Path
from zoneinfo import ZoneInfo

def github(path):
    headers = {'Accept': 'application/vnd.github+json', 'User-Agent': 'KriegSata-Profile'}
    if token := os.getenv('GITHUB_TOKEN'):
        headers['Authorization'] = 'Bearer ' + token
    req = urllib.request.Request('https://api.github.com' + path, headers=headers)
    with urllib.request.urlopen(req, timeout=25) as response:
        return json.load(response)

p = Path('metrics.json')
m = json.loads(p.read_text(encoding='utf8'))
baseline = date.fromisoformat(m['baseline_date'])
today = datetime.now(ZoneInfo('Asia/Manila')).date()
total = 523 + max(0, (today - baseline).days)

try:
    repos = [r for r in github('/users/KriegSata/repos?per_page=100') if not r.get('fork')]
    repo_count = len(repos)
    star_count = sum(r.get('stargazers_count', 0) for r in repos)
except Exception:
    repo_count = m.get('repos', 12)
    star_count = m.get('stars', 3)

dp = Path('data.js')
ds = dp.read_text(encoding='utf8')
assets, end = json.JSONDecoder().raw_decode(ds[len('const assets='):])
groups_match = re.search(r'const groups=(\[.*?\]);', ds[len('const assets=') + end:])
tool_count = sum(len(g) for g in json.loads(groups_match.group(1))) if groups_match else 42

m['last_date'] = today.isoformat()
m['active_days'] = total
m['repos'] = repo_count
m['stars'] = star_count
m['tools'] = tool_count
p.write_text(json.dumps(m, indent=2), encoding='utf8')

month_label = today.strftime('%b %Y')
stats_style = (
    '<style>@media(prefers-reduced-motion:no-preference){'
    '.a{transform-box:fill-box;transform-origin:center;animation:pop .55s var(--t) backwards,barWave 4.6s ease-in-out calc(1.2s + var(--t)) infinite}'
    '@keyframes pop{from{opacity:0;transform:scale(.12)}70%{transform:scale(1.06)}}'
    '@keyframes barWave{0%,68%,100%{filter:brightness(1)}80%{filter:brightness(1.45)}}'
    '.live-dot{transform-box:fill-box;transform-origin:center;animation:dotBeat 2.2s ease-in-out infinite}'
    '@keyframes dotBeat{0%,100%{opacity:.55;transform:scale(.85)}50%{opacity:1;transform:scale(1.2)}}'
    '}</style>'
)
for suffix in ['', '-small']:
    sp = Path('assets/stats' + suffix + '.svg')
    s = sp.read_text(encoding='utf8')
    s = re.sub(r'<style>.*?</style>', stats_style, s, count=1, flags=re.S)
    s = s.replace('fill="#ff5148" style="--t:0ms" class="a"', 'fill="#ff5148" class="live-dot"')
    xs = (60, 180, 300, 420) if suffix else (120, 360, 600, 840)
    for x, value in zip(xs, [str(repo_count), str(star_count), str(tool_count), str(total)]):
        s = re.sub(r'(<text x="' + str(x) + r'"[^>]*font-size="24"[^>]*>)[^<]+', lambda match: match[1] + value, s)
    s = re.sub(r'(<text x="' + str(xs[2]) + r'"[^>]*font-size="15"[^>]*>)[^<]+', r'\1tools', s)
    s = re.sub(r'public repos (?:Â)?· [A-Za-z]{3} \d{4}', f'public repos · {month_label}', s)
    s = s.replace(chr(194) + '·', '·')
    s = s.replace('Logarithmic scale', '523 baseline · live GitHub stats')
    s = s.replace('523 baseline · languages self-reported', '523 baseline · live GitHub stats')
    sp.write_text(s, encoding='utf8')

for suffix in ['', '-small']:
    assets['stats' + suffix] = Path('assets/stats' + suffix + '.svg').read_text(encoding='utf8')
dp.write_text('const assets=' + json.dumps(assets) + ds[len('const assets=') + end:], encoding='utf8')

# Use content filenames so GitHub cannot reuse a cached broken image.
readme = Path('README.md')
markdown = readme.read_text(encoding='utf8')
for suffix in ['', '-small']:
    image = Path('assets/stats' + suffix + '.svg')
    tag = hashlib.sha256(image.read_bytes()).hexdigest()[:12]
    name = 'assets/stats' + suffix + '-' + tag + '.svg'
    for old in Path('assets').glob('stats' + suffix + '-*.svg'):
        if re.fullmatch(r'stats' + re.escape(suffix) + r'-[a-f0-9]{12}\.svg', old.name) and old.name != Path(name).name:
            old.unlink()
    Path(name).write_bytes(image.read_bytes())
    pattern = r'(?:https://raw.githubusercontent.com/KriegSata/KriegSata/[^/]+/)?assets/stats' + suffix + r'(?:-[a-f0-9]{12})?\.svg(?:\?[^"]*)?'
    markdown = re.sub(pattern, name, markdown)
markdown = re.sub(
    r'\d+ repos · \d+ stars · [^"]+ active days(?: baseline)?(?=")',
    f'{repo_count} repos · {star_count} stars · {tool_count} tools · {total} active days',
    markdown,
)
readme.write_text(markdown, encoding='utf8')


