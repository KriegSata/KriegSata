import xml.etree.ElementTree as ET
from html import escape
from pathlib import Path

PILLS = [
    (
        'portfolio',
        'Portfolio',
        '0s',
        '<path d="M2 4.5A1.5 1.5 0 0 1 3.5 3h3l1.5 1.5H13A1.5 1.5 0 0 1 14.5 6v6A1.5 1.5 0 0 1 13 13.5H3.5A1.5 1.5 0 0 1 2 12V4.5z" fill="none" stroke="{icon}" stroke-width="1.5" stroke-linejoin="round"/>'
        '<path d="M5.2 8.2l1.6 1.5-1.6 1.5M8.6 11.2h2.2" fill="none" stroke="{accent}" stroke-width="1.4" stroke-linecap="round" stroke-linejoin="round"/>',
    ),
    (
        'linkedin',
        'LinkedIn',
        '0.7s',
        '<rect x="2" y="2" width="12.5" height="12.5" rx="2.5" fill="none" stroke="{icon}" stroke-width="1.5"/>'
        '<circle cx="5.4" cy="5.5" r="1" fill="{accent}"/>'
        '<path d="M5.4 7.7v3.6M8.3 11.3V7.7m0 1.4c0-1.1 1-1.5 1.7-1.5.9 0 1.4.6 1.4 1.6v2.1" fill="none" stroke="{icon}" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"/>',
    ),
    (
        'codepen',
        'CodePen',
        '1.4s',
        '<polygon points="8.25,1.8 14.5,5.8 14.5,10.7 8.25,14.7 2,10.7 2,5.8" fill="none" stroke="{icon}" stroke-width="1.5" stroke-linejoin="round"/>'
        '<path d="M2 5.8l6.25 4.1 6.25-4.1M2 10.7l6.25-4.1 6.25 4.1M8.25 1.8v4.8M8.25 9.9v4.8" fill="none" stroke="{accent}" stroke-width="1.2" stroke-linejoin="round" stroke-linecap="round"/>',
    ),
    (
        'repos',
        'Repositories',
        '2.1s',
        '<path d="M3.2 2.8A1.3 1.3 0 0 1 4.5 1.5h8.7v11H4.5a1.3 1.3 0 0 0-1.3 1.3V2.8z" fill="none" stroke="{icon}" stroke-width="1.5" stroke-linejoin="round"/>'
        '<path d="M3.2 13.8A1.3 1.3 0 0 1 4.5 12.5h8.7v2.4H4.5a1.3 1.3 0 0 1-1.3-1.1z" fill="none" stroke="{icon}" stroke-width="1.5" stroke-linejoin="round"/>'
        '<path d="M6.2 5.2h4.4M6.2 8.2h3.1" fill="none" stroke="{accent}" stroke-width="1.4" stroke-linecap="round"/>',
    ),
]


def build_pill_svg(label: str, delay: str, icon_markup: str, light: bool = False) -> str:
    w, h = 184, 44
    if light:
        bg = '#fffbfa'
        bg_soft = '#f7efee'
        border = '#e4d2d4'
        text = '#1c1116'
        accent = '#d63631'
        sheen = '#d63631'
        sheen_op = '.11'
    else:
        bg = '#140f13'
        bg_soft = '#1d1419'
        border = '#422c31'
        text = '#fff3ef'
        accent = '#ff6259'
        sheen = '#ff8f83'
        sheen_op = '.16'

    rendered_icon = icon_markup.format(icon=text, accent=accent)
    font_size = 13.5 if len(label) > 10 else 14
    text_x = 46 if len(label) > 10 else 48
    svg = (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" '
        f'font-family="Consolas,monospace" role="img" aria-label="{escape(label)}">'
        '<defs>'
        f'<clipPath id="pillClip"><rect x="1" y="1" width="{w-2}" height="{h-2}" rx="11"/></clipPath>'
        f'<linearGradient id="bgGrad" x1="0" y1="0" x2="0" y2="1">'
        f'<stop offset="0%" stop-color="{bg_soft}"/><stop offset="100%" stop-color="{bg}"/>'
        f'</linearGradient>'
        '<linearGradient id="sheenGrad" x1="0" y1="0" x2="1" y2="0">'
        f'<stop offset="0%" stop-color="{sheen}" stop-opacity="0"/>'
        f'<stop offset="50%" stop-color="{sheen}" stop-opacity="{sheen_op}"/>'
        f'<stop offset="100%" stop-color="{sheen}" stop-opacity="0"/>'
        '</linearGradient>'
        '</defs>'
        '<style>'
        '@media(prefers-reduced-motion:no-preference){'
        f'.sheen{{animation:sweep 5.6s ease-in-out {delay} infinite}}'
        '@keyframes sweep{0%,58%{transform:translateX(-90px) skewX(-22deg)}100%{transform:translateX(260px) skewX(-22deg)}}'
        f'.dot{{transform-box:fill-box;transform-origin:center;animation:beat 2.6s ease-in-out {delay} infinite}}'
        '@keyframes beat{0%,100%{opacity:.5;transform:scale(.82)}50%{opacity:1;transform:scale(1.25)}}'
        f'.arr{{transform-box:fill-box;transform-origin:center;animation:nudge 3s ease-in-out {delay} infinite}}'
        '@keyframes nudge{0%,70%,100%{transform:translate(0,0);opacity:.78}85%{transform:translate(2px,-2px);opacity:1}}'
        '}'
        '</style>'
        f'<rect x=".5" y=".5" width="{w-1}" height="{h-1}" rx="11" fill="url(#bgGrad)" stroke="{border}"/>'
        f'<g clip-path="url(#pillClip)">'
        f'<rect class="sheen" x="0" y="-4" width="54" height="{h+8}" fill="url(#sheenGrad)"/>'
        '</g>'
        f'<circle class="dot" cx="15" cy="22" r="2.4" fill="{accent}"/>'
        f'<g transform="translate(24,14)">{rendered_icon}</g>'
        f'<text x="{text_x}" y="27" font-size="{font_size}" font-weight="700" fill="{text}">{escape(label)}</text>'
        f'<text class="arr" x="{w-16}" y="27" font-size="14" font-weight="700" fill="{accent}" text-anchor="end">↗</text>'
        '</svg>'
    )
    ET.fromstring(svg)
    return svg


def main():
    out = Path('assets')
    for pill_id, label, delay, icon_markup in PILLS:
        (out / f'link-{pill_id}.svg').write_text(
            build_pill_svg(label, delay, icon_markup, light=False), encoding='utf8'
        )
        (out / f'link-{pill_id}-light.svg').write_text(
            build_pill_svg(label, delay, icon_markup, light=True), encoding='utf8'
        )
    print(f'Generated {len(PILLS) * 2} social pill SVGs.')


if __name__ == '__main__':
    main()
