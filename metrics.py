import json, re, urllib.request
from pathlib import Path

p = Path('metrics.json')
m = json.loads(p.read_text(encoding='utf8'))
calendar = urllib.request.urlopen('https://github.com/users/KriegSata/contributions', timeout=25).read().decode()
if 'data-date=' not in calendar:
    raise RuntimeError('Contribution calendar unavailable')
dates = {d for d, level in re.findall(r'data-date="([0-9-]+)"[^>]*data-level="([0-4])"', calendar) if d > m['baseline_date'] and int(level)}
m['active_dates'] = sorted(set(m['active_dates']) | dates)
p.write_text(json.dumps(m, indent=2), encoding='utf8')
for suffix in ['', '-small']:
    p = Path('assets/stats' + suffix + '.svg')
    s = p.read_text(encoding='utf8')
    for x, value in [(420 if suffix else 840, str(523 + len(m['active_dates']))), (300 if suffix else 600, '30+')]:
        s = re.sub(r'(<text x="' + str(x) + r'"[^>]*font-size="24"[^>]*>)[^<]+', lambda match: match[1] + value, s)
    s = s.replace(chr(194) + '·', '·')
    s = s.replace('Logarithmic scale', '523 baseline · languages self-reported')
    p.write_text(s, encoding='utf8')
p = Path('data.js')
s = p.read_text(encoding='utf8')
assets, end = json.JSONDecoder().raw_decode(s[len('const assets='):])
for suffix in ['', '-small']:
    assets['stats' + suffix] = Path('assets/stats' + suffix + '.svg').read_text(encoding='utf8')
p.write_text('const assets=' + json.dumps(assets) + s[len('const assets=') + end:], encoding='utf8')

# Use content filenames so GitHub cannot reuse a cached broken image.
import hashlib
readme = Path('README.md')
markdown = readme.read_text(encoding='utf8')
for suffix in ['', '-small']:
    image = Path('assets/stats' + suffix + '.svg')
    tag = hashlib.sha256(image.read_bytes()).hexdigest()[:12]
    name = 'assets/stats' + suffix + '-' + tag + '.svg'
    Path(name).write_bytes(image.read_bytes())
    pattern = r'(?:https://raw.githubusercontent.com/KriegSata/KriegSata/[^/]+/)?assets/stats' + suffix + r'(?:-[a-f0-9]{12})?\.svg(?:\?[^"]*)?'
    markdown = re.sub(pattern, name, markdown)
total = 523 + len(m['active_dates'])
markdown = re.sub(r'\d+ active days(?: baseline)?(?=")', f'{total} active days', markdown)
readme.write_text(markdown, encoding='utf8')
