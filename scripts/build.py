"""Generates the animated SVGs used by the profile README.

All text is converted to vector paths (fontTools) so the SVGs look identical
everywhere, since GitHub renders SVGs as <img> and cannot load web fonts.
Run: python3 scripts/build.py
"""
from pathlib import Path
from fontTools.ttLib import TTFont
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen

FONTS = Path("/home/buzo/Desktop/client sample/Podcast_Portfolio_Edit/fonts")
OUT = Path(__file__).resolve().parent.parent / "assets"
OUT.mkdir(exist_ok=True)


class Font:
    def __init__(self, path):
        self.f = TTFont(path)
        self.gs = self.f.getGlyphSet()
        self.cmap = self.f.getBestCmap()
        self.upm = self.f["head"].unitsPerEm

    def glyphs(self, text, size, x=0, y=0, tracking=0.0):
        """Return list of (char, path_d, x_start, advance) laid out from x,y (baseline)."""
        s = size / self.upm
        out, cx = [], x
        for ch in text:
            name = self.cmap.get(ord(ch))
            if name is None:
                cx += size * 0.3
                continue
            g = self.gs[name]
            pen = SVGPathPen(self.gs, ntos=lambda v: ('%.1f' % v).rstrip('0').rstrip('.'))
            g.draw(TransformPen(pen, (s, 0, 0, -s, cx, y)))
            adv = g.width * s
            out.append((ch, pen.getCommands(), cx, adv))
            cx += adv + tracking * size
        return out

    def width(self, text, size, tracking=0.0):
        g = self.glyphs(text, size, tracking=tracking)
        if not g:
            return 0
        return g[-1][2] + g[-1][3] - g[0][2]

    def text(self, text, size, x, y, tracking=0.0, anchor="start", **attrs):
        w = self.width(text, size, tracking)
        if anchor == "middle":
            x -= w / 2
        elif anchor == "end":
            x -= w
        d = "".join(p for _, p, _, _ in self.glyphs(text, size, x, y, tracking))
        a = " ".join(f'{k.replace("_", "-")}="{v}"' for k, v in attrs.items())
        return f'<path d="{d}" {a}/>'

    def letters(self, text, size, x, y, tracking=0.0, anchor="start", cls="l"):
        w = self.width(text, size, tracking)
        if anchor == "middle":
            x -= w / 2
        parts = []
        for i, (ch, d, gx, adv) in enumerate(self.glyphs(text, size, x, y, tracking)):
            if not d:
                continue
            parts.append(f'<path class="{cls}" style="--i:{i}" d="{d}"/>')
        return "\n".join(parts)


ANTON = Font(FONTS / "Anton-Regular.ttf")
SERIF = Font(FONTS / "InstrumentSerif-Italic.ttf")
MONO = Font(FONTS / "JetBrainsMono.ttf")

GRAIN = """
<filter id="grain" x="0" y="0" width="100%" height="100%">
  <feTurbulence type="fractalNoise" baseFrequency="0.9" numOctaves="2" stitchTiles="stitch"/>
  <feColorMatrix values="0 0 0 0 1  0 0 0 0 1  0 0 0 0 1  0 0 0 0.9 0"/>
</filter>"""

GRAIN_CSS = """
.grain{animation:grain 0.5s steps(1) infinite;opacity:.07;mix-blend-mode:screen}
@keyframes grain{0%{transform:translate(0,0)}20%{transform:translate(-30px,20px)}40%{transform:translate(25px,-35px)}
60%{transform:translate(-15px,-10px)}80%{transform:translate(35px,30px)}100%{transform:translate(0,0)}}
"""


def grain_rect(w, h):
    return f'<rect class="grain" x="-60" y="-60" width="{w+120}" height="{h+120}" filter="url(#grain)"/>'


def svg(w, h, body, css, defs=""):
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}">
<defs>{GRAIN}{defs}</defs>
<style>{GRAIN_CSS}{css}</style>
<g>
{body}
</g>
</svg>"""


def digit_strip(x, y, size, count, dur, cls, fill):
    """Vertical strip of digits 0..count-1 that steps through, clipped to one cell."""
    cell = size * 1.3
    paths = []
    for n in range(count):
        label = f"{n:02d}" if count > 10 else str(n)
        paths.append(MONO.text(label, size, 0, cell * n + size, fill=fill))
    wcell = MONO.width("00" if count > 10 else "0", size) + 2
    cid = f"clip_{cls}"
    return (
        f'<clipPath id="{cid}"><rect x="{x}" y="{y}" width="{wcell}" height="{cell}"/></clipPath>'
        f'<g clip-path="url(#{cid})"><g transform="translate({x},{y + (cell - size) / 2 - size * 0.12})">'
        f'<g class="{cls}">{"".join(paths)}</g></g></g>',
        f".{cls}{{animation:{cls} {dur}s steps({count}) infinite}}"
        f"@keyframes {cls}{{from{{transform:translateY(0)}}to{{transform:translateY(-{cell * count}px)}}}}",
        wcell,
    )


# ---------------------------------------------------------------- HERO
def hero():
    W, H = 1280, 560
    ivory = "#f2ede3"
    dim = "#8a857c"
    css = f"""
.bars{{animation:bars 1.6s cubic-bezier(.7,0,.2,1) both}}
.barT{{transform-origin:top}} .barB{{transform-origin:bottom}}
@keyframes bars{{from{{transform:scaleY(5)}}to{{transform:scaleY(1)}}}}
.pres{{opacity:0;animation:pres 2.6s ease .4s both}}
@keyframes pres{{0%{{opacity:0;letter-spacing:0}}35%,70%{{opacity:1}}100%{{opacity:0}}}}
.l{{opacity:0;fill:url(#gold);animation:rise 1.4s cubic-bezier(.16,1,.3,1) both;animation-delay:calc(2.6s + var(--i)*0.08s)}}
@keyframes rise{{from{{opacity:0;transform:translateY(40px);filter:blur(14px)}}to{{opacity:1;transform:none;filter:blur(0)}}}}
.shine{{animation:shine 7s ease-in-out 4.4s infinite}}
@keyframes shine{{0%{{transform:translateX(-900px)}}35%,100%{{transform:translateX(1400px)}}}}
.flare{{opacity:0;animation:flare 1.8s ease-out 2.9s both}}
@keyframes flare{{0%{{opacity:0;transform:scaleX(.1)}}30%{{opacity:1}}100%{{opacity:0;transform:scaleX(1.4)}}}}
.fade1{{opacity:0;animation:fade 1.4s ease 4.0s both}}
.fade2{{opacity:0;animation:fade 1.4s ease 4.8s both}}
.fade3{{opacity:0;animation:fade 1.2s ease 5.4s both}}
@keyframes fade{{from{{opacity:0;transform:translateY(10px)}}to{{opacity:1;transform:none}}}}
.rec{{animation:blink 1.2s steps(1) infinite}}
@keyframes blink{{50%{{opacity:0}}}}
.flick{{animation:flick 4s steps(1) infinite}}
@keyframes flick{{0%,100%{{opacity:1}}31%{{opacity:.94}}33%{{opacity:1}}71%{{opacity:.96}}}}
.dust{{animation:dust 9s linear infinite}}
@keyframes dust{{from{{transform:translateY(0)}}to{{transform:translateY(-180px)}}}}
.line{{stroke-dasharray:420;stroke-dashoffset:420;animation:draw 1.6s ease 5.2s forwards}}
@keyframes draw{{to{{stroke-dashoffset:0}}}}
"""
    defs = f"""
<radialGradient id="vig" cx="50%" cy="48%" r="75%"><stop offset="0" stop-color="#1a1712"/><stop offset=".55" stop-color="#0b0a09"/><stop offset="1" stop-color="#000"/></radialGradient>
<linearGradient id="gold" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#fff7e6"/><stop offset=".55" stop-color="{ivory}"/><stop offset="1" stop-color="#c9a76b"/></linearGradient>
<linearGradient id="shineG" x1="0" x2="1"><stop offset="0" stop-color="#fff" stop-opacity="0"/><stop offset=".5" stop-color="#fff" stop-opacity=".55"/><stop offset="1" stop-color="#fff" stop-opacity="0"/></linearGradient>
<linearGradient id="flareG" x1="0" x2="1"><stop offset="0" stop-color="#6fb7ff" stop-opacity="0"/><stop offset=".5" stop-color="#d9ecff"/><stop offset="1" stop-color="#6fb7ff" stop-opacity="0"/></linearGradient>
<filter id="blur8"><feGaussianBlur stdDeviation="3"/></filter>
<filter id="blur30"><feGaussianBlur stdDeviation="30"/></filter>
"""
    title_size = 190
    title_y = 318
    title = ANTON.letters("JAIVANSH", title_size, W / 2, title_y, tracking=0.04, anchor="middle")
    tw = ANTON.width("JAIVANSH", title_size, 0.04)
    clip = f'<clipPath id="tclip">{ANTON.text("JAIVANSH", title_size, W/2, title_y, 0.04, anchor="middle")}</clipPath>'

    dust = "".join(
        f'<circle cx="{(i * 137) % W}" cy="{(i * 89) % 700}" r="{0.6 + (i % 3) * 0.5}" fill="#fff" opacity="{0.08 + (i % 4) * 0.05}"/>'
        for i in range(70)
    )

    # timecode: 00:00:0S:FF
    tc_x, tc_y, tc_s = W - 250, 82, 15
    pre = MONO.text("00:00:", tc_s, tc_x, tc_y + tc_s, fill=dim)
    pre_w = MONO.width("00:00:", tc_s)
    sec, sec_css, sw = digit_strip(tc_x + pre_w + MONO.width("0", tc_s), tc_y, tc_s, 10, 10, "secs", dim)
    zero = MONO.text("0", tc_s, tc_x + pre_w, tc_y + tc_s, fill=dim)
    colon_x = tc_x + pre_w + MONO.width("00", tc_s)
    colon = MONO.text(":", tc_s, colon_x, tc_y + tc_s, fill=dim)
    fr, fr_css, _ = digit_strip(colon_x + MONO.width(":", tc_s), tc_y, tc_s, 24, 1, "frames", dim)
    css += sec_css + fr_css

    body = f"""
<rect width="{W}" height="{H}" fill="url(#vig)"/>
<g class="dust">{dust}</g>
<ellipse cx="{W/2}" cy="{title_y-70}" rx="420" ry="90" fill="#c9a76b" opacity=".10" filter="url(#blur30)"/>
{clip}
<g class="flick">
  <g class="pres">{MONO.text("A  Z E N S Y N C  P R O D U C T I O N", 14, W/2, 290, anchor="middle", fill=dim)}</g>
  {title}
  <g clip-path="url(#tclip)"><rect class="shine" x="0" y="100" width="260" height="260" fill="url(#shineG)" transform="skewX(-20)"/></g>
  <g class="flare" style="transform-origin:{W/2}px {title_y-70}px">
    <rect x="{W/2-560}" y="{title_y-72}" width="1120" height="3" fill="url(#flareG)" filter="url(#blur8)"/>
    <rect x="{W/2-560}" y="{title_y-71}" width="1120" height="1.2" fill="url(#flareG)"/>
  </g>
  <g class="fade1">{SERIF.text("builds the web, breaks it on purpose, and teaches machines to talk.", 31, W/2, title_y+62, anchor="middle", fill=ivory)}</g>
  <path class="line" d="M{W/2-210} {title_y+92} H{W/2+210}" stroke="#c9a76b" stroke-opacity=".5" stroke-width="1"/>
  <g class="fade2">{MONO.text("FULL-STACK   /   SECURITY   /   AI", 15, W/2, title_y+128, tracking=0.12, anchor="middle", fill="#c9a76b")}</g>
</g>
<rect class="bars barT" width="{W}" height="56" fill="#000"/>
<rect class="bars barB" y="{H-56}" width="{W}" height="56" fill="#000"/>
<g class="fade3">
  <circle class="rec" cx="64" cy="{tc_y+9}" r="6" fill="#e5342b"/>
  {MONO.text("REC", 15, 78, tc_y + tc_s, fill="#e5342b")}
  {MONO.text("SCENE 01  TAKE 07", 13, 130, tc_y + tc_s - 1, fill=dim)}
  {pre}{zero}{sec}{colon}{fr}
  {MONO.text("BCA, SHOOLINI UNIVERSITY", 12, 64, H-84, tracking=0.1, fill=dim)}
  {MONO.text("OPEN TO REMOTE INTERNSHIPS", 12, W-64, H-84, tracking=0.1, anchor="end", fill=ivory)}
  <path d="M40 72 v-18 h18 M{W-40} 72 v-18 h-18 M40 {H-72} v18 h18 M{W-40} {H-72} v18 h-18" fill="none" stroke="{dim}" stroke-width="1.2" transform="translate(0,{0})"/>
</g>
{grain_rect(W, H)}
"""
    (OUT / "hero.svg").write_text(svg(W, H, body, css, defs))


# ---------------------------------------------------------------- POSTERS
def poster(name, *, title, tagline, credits, bg, fg, accent, art, art_css, title_size=150, sub2=None):
    W, H = 600, 860
    css = f"""
.sweep{{animation:sweep 6s ease-in-out infinite}}
@keyframes sweep{{0%{{transform:translateX(-500px) skewX(-18deg)}}45%,100%{{transform:translateX(900px) skewX(-18deg)}}}}
{art_css}
"""
    defs = f"""
<linearGradient id="fadeB" x1="0" y1="0" x2="0" y2="1"><stop offset=".35" stop-color="{bg}" stop-opacity="0"/><stop offset=".72" stop-color="{bg}"/></linearGradient>
<linearGradient id="sw" x1="0" x2="1"><stop offset="0" stop-color="#fff" stop-opacity="0"/><stop offset=".5" stop-color="#fff" stop-opacity=".09"/><stop offset="1" stop-color="#fff" stop-opacity="0"/></linearGradient>
<filter id="glow"><feGaussianBlur stdDeviation="6" result="b"/><feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge></filter>
<filter id="soft"><feGaussianBlur stdDeviation="40"/></filter>
"""
    cy = 640
    title_size = min(title_size, 520 / ANTON.width(title, 1, 0.02))
    lines = [MONO.text(c, 11, W / 2, cy + 112 + i * 17, tracking=0.12, anchor="middle", fill=fg, opacity=".62") for i, c in enumerate(credits)]
    body = f"""
<rect width="{W}" height="{H}" fill="{bg}"/>
{art}
<rect width="{W}" height="{H}" fill="url(#fadeB)"/>
{MONO.text("J A I V A N S H   P R E S E N T S", 11, W/2, 46, anchor="middle", fill=fg, opacity=".7")}
{ANTON.text(title, title_size, W/2, cy, tracking=0.02, anchor="middle", fill=fg)}
{SERIF.text(tagline, 27, W/2, cy+50, anchor="middle", fill=accent)}
{SERIF.text(sub2, 27, W/2, cy+82, anchor="middle", fill=accent) if sub2 else ""}
{"".join(lines)}
<rect class="sweep" x="0" y="0" width="160" height="{H}" fill="url(#sw)"/>
<rect x="14" y="14" width="{W-28}" height="{H-28}" fill="none" stroke="{fg}" stroke-opacity=".18"/>
{grain_rect(W, H)}
"""
    (OUT / f"poster-{name}.svg").write_text(svg(W, H, body, css, defs))


def posters():
    # VEXOR: a watching red eye
    rings = "".join(
        f'<circle cx="300" cy="300" r="{r}" fill="none" stroke="#ff2b2b" stroke-opacity="{o}" stroke-width="{sw}" class="ring" style="--d:{i*0.35}s"/>'
        for i, (r, o, sw) in enumerate([(210, .12, 1), (170, .2, 1), (130, .35, 1.5), (92, .6, 2)])
    )
    ticks = "".join(
        f'<rect x="299" y="58" width="2" height="{14 if i % 5 else 26}" fill="#ff2b2b" opacity=".5" transform="rotate({i*6} 300 300)"/>' for i in range(60)
    )
    vexor_art = f"""
<circle cx="300" cy="300" r="260" fill="#ff1a1a" opacity=".16" filter="url(#soft)"/>
<g class="spin">{ticks}</g>
{rings}
<g class="eye" filter="url(#glow)">
  <circle cx="300" cy="300" r="46" fill="#ff2b2b"/>
  <circle cx="300" cy="300" r="18" fill="#ffd9d9"/>
</g>
{MONO.text("> I am not your assistant.", 13, 300, 568, anchor="middle", fill="#ff6b6b", opacity=".8")}
"""
    vexor_css = """
.spin{transform-origin:300px 300px;animation:spin 40s linear infinite}
@keyframes spin{to{transform:rotate(360deg)}}
.eye{transform-origin:300px 300px;animation:eye 3.2s ease-in-out infinite}
@keyframes eye{0%,100%{transform:scale(1);opacity:1}50%{transform:scale(.86);opacity:.8}92%{transform:scaleY(1)}95%{transform:scaleY(.08)}98%{transform:scaleY(1)}}
.ring{transform-origin:300px 300px;animation:ring 3.2s ease-in-out infinite;animation-delay:var(--d)}
@keyframes ring{50%{transform:scale(1.05)}}
"""
    poster("vexor", title="VEXOR", tagline="A 62M-parameter language model.", sub2="Built from scratch. Bad attitude included.",
           credits=["LLAMA-STYLE DECODER  /  OWN 16K BPE TOKENIZER", "PILOT RUN: VAL LOSS 6.36 > 4.04, PPL 577 > 57", "PYTORCH  /  1.7 GB VRAM"],
           bg="#0a0505", fg="#f4e9e6", accent="#ff5a4f", art=vexor_art, art_css=vexor_css)

    # CODEFORGE: stacked locked containers + typing terminal
    boxes = ""
    for i, (x, y) in enumerate([(150, 330), (300, 330), (225, 220), (75, 440), (225, 440), (375, 440)]):
        boxes += f"""<g class="box" style="--d:{i*0.25}s">
<rect x="{x}" y="{y}" width="140" height="100" fill="#160d04" stroke="#ff9a1f" stroke-opacity=".75" stroke-width="1.5"/>
<path d="M{x+20} {y+20} v60 M{x+45} {y+20} v60 M{x+70} {y+20} v60 M{x+95} {y+20} v60 M{x+120} {y+20} v60" stroke="#ff9a1f" stroke-opacity=".22"/>
</g>"""
    langs = ["python", "c++", "java", "go", "rust", "node", "c", "php"]
    term = "".join(
        MONO.text(f"$ run --sandbox {l}", 12, 92, 112 + i * 18, fill="#ffb455", opacity=f"{0.35 + i*0.08:.2f}", **{"class": "tl", "style": f"--d:{i*0.4}s"})
        for i, l in enumerate(langs[:5])
    )
    cf_art = f"""
<circle cx="300" cy="380" r="240" fill="#ff8a00" opacity=".13" filter="url(#soft)"/>
<rect x="70" y="80" width="460" height="110" fill="#0e0803" stroke="#ff9a1f" stroke-opacity=".35"/>
{term}
<rect class="cursor" x="300" y="164" width="9" height="15" fill="#ffb455"/>
{boxes}
"""
    cf_css = """
.box{animation:box 3s ease-in-out infinite;animation-delay:var(--d)}
@keyframes box{0%,100%{transform:translateY(0)}50%{transform:translateY(-6px)}}
.tl{opacity:0;animation:tl 5s steps(1) infinite;animation-delay:var(--d)}
@keyframes tl{0%{opacity:0}10%,85%{opacity:1}100%{opacity:0}}
.cursor{animation:blink 1s steps(1) infinite}
@keyframes blink{50%{opacity:0}}
"""
    poster("codeforge", title="CODEFORGE", title_size=118, tagline="Eight languages. One locked box.", sub2="Your code runs. Nothing escapes.",
           credits=["DOCKER SANDBOX  /  NO NETWORK  /  NON-ROOT  /  HARD TIMEOUTS", "NEXT.JS  /  EXPRESS  /  POSTGRESQL"],
           bg="#0b0703", fg="#fbefe0", accent="#ffa23a", art=cf_art, art_css=cf_css)

    # WIRESHADOW: radar sweep with blips
    grid = "".join(f'<circle cx="300" cy="320" r="{r}" fill="none" stroke="#33ffa8" stroke-opacity=".22"/>' for r in (70, 140, 210, 270))
    blips = "".join(
        f'<g class="blip" style="--d:{d}s"><circle cx="{x}" cy="{y}" r="5" fill="#33ffa8"/><circle cx="{x}" cy="{y}" r="5" fill="none" stroke="#33ffa8" class="ping"/>'
        f'{MONO.text(lbl, 10, x+12, y+4, fill="#33ffa8", opacity=".8")}</g>'
        for x, y, d, lbl in [(380, 230, 0.6, ":22 ssh"), (190, 400, 1.9, ":80 http"), (420, 420, 2.8, ":3306 CVE!"), (230, 200, 3.6, ":443")]
    )
    ws_art = f"""
<circle cx="300" cy="320" r="260" fill="#00ff95" opacity=".08" filter="url(#soft)"/>
{grid}
<path d="M30 320 H570 M300 50 V590" stroke="#33ffa8" stroke-opacity=".18"/>
<g class="radar"><path d="M300 320 L300 50 A270 270 0 0 1 491 129 Z" fill="url(#cone)"/></g>
{blips}
"""
    ws_css = """
.radar{transform-origin:300px 320px;animation:spin 4s linear infinite}
@keyframes spin{to{transform:rotate(360deg)}}
.blip{opacity:0;animation:blip 4s ease-out infinite;animation-delay:var(--d)}
@keyframes blip{0%{opacity:0}5%{opacity:1}70%{opacity:.5}100%{opacity:0}}
.ping{transform-box:fill-box;transform-origin:center;animation:ping 4s ease-out infinite;animation-delay:inherit}
@keyframes ping{0%{transform:scale(1);opacity:1}30%{transform:scale(4);opacity:0}100%{opacity:0}}
"""
    ws_defs_extra = '<linearGradient id="cone" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#33ffa8" stop-opacity=".0"/><stop offset="1" stop-color="#33ffa8" stop-opacity=".35"/></linearGradient>'
    poster("wireshadow", title="WIRESHADOW", title_size=112, tagline="It maps your network", sub2="before someone else does.",
           credits=["HOST DISCOVERY  /  PORT SCAN  /  CVE MATCHING", "AI RISK GRADES  /  PDF REPORTS", "PYTHON  /  NMAP  /  SQLITE"],
           bg="#020a07", fg="#e6fff4", accent="#3dffb0", art=ws_art.replace("{grid}", grid), art_css=ws_css)
    # inject extra gradient
    p = OUT / "poster-wireshadow.svg"
    p.write_text(p.read_text().replace("</defs>", ws_defs_extra + "</defs>", 1))

    # REMEMBR: constellation of memories (light poster for contrast)
    pts = [(120, 160), (250, 110), (400, 150), (480, 260), (330, 250), (190, 290), (90, 400), (260, 420), (420, 390), (510, 480), (330, 520), (160, 520)]
    edges = [(0, 1), (1, 2), (2, 3), (1, 4), (4, 5), (0, 5), (5, 6), (5, 7), (4, 8), (3, 8), (8, 9), (7, 10), (10, 9), (6, 11), (11, 7), (7, 8)]
    lines = "".join(
        f'<path class="edge" style="--d:{i*0.18:.2f}s" d="M{pts[a][0]} {pts[a][1]} L{pts[b][0]} {pts[b][1]}" stroke="#1d1a16" stroke-opacity=".45" stroke-width="1.2"/>'
        for i, (a, b) in enumerate(edges)
    )
    nodes = "".join(
        f'<circle class="node" style="--d:{i*0.22:.2f}s" cx="{x}" cy="{y}" r="{7 if i % 3 == 0 else 4.5}" fill="{"#d2452b" if i in (4, 8) else "#1d1a16"}"/>'
        for i, (x, y) in enumerate(pts)
    )
    words = "".join(
        SERIF.text(w, 17, x + (-12 if x > 400 else 12), y - 10, anchor="end" if x > 400 else "start", fill="#1d1a16", opacity=".55") for w, (x, y) in zip(["you said", "last tuesday", "prefers dark mode", "the bug in auth"], [pts[0], pts[2], pts[6], pts[9]])
    )
    rm_art = f"""
{lines}{nodes}{words}
"""
    rm_css = """
.edge{stroke-dasharray:300;stroke-dashoffset:300;animation:edge 6s ease-in-out infinite;animation-delay:var(--d)}
@keyframes edge{0%{stroke-dashoffset:300}35%,80%{stroke-dashoffset:0}100%{stroke-dashoffset:-300}}
.node{transform-box:fill-box;transform-origin:center;animation:node 3s ease-in-out infinite;animation-delay:var(--d)}
@keyframes node{50%{transform:scale(1.5)}}
.grain{mix-blend-mode:multiply;opacity:.05}
"""
    poster("remembr", title="REMEMBR", tagline="Your LLM forgets.", sub2="This doesn't.",
           credits=["MEMORY LAYER FOR LLM APPS  /  SEMANTIC SEARCH", "NEXT.JS  /  TYPESCRIPT  /  CHROMADB  /  FIREBASE"],
           bg="#efe8dc", fg="#1d1a16", accent="#c2401f", art=rm_art, art_css=rm_css)


# ---------------------------------------------------------------- FILM STRIP DIVIDER
def filmstrip():
    W, H = 1280, 44
    holes = "".join(f'<rect x="{i*28+8}" y="7" width="14" height="9" rx="2" fill="#000"/><rect x="{i*28+8}" y="{H-16}" width="14" height="9" rx="2" fill="#000"/>' for i in range(60))
    frames = "".join(f'<rect x="{i*112+4}" y="19" width="104" height="6" fill="#c9a76b" opacity="{0.25 + (i%3)*0.1}"/>' for i in range(14))
    css = ".roll{animation:roll 2.4s linear infinite}@keyframes roll{to{transform:translateX(-112px)}}"
    body = f'<rect width="{W}" height="{H}" fill="#14110d"/><g class="roll">{holes}{frames}</g>'
    (OUT / "filmstrip.svg").write_text(svg(W, H, body, css))


# ---------------------------------------------------------------- END CREDITS
def credits():
    W, H = 1280, 420
    ivory, dim, gold = "#f2ede3", "#8a857c", "#c9a76b"
    rows = [
        ("DIRECTED BY", "Jaivansh"),
        ("WRITTEN IN", "TypeScript, JavaScript, Python, C++"),
        ("FRONTEND", "React, Next.js, Tailwind CSS"),
        ("BACKEND", "Node.js, Express, PostgreSQL, Firebase"),
        ("ARTIFICIAL INTELLIGENCE", "PyTorch, LLM APIs, embeddings, RAG, ChromaDB"),
        ("SECURITY", "Burp Suite, Metasploit, OWASP ZAP, Nmap, Scapy"),
        ("INFRASTRUCTURE", "Docker, Linux, Git, Vercel"),
        ("MOTION GRAPHICS", "Remotion"),
        ("OPEN SOURCE APPEARANCES", "OWASP Nest, Rocket.Chat EmbeddedChat"),
        ("PRODUCTION COMPANY", "ZenSync"),
        ("FILMED ON LOCATION", "Sirsa, Haryana, India"),
    ]
    y, parts = 0, []
    for role, name in rows:
        parts.append(MONO.text(role, 13, W / 2 - 24, y + 22, tracking=0.14, anchor="end", fill=dim))
        parts.append(SERIF.text(name, 28, W / 2 + 24, y + 25, anchor="start", fill=ivory))
        y += 58
    y += 60
    parts.append(ANTON.text("THE END?", 64, W / 2, y + 60, tracking=0.08, anchor="middle", fill=ivory))
    parts.append(MONO.text("SEQUEL IN PRODUCTION.  CASTING: REMOTE INTERNSHIPS.", 13, W / 2, y + 100, tracking=0.12, anchor="middle", fill=gold))
    total = y + 120
    travel = total + H
    css = f".roll{{animation:roll 22s linear infinite}}@keyframes roll{{from{{transform:translateY(70px)}}to{{transform:translateY(-{total}px)}}}}"
    defs = """<linearGradient id="mk" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#000" stop-opacity="1"/><stop offset=".22" stop-color="#000" stop-opacity="0"/>
<stop offset=".78" stop-color="#000" stop-opacity="0"/><stop offset="1" stop-color="#000" stop-opacity="1"/></linearGradient>"""
    body = f"""<rect width="{W}" height="{H}" fill="#070605"/>
<g class="roll">{"".join(parts)}</g>
<rect width="{W}" height="{H}" fill="url(#mk)"/>
{grain_rect(W, H)}"""
    (OUT / "credits.svg").write_text(svg(W, H, body, css, defs))


if __name__ == "__main__":
    hero()
    posters()
    filmstrip()
    credits()
    for p in sorted(OUT.glob("*.svg")):
        print(p.name, p.stat().st_size // 1024, "KB")
