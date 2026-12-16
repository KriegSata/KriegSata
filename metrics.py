import json, re, urllib.request
from pathlib import Path

p = Path('metrics.json')
m = json.loads(p.read_text())
calendar = urllib.request.urlopen('https://github.com/users/KriegSata/contributions', timeout=25).read().decode()
if 'data-date=' not in calendar:
    raise RuntimeError('Contribution calendar unavailable')
dates = {d for d, level in re.findall(r'data-date="([0-9-]+)"[^>]*data-level="([0-4])"', calendar) if d > m['baseline_date'] and int(level)}
m['active_dates'] = sorted(set(m['active_dates']) | dates)
p.write_text(json.dumps(m, indent=2))
for suffix in ['', '-small']:
    p = Path('assets/stats' + suffix + '.svg')
    s = p.read_text()
    for x, value in [(420 if suffix else 840, str(523 + len(m['active_dates']))), (300 if suffix else 600, '30+')]:
        s = re.sub(r'(<text x="' + str(x) + r'"[^>]*>)[^<]+', lambda match: match[1] + value, s)
    s = s.replace('Logarithmic scale', '523 baseline · languages self-reported')
    p.write_text(s)
p = Path('data.js')
s = p.read_text()
assets, end = json.JSONDecoder().raw_decode(s[len('const assets='):])
for suffix in ['', '-small']:
    assets['stats' + suffix] = Path('assets/stats' + suffix + '.svg').read_text()
p.write_text('const assets=' + json.dumps(assets) + s[len('const assets=') + end:])
