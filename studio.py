import hashlib, json, os, re, urllib.request, xml.etree.ElementTree as ET
from html import escape
from pathlib import Path

USERNAME = 'KriegSata'


def github(path):
    headers = {'Accept': 'application/vnd.github+json', 'User-Agent': 'KriegSata-Profile'}
    if token := os.getenv('GITHUB_TOKEN'):
        headers['Authorization'] = 'Bearer ' + token
    req = urllib.request.Request('https://api.github.com' + path, headers=headers)
    with urllib.request.urlopen(req, timeout=25) as response:
        return json.load(response)


def fetch_commits():
    repos = github(f'/users/{USERNAME}/repos?sort=pushed&per_page=20')
    repos = [r for r in repos if not r.get('fork') and r['name'].lower() != USERNAME.lower()]
    rows = []
    for repo in repos[:4]:
        try:
            commits = github(f"/repos/{repo['full_name']}/commits?per_page=5")
        except urllib.error.HTTPError as err:
            if err.code == 409:
                continue
            raise
        for c in commits:
            msg = c['commit']['message'].splitlines()[0].strip()
            rows.append({
                'sha': c['sha'][:7],
                'repo': repo['name'],
                'msg': msg,
                'date': c['commit']['committer']['date'],
            })
    rows.sort(key=lambda r: r['date'], reverse=True)
    return rows[:7]


def px(x, y, w, h, fill, op=None, cls=None, style=None):
    attrs = [f'x="{x}"', f'y="{y}"', f'width="{w}"', f'height="{h}"', f'fill="{fill}"']
    if op is not None:
        attrs.append(f'opacity="{op}"')
    if cls:
        attrs.append(f'class="{cls}"')
    if style:
        attrs.append(f'style="{style}"')
    return f'<rect {" ".join(attrs)}/>'


def build_studio_svg(commits, small=False):
    w_out, h_out = (480, 220) if small else (960, 440)
    # 240x110 logical pixel grid scaled 4x into 960x440 viewBox
    px_parts = []

    # --- 1. ROOM WALL & SUBTLE VERTICAL PANELING ---
    px_parts.append(px(0, 0, 240, 86, '#130e13'))
    for wx in range(0, 240, 12):
        px_parts.append(px(wx, 0, 6, 84, '#181118', op='.45'))
    # Subtle top cornice & baseboard trim
    px_parts.append(px(0, 0, 240, 3, '#1e151d'))
    px_parts.append(px(0, 83, 240, 2, '#241a20'))
    px_parts.append(px(0, 85, 240, 1, '#0b080b'))

    # --- 2. NIGHT WINDOW (LEFT WALL: x=10..74, y=10..60) ---
    # Soft moonlight glow cast on wall around window
    px_parts.append(px(8, 8, 68, 54, '#241628', op='.55'))
    # Outer window frame
    px_parts.append(px(10, 10, 64, 50, '#2a1f26'))
    px_parts.append(px(11, 11, 62, 48, '#1a1218'))

    # Animated sky inside window clip (logical coords x=12..72, y=12..58)
    win_parts = [
        '<g clip-path="url(#winClip)">',
        # Night sky bands (deep indigo -> plum -> crimson horizon)
        px(12, 12, 60, 16, '#0b0d1e'),
        px(12, 28, 60, 12, '#161229'),
        px(12, 40, 60, 9, '#261428'),
        px(12, 49, 60, 9, '#3a1724'),
        # Pixel crescent moon
        px(57, 16, 6, 6, '#ffe8d6', op='.16'),
        px(58, 17, 4, 4, '#fff1de'),
        px(57, 18, 6, 2, '#fff1de'),
        px(60, 17, 3, 3, '#0b0d1e'),
    ]
    # Twinkling stars
    stars = [
        (16, 15, '0s'), (24, 19, '.7s'), (32, 14, '1.3s'), (42, 17, '.4s'),
        (50, 14, '1.8s'), (20, 26, '1.1s'), (36, 23, '2.1s'), (48, 25, '.9s'),
        (65, 22, '1.5s'), (28, 30, '.2s'),
    ]
    for sx, sy, sd in stars:
        win_parts.append(px(sx, sy, 1, 1, '#fff3ef', cls='tw', style=f'animation-delay:{sd}'))

    # Drifting pixel clouds (2 seamless looping layers)
    win_parts.append(
        '<g class="cloud1">'
        + px(14, 24, 12, 2, '#2d2342', op='.85') + px(17, 22, 6, 2, '#3a2d54', op='.85')
        + px(44, 29, 14, 2, '#34223d', op='.8') + px(48, 27, 7, 2, '#432a4c', op='.8')
        + '</g>'
    )
    win_parts.append(
        '<g class="cloud2">'
        + px(26, 35, 16, 2, '#3d2138', op='.75') + px(30, 33, 8, 2, '#4c2842', op='.75')
        + '</g>'
    )

    # Distant crimson-noir city skyline
    buildings = [
        (12, 46, 7, 12), (19, 41, 6, 17), (25, 48, 5, 10), (30, 38, 8, 20),
        (38, 44, 7, 14), (45, 40, 6, 18), (51, 47, 6, 11), (57, 42, 7, 16), (64, 45, 8, 13),
    ]
    for bx, by, bw, bh in buildings:
        win_parts.append(px(bx, by, bw, bh, '#110b14'))
        win_parts.append(px(bx, by, bw, 1, '#261729'))
    # Tiny lit skyline windows (some gently blinking)
    city_lights = [
        (14, 49, '#ff8f83', None), (21, 44, '#ffd099', 'tw'), (21, 48, '#ff6259', None),
        (32, 41, '#ffd099', None), (35, 45, '#ff8f83', 'tw'), (32, 50, '#ffd099', None),
        (40, 47, '#ff6259', None), (47, 43, '#ffd099', 'tw'), (47, 49, '#ff8f83', None),
        (59, 45, '#ffd099', None), (61, 49, '#ff6259', 'tw'), (66, 48, '#ffd099', None),
    ]
    for lx, ly, lc, lcls in city_lights:
        win_parts.append(px(lx, ly, 1, 2, lc, op='.85', cls=lcls))

    # Gentle pixel rain streaks (wrapped vertically inside window clip)
    rain_coords = [(17, 12), (25, 22), (33, 15), (41, 28), (49, 18), (57, 25), (65, 14), (21, 34), (45, 36), (61, 32)]
    win_parts.append('<g class="rain">')
    for rx, ry in rain_coords:
        win_parts.append(px(rx, ry, 1, 3, '#c8b8d8', op='.28'))
        win_parts.append(px(rx, ry - 46, 1, 3, '#c8b8d8', op='.28'))
    win_parts.append('</g>')
    win_parts.append('</g>')
    px_parts.extend(win_parts)

    # Window cross mullions & sill
    px_parts.append(px(41, 12, 2, 46, '#2a1f26'))
    px_parts.append(px(12, 36, 60, 2, '#2a1f26'))
    px_parts.append(px(8, 59, 68, 3, '#39282b'))
    px_parts.append(px(8, 59, 68, 1, '#4f383d'))

    # --- 3. TOP WALL NEON WAVEFRAME ABOVE MONITOR (x=86..154, y=8..22) ---
    px_parts.append(px(86, 8, 68, 14, '#1b1318'))
    px_parts.append(px(87, 9, 66, 12, '#0e0a0e'))
    px_parts.append(px(86, 8, 68, 1, '#39282b'))
    px_parts.append(px(86, 21, 68, 1, '#39282b'))
    px_parts.append(px(86, 8, 1, 14, '#39282b'))
    px_parts.append(px(153, 8, 1, 14, '#39282b'))
    # Corner LED pixels on poster frame
    px_parts.append(px(89, 11, 2, 2, '#ff6259', cls='dot'))
    px_parts.append(px(149, 11, 2, 2, '#ff6259', cls='dot'))

    # --- 4. RIGHT WALL BOOKSHELF + LANGUAGE BOOKS + MINI SERVER RACK ---
    # Upper shelf (x=172..230, y=31..33)
    px_parts.append(px(172, 31, 58, 2, '#3a292e'))
    px_parts.append(px(172, 31, 58, 1, '#523a41'))
    px_parts.append(px(177, 33, 2, 4, '#271c21'))
    px_parts.append(px(223, 33, 2, 4, '#271c21'))

    # 6 Core Language Books on upper shelf: C, C++, Java, Python, JS, TS
    books = [
        (175, 19, 4, 12, '#a9bacd', '#dce7f3'),  # C
        (180, 17, 4, 14, '#3b7ddd', '#79adff'),  # C++
        (185, 20, 4, 11, '#ff9f43', '#ffcf99'),  # Java
        (190, 16, 5, 15, '#5b8def', '#ffd43b'),  # Python (blue + gold band)
        (196, 20, 4, 11, '#f7df1e', '#fff494'),  # JavaScript
        (201, 18, 4, 13, '#3178c6', '#74b9ff'),  # TypeScript
    ]
    for bx, by, bw, bh, bc, stripe in books:
        px_parts.append(px(bx, by, bw, bh, bc))
        px_parts.append(px(bx, by + 2, bw, 1, stripe))
        px_parts.append(px(bx + bw - 1, by, 1, bh, '#0e0b0e', op='.28'))
    # Leaning book
    px_parts.append(px(206, 22, 3, 9, '#ff6259'))
    px_parts.append(px(206, 24, 3, 1, '#ffb7a2'))
    # Tiny pixel crab figurine on shelf (nod to Shellfie-Crab-Identifictation!)
    px_parts.append(px(216, 27, 6, 3, '#ff5348'))
    px_parts.append(px(215, 25, 2, 2, '#ff6259'))
    px_parts.append(px(221, 25, 2, 2, '#ff6259'))
    px_parts.append(px(217, 28, 1, 1, '#0e0b0e'))
    px_parts.append(px(220, 28, 1, 1, '#0e0b0e'))
    px_parts.append(px(215, 30, 1, 1, '#cc2c31'))
    px_parts.append(px(217, 30, 1, 1, '#cc2c31'))
    px_parts.append(px(220, 30, 1, 1, '#cc2c31'))
    px_parts.append(px(222, 30, 1, 1, '#cc2c31'))

    # Lower mini shelf with Linux/Docker homelab server node (x=176..230, y=54..56)
    px_parts.append(px(176, 54, 54, 2, '#3a292e'))
    px_parts.append(px(176, 54, 54, 1, '#523a41'))
    px_parts.append(px(181, 56, 2, 3, '#271c21'))
    px_parts.append(px(223, 56, 2, 3, '#271c21'))
    # Server chassis (2 stacked U-blades)
    px_parts.append(px(180, 44, 24, 10, '#1e1820'))
    px_parts.append(px(181, 45, 22, 4, '#130e15'))
    px_parts.append(px(181, 50, 22, 3, '#130e15'))
    # Server vents + blinking status LEDs
    for vx in range(183, 195, 2):
        px_parts.append(px(vx, 46, 1, 2, '#2d2330'))
    px_parts.append(px(197, 46, 1, 1, '#50fa7b', cls='led1'))
    px_parts.append(px(199, 46, 1, 1, '#ff6259', cls='led2'))
    px_parts.append(px(201, 46, 1, 1, '#ffb86c', cls='led3'))
    px_parts.append(px(197, 51, 1, 1, '#68d2c4', cls='led2'))
    px_parts.append(px(199, 51, 1, 1, '#ff6259', cls='led1'))
    # Tiny glowing glass bottle / coffee jar next to server
    px_parts.append(px(211, 47, 7, 7, '#2c1f24'))
    px_parts.append(px(212, 46, 5, 1, '#523a41'))
    px_parts.append(px(212, 49, 5, 4, '#5e3424'))
    px_parts.append(px(213, 49, 1, 3, '#8a523c'))

    # --- 5. DESK SURFACE & UNDER-DESK ---
    # Desk top perspective plane
    px_parts.append(px(0, 76, 240, 8, '#24191f'))
    px_parts.append(px(0, 76, 240, 1, '#3d2a32'))
    # Desk front apron & glowing crimson under-desk LED strip
    px_parts.append(px(0, 84, 240, 3, '#191116'))
    px_parts.append(px(0, 87, 240, 1, '#ff6259', op='.45', cls='ledStrip'))
    # Under-desk floor shadow
    px_parts.append(px(0, 88, 240, 22, '#0e0a0e'))
    # Desk legs
    px_parts.append(px(6, 87, 5, 15, '#191216'))
    px_parts.append(px(229, 87, 5, 15, '#191216'))
    # Under-desk crimson PC tower (left-center subtle detail)
    px_parts.append(px(18, 88, 16, 14, '#161117'))
    px_parts.append(px(20, 90, 12, 10, '#100c11'))
    px_parts.append(px(22, 92, 8, 1, '#ff6259', op='.65', cls='led1'))
    px_parts.append(px(22, 95, 8, 1, '#ff6259', op='.4', cls='led2'))

    # --- 6. DESK LAMP (LEFT: x=14..32, y=50..78) ---
    # Ambient lamp glow cone over left desk
    px_parts.append('<polygon points="22,58 6,79 44,79 30,58" fill="#ffb86c" opacity=".07" class="flicker"/>')
    # Lamp base, arm, shade, warm bulb
    px_parts.append(px(13, 76, 11, 2, '#3a2b30'))
    px_parts.append(px(15, 75, 7, 1, '#4f3b42'))
    px_parts.append(px(17, 62, 2, 13, '#33252a'))
    px_parts.append(px(18, 54, 2, 9, '#3d2d33'))
    px_parts.append(px(19, 53, 8, 2, '#4a363d'))
    px_parts.append(px(22, 55, 8, 3, '#ff6259'))
    px_parts.append(px(21, 57, 10, 1, '#d9443e'))
    px_parts.append(px(24, 58, 4, 1, '#ffe4b5', cls='flicker'))

    # --- 7. SWAYING POTTED DESK PLANT (x=35..51, y=60..79) ---
    px_parts.append('<g class="sway">')
    px_parts.append(px(41, 63, 2, 8, '#2d8a61'))
    px_parts.append(px(38, 65, 3, 2, '#45b884'))
    px_parts.append(px(36, 63, 3, 2, '#5ce0a5'))
    px_parts.append(px(43, 64, 4, 2, '#45b884'))
    px_parts.append(px(45, 62, 3, 2, '#5ce0a5'))
    px_parts.append(px(39, 68, 3, 2, '#369c6f'))
    px_parts.append(px(43, 67, 4, 2, '#369c6f'))
    px_parts.append(px(41, 60, 2, 3, '#5ce0a5'))
    px_parts.append('</g>')
    # Terracotta pot (stationary)
    px_parts.append(px(37, 71, 10, 2, '#b85442'))
    px_parts.append(px(38, 73, 8, 6, '#963f32'))
    px_parts.append(px(39, 73, 2, 5, '#b85442', op='.6'))

    # --- 8. STEAMING COFFEE MUG (x=56..68, y=69..79) ---
    # Animated rising steam wisps
    px_parts.append(px(59, 66, 1, 2, '#fff3ef', cls='steam', style='animation-delay:0s'))
    px_parts.append(px(62, 65, 1, 3, '#ffcdc4', cls='steam', style='animation-delay:.8s'))
    px_parts.append(px(60, 67, 1, 2, '#fff3ef', cls='steam', style='animation-delay:1.6s'))
    # Mug body & handle
    px_parts.append(px(57, 71, 8, 8, '#f0e2dc'))
    px_parts.append(px(58, 71, 6, 1, '#4a2518'))  # dark coffee inside
    px_parts.append(px(57, 74, 8, 2, '#ff6259'))  # crimson stripe on mug
    px_parts.append(px(65, 73, 2, 1, '#f0e2dc'))
    px_parts.append(px(66, 73, 1, 4, '#f0e2dc'))
    px_parts.append(px(65, 76, 2, 1, '#f0e2dc'))
    px_parts.append(px(58, 72, 1, 6, '#ffffff', op='.45'))

    # --- 9. CENTERPIECE MONITOR + KEYBOARD + MOUSE (x=76..164, y=26..83) ---
    px_parts.append('<ellipse class="screenGlow" cx="120" cy="49" rx="56" ry="30" fill="url(#monGlow)" shape-rendering="auto"/>')
    # Monitor stand & base
    px_parts.append(px(116, 71, 8, 6, '#261d22'))
    px_parts.append(px(108, 76, 24, 2, '#35282f'))
    px_parts.append(px(110, 75, 20, 1, '#47363f'))
    # Monitor outer bezel
    px_parts.append(px(76, 26, 88, 46, '#2c2127'))
    px_parts.append(px(77, 27, 86, 44, '#1b1418'))
    # Screen glass backing
    px_parts.append(px(79, 29, 82, 39, '#0a080c'))
    # Tiny monitor chin power LED
    px_parts.append(px(158, 70, 2, 1, '#50fa7b', cls='dot'))

    # Desk mat under keyboard & mouse
    px_parts.append(px(86, 78, 74, 5, '#171115'))
    px_parts.append(px(86, 78, 74, 1, '#2b1e24'))
    # Mechanical keyboard with crimson RGB strip
    px_parts.append(px(94, 79, 46, 4, '#241b21'))
    px_parts.append(px(95, 83, 44, 1, '#ff6259', op='.7', cls='rgbBar'))
    for kx in range(96, 138, 3):
        px_parts.append(px(kx, 80, 2, 1, '#3e3038'))
        px_parts.append(px(kx, 81, 2, 1, '#352830'))
    # Spacebar highlight
    px_parts.append(px(110, 81, 14, 1, '#ff6259', op='.85'))
    # Pixel mouse
    px_parts.append(px(146, 79, 6, 4, '#2d2228'))
    px_parts.append(px(148, 79, 2, 2, '#ff6259', op='.7'))

    # --- 10. SLEEPING PIXEL CAT ON RIGHT DESK (x=180..210, y=67..80) ---
    # Animated wagging tail behind body
    px_parts.append('<g class="catTail">')
    px_parts.append(px(178, 75, 5, 2, '#2d2630'))
    px_parts.append(px(176, 73, 3, 2, '#2d2630'))
    px_parts.append(px(175, 72, 2, 2, '#4a3f4f'))
    px_parts.append('</g>')
    # Breathing curled body
    px_parts.append('<g class="catBreathe">')
    px_parts.append(px(182, 71, 20, 8, '#26202a'))
    px_parts.append(px(184, 69, 15, 3, '#312936'))
    px_parts.append(px(186, 70, 8, 2, '#3d3344'))
    # Cat head + ears + sleeping eyes + pink nose
    px_parts.append(px(198, 70, 10, 8, '#2d2630'))
    px_parts.append(px(199, 68, 2, 2, '#2d2630'))  # left ear
    px_parts.append(px(205, 68, 2, 2, '#2d2630'))  # right ear
    px_parts.append(px(200, 69, 1, 1, '#ff8f83'))  # inner ear
    px_parts.append(px(205, 69, 1, 1, '#ff8f83'))
    px_parts.append(px(200, 74, 2, 1, '#120e14'))  # closed eyes
    px_parts.append(px(204, 74, 2, 1, '#120e14'))
    px_parts.append(px(203, 75, 1, 1, '#ff8f83'))  # tiny nose
    # White paws tucked in
    px_parts.append(px(196, 78, 4, 1, '#ede3e0'))
    px_parts.append(px(202, 78, 4, 1, '#ede3e0'))
    px_parts.append('</g>')

    # --- 11. STUDIO HEADPHONES ON STAND (FAR RIGHT: x=218..233, y=61..79) ---
    px_parts.append(px(222, 77, 8, 2, '#35282f'))
    px_parts.append(px(225, 64, 2, 13, '#2c2127'))
    px_parts.append(px(221, 63, 10, 2, '#3e2f37'))
    px_parts.append(px(220, 65, 2, 7, '#2a2026'))
    px_parts.append(px(230, 65, 2, 7, '#2a2026'))
    px_parts.append(px(219, 69, 3, 5, '#ff6259'))
    px_parts.append(px(230, 69, 3, 5, '#ff6259'))
    px_parts.append(px(220, 70, 1, 3, '#1a1216'))
    px_parts.append(px(231, 70, 1, 3, '#1a1216'))

    # --- HIGH-RES VECTOR LAYER (960x440 coords: wall waveform, terminal text, Zzz, footer HUD) ---
    # Live commit lines inside monitor screen (x=316..644, y=116..272)
    commit_lines = [('$ git log --oneline -n 7', '#ff8f83', True)]
    for c in commits:
        repo_short = c['repo'][:14]
        msg_max = max(14, 39 - len(repo_short))
        msg_short = c['msg'][:msg_max] + ('…' if len(c['msg']) > msg_max else '')
        commit_lines.append((f"{c['sha']} {repo_short}: {msg_short}", '#f5e8e4', False))
    if len(commit_lines) == 1:
        commit_lines.append(('7e964f1 Toko: latest public commits', '#f5e8e4', False))

    line_h = 16
    block_h = len(commit_lines) * line_h
    term_rows = []
    for copy_idx in range(2):
        y_base = 148 + copy_idx * block_h
        for i, (txt, col, is_cmd) in enumerate(commit_lines):
            y = y_base + i * line_h
            if is_cmd:
                term_rows.append(
                    f'<text x="326" y="{y}" font-size="11.5" font-weight="700" fill="{col}">{escape(txt)}</text>'
                )
            else:
                sha_part, rest_part = txt.split(' ', 1)
                term_rows.append(
                    f'<text x="326" y="{y}" font-size="10.5">'
                    f'<tspan fill="#ff6259">{escape(sha_part)}</tspan>'
                    f'<tspan fill="#d6c8cc"> {escape(rest_part)}</tspan>'
                    f'</text>'
                )

    hi_res = [
        # Animated crimson waveform inside top wall poster (x=344..616, y=32..88)
        '<path d="M366 60 L402 60 L414 48 L424 72 L434 42 L446 74 L458 52 L470 60 '
        'L504 60 L516 49 L526 70 L536 45 L548 71 L560 54 L572 60 L592 60" '
        'fill="none" stroke="#391c22" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"/>',
        '<path class="wavePulse" d="M366 60 L402 60 L414 48 L424 72 L434 42 L446 74 L458 52 L470 60 '
        'L504 60 L516 49 L526 70 L536 45 L548 71 L560 54 L572 60 L592 60" '
        'fill="none" stroke="#ff6259" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round" pathLength="1"/>',

        # Monitor terminal header bar (fixed inside bezel)
        '<rect x="316" y="116" width="328" height="18" fill="#181217"/>',
        '<circle cx="326" cy="125" r="3" fill="#ff6259"/>',
        '<circle cx="336" cy="125" r="3" fill="#ffb86c"/>',
        '<circle cx="346" cy="125" r="3" fill="#50fa7b"/>',
        '<text x="480" y="129" font-size="10.5" fill="#b8a8ad" text-anchor="middle">kriegsata@linux: ~/dev</text>',

        # Clipped continuously scrolling git log inside monitor
        '<g clip-path="url(#termClip)">',
        f'<g class="termScroll" style="--sh:-{block_h}px">' + ''.join(term_rows) + '</g>',
        # Subtle CRT scanline sheen over monitor
        '<rect x="316" y="134" width="328" height="122" fill="url(#crtLines)" opacity=".35"/>',
        '</g>',

        # Monitor bottom status line + blinking cursor
        '<rect x="316" y="256" width="328" height="16" fill="#140f14"/>',
        '<text x="326" y="267" font-size="10" fill="#ff6259">● LIVE</text>',
        '<text x="372" y="267" font-size="10" fill="#9c8d92">branch: main</text>',
        '<rect class="cursor" x="454" y="259" width="6" height="10" fill="#ff8f83"/>',
        '<text x="636" y="267" font-size="10" fill="#9c8d92" text-anchor="end">utf-8 · zsh</text>',

        # Floating Zzz above sleeping cat (around x=815, y=268)
        '<text x="814" y="264" font-size="11" font-weight="700" fill="#ffb7a2" class="zzz" style="animation-delay:0s">z</text>',
        '<text x="826" y="254" font-size="13" font-weight="700" fill="#ff8f83" class="zzz" style="animation-delay:1s">Z</text>',
        '<text x="838" y="244" font-size="11" font-weight="700" fill="#ffb7a2" class="zzz" style="animation-delay:2s">z</text>',

        # Bottom integrated HUD bar
        '<rect x="0" y="406" width="960" height="34" fill="#0d090d" opacity=".92"/>',
        '<line x1="0" y1="406" x2="960" y2="406" stroke="#39282b" stroke-width="1"/>',
        '<rect class="dot" x="22" y="418" width="10" height="10" rx="2" fill="#ff6259"/>',
        '<text x="42" y="427" font-size="14" font-weight="700" fill="#fff3ef">studio</text>',
        '<text x="108" y="427" font-size="13" fill="#beafb4">live commits · coffee · linux</text>',
        '<text x="938" y="427" font-size="13" font-weight="700" fill="#ff6259" text-anchor="end">~/KriegSata</text>',
    ]

    style = (
        '<style>'
        '@media(prefers-reduced-motion:no-preference){'
        '.tw{animation:tw 2.6s ease-in-out infinite}@keyframes tw{0%,100%{opacity:.95}50%{opacity:.15}}'
        '.cloud1{animation:cDrift1 26s linear infinite}@keyframes cDrift1{0%{transform:translateX(-18px)}100%{transform:translateX(68px)}}'
        '.cloud2{animation:cDrift2 34s linear infinite}@keyframes cDrift2{0%{transform:translateX(54px)}100%{transform:translateX(-34px)}}'
        '.rain{animation:rFall 1.3s linear infinite}@keyframes rFall{to{transform:translateY(46px)}}'
        '.steam{animation:steamUp 2.4s ease-out infinite}@keyframes steamUp{0%{transform:translateY(0);opacity:0}25%{opacity:.75}100%{transform:translateY(-7px);opacity:0}}'
        '.sway{transform-origin:42px 71px;animation:plantSway 4.8s ease-in-out infinite}@keyframes plantSway{0%,100%{transform:rotate(-2.2deg)}50%{transform:rotate(2.6deg)}}'
        '.flicker{animation:lampFl 3.8s ease-in-out infinite}@keyframes lampFl{0%,100%{opacity:.09}45%{opacity:.14}52%{opacity:.06}60%{opacity:.12}}'
        '.screenGlow{animation:sGlow 4.4s ease-in-out infinite}@keyframes sGlow{0%,100%{opacity:.55}50%{opacity:1}}'
        '.catBreathe{transform-origin:194px 79px;animation:cBr 3.6s ease-in-out infinite}@keyframes cBr{0%,100%{transform:scaleY(1)}50%{transform:scaleY(1.06)}}'
        '.catTail{transform-origin:183px 76px;animation:cTail 2.8s ease-in-out infinite}@keyframes cTail{0%,100%{transform:rotate(0deg)}50%{transform:rotate(-15deg)}}'
        '.zzz{animation:zzzUp 3s ease-out infinite}@keyframes zzzUp{0%{transform:translate(0,4px);opacity:0}30%{opacity:.95}100%{transform:translate(8px,-18px);opacity:0}}'
        '.termScroll{animation:tScroll 16s linear infinite}@keyframes tScroll{from{transform:translateY(0)}to{transform:translateY(var(--sh))}}'
        '.wavePulse{stroke-dasharray:.28 .72;animation:wFlow 2.8s linear infinite}@keyframes wFlow{from{stroke-dashoffset:1}to{stroke-dashoffset:0}}'
        '.cursor{animation:blink 1s steps(1,end) infinite}@keyframes blink{0%,49%{opacity:1}50%,100%{opacity:0}}'
        '.dot{transform-box:fill-box;transform-origin:center;animation:dotBeat 2.2s ease-in-out infinite}@keyframes dotBeat{0%,100%{opacity:.55;transform:scale(.85)}50%{opacity:1;transform:scale(1.2)}}'
        '.led1{animation:lBlink 1.8s steps(1,end) infinite}.led2{animation:lBlink 2.3s steps(1,end) .6s infinite}.led3{animation:lBlink 1.4s steps(1,end) 1.1s infinite}@keyframes lBlink{0%,55%{opacity:1}56%,100%{opacity:.2}}'
        '.rgbBar{animation:rgbPulse 3.6s ease-in-out infinite}@keyframes rgbPulse{0%,100%{fill:#ff6259;opacity:.6}50%{fill:#ff9b8a;opacity:1}}'
        '.ledStrip{animation:stripPulse 4s ease-in-out infinite}@keyframes stripPulse{0%,100%{opacity:.3}50%{opacity:.7}}'
        '}'
        '@media(prefers-reduced-motion:reduce){.zzz,.rain{display:none}}'
        '</style>'
    )

    defs = (
        '<defs>'
        '<clipPath id="cardClip"><rect x="1" y="1" width="958" height="438" rx="14"/></clipPath>'
        '<clipPath id="winClip"><rect x="12" y="12" width="60" height="46"/></clipPath>'
        '<clipPath id="termClip"><rect x="316" y="134" width="328" height="122"/></clipPath>'
        '<radialGradient id="monGlow" cx="50%" cy="50%" r="50%">'
        '<stop offset="0%" stop-color="#ff4d45" stop-opacity=".28"/>'
        '<stop offset="65%" stop-color="#ff4d45" stop-opacity=".08"/>'
        '<stop offset="100%" stop-color="#ff4d45" stop-opacity="0"/>'
        '</radialGradient>'
        '<pattern id="crtLines" width="4" height="4" patternUnits="userSpaceOnUse">'
        '<rect width="4" height="2" fill="#000000" opacity=".28"/>'
        '</pattern>'
        '</defs>'
    )

    svg = (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{w_out}" height="{h_out}" viewBox="0 0 960 440" '
        f'font-family="Consolas,monospace" role="img" aria-label="KriegSata animated pixel studio">'
        + defs
        + style
        + '<rect x=".5" y=".5" width="959" height="439" rx="15" fill="#0e0b0e" stroke="#39282b"/>'
        + '<g clip-path="url(#cardClip)">'
        + '<g transform="scale(4)" shape-rendering="crispEdges">'
        + ''.join(px_parts)
        + '</g>'
        + ''.join(hi_res)
        + '</g>'
        + '<rect x=".5" y=".5" width="959" height="439" rx="15" fill="none" stroke="#39282b"/>'
        + '</svg>'
    )
    ET.fromstring(svg)
    return svg


def main():
    commits = fetch_commits()
    for suffix, small in [('', False), ('-small', True)]:
        svg = build_studio_svg(commits, small=small)
        Path(f'assets/studio{suffix}.svg').write_text(svg, encoding='utf8')

    # Sync to data.js
    dp = Path('data.js')
    ds = dp.read_text(encoding='utf8')
    assets, end = json.JSONDecoder().raw_decode(ds[len('const assets='):])
    for suffix in ['', '-small']:
        assets['studio' + suffix] = Path(f'assets/studio{suffix}.svg').read_text(encoding='utf8')
    dp.write_text('const assets=' + json.dumps(assets) + ds[len('const assets=') + end:], encoding='utf8')

    # Cache-bust in README.md
    readme = Path('README.md')
    md = readme.read_text(encoding='utf8')
    hashed = {}
    for suffix in ['', '-small']:
        image = Path(f'assets/studio{suffix}.svg')
        tag = hashlib.sha256(image.read_bytes()).hexdigest()[:12]
        name = f'assets/studio{suffix}-{tag}.svg'
        for old in Path('assets').glob(f'studio{suffix}-*.svg'):
            if re.fullmatch(r'studio' + re.escape(suffix) + r'-[a-f0-9]{12}\.svg', old.name) and old.name != Path(name).name:
                old.unlink()
        Path(name).write_bytes(image.read_bytes())
        hashed[suffix] = name

    tag_html = (
        f'<picture><source media="(max-width: 650px)" srcset="{hashed["-small"]}">'
        f'<img width="100%" alt="KriegSata animated pixel studio · live scrolling commits, coffee and Linux" src="{hashed[""]}"></picture>'
    )
    if re.search(r'<picture>[^<]*<source[^>]*assets/studio-small[^<]*<img[^>]*assets/studio[^>]*></picture>', md):
        md = re.sub(
            r'<picture>[^<]*<source[^>]*assets/studio-small[^<]*<img[^>]*assets/studio[^>]*></picture>',
            tag_html,
            md,
        )
    else:
        # Place right below the bio/links and above git log --graph
        about_re = re.compile(r'<picture>[^<]*<source[^>]*assets/about-small[^<]*<img[^>]*assets/about[^>]*></picture>')
        m = about_re.search(md)
        assert m, 'Could not find about picture element in README.md'
        md = md[:m.start()] + tag_html + '\n\n\n\n' + md[m.start():]
    readme.write_text(md, encoding='utf8')
    print(f'Generated studio SVGs ({len(commits)} live commits): {hashed[""]}')


if __name__ == '__main__':
    main()
