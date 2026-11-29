"""
Generate the ink-wash SVG assets for the Ethergray2007 GitHub profile README.

Usage:
    pip install fonttools brotli
    python scripts/build_svgs.py

Fonts (SIL OFL: Ma Shan Zheng & Cinzel) are cached in scripts/.fonts/, subset
to the exact characters each SVG uses, and embedded as base64 woff2 so rendering
is consistent across all devices (GitHub <img> SVGs cannot load external fonts).
"""
from __future__ import annotations

import base64
import io
import math
import random
import urllib.request
from pathlib import Path

from fontTools import subset
from fontTools.ttLib import TTFont
from fontTools.varLib import instancer

ROOT = Path(__file__).resolve().parent.parent
ASSETS = ROOT / "assets"
FONT_DIR = Path(__file__).resolve().parent / ".fonts"

# ─────────────────────────────── config ───────────────────────────────
PALETTE = {
    "light": dict(
        paper="#F5F0E6", paper2="#ECE5D7", ink="#1C2127", sub_ink="#384047", mute="#746F66",
        qing="#5F9EA0", qing_hi="#78B6B8", deep="#2B595B", zhu="#B83B2E",
        wood="#4A382E", wood_hi="#806554", brass="#B89B6A", edge="#D6CCB8",
        shadow="#2A241E",
    ),
    "dark": dict(
        paper="#0D1117", paper2="#131921", ink="#E8EEF4", sub_ink="#C9D3DC", mute="#8E98A4",
        qing="#7DC0C2", qing_hi="#9BD8DA", deep="#3B7A7C", zhu="#D64C3F",
        wood="#262C34", wood_hi="#4E5864", brass="#9E875E", edge="#2C3540",
        shadow="#05070A",
    ),
}

NAME = "ETHERGRAY"
SUBTITLE = "以光为墨 · 以帧为卷"
VERTICAL = "明日方舟"
SEAL = "夕"
TYPING_LINES = [
    "Computer Graphics · Rendering",
    "C++ · OpenGL · 3D Math",
    "Arknights · 夕",
]
QUOTE_TEXT = "讲话太难懂了，我画出来给你看看。"
QUOTE_BY = "夕 · DUSK"
ABOUT = [
    ("方向", "计算机图形学 · 渲染"),
    ("技术", "C/C++ · OpenGL · 3D 数学"),
    ("在学", "AI · 数字人 · HCI"),
    ("兴趣", "动漫 · 游戏 · 明日方舟"),
]
TITLES = {
    "tools":     ("笔墨", "TOOLS", "器"),
    "findme":    ("门",   "FIND ME", "访"),
    "footprint": ("足迹", "CONTRIBUTIONS", "行"),
}
FOOTER_TEXT = "一画一世界 · 一帧一光阴"

FONTS = {
    "MSZ": (
        "MaShanZheng-Regular.ttf",
        "https://github.com/google/fonts/raw/main/ofl/mashanzheng/MaShanZheng-Regular.ttf",
    ),
    "Cinzel": (
        "Cinzel.ttf",
        "https://github.com/google/fonts/raw/main/ofl/cinzel/Cinzel%5Bwght%5D.ttf",
    ),
}
CINZEL_WEIGHT = 600

# ─────────────────────────────── fonts ────────────────────────────────
_font_cache: dict[str, TTFont] = {}


def load_font(key: str) -> TTFont:
    if key not in _font_cache:
        fname, url = FONTS[key]
        path = FONT_DIR / fname
        if not path.exists():
            FONT_DIR.mkdir(parents=True, exist_ok=True)
            print(f"downloading {fname} …")
            urllib.request.urlretrieve(url, path)
        f = TTFont(path)
        if "fvar" in f:
            f = instancer.instantiateVariableFont(f, {"wght": CINZEL_WEIGHT})
        _font_cache[key] = f
    return _font_cache[key]


def font_face(key: str, text: str) -> str:
    """Return an @font-face rule embedding a woff2 subset of `key` for `text`."""
    font = load_font(key)
    cmap = font.getBestCmap()
    chars = "".join(sorted({c for c in text if ord(c) in cmap}))
    if not chars:
        return ""
    buf = io.BytesIO()
    font.save(buf)
    buf.seek(0)
    f = TTFont(buf)
    opts = subset.Options()
    opts.flavor = "woff2"
    opts.layout_features = ["kern", "liga"]
    opts.name_IDs = []
    opts.notdef_outline = False
    sub = subset.Subsetter(opts)
    sub.populate(text=chars)
    sub.subset(f)
    out = io.BytesIO()
    f.flavor = "woff2"
    f.save(out)
    b64 = base64.b64encode(out.getvalue()).decode()
    return f"@font-face{{font-family:'{key}';src:url(data:font/woff2;base64,{b64}) format('woff2');}}"


def measure(text: str, size: float, order=("Cinzel", "MSZ"), spacing: float = 0) -> float:
    """Approximate rendered width using per-glyph advances with font fallback."""
    w = 0.0
    for ch in text:
        for key in order:
            f = load_font(key)
            g = f.getBestCmap().get(ord(ch))
            if g:
                w += f["hmtx"][g][0] / f["head"].unitsPerEm * size
                break
        else:
            w += size * 0.5
        w += spacing
    return w


def svg_doc(w: int, h: int, defs: str, style: str, body: str, title: str, viewbox: str | None = None) -> str:
    vb = viewbox or f"0 0 {w} {h}"
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="{vb}" '
        f'role="img" aria-label="{title}">\n<title>{title}</title>\n'
        f'<defs>\n{defs}\n</defs>\n<style>\n{style}\n</style>\n{body}\n</svg>\n'
    )


# ───────────────────────────── shapes ─────────────────────────────────
def ridge(width: float, base: float, amp: float, seed: int, step: float = 6, bottom: float = 420) -> str:
    """Closed mountain silhouette path (sum of sines + jitter), filled down to `bottom`."""
    rnd = random.Random(seed)
    waves = [
        (rnd.uniform(0.0022, 0.0055), rnd.uniform(0, 6.28), rnd.uniform(0.55, 1.0)),
        (rnd.uniform(0.008, 0.015), rnd.uniform(0, 6.28), rnd.uniform(0.22, 0.45)),
        (rnd.uniform(0.02, 0.038), rnd.uniform(0, 6.28), rnd.uniform(0.06, 0.14)),
    ]
    pts = []
    x = -20.0
    while x <= width + 20:
        y = base - amp * sum(a * (0.5 + 0.5 * math.sin(f * x + p)) for f, p, a in waves) / 1.6
        y += rnd.uniform(-1.1, 1.1)
        pts.append(f"{x:.1f},{y:.1f}")
        x += step
    return f"M-20,{bottom} L{' L'.join(pts)} L{width + 20},{bottom} Z"


def brush(x0: float, y0: float, length: float, thick: float, seed: int, n: int = 64) -> str:
    """Tapered calligraphic brush stroke: fuller head, natural wobble, fine tail."""
    rnd = random.Random(seed)
    top, bot = [], []
    for i in range(n + 1):
        t = i / n
        h = thick * (math.sin(math.pi * min(1, t * 1.12)) ** 0.52) * (1 - 0.58 * t) + 0.35
        wob = math.sin(t * 6.5 + seed) * thick * 0.13
        x = x0 + length * t
        top.append(f"{x:.1f},{y0 - h / 2 + wob + rnd.uniform(-0.35, 0.35):.1f}")
        bot.append(f"{x:.1f},{y0 + h / 2 + wob + rnd.uniform(-0.35, 0.35):.1f}")
    return "M" + " L".join(top) + " L" + " L".join(reversed(bot)) + " Z"


def corner_brackets(x0: float, y0: float, x1: float, y1: float, size: float, color: str, opacity: float = 0.55) -> str:
    """Delicate traditional scroll corner brackets (角饰)."""
    s = size
    g = 4.5
    paths = [
        f"M{x0},{y0+s} V{y0} H{x0+s} M{x0+g},{y0+s*0.65} V{y0+g} H{x0+s*0.65}",
        f"M{x1-s},{y0} H{x1} V{y0+s} M{x1-s*0.65},{y0+g} H{x1-g} V{y0+s*0.65}",
        f"M{x0},{y1-s} V{y1} H{x0+s} M{x0+g},{y1-s*0.65} V{y1-g} H{x0+s*0.65}",
        f"M{x1-s},{y1} H{x1} V{y1-s} M{x1-s*0.65},{y1-g} H{x1-g} V{y1-s*0.65}",
    ]
    return (
        f'<path d="{" ".join(paths)}" fill="none" stroke="{color}" '
        f'stroke-width="1.2" stroke-linecap="square" opacity="{opacity}"/>'
    )


def seal_group(cx: float, cy: float, size: float, char: str, color: str, paper: str, rot: float = -4, cls: str = "seal") -> str:
    s = size
    pad = max(2.4, s * 0.085)
    return (
        f'<g transform="translate({cx:.1f} {cy:.1f}) rotate({rot})">'
        f'<g class="{cls}" filter="url(#stamp)">'
        f'<rect x="{-s/2:.1f}" y="{-s/2:.1f}" width="{s:.1f}" height="{s:.1f}" rx="{s*0.12:.1f}" fill="{color}"/>'
        f'<rect x="{-s/2+pad:.1f}" y="{-s/2+pad:.1f}" width="{s-2*pad:.1f}" height="{s-2*pad:.1f}" '
        f'rx="{s*0.07:.1f}" fill="none" stroke="{paper}" stroke-width="{max(1.0, s*0.036):.2f}" opacity=".88"/>'
        f'<text x="0" y="{s*0.25:.1f}" text-anchor="middle" font-family="MSZ" font-size="{s*0.66:.1f}" '
        f'fill="{paper}">{char}</text></g></g>'
    )


INK_FILTERS = """
<filter id="rough" x="-5%" y="-20%" width="110%" height="140%">
  <feTurbulence type="fractalNoise" baseFrequency="0.032" numOctaves="3" seed="7" result="n"/>
  <feDisplacementMap in="SourceGraphic" in2="n" scale="6.5" xChannelSelector="R" yChannelSelector="G"/>
</filter>
<filter id="dry" x="-5%" y="-35%" width="110%" height="170%">
  <feTurbulence type="fractalNoise" baseFrequency="0.012 0.55" numOctaves="2" seed="3" result="s"/>
  <feColorMatrix in="s" type="matrix" values="0 0 0 0 0  0 0 0 0 0  0 0 0 0 0  0 0 0 -2.1 1.78" result="m"/>
  <feComposite in="SourceGraphic" in2="m" operator="in" result="c"/>
  <feTurbulence type="fractalNoise" baseFrequency="0.04" numOctaves="2" seed="9" result="n"/>
  <feDisplacementMap in="c" in2="n" scale="3.5" xChannelSelector="R" yChannelSelector="G"/>
</filter>
<filter id="stamp" x="-12%" y="-12%" width="124%" height="124%">
  <feTurbulence type="fractalNoise" baseFrequency="0.85" numOctaves="1" seed="4" result="t"/>
  <feColorMatrix in="t" type="matrix" values="0 0 0 0 0  0 0 0 0 0  0 0 0 0 0  0 0 0 -2.6 2.25" result="m"/>
  <feComposite in="SourceGraphic" in2="m" operator="in"/>
</filter>
<filter id="blur8" x="-20%" y="-300%" width="140%" height="700%"><feGaussianBlur stdDeviation="8"/></filter>
<filter id="blur14" x="-30%" y="-30%" width="160%" height="160%"><feGaussianBlur stdDeviation="14"/></filter>
"""

REDUCED = "@media (prefers-reduced-motion: reduce){*{animation:none!important}}"


# ───────────────────────────── banner ─────────────────────────────────
def banner(mode: str) -> str:
    p = PALETTE[mode]
    W, H = 900, 320
    dark = mode == "dark"
    type_size = 20
    type_x, type_y = 74, 248

    # typing lines: negative delays prevent backwards-fill from showing upcoming carets
    n_lines = len(TYPING_LINES)
    per = 4
    cycle = n_lines * per
    lines_svg, kf = [], []
    for i, line in enumerate(TYPING_LINES):
        w = measure(line, type_size, spacing=1.5) + 4
        delay = -((n_lines - i) % n_lines) * per
        lines_svg.append(
            f'<g class="ln ln{i}"><text x="{type_x}" y="{type_y}" font-family="Cinzel, MSZ" '
            f'font-size="{type_size}" letter-spacing="1.5" fill="{p["deep"] if not dark else p["qing_hi"]}">{line}</text>'
            f'<rect class="caret" x="{type_x}" y="{type_y - 18}" width="2.4" height="22" rx="1" fill="{p["zhu"]}"/></g>'
        )
        kf.append(
            f"@keyframes car{i}{{0%{{transform:translateX(0)}}10%,27%{{transform:translateX({w:.0f}px)}}"
            f"32%,100%{{transform:translateX(0)}}}}"
        )
        kf.append(
            f".ln{i}{{animation:type {cycle}s linear {delay}s infinite}}"
            f".ln{i} .caret{{animation:car{i} {cycle}s linear {delay}s infinite, blink .8s steps(1) infinite}}"
        )
        kf.append(
            f".ln{i} text{{animation:clip{i} {cycle}s linear {delay}s infinite}}"
            f"@keyframes clip{i}{{0%{{clip-path:inset(-10px {w:.0f}px -10px 0)}}10%,27%{{clip-path:inset(-10px -4px -10px 0)}}"
            f"32%,100%{{clip-path:inset(-10px {w:.0f}px -10px 0)}}}}"
        )

    style = "\n".join([
        font_face("Cinzel", NAME + "".join(TYPING_LINES)),
        font_face("MSZ", SUBTITLE + VERTICAL + SEAL + "".join(TYPING_LINES)),
        "@keyframes type{0%{opacity:0}0.5%{opacity:1}31.5%{opacity:1}32%,100%{opacity:0}}",
        "@keyframes blink{50%{opacity:0}}",
        *kf,
        "@keyframes drift{0%,100%{transform:translateX(-28px)}50%{transform:translateX(28px)}}",
        "@keyframes drift2{0%,100%{transform:translateX(24px)}50%{transform:translateX(-24px)}}",
        ".mist1{animation:drift 22s ease-in-out infinite}.mist2{animation:drift2 28s ease-in-out infinite}",
        "@keyframes rise{from{opacity:0;transform:translateY(10px);letter-spacing:4px}to{opacity:1;transform:none}}",
        ".name{animation:rise 1.3s cubic-bezier(.2,.7,.2,1) both}",
        ".sub{animation:rise 1.3s .25s cubic-bezier(.2,.7,.2,1) both}",
        "@keyframes press{0%{opacity:0;transform:scale(1.5)}60%{opacity:1;transform:scale(.94)}100%{opacity:1;transform:scale(1)}}",
        ".seal{transform-box:fill-box;transform-origin:center;animation:press .7s 1.0s ease-out both}",
        "@keyframes fly{from{transform:translate(0,0)}to{transform:translate(-150px,-14px)}}",
        ".birds{animation:fly 32s linear infinite alternate}",
        "@keyframes mote{0%,100%{opacity:.15;transform:translateY(0)}50%{opacity:.75;transform:translateY(-14px)}}",
        ".mote1{animation:mote 7s ease-in-out infinite}.mote2{animation:mote 9s 2s ease-in-out infinite}.mote3{animation:mote 8s 4s ease-in-out infinite}",
        "@media (prefers-reduced-motion: reduce){*{animation:none!important}.ln1,.ln2{display:none}.caret{display:none}}",
    ])

    defs = INK_FILTERS + f"""
<filter id="papergrain" x="0" y="0" width="100%" height="100%">
  <feTurbulence type="fractalNoise" baseFrequency="0.65" numOctaves="2" seed="12"/>
  <feColorMatrix type="matrix" values="0 0 0 0 {0.42 if not dark else 0.75}  0 0 0 0 {0.38 if not dark else 0.85}  0 0 0 0 {0.32 if not dark else 0.9}  0 0 0 {0.06 if not dark else 0.035} 0"/>
</filter>
<linearGradient id="sky" x1="0" y1="0" x2="1" y2="1">
  <stop offset="0" stop-color="{p['paper']}"/>
  <stop offset=".65" stop-color="{p['paper'] if not dark else '#101820'}"/>
  <stop offset="1" stop-color="{p['paper2'] if not dark else '#122026'}"/>
</linearGradient>
<radialGradient id="sunHalo" cx="50%" cy="50%" r="50%">
  <stop offset="0" stop-color="{p['zhu']}" stop-opacity="{.48 if dark else .36}"/>
  <stop offset=".45" stop-color="{p['zhu']}" stop-opacity="{.20 if dark else .14}"/>
  <stop offset=".8" stop-color="{p['qing']}" stop-opacity="{.08 if dark else .04}"/>
  <stop offset="1" stop-color="{p['zhu']}" stop-opacity="0"/>
</radialGradient>
<linearGradient id="sunDisk" x1="0" y1="0" x2="0" y2="1">
  <stop offset="0" stop-color="{p['zhu']}" stop-opacity="{.82 if dark else .72}"/>
  <stop offset=".7" stop-color="{p['zhu']}" stop-opacity="{.52 if dark else .42}"/>
  <stop offset="1" stop-color="{p['zhu']}" stop-opacity=".12"/>
</linearGradient>
<linearGradient id="m0" x1="0" y1="0" x2="0" y2="1">
  <stop offset="0" stop-color="{p['qing']}" stop-opacity="{.18 if not dark else .16}"/><stop offset=".75" stop-color="{p['qing']}" stop-opacity="0"/>
</linearGradient>
<linearGradient id="m1" x1="0" y1="0" x2="0" y2="1">
  <stop offset="0" stop-color="{p['qing']}" stop-opacity="{.34 if not dark else .30}"/><stop offset=".75" stop-color="{p['qing']}" stop-opacity="0"/>
</linearGradient>
<linearGradient id="m2" x1="0" y1="0" x2="0" y2="1">
  <stop offset="0" stop-color="{p['deep']}" stop-opacity="{.58 if not dark else .66}"/><stop offset=".8" stop-color="{p['deep']}" stop-opacity="0"/>
</linearGradient>
<linearGradient id="m3" x1="0" y1="0" x2="0" y2="1">
  <stop offset="0" stop-color="{p['ink'] if not dark else '#1B3D40'}" stop-opacity="{.78 if not dark else .95}"/><stop offset=".88" stop-color="{p['ink'] if not dark else '#1B3D40'}" stop-opacity="0"/>
</linearGradient>
<linearGradient id="fadeL" x1="0" y1="0" x2="1" y2="0">
  <stop offset="0" stop-color="#fff" stop-opacity="0"/><stop offset=".32" stop-color="#fff" stop-opacity=".18"/>
  <stop offset=".58" stop-color="#fff" stop-opacity="1"/>
</linearGradient>
<mask id="right"><rect width="{W}" height="{H}" fill="url(#fadeL)"/></mask>
<clipPath id="card"><rect width="{W}" height="{H}" rx="18"/></clipPath>
"""
    vx = W - 48
    vert = "".join(f'<text x="{vx}" y="{162 + i*26}" text-anchor="middle">{c}</text>' for i, c in enumerate(VERTICAL))
    birds = "".join(
        f'<path d="M{x},{y} q5,-5 10,0 q5,-5 10,0" fill="none" stroke="{p["ink"]}" stroke-width="1.35" '
        f'stroke-linecap="round" opacity=".52"/>'
        for x, y in [(598, 68), (624, 80), (576, 86), (642, 66)]
    )
    # delicate traditional mountain pavilion silhouette tucked onto the mid-ridge
    pavilion = (
        f'<g transform="translate(558 175) scale(0.85)" fill="{p["deep"] if not dark else p["qing"]}" opacity="{.55 if not dark else .45}">'
        f'<path d="M-14,0 Q0,-8 14,0 L10,2 H-10 Z"/>'
        f'<path d="M-10,-6 Q0,-14 10,-6 L7,-4 H-7 Z"/>'
        f'<rect x="-7" y="2" width="2" height="9"/><rect x="5" y="2" width="2" height="9"/>'
        f'<rect x="-11" y="10" width="22" height="2.2"/></g>'
    )
    # floating ink & cinnabar motes
    motes = (
        f'<g class="mote1"><circle cx="485" cy="92" r="2.2" fill="{p["qing"]}"/><circle cx="745" cy="76" r="1.8" fill="{p["zhu"]}"/></g>'
        f'<g class="mote2"><circle cx="530" cy="145" r="1.6" fill="{p["zhu"]}"/><circle cx="425" cy="188" r="2.0" fill="{p["qing"]}"/></g>'
        f'<g class="mote3"><circle cx="645" cy="138" r="1.8" fill="{p["qing_hi"]}"/><circle cx="775" cy="164" r="1.5" fill="{p["zhu"]}"/></g>'
    )
    # organic ink droplets near the brush tail under ETHERGRAY
    splatter = (
        f'<circle cx="412" cy="158" r="2.1" fill="{p["qing"]}" opacity=".75"/>'
        f'<circle cx="424" cy="154" r="1.3" fill="{p["qing"]}" opacity=".55"/>'
        f'<circle cx="433" cy="160" r="1.0" fill="{p["zhu"]}" opacity=".7"/>'
    )

    body = f"""
<g clip-path="url(#card)">
  <rect width="{W}" height="{H}" fill="url(#sky)"/>
  <rect width="{W}" height="{H}" filter="url(#papergrain)"/>

  <!-- Dusk sun veiled in sunset aura -->
  <circle cx="684" cy="116" r="112" fill="url(#sunHalo)"/>
  <circle cx="684" cy="116" r="39" fill="url(#sunDisk)" filter="url(#rough)"/>
  <circle cx="684" cy="116" r="48" fill="none" stroke="{p['zhu']}" stroke-width="0.9" stroke-dasharray="6 8" opacity="{.32 if dark else .24}"/>

  <!-- Layered ink-wash mountain landscape -->
  <g mask="url(#right)">
    <path d="{ridge(W, 158, 108, 31)}" fill="url(#m0)" filter="url(#rough)"/>
    <path d="{ridge(W, 188, 122, 11)}" fill="url(#m1)" filter="url(#rough)"/>
    {pavilion}
    <ellipse class="mist1" cx="635" cy="170" rx="280" ry="18" fill="{p['paper']}" opacity="{.82 if not dark else .55}" filter="url(#blur8)"/>
    <path d="{ridge(W, 240, 112, 23)}" fill="url(#m2)" filter="url(#rough)"/>
    <ellipse class="mist2" cx="720" cy="248" rx="250" ry="15" fill="{p['paper']}" opacity="{.80 if not dark else .52}" filter="url(#blur8)"/>
    <path d="{ridge(W, 304, 96, 5)}" fill="url(#m3)" filter="url(#rough)"/>
  </g>

  <g class="birds">{birds}</g>
  {motes}

  <!-- Right colophon: subtle vertical guide + cinnabar seal + inscription -->
  <line x1="{vx - 24}" y1="54" x2="{vx - 24}" y2="264" stroke="{p['edge']}" stroke-width="0.9" opacity=".65"/>
  <g font-family="MSZ" font-size="20" fill="{p['mute']}" opacity=".88">{vert}</g>
  {seal_group(vx, 106, 46, SEAL, p['zhu'], p['paper'])}

  <!-- Left typography & calligraphic brush stroke -->
  <text class="name" x="70" y="138" font-family="Cinzel" font-size="66" letter-spacing="10" fill="{p['ink']}">{NAME}</text>
  <path d="{brush(72, 158, 332, 6.5, 2)}" fill="{p['qing']}" filter="url(#dry)" opacity=".92"/>
  {splatter}
  <text class="sub" x="74" y="200" font-family="MSZ, Cinzel" font-size="29" letter-spacing="4" fill="{p['deep'] if not dark else p['qing']}">{SUBTITLE}</text>
  <rect x="60" y="{type_y - 14}" width="3" height="14" rx="1.5" fill="{p['qing']}" opacity=".55"/>
  {''.join(lines_svg)}

  <!-- Scroll frame & corner ornaments -->
  <rect x="11" y="11" width="{W-22}" height="{H-22}" rx="12" fill="none" stroke="{p['qing']}" stroke-opacity="{.22 if not dark else .20}" stroke-width="0.9"/>
  {corner_brackets(16, 16, W - 16, H - 16, 18, p['qing'], 0.55 if dark else 0.48)}
  <rect x=".75" y=".75" width="{W-1.5}" height="{H-1.5}" rx="17.5" fill="none" stroke="{p['edge']}" stroke-width="1.5"/>
</g>"""
    return svg_doc(W, H, defs, style, body, f"{NAME} — {SUBTITLE}")


# ───────────────────────────── quote ──────────────────────────────────
def quote_svg(mode: str) -> str:
    p = PALETTE[mode]
    dark = mode == "dark"
    W, H = 760, 104
    style = "\n".join([
        font_face("MSZ", QUOTE_TEXT + "「」夕"),
        font_face("Cinzel", QUOTE_BY + "—"),
        "@keyframes qin{from{opacity:0;transform:translateY(6px)}to{opacity:1;transform:none}}",
        ".q{animation:qin 1.0s .15s ease-out both}",
        REDUCED,
    ])
    defs = INK_FILTERS + f"""
<linearGradient id="qline" x1="0" y1="0" x2="1" y2="0">
  <stop offset="0" stop-color="{p['qing']}" stop-opacity="0"/>
  <stop offset=".5" stop-color="{p['qing']}" stop-opacity=".65"/>
  <stop offset="1" stop-color="{p['qing']}" stop-opacity="0"/>
</linearGradient>"""
    body = f"""
<g class="q">
  <text x="{W/2}" y="48" text-anchor="middle" font-family="MSZ" font-size="30" letter-spacing="3" fill="{p['ink']}">
    <tspan fill="{p['qing']}" font-size="34">「</tspan>{QUOTE_TEXT}<tspan fill="{p['qing']}" font-size="34">」</tspan>
  </text>
  <path d="{brush(W/2 - 125, 65, 250, 2.5, 19)}" fill="url(#qline)" filter="url(#dry)"/>
  <text x="{W/2}" y="90" text-anchor="middle" font-family="Cinzel, MSZ" font-size="14" letter-spacing="3" fill="{p['mute']}">
    — <tspan font-family="MSZ" font-size="18" fill="{p['zhu'] if not dark else p['qing']}">夕</tspan> · DUSK —
  </text>
</g>"""
    return svg_doc(W, H, defs, style, body, f"「{QUOTE_TEXT}」— {QUOTE_BY}")


# ───────────────────────────── about card ─────────────────────────────
def about(mode: str) -> str:
    p = PALETTE[mode]
    dark = mode == "dark"
    W, H = 560, 342
    text = "".join(a + b for a, b in ABOUT) + "关于墨" + "ABOUT"
    style = "\n".join([
        font_face("MSZ", text),
        font_face("Cinzel", "ABOUT" + "".join(b for _, b in ABOUT)),
        "@keyframes unroll{from{clip-path:inset(0 50% 0 50%)}to{clip-path:inset(0 0 0 0)}}",
        ".paper{animation:unroll 1.15s cubic-bezier(.3,.7,.2,1) both}",
        "@keyframes rowin{from{opacity:0;transform:translateX(-8px)}to{opacity:1;transform:none}}",
        *[f".r{i}{{animation:rowin .55s {0.95 + i*0.16:.2f}s ease-out both}}" for i in range(len(ABOUT))],
        REDUCED,
    ])
    defs = INK_FILTERS + f"""
<filter id="fiber" x="0" y="0" width="100%" height="100%">
  <feTurbulence type="fractalNoise" baseFrequency="0.75" numOctaves="2" seed="2"/>
  <feColorMatrix type="matrix" values="0 0 0 0 {0.42 if not dark else 0.8}  0 0 0 0 {0.37 if not dark else 0.85}  0 0 0 0 {0.32 if not dark else 0.9}  0 0 0 {.085 if not dark else .04} 0"/>
</filter>
<linearGradient id="rod" x1="0" y1="0" x2="1" y2="0">
  <stop offset="0" stop-color="{p['wood']}"/>
  <stop offset=".35" stop-color="{p['wood_hi']}"/>
  <stop offset=".68" stop-color="{p['wood']}"/>
  <stop offset="1" stop-color="{p['shadow']}"/>
</linearGradient>
<linearGradient id="cap" x1="0" y1="0" x2="1" y2="0">
  <stop offset="0" stop-color="{p['deep']}"/>
  <stop offset=".45" stop-color="{p['qing']}"/>
  <stop offset="1" stop-color="{p['deep']}"/>
</linearGradient>
<linearGradient id="shL" x1="0" y1="0" x2="1" y2="0">
  <stop offset="0" stop-color="{p['shadow']}" stop-opacity="{.22 if not dark else .45}"/>
  <stop offset="1" stop-color="{p['shadow']}" stop-opacity="0"/>
</linearGradient>
<linearGradient id="shR" x1="1" y1="0" x2="0" y2="0">
  <stop offset="0" stop-color="{p['shadow']}" stop-opacity="{.22 if not dark else .45}"/>
  <stop offset="1" stop-color="{p['shadow']}" stop-opacity="0"/>
</linearGradient>
<linearGradient id="wm" x1="0" y1="0" x2="0" y2="1">
  <stop offset="0" stop-color="{p['qing']}" stop-opacity="{.15 if not dark else .13}"/>
  <stop offset="1" stop-color="{p['qing']}" stop-opacity="0"/>
</linearGradient>
<clipPath id="paperClip"><rect x="28" y="24" width="{W-56}" height="{H-48}"/></clipPath>"""

    rows = []
    y0, gap = 104, 56
    for i, (k, v) in enumerate(ABOUT):
        y = y0 + i * gap
        # crisp rotated diamond cinnabar accent
        rows.append(
            f'<g class="r{i}">'
            f'<rect x="132" y="{y-11}" width="6.5" height="6.5" rx="1" transform="rotate(45 135.25 {y-7.75})" fill="{p["zhu"]}"/>'
            f'<text x="150" y="{y}" font-family="MSZ" font-size="24" fill="{p["qing"] if dark else p["deep"]}">{k}</text>'
            f'<text x="212" y="{y}" font-family="Cinzel, MSZ" font-size="20" fill="{p["ink"]}">{v}</text>'
            + (
                f'<path d="M150,{y+18} H504" stroke="{p["edge"]}" stroke-width="1" stroke-dasharray="2 5" opacity=".85"/>'
                if i < len(ABOUT) - 1 else ""
            )
            + "</g>"
        )

    px0, px1 = 28, W - 28
    # subtle corner seal inside scroll paper
    mini_seal = seal_group(W - 58, H - 56, 26, "墨", p["zhu"], p["paper"] if not dark else p["paper2"], rot=4, cls="s")

    body = f"""
<g class="paper">
  <rect x="{px0}" y="24" width="{px1-px0}" height="{H-48}" fill="{p['paper'] if not dark else p['paper2']}"/>
  <rect x="{px0}" y="24" width="{px1-px0}" height="{H-48}" filter="url(#fiber)"/>

  <!-- Faint ink-wash mountain watermark inside bottom-right of paper -->
  <g clip-path="url(#paperClip)">
    <path d="{ridge(W, 302, 74, 41, bottom=360)}" fill="url(#wm)" filter="url(#rough)"/>
    <!-- Soft cast shadow from left/right wooden rods -->
    <rect x="{px0}" y="24" width="18" height="{H-48}" fill="url(#shL)"/>
    <rect x="{px1-18}" y="24" width="18" height="{H-48}" fill="url(#shR)"/>
  </g>

  <!-- Double-line scroll matting (装裱绫边) + corner accents -->
  <rect x="{px0+10}" y="34" width="{px1-px0-20}" height="{H-68}" fill="none" stroke="{p['qing']}" stroke-opacity="{.45 if not dark else .35}" stroke-width="1.2"/>
  <rect x="{px0+14}" y="38" width="{px1-px0-28}" height="{H-76}" fill="none" stroke="{p['edge']}" stroke-opacity=".7" stroke-width="0.7"/>
  {corner_brackets(px0 + 18, 42, px1 - 18, H - 42, 11, p['qing'], 0.5)}

  <!-- Left vertical title column -->
  <g font-family="MSZ" font-size="42" fill="{p['ink']}" text-anchor="middle">
    <text x="82" y="118">关</text>
    <text x="82" y="168">于</text>
  </g>
  <text x="82" y="202" font-family="Cinzel" font-size="11" letter-spacing="3.5" fill="{p['mute']}" text-anchor="middle">ABOUT</text>
  <path d="{brush(66, 222, 32, 3.2, 5)}" fill="{p['zhu']}" filter="url(#dry)"/>
  <line x1="116" y1="62" x2="116" y2="{H-62}" stroke="{p['edge']}" stroke-width="1"/>

  {''.join(rows)}
  {mini_seal}
</g>

<!-- Left & right cylindrical wooden scroll rods with jade end-caps & brass collars -->
<g>
  <rect x="11" y="12" width="18" height="{H-24}" rx="4" fill="url(#rod)"/>
  <rect x="{W-29}" y="12" width="18" height="{H-24}" rx="4" fill="url(#rod)"/>
  <!-- brass collars -->
  <rect x="10" y="17" width="20" height="4" rx="1" fill="{p['brass']}"/>
  <rect x="10" y="{H-21}" width="20" height="4" rx="1" fill="{p['brass']}"/>
  <rect x="{W-30}" y="17" width="20" height="4" rx="1" fill="{p['brass']}"/>
  <rect x="{W-30}" y="{H-21}" width="20" height="4" rx="1" fill="{p['brass']}"/>
  <!-- celadon jade end-caps -->
  <rect x="8" y="4" width="24" height="13" rx="4" fill="url(#cap)"/>
  <rect x="8" y="{H-17}" width="24" height="13" rx="4" fill="url(#cap)"/>
  <rect x="{W-32}" y="4" width="24" height="13" rx="4" fill="url(#cap)"/>
  <rect x="{W-32}" y="{H-17}" width="24" height="13" rx="4" fill="url(#cap)"/>
</g>"""
    return svg_doc(W, H, defs, style, body, "关于 · About")


# ───────────────────────────── section titles ─────────────────────────
def title_svg(zh: str, en: str, seal_char: str, mode: str) -> str:
    p = PALETTE[mode]
    dark = mode == "dark"
    W, H = 640, 90
    zh_size, en_size = 38, 15
    zw = measure(zh, zh_size, order=("MSZ",), spacing=6) - 6
    ew = measure(en, en_size, order=("Cinzel",), spacing=4.5) - 4.5
    gap, seal = 24, 30
    total = seal + 14 + zw + gap + ew
    x = (W - total) / 2
    style = "\n".join([
        font_face("MSZ", zh + seal_char),
        font_face("Cinzel", en + "·"),
        "@keyframes draw{from{clip-path:inset(0 100% 0 0)}to{clip-path:inset(0 0 0 0)}}",
        ".stroke{animation:draw 1.3s .2s cubic-bezier(.4,.1,.2,1) both}",
        "@keyframes fade{from{opacity:0;transform:translateY(5px)}to{opacity:1;transform:none}}",
        ".t{animation:fade .85s ease-out both}",
        REDUCED,
    ])
    zh_col = p["qing_hi"] if dark else p["deep"]
    en_col = p["mute"]
    defs = INK_FILTERS + f"""
<linearGradient id="g" x1="0" y1="0" x2="1" y2="0">
  <stop offset="0" stop-color="{p['qing']}" stop-opacity="0"/>
  <stop offset=".18" stop-color="{p['qing']}" stop-opacity=".95"/>
  <stop offset=".78" stop-color="{p['qing']}" stop-opacity=".75"/>
  <stop offset="1" stop-color="{p['qing']}" stop-opacity="0"/>
</linearGradient>"""
    sx = x + seal / 2
    dot_x = x + seal + 14 + zw + gap / 2
    body = f"""
<g class="t">
  {seal_group(sx, 43, seal, seal_char, p['zhu'], p['paper'] if not dark else '#0D1117', rot=-5, cls='s')}
  <text x="{x + seal + 14:.1f}" y="55" font-family="MSZ" font-size="{zh_size}" letter-spacing="6" fill="{zh_col}">{zh}</text>
  <circle cx="{dot_x:.1f}" cy="46" r="2.2" fill="{p['zhu']}" opacity=".75"/>
  <text x="{x + seal + 14 + zw + gap:.1f}" y="52" font-family="Cinzel" font-size="{en_size}" letter-spacing="4.5" fill="{en_col}">{en}</text>
</g>
<path class="stroke" d="{brush(W/2 - 185, 74, 370, 4.5, 8)}" fill="url(#g)" filter="url(#dry)"/>"""
    return svg_doc(W, H, defs, style, body, f"{zh} · {en.title()}")


# ───────────────────────────── OpenGL tile ────────────────────────────
def opengl_tile(mode: str) -> str:
    """skillicons.dev has no OpenGL icon — draw a matching 3D graphics emblem tile."""
    p = PALETTE[mode]
    dark = mode == "dark"
    bg = "#242938" if dark else "#F4F2ED"
    fg = "#8FD0D2" if dark else "#2B595B"
    wire = "#5F9EA0" if dark else "#4E8E90"
    style = font_face("Cinzel", "OPENGL")
    # isometric wireframe cube + axes vertices honoring Computer Graphics
    body = f"""
<rect width="256" height="256" rx="60" fill="{bg}"/>
<g transform="translate(128 92)" fill="none" stroke-linecap="round" stroke-linejoin="round">
  <polygon points="0,-54 47,-27 47,27 0,54 -47,27 -47,-27" stroke="{wire}" stroke-width="7" fill="{fg}" fill-opacity="{.12 if dark else .09}"/>
  <polyline points="-47,-27 0,0 47,-27" stroke="{fg}" stroke-width="6.5"/>
  <line x1="0" y1="0" x2="0" y2="54" stroke="{fg}" stroke-width="6.5"/>
  <polyline points="-47,27 0,0 47,27" stroke="{wire}" stroke-width="3.5" stroke-dasharray="6 6" opacity=".55"/>
  <line x1="0" y1="-54" x2="0" y2="0" stroke="{wire}" stroke-width="3.5" stroke-dasharray="6 6" opacity=".55"/>
  <circle cx="0" cy="0" r="7.5" fill="{p['zhu']}"/>
</g>
<text x="128" y="206" text-anchor="middle" font-family="Cinzel" font-size="44" letter-spacing="3" fill="{fg}">OPENGL</text>"""
    # viewBox padded by 22 units each side so spacing matches skillicons' 8.25px gap
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="56" height="48" viewBox="-22 0 300 256" role="img" '
        f'aria-label="OpenGL"><title>OpenGL</title><style>{style}</style>{body}</svg>\n'
    )


# ───────────────────────────── link plaques ───────────────────────────
def link_plaque(kind: str, zh: str, en: str, icon_path: str) -> str:
    """Inkstone lacquer plaque button — crisp on both white and #0D1117 GitHub themes."""
    W, H = 186, 52
    bg, bg2 = "#161E24", "#1E2A31"
    border, hi, fg, mute, zhu = "#5F9EA0", "#8FD0D2", "#EFF3F6", "#9AA8B2", "#D64C3F"
    style = "\n".join([
        font_face("MSZ", zh),
        font_face("Cinzel", en),
    ])
    defs = f"""
<linearGradient id="lacq" x1="0" y1="0" x2="1" y2="1">
  <stop offset="0" stop-color="{bg2}"/>
  <stop offset="1" stop-color="{bg}"/>
</linearGradient>"""
    if zh:
        label = (
            f'<text x="64" y="33" font-family="MSZ" font-size="22" letter-spacing="2" fill="{fg}">{zh}</text>'
            f'<circle cx="116" cy="26" r="2" fill="{zhu}"/>'
            f'<text x="126" y="31" font-family="Cinzel" font-size="13" letter-spacing="2" fill="{hi}">{en}</text>'
        )
    else:
        fs = 12.5 if len(en) > 8 else 15.5
        ls = 1.6 if len(en) > 8 else 3.0
        label = (
            f'<text x="119" y="31" text-anchor="middle" font-family="Cinzel" font-size="{fs}" letter-spacing="{ls}" fill="{fg}">{en}</text>'
        )
    body = f"""
<rect x="1" y="1" width="{W-2}" height="{H-2}" rx="8" fill="url(#lacq)" stroke="{border}" stroke-width="1.3" stroke-opacity=".8"/>
<rect x="4.5" y="4.5" width="{W-9}" height="{H-9}" rx="5.5" fill="none" stroke="{hi}" stroke-width="0.6" stroke-opacity=".28"/>
<rect x="{W-11}" y="8" width="4" height="4" rx="1" fill="{zhu}" opacity=".9"/>
<g transform="translate(22 14)" fill="{hi}">{icon_path}</g>
<line x1="54" y1="14" x2="54" y2="38" stroke="{border}" stroke-width="0.9" stroke-opacity=".45"/>
{label}"""
    return svg_doc(W, H, defs, style, body, f"{zh} {en}".strip())


ICONS = {
    # open book / ink brush blog icon (24x24)
    "blog": '<path d="M4 5.5A2.5 2.5 0 0 1 6.5 3H11v17H6.5A2.5 2.5 0 0 0 4 22V5.5zm16 0A2.5 2.5 0 0 0 17.5 3H13v17h4.5a2.5 2.5 0 0 1 2.5 2V5.5z" fill="none" stroke="#8FD0D2" stroke-width="1.8" stroke-linejoin="round"/><circle cx="16.5" cy="8.5" r="1.3" fill="#D64C3F"/>',
    # GitHub Octocat (24x24)
    "github": '<path d="M12 .5A11.5 11.5 0 0 0 .5 12c0 5.08 3.29 9.39 7.86 10.91.58.11.79-.25.79-.55v-2.13c-3.2.7-3.87-1.36-3.87-1.36-.52-1.33-1.28-1.69-1.28-1.69-1.05-.72.08-.7.08-.7 1.16.08 1.77 1.19 1.77 1.19 1.03 1.77 2.7 1.26 3.36.96.1-.75.4-1.26.73-1.55-2.55-.29-5.24-1.28-5.24-5.68 0-1.26.45-2.28 1.19-3.09-.12-.29-.52-1.46.11-3.04 0 0 .97-.31 3.16 1.18a10.9 10.9 0 0 1 5.76 0c2.19-1.49 3.16-1.18 3.16-1.18.63 1.58.23 2.75.11 3.04.74.81 1.19 1.83 1.19 3.09 0 4.41-2.69 5.39-5.26 5.67.42.36.79 1.07.79 2.16v3.2c0 .31.21.67.8.55A11.5 11.5 0 0 0 23.5 12 11.5 11.5 0 0 0 12 .5z"/>',
    # X logo (24x24)
    "x": '<path d="M18.244 2.25h3.308l-7.227 8.26 8.502 11.24H16.17l-5.214-6.817L4.99 21.75H1.68l7.73-8.835L1.254 2.25H8.08l4.713 6.231zm-1.161 17.52h1.833L7.084 4.126H5.117z"/>',
}


# ───────────────────────────── divider ────────────────────────────────
def divider(mode: str) -> str:
    p = PALETTE[mode]
    dark = mode == "dark"
    W, H = 760, 52
    style = "\n".join([
        "@keyframes draw{from{clip-path:inset(0 100% 0 0)}to{clip-path:inset(0 0 0 0)}}",
        ".stroke{animation:draw 1.8s cubic-bezier(.4,.1,.2,1) both}",
        "@keyframes pop{from{opacity:0;transform:scale(.6)}to{opacity:1;transform:scale(1)}}",
        ".dot{transform-box:fill-box;transform-origin:center;animation:pop .6s 1.5s both}",
        REDUCED,
    ])
    c = p["qing_hi"] if dark else p["qing"]
    defs = INK_FILTERS + f"""
<linearGradient id="g" x1="0" y1="0" x2="1" y2="0">
  <stop offset="0" stop-color="{c}" stop-opacity="0"/>
  <stop offset=".15" stop-color="{c}" stop-opacity=".95"/>
  <stop offset=".5" stop-color="{p['deep'] if not dark else c}" stop-opacity=".95"/>
  <stop offset=".85" stop-color="{c}" stop-opacity=".75"/>
  <stop offset="1" stop-color="{c}" stop-opacity="0"/>
</linearGradient>"""
    # subtle central ink mountain wave crest + brush stroke + cinnabar ink-drop
    body = f"""
<path class="stroke" d="{brush(16, 28, W - 32, 9.5, 21, n=96)}" fill="url(#g)" filter="url(#dry)"/>
<path class="dot" d="M{W/2-34},26 Q{W/2-12},8 {W/2},22 Q{W/2+14},12 {W/2+34},26" fill="none" stroke="{c}" stroke-width="1.6" stroke-linecap="round" opacity=".75"/>
<circle class="dot" cx="{W/2}" cy="13" r="3.4" fill="{p['zhu']}" filter="url(#rough)"/>"""
    return svg_doc(W, H, defs, style, body, "")


# ───────────────────────────── footer ─────────────────────────────────
def footer(mode: str) -> str:
    p = PALETTE[mode]
    dark = mode == "dark"
    W, H = 640, 68
    style = "\n".join([
        font_face("MSZ", FOOTER_TEXT + "夕"),
        font_face("Cinzel", "·"),
    ])
    defs = INK_FILTERS + f"""
<linearGradient id="fl" x1="0" y1="0" x2="1" y2="0">
  <stop offset="0" stop-color="{p['qing']}" stop-opacity="0"/>
  <stop offset="1" stop-color="{p['qing']}" stop-opacity=".6"/>
</linearGradient>
<linearGradient id="fr" x1="0" y1="0" x2="1" y2="0">
  <stop offset="0" stop-color="{p['qing']}" stop-opacity=".6"/>
  <stop offset="1" stop-color="{p['qing']}" stop-opacity="0"/>
</linearGradient>"""
    body = f"""
<line x1="66" y1="34" x2="152" y2="34" stroke="url(#fl)" stroke-width="1.2"/>
<text x="{W/2 - 16}" y="42" text-anchor="middle" font-family="MSZ, Cinzel" font-size="24" letter-spacing="4" fill="{p['sub_ink'] if not dark else p['mute']}">{FOOTER_TEXT}</text>
{seal_group(W/2 + 166, 34, 24, "夕", p['zhu'], p['paper'] if not dark else '#0D1117', rot=-6, cls='s')}
<line x1="{W/2 + 190}" y1="34" x2="{W - 50}" y2="34" stroke="url(#fr)" stroke-width="1.2"/>"""
    return svg_doc(W, H, defs, style, body, FOOTER_TEXT)


# ───────────────────────────── main ───────────────────────────────────
def main() -> None:
    ASSETS.mkdir(exist_ok=True)
    out: dict[str, str] = {}
    for mode in ("light", "dark"):
        out[f"banner-{mode}.svg"] = banner(mode)
        out[f"quote-{mode}.svg"] = quote_svg(mode)
        out[f"about-{mode}.svg"] = about(mode)
        out[f"opengl-{mode}.svg"] = opengl_tile(mode)
        out[f"divider-{mode}.svg"] = divider(mode)
        out[f"footer-{mode}.svg"] = footer(mode)
        for key, (zh, en, seal_char) in TITLES.items():
            out[f"title-{key}-{mode}.svg"] = title_svg(zh, en, seal_char, mode)

    out["btn-blog.svg"] = link_plaque("blog", "博客", "BLOG", ICONS["blog"])
    out["btn-github.svg"] = link_plaque("github", "", "GITHUB", ICONS["github"])
    out["btn-x.svg"] = link_plaque("x", "", "X / TWITTER", ICONS["x"])

    for name, svg in sorted(out.items()):
        (ASSETS / name).write_text(svg, encoding="utf-8")
        print(f"{name:28s} {len(svg.encode()) / 1024:6.1f} KB")


if __name__ == "__main__":
    main()
