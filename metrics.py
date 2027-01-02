import hashlib, json, math, os, re, sys, urllib.request
from datetime import date, datetime
from pathlib import Path
from zoneinfo import ZoneInfo

def github(path):
    headers = {
        'Accept': 'application/vnd.github+json',
        'User-Agent': 'KriegSata-Profile',
        'Cache-Control': 'no-cache',
    }
    if token := os.getenv('GITHUB_TOKEN'):
        headers['Authorization'] = 'Bearer ' + token
    req = urllib.request.Request('https://api.github.com' + path, headers=headers)
    with urllib.request.urlopen(req, timeout=25) as response:
        return json.load(response)

def fetch_repos(user='KriegSata'):
    all_repos = []
    page = 1
    while True:
        batch = github(f'/users/{user}/repos?type=owner&per_page=100&page={page}')
        if not batch:
            break
        all_repos.extend(batch)
        if len(batch) < 100:
            break
        page += 1
    return all_repos

def render_stats_svg(small, repo_count, star_count, tool_count, total, month_label, light=False):
    width = 480 if small else 960
    centers = (60, 180, 300, 420) if small else (120, 360, 600, 840)
    dividers = (120, 240, 360) if small else (240, 480, 720)
    columns = [
        ('repos', repo_count),
        ('stars', star_count),
        ('tools', tool_count),
        ('active days', total),
    ]
    max_val = max((val for _, val in columns), default=0) or 1

    if light:
        bg, border, fg, muted, div_col, accent = '#fffbfa', '#e4d2d4', '#1c1116', '#6b5159', '#e8d7d9', '#d63631'
        wave_peak = 'filter:brightness(1.22) saturate(1.15)'
    else:
        bg, border, fg, muted, div_col, accent = '#0e0b0e', '#39282b', '#fff3ef', '#c3b5b6', '#302427', '#ff5148'
        wave_peak = 'filter:brightness(1.45)'

    stats_style = (
        '<style>@media(prefers-reduced-motion:no-preference){'
        '.a{transform-box:fill-box;transform-origin:center;animation:pop .55s var(--t) backwards,barWave 4.6s ease-in-out calc(1.2s + var(--t)) infinite}'
        '@keyframes pop{from{opacity:0;transform:scale(.12)}70%{transform:scale(1.06)}}'
        f'@keyframes barWave{{0%,68%,100%{{filter:brightness(1)}}80%{{{wave_peak}}}}}'
        '.live-dot{transform-box:fill-box;transform-origin:center;animation:dotBeat 2.2s ease-in-out infinite}'
        '@keyframes dotBeat{0%,100%{opacity:.55;transform:scale(.85)}50%{opacity:1;transform:scale(1.2)}}'
        '}</style>'
    )
    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="266" viewBox="0 0 {width} 266" font-family="Consolas,monospace">',
        stats_style,
        f'<rect x=".5" y=".5" width="{width - 1}" height="265" rx="14" fill="{bg}" stroke="{border}"/>',
        f'<rect x="24" y="26" width="11" height="11" rx="1.4" fill="{accent}" class="live-dot"/>',
        f'<text x="46" y="38" font-size="20" fill="{fg}" font-weight="700" text-anchor="start">stats</text>',
        f'<text x="125" y="37" font-size="14" fill="{muted}" font-weight="400" text-anchor="start">public repos · {month_label}</text>',
    ]
    for col_idx, (cx, (label, val)) in enumerate(zip(centers, columns)):
        bars = max(1, min(12, round(12 * math.log1p(val) / math.log1p(max_val))))
        value_y = 185 - (bars - 1) * 7 - 13
        parts.append(f'<text x="{cx}" y="220" font-size="15" fill="{muted}" font-weight="400" text-anchor="middle">{label}</text>')
        parts.append(f'<text x="{cx}" y="{value_y}" font-size="24" fill="{fg}" font-weight="700" text-anchor="middle">{val}</text>')
        for i in range(bars):
            y = 185 - i * 7
            color = f'rgb({140 + i * 9},{12 + i * 4},{25 + i * 3})'
            delay = col_idx * 170 + i * 75
            parts.append(f'<rect x="{cx - 29}" y="{y}" width="58" height="6" rx="1.4" fill="{color}" style="--t:{delay}ms" class="a"/>')
    parts.append(f'<text x="20" y="250" font-size="13" fill="{muted}" font-weight="400" text-anchor="start">523 baseline · live GitHub stats</text>')
    for dx in dividers:
        parts.append(f'<path d="M{dx} 65v164" stroke="{div_col}"/>')
    parts.append('</svg>')
    return ''.join(parts)

p = Path('metrics.json')
m = json.loads(p.read_text(encoding='utf8'))
baseline = date.fromisoformat(m['baseline_date'])
today = datetime.now(ZoneInfo('Asia/Manila')).date()
total = 523 + max(0, (today - baseline).days)

try:
    all_repos = fetch_repos('KriegSata')
    repo_count = sum(1 for r in all_repos if not r.get('fork'))
    star_count = sum(r.get('stargazers_count', 0) for r in all_repos)
except Exception as exc:
    print(f'Warning: GitHub API fetch failed: {exc}', file=sys.stderr)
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
for suffix in ['', '-small']:
    sp = Path('assets/stats' + suffix + '.svg')
    svg = render_stats_svg(bool(suffix), repo_count, star_count, tool_count, total, month_label, light=False)
    sp.write_text(svg, encoding='utf8')
    assets['stats' + suffix] = svg

light_svg = render_stats_svg(False, repo_count, star_count, tool_count, total, month_label, light=True)
Path('assets/stats-light.svg').write_text(light_svg, encoding='utf8')

dp.write_text('const assets=' + json.dumps(assets) + ds[len('const assets=') + end:], encoding='utf8')

# Use content filenames so GitHub cannot reuse a cached broken image.
dark_tag = hashlib.sha256(Path('assets/stats.svg').read_bytes()).hexdigest()[:12]
light_tag = hashlib.sha256(Path('assets/stats-light.svg').read_bytes()).hexdigest()[:12]
dark_name = f'assets/stats-{dark_tag}.svg'
light_name = f'assets/stats-light-{light_tag}.svg'

for old in Path('assets').glob('stats-*.svg'):
    if re.fullmatch(r'stats-[a-f0-9]{12}\.svg', old.name) and old.name != Path(dark_name).name:
        old.unlink()
for old in Path('assets').glob('stats-small-*.svg'):
    if re.fullmatch(r'stats-small-[a-f0-9]{12}\.svg', old.name):
        old.unlink()
for old in Path('assets').glob('stats-light-*.svg'):
    if re.fullmatch(r'stats-light-[a-f0-9]{12}\.svg', old.name) and old.name != Path(light_name).name:
        old.unlink()

Path(dark_name).write_bytes(Path('assets/stats.svg').read_bytes())
Path(light_name).write_bytes(Path('assets/stats-light.svg').read_bytes())

readme = Path('README.md')
markdown = readme.read_text(encoding='utf8')
alt_text = f'{repo_count} repos · {star_count} stars · {tool_count} tools · {total} active days'
tag_html = (
    f'<picture>'
    f'<source media="(prefers-color-scheme: light)" srcset="{light_name}">'
    f'<source media="(prefers-color-scheme: dark)" srcset="{dark_name}">'
    f'<img width="100%" alt="{alt_text}" src="{dark_name}">'
    f'</picture>'
)
pattern = re.compile(r'<picture>[^<]*<source[^>]*assets/stats-(?:small|light)[^<]*(?:<source[^>]*assets/stats-[^<]*)?<img[^>]*assets/stats[^>]*></picture>')
if pattern.search(markdown):
    markdown = pattern.sub(tag_html, markdown, count=1)
readme.write_text(markdown, encoding='utf8')

index_path = Path('index.html')
if index_path.exists():
    index_html = index_path.read_text(encoding='utf8')
    index_html = re.sub(
        r'(<div\s+data-art="stats"\s+role="img"\s+aria-label=")[^"]*(")',
        lambda match: f'{match.group(1)}{repo_count} public non-fork repositories, {star_count} stars, {tool_count} tools, {total} active days.{match.group(2)}',
        index_html,
        count=1,
    )
    index_path.write_text(index_html, encoding='utf8')

print(f'Updated stats: {repo_count} repos, {star_count} stars, {tool_count} tools, {total} active days')
