import xml.etree.ElementTree as ET
from pathlib import Path


def build_divider_svg(light: bool = False) -> str:
    if light:
        rail = '#e8d5d7'
        tick = '#d7b8bc'
        accent = '#d63631'
        glow_mid = '#e6524c'
        diamond_bg = '#fffbfa'
    else:
        rail = '#2c1d21'
        tick = '#4a3136'
        accent = '#ff6259'
        glow_mid = '#ffb7a2'
        diamond_bg = '#0e0b0e'

    svg = (
        '<svg xmlns="http://www.w3.org/2000/svg" width="960" height="20" viewBox="0 0 960 20" role="presentation">'
        '<defs>'
        '<linearGradient id="railFade" x1="0" y1="0" x2="1" y2="0">'
        f'<stop offset="0%" stop-color="{rail}" stop-opacity="0"/>'
        f'<stop offset="10%" stop-color="{rail}" stop-opacity="1"/>'
        f'<stop offset="90%" stop-color="{rail}" stop-opacity="1"/>'
        f'<stop offset="100%" stop-color="{rail}" stop-opacity="0"/>'
        '</linearGradient>'
        '<linearGradient id="sigPacket" x1="0" y1="0" x2="1" y2="0">'
        f'<stop offset="0%" stop-color="{accent}" stop-opacity="0"/>'
        f'<stop offset="55%" stop-color="{accent}" stop-opacity="0.9"/>'
        f'<stop offset="88%" stop-color="{glow_mid}" stop-opacity="1"/>'
        f'<stop offset="100%" stop-color="{accent}" stop-opacity="0"/>'
        '</linearGradient>'
        '<clipPath id="divClip"><rect x="60" y="0" width="840" height="20"/></clipPath>'
        '</defs>'
        '<style>'
        '@media(prefers-reduced-motion:no-preference){'
        '.node{transform-box:fill-box;transform-origin:center;animation:nodePulse 2.8s ease-in-out infinite}'
        '@keyframes nodePulse{0%,100%{transform:scale(.92);opacity:.8}50%{transform:scale(1.16);opacity:1}}'
        '.ring{transform-box:fill-box;transform-origin:center;animation:ringPing 2.8s ease-out infinite}'
        '@keyframes ringPing{0%{transform:scale(.8);opacity:.75}100%{transform:scale(2.1);opacity:0}}'
        '}'
        '@media(prefers-reduced-motion:reduce){.packet,.ring{display:none}}'
        '</style>'
        '<rect x="0" y="9" width="960" height="2" rx="1" fill="url(#railFade)"/>'
        f'<rect x="260" y="6" width="1.5" height="8" rx=".75" fill="{tick}"/>'
        f'<rect x="270" y="7.5" width="1.5" height="5" rx=".75" fill="{tick}" opacity=".7"/>'
        f'<rect x="688.5" y="7.5" width="1.5" height="5" rx=".75" fill="{tick}" opacity=".7"/>'
        f'<rect x="698.5" y="6" width="1.5" height="8" rx=".75" fill="{tick}"/>'
        '<g clip-path="url(#divClip)">'
        '<rect class="packet" x="-140" y="8.5" width="140" height="3" rx="1.5" fill="url(#sigPacket)">'
        '<animate attributeName="x" from="-140" to="960" dur="4.2s" repeatCount="indefinite"/>'
        '</rect>'
        '</g>'
        f'<polygon class="ring" points="480,4 486,10 480,16 474,10" fill="none" stroke="{accent}" stroke-width="1.2"/>'
        f'<polygon class="node" points="480,5 485,10 480,15 475,10" fill="{diamond_bg}" stroke="{accent}" stroke-width="1.6"/>'
        f'<circle cx="480" cy="10" r="1.4" fill="{accent}"/>'
        '</svg>'
    )
    ET.fromstring(svg)
    return svg


def main():
    Path('assets/divider.svg').write_text(build_divider_svg(light=False), encoding='utf8')
    Path('assets/divider-light.svg').write_text(build_divider_svg(light=True), encoding='utf8')
    print('Generated assets/divider.svg and assets/divider-light.svg')


if __name__ == '__main__':
    main()
