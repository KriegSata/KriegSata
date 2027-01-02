import hashlib, json, re, urllib.request
from datetime import date
from html import escape
from pathlib import Path

USERNAME = 'KriegSata'
COLORS = ['#191216', '#4c161d', '#8a1f27', '#cc2c31', '#ff6259']


def fetch_contributions():
    req = urllib.request.Request(
        f'https://github.com/users/{USERNAME}/contributions',
        headers={'User-Agent': 'KriegSata-Profile'},
    )
    html = urllib.request.urlopen(req, timeout=25).read().decode('utf8', errors='replace')
    entries = re.findall(r'data-date="([0-9-]+)"[^>]*data-level="([0-4])"', html)
    if not entries:
        raise RuntimeError('Contribution calendar unavailable')
    total_match = re.search(r'([\d,]+)\s+contributions?\s+in\s+the\s+last\s+year', html)
    total_label = total_match.group(1) if total_match else str(sum(1 for _, lv in entries if int(lv)))
    day_map = {d: int(lv) for d, lv in entries}
    sorted_dates = sorted(day_map)
    start = date.fromisoformat(sorted_dates[0])
    # Align Sunday = 0
    start_dow = (start.weekday() + 1) % 7
    cells = {}
    max_col = 0
    for ds in sorted_dates:
        dt = date.fromisoformat(ds)
        offset = (dt - start).days + start_dow
        col, row = divmod(offset, 7)
        cells[(col, row)] = day_map[ds]
        if col > max_col:
            max_col = col
    cols = max_col + 1
    return cols, cells, total_label


def build_snake_path(cols: int, cells: dict, max_steps: int = 160):
    # Greedy nearest-active-cell Manhattan tour with smooth serpentine fallback
    active = {(c, r) for (c, r), lv in cells.items() if lv > 0}
    path = [(0, 0)]
    cur = (0, 0)
    visited_active = set()

    def step_toward(src, dst):
        cx, cy = src
        tx, ty = dst
        pts = []
        while cx != tx:
            cx += 1 if tx > cx else -1
            pts.append((cx, cy))
        while cy != ty:
            cy += 1 if ty > cy else -1
            pts.append((cx, cy))
        return pts

    # Sweep left-to-right in bands so the snake moves naturally across the full year
    band_targets = sorted(active, key=lambda p: (p[0] // 4, p[1] if (p[0] // 4) % 2 == 0 else -p[1], p[0]))
    # Pick evenly distributed targets if there are many so total path stays crisp & snappy
    if len(band_targets) > 40:
        stride = len(band_targets) / 40.0
        targets = [band_targets[int(i * stride)] for i in range(40)]
    else:
        targets = band_targets

    # Ensure snake visits full span even if sparse
    if not targets:
        targets = [(cols - 1, 0), (cols - 1, 6), (0, 6)]

    for tgt in targets:
        seg = step_toward(cur, tgt)
        for p in seg:
            if len(path) >= max_steps - 20:
                break
            path.append(p)
            cur = p
            if p in active:
                visited_active.add(p)
        if len(path) >= max_steps - 20:
            break

    # Return cleanly along bottom/left edge back to (0, 0) so loop is seamless
    if cur[1] != 6:
        for p in step_toward(cur, (cur[0], 6)):
            path.append(p)
            cur = p
    for p in step_toward(cur, (0, 6)):
        path.append(p)
        cur = p
    for p in step_toward(cur, (0, 0)):
        path.append(p)
        cur = p

    return path


def render_arcade(cols: int, cells: dict, path: list, total_label: str, small: bool) -> str:
    # For small viewport, show the latest 28 weeks so tiles stay crisp and readable
    if small:
        col_offset = max(0, cols - 28)
        vis_cols = cols - col_offset
        w, h = 480, 198
        pad_x = 22
        cell_step = (w - 2 * pad_x) / vis_cols
        cell_size = max(8, int(cell_step - 3))
        grid_y = 66
        # Build a clean path inside the visible 28-week window
        vis_cells = {(c - col_offset, r): lv for (c, r), lv in cells.items() if c >= col_offset}
        vis_path = build_snake_path(vis_cols, vis_cells, max_steps=130)
    else:
        col_offset = 0
        vis_cols = cols
        w, h = 960, 224
        pad_x = 24
        cell_step = (w - 2 * pad_x) / vis_cols
        cell_size = max(10, int(cell_step - 3.5))
        grid_y = 68
        vis_cells = cells
        vis_path = path

    dur = 18.0 if small else 24.0
    n_steps = len(vis_path) - 1

    # Record first step index when snake head reaches each active cell
    eat_step = {}
    for idx, pos in enumerate(vis_path):
        if pos not in eat_step and vis_cells.get(pos, 0) > 0:
            eat_step[pos] = idx

    def xy(col, row):
        return (round(pad_x + col * cell_step, 1), round(grid_y + row * (cell_size + 4), 1))

    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" font-family="Consolas,monospace">',
        '<defs>'
        '<filter id="glow" x="-40%" y="-40%" width="180%" height="180%">'
        '<feGaussianBlur stdDeviation="2.4" result="b"/>'
        '<feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge>'
        '</filter>'
        '</defs>',
        '<style>'
        '@media(prefers-reduced-motion:no-preference){'
        '.dot{transform-box:fill-box;transform-origin:center;animation:dotBeat 2s ease-in-out infinite}'
        '@keyframes dotBeat{0%,100%{opacity:.55;transform:scale(.85)}50%{opacity:1;transform:scale(1.2)}}'
        '}'
        '@media(prefers-reduced-motion:reduce){.snake{display:none}}'
        '</style>',
        f'<rect x=".5" y=".5" width="{w-1}" height="{h-1}" rx="15" fill="#0e0b0e" stroke="#39282b"/>',
        '<rect class="dot" x="24" y="26" width="11" height="11" rx="2" fill="#ff554b"/>',
        '<text x="46" y="38" fill="#fff4ee" font-size="20" font-weight="700" text-anchor="start">arcade</text>',
        '<text x="132" y="37" fill="#c3b5b6" font-size="14" font-weight="400" text-anchor="start">snake --contributions</text>',
        f'<text x="{w-24}" y="37" fill="#ff6259" font-size="14" font-weight="700" text-anchor="end">{escape(total_label)} commits</text>',
    ]

    # Contribution cells
    for c in range(vis_cols):
        for r in range(7):
            lv = vis_cells.get((c, r), 0)
            x, y = xy(c, r)
            fill = COLORS[lv]
            if (c, r) in eat_step and n_steps > 0:
                t = max(0.02, min(0.92, eat_step[(c, r)] / n_steps))
                t_flash = min(0.94, t + 0.015)
                t_gone = min(0.96, t + 0.035)
                parts.append(
                    f'<rect x="{x}" y="{y}" width="{cell_size}" height="{cell_size}" rx="2.5" fill="{fill}">'
                    f'<animate attributeName="fill" values="{fill};{fill};#ffe0d6;#191216;#191216;{fill}" '
                    f'keyTimes="0;{t:.4f};{t_flash:.4f};{t_gone:.4f};0.9700;1" dur="{dur}s" repeatCount="indefinite"/>'
                    f'</rect>'
                )
            else:
                parts.append(
                    f'<rect x="{x}" y="{y}" width="{cell_size}" height="{cell_size}" rx="2.5" fill="{fill}"/>'
                )

    # Snake segments (head + 5 trailing body segments)
    seg_styles = [
        ('#fff3ef', 1.0, 0),
        ('#ff8a7a', 0.95, 1),
        ('#ff6259', 0.85, 2),
        ('#e03b35', 0.72, 3),
        ('#b52328', 0.56, 4),
        ('#7d1820', 0.40, 5),
    ]
    parts.append('<g class="snake" filter="url(#glow)">')
    for seg_color, seg_op, lag in reversed(seg_styles):
        shifted = vis_path[-lag:] + vis_path[:-lag] if lag else vis_path
        xs = ';'.join(str(xy(c, r)[0]) for c, r in shifted)
        ys = ';'.join(str(xy(c, r)[1]) for c, r in shifted)
        inset = 0 if lag == 0 else (0.6 if lag <= 2 else 1.3)
        sz = round(cell_size - inset * 2, 1)
        off = round(inset, 1)
        parts.append(
            f'<rect width="{sz}" height="{sz}" rx="3" fill="{seg_color}" opacity="{seg_op}" transform="translate({off},{off})">'
            f'<animate attributeName="x" values="{xs}" dur="{dur}s" repeatCount="indefinite"/>'
            f'<animate attributeName="y" values="{ys}" dur="{dur}s" repeatCount="indefinite"/>'
            f'</rect>'
        )
    parts.append('</g>')

    # Footer legend
    foot_y = h - 18
    parts.append(
        f'<text x="24" y="{foot_y}" fill="#9e8e92" font-size="12" text-anchor="start">live contribution snake</text>'
    )
    lx = w - 24 - 5 * 14
    parts.append(f'<text x="{lx - 8}" y="{foot_y}" fill="#9e8e92" font-size="11" text-anchor="end">Less</text>')
    for idx, col_hex in enumerate(COLORS):
        parts.append(f'<rect x="{lx + idx * 14}" y="{foot_y - 9}" width="10" height="10" rx="2" fill="{col_hex}"/>')
    parts.append('</svg>')
    return ''.join(parts)


def main():
    cols, cells, total_label = fetch_contributions()
    path = build_snake_path(cols, cells, max_steps=165)

    for suffix, small in [('', False), ('-small', True)]:
        svg = render_arcade(cols, cells, path, total_label, small)
        Path(f'assets/arcade{suffix}.svg').write_text(svg, encoding='utf8')

    # Sync to data.js
    dp = Path('data.js')
    ds = dp.read_text(encoding='utf8')
    assets, end = json.JSONDecoder().raw_decode(ds[len('const assets='):])
    for suffix in ['', '-small']:
        assets['arcade' + suffix] = Path(f'assets/arcade{suffix}.svg').read_text(encoding='utf8')
    dp.write_text('const assets=' + json.dumps(assets) + ds[len('const assets=') + end:], encoding='utf8')

    # Cache-bust in README.md
    readme = Path('README.md')
    md = readme.read_text(encoding='utf8')
    hashed = {}
    for suffix in ['', '-small']:
        image = Path(f'assets/arcade{suffix}.svg')
        tag = hashlib.sha256(image.read_bytes()).hexdigest()[:12]
        name = f'assets/arcade{suffix}-{tag}.svg'
        for old in Path('assets').glob(f'arcade{suffix}-*.svg'):
            if re.fullmatch(r'arcade' + re.escape(suffix) + r'-[a-f0-9]{12}\.svg', old.name) and old.name != Path(name).name:
                old.unlink()
        Path(name).write_bytes(image.read_bytes())
        hashed[suffix] = name

    tag_html = (
        f'<picture><source media="(max-width: 650px)" srcset="{hashed["-small"]}">'
        f'<img width="100%" alt="Animated contribution snake · {total_label} commits" src="{hashed[""]}"></picture>'
    )
    if re.search(r'<picture>[^<]*<source[^>]*assets/arcade-small[^<]*<img[^>]*assets/arcade[^>]*></picture>', md):
        md = re.sub(
            r'<picture>[^<]*<source[^>]*assets/arcade-small[^<]*<img[^>]*assets/arcade[^>]*></picture>',
            tag_html,
            md,
        )
    else:
        marker = '<picture><img width="100%" alt="Selected projects" src="assets/projects.svg"></picture>'
        md = md.replace(marker, tag_html + '\n\n\n\n' + marker, 1)
    readme.write_text(md, encoding='utf8')


if __name__ == '__main__':
    main()
