import base64, hashlib, json, re, xml.etree.ElementTree as ET
from html import escape
from pathlib import Path


def darken_light_icon(data_uri: str) -> str:
    prefix, b64 = data_uri.split(',', 1)
    svg = base64.b64decode(b64).decode('utf8', errors='replace')
    for light_hex in ('#eee', '#f1eded', '#e5e8f8'):
        svg = re.sub(re.escape(light_hex), '#1c1116', svg, flags=re.IGNORECASE)
    return prefix + ',' + base64.b64encode(svg.encode('utf8')).decode('ascii')


def load_stack():
    ds = Path('data.js').read_text(encoding='utf8')
    groups = json.loads(re.search(r'const groups=(\[.*?\]);', ds).group(1))
    icons = json.loads(re.search(r'const icons=(\[.*?\]);', ds).group(1))
    names = [n for g in groups for n in g]
    if len(names) != len(icons):
        raise SystemExit(f'Stack mismatch: {len(names)} names vs {len(icons)} icons')
    return names, icons


def build_marquee_svg(names, icons, w: int, light: bool = False) -> str:
    card_w, card_h, gap = 114, 82, 10
    step = card_w + gap
    row_ys = [64, 156, 248]
    h = 348

    if light:
        bg = '#fffbfa'
        border = '#e4d2d4'
        tile_bg = '#f7efee'
        tile_border = '#ebdadb'
        text_primary = '#1c1116'
        text_muted = '#6b5159'
        accent = '#d63631'
        stripe_op = '.45'
    else:
        bg = '#0e0b0e'
        border = '#39282b'
        tile_bg = '#161215'
        tile_border = '#2c2125'
        text_primary = '#fff4ee'
        text_muted = '#c3b5b6'
        accent = '#ff6259'
        stripe_op = '.35'

    # Split into 3 balanced rows: for 44 tools -> 15, 15, 14
    n = len(names)
    c1 = (n + 2) // 3
    c2 = c1 + (n - c1 + 1) // 2
    slices = [(0, c1), (c1, c2), (c2, n)]

    defs = [
        '<defs>',
        f'<clipPath id="vp"><rect x="16" y="58" width="{w-32}" height="{h-68}" rx="8"/></clipPath>',
        '<linearGradient id="fadeL" x1="0" y1="0" x2="1" y2="0">'
        f'<stop offset="0%" stop-color="{bg}"/><stop offset="100%" stop-color="{bg}" stop-opacity="0"/>'
        '</linearGradient>',
        '<linearGradient id="fadeR" x1="0" y1="0" x2="1" y2="0">'
        f'<stop offset="0%" stop-color="{bg}" stop-opacity="0"/><stop offset="100%" stop-color="{bg}"/>'
        '</linearGradient>',
    ]
    for idx, (name, icon) in enumerate(zip(names, icons)):
        use_icon = darken_light_icon(icon) if (light and name in ('GitHub', 'Gradle')) else icon
        fs = 14 if len(name) <= 10 else (12.5 if len(name) <= 12 else (11.5 if len(name) <= 13 else 10.5))
        defs.append(
            f'<g id="t{idx}">'
            f'<rect width="{card_w}" height="{card_h}" rx="10" fill="{tile_bg}" stroke="{tile_border}"/>'
            f'<rect x="1" y="1" width="{card_w-2}" height="2" rx="1" fill="{accent}" opacity="{stripe_op}"/>'
            f'<image x="{(card_w-32)//2}" y="12" width="32" height="32" href="{use_icon}"/>'
            f'<text x="{card_w//2}" y="66" fill="{text_primary}" font-size="{fs}" font-weight="400" text-anchor="middle">{escape(name)}</text>'
            f'</g>'
        )
    defs.append('</defs>')

    durs = (36, 40, 38)
    tracks = []
    kf_rules = []
    for r_idx, (start, end) in enumerate(slices):
        count = end - start
        row_len = count * step
        y = row_ys[r_idx]
        if r_idx % 2 == 0:
            kf_name = f'scrollL{r_idx}'
            kf_rules.append(f'@keyframes {kf_name}{{0%{{transform:translateX(0)}}100%{{transform:translateX(-{row_len}px)}}}}')
        else:
            kf_name = f'scrollR{r_idx}'
            kf_rules.append(f'@keyframes {kf_name}{{0%{{transform:translateX(-{row_len}px)}}100%{{transform:translateX(0)}}}}')
        kf_rules.append(f'.m{r_idx}{{animation:{kf_name} {durs[r_idx]}s linear infinite}}')
        uses = []
        for copy in range(2):
            for c_idx in range(count):
                x = copy * row_len + c_idx * step
                uses.append(f'<use href="#t{start + c_idx}" x="{x}" y="{y}"/>')
        tracks.append(f'<g class="m{r_idx}">' + ''.join(uses) + '</g>')

    style = (
        '<style>'
        '@media(prefers-reduced-motion:no-preference){'
        + ''.join(kf_rules)
        + '.dot{transform-box:fill-box;transform-origin:center;animation:dotBeat 2.2s ease-in-out infinite}'
        + '@keyframes dotBeat{0%,100%{opacity:.55;transform:scale(.85)}50%{opacity:1;transform:scale(1.18)}}'
        + '}'
        + '</style>'
    )

    fade_w = 34 if w <= 480 else 56
    svg = (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" font-family="Consolas,monospace">'
        + ''.join(defs)
        + style
        + f'<rect x=".5" y=".5" width="{w-1}" height="{h-1}" rx="15" fill="{bg}" stroke="{border}"/>'
        + f'<rect class="dot" x="24" y="26" width="11" height="11" rx="2" fill="{accent}"/>'
        + f'<text x="46" y="38" fill="{text_primary}" font-size="21" font-weight="700" text-anchor="start">stack</text>'
        + f'<text x="132" y="37" fill="{text_muted}" font-size="16" font-weight="400" text-anchor="start">ls ~/stack</text>'
        + f'<text x="{w-24}" y="37" fill="{accent}" font-size="16" font-weight="700" text-anchor="end">{n} tools</text>'
        + '<g clip-path="url(#vp)">'
        + ''.join(tracks)
        + f'<rect x="16" y="58" width="{fade_w}" height="{h-68}" fill="url(#fadeL)"/>'
        + f'<rect x="{w-16-fade_w}" y="58" width="{fade_w}" height="{h-68}" fill="url(#fadeR)"/>'
        + '</g></svg>'
    )
    ET.fromstring(svg)
    return svg


def main():
    names, icons = load_stack()
    dark_desktop = build_marquee_svg(names, icons, 960, light=False)
    dark_small = build_marquee_svg(names, icons, 480, light=False)
    light_desktop = build_marquee_svg(names, icons, 960, light=True)

    Path('assets/stack.svg').write_text(dark_desktop, encoding='utf8')
    Path('assets/stack-small.svg').write_text(dark_small, encoding='utf8')
    Path('assets/stack-light.svg').write_text(light_desktop, encoding='utf8')

    # Clean up old hashed stack-*.svg and stack-small-*.svg files
    dark_tag = hashlib.sha256(Path('assets/stack.svg').read_bytes()).hexdigest()[:12]
    light_tag = hashlib.sha256(Path('assets/stack-light.svg').read_bytes()).hexdigest()[:12]
    dark_name = f'assets/stack-{dark_tag}.svg'
    light_name = f'assets/stack-light-{light_tag}.svg'

    for old in Path('assets').glob('stack-*.svg'):
        if re.fullmatch(r'stack-[a-f0-9]{12}\.svg', old.name) and old.name != Path(dark_name).name:
            old.unlink()
    for old in Path('assets').glob('stack-small-*.svg'):
        if re.fullmatch(r'stack-small-[a-f0-9]{12}\.svg', old.name):
            old.unlink()
    for old in Path('assets').glob('stack-light-*.svg'):
        if re.fullmatch(r'stack-light-[a-f0-9]{12}\.svg', old.name) and old.name != Path(light_name).name:
            old.unlink()

    Path(dark_name).write_bytes(Path('assets/stack.svg').read_bytes())
    Path(light_name).write_bytes(Path('assets/stack-light.svg').read_bytes())

    alt = ', '.join(names)
    pic = (
        f'<picture>'
        f'<source media="(prefers-color-scheme: light)" srcset="{light_name}">'
        f'<source media="(prefers-color-scheme: dark)" srcset="{dark_name}">'
        f'<img width="100%" alt="{escape(alt)}" src="{dark_name}">'
        f'</picture>'
    )
    readme = Path('README.md')
    md = readme.read_text(encoding='utf8')
    pattern = re.compile(r'<picture>[^<]*<source[^>]*assets/stack-(?:small|light)[^<]*(?:<source[^>]*assets/stack-[^<]*)?<img[^>]*assets/stack[^>]*></picture>')
    if not pattern.search(md):
        raise SystemExit('Could not find stack <picture> element in README.md')
    md = pattern.sub(pic, md, count=1)
    readme.write_text(md, encoding='utf8')
    print(f'Generated {dark_name} and {light_name} ({len(names)} tools).')


if __name__ == '__main__':
    main()
