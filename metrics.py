import hashlib, json, re
from datetime import date, datetime
from pathlib import Path
from zoneinfo import ZoneInfo

p = Path('metrics.json')
m = json.loads(p.read_text(encoding='utf8'))
baseline = date.fromisoformat(m['baseline_date'])
today = datetime.now(ZoneInfo('Asia/Manila')).date()
total = 523 + max(0, (today - baseline).days)
m['last_date'] = today.isoformat()
m['active_days'] = total
p.write_text(json.dumps(m, indent=2), encoding='utf8')

for suffix in ['', '-small']:
    sp = Path('assets/stats' + suffix + '.svg')
    s = sp.read_text(encoding='utf8')
    for x, value in [(420 if suffix else 840, str(total)), (300 if suffix else 600, '30+')]:
        s = re.sub(r'(<text x="' + str(x) + r'"[^>]*font-size="24"[^>]*>)[^<]+', lambda match: match[1] + value, s)
    s = s.replace(chr(194) + '·', '·')
    s = s.replace('Logarithmic scale', '523 baseline · languages self-reported')
    sp.write_text(s, encoding='utf8')

dp = Path('data.js')
ds = dp.read_text(encoding='utf8')
assets, end = json.JSONDecoder().raw_decode(ds[len('const assets='):])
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
markdown = re.sub(r'\d+ active days(?: baseline)?(?=")', f'{total} active days', markdown)
readme.write_text(markdown, encoding='utf8')

