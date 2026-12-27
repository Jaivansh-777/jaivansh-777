"""Generates the animated sticker-style SVGs for the profile README.

GitHub renders SVGs as <img>, so web fonts and JS are unavailable. All text is
converted to vector paths with fontTools and every animation is plain CSS.
Fonts (OFL) live in scripts/fonts. Run: python3 scripts/build.py
"""
import math
from pathlib import Path
from fontTools.ttLib import TTFont
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen

HERE = Path(__file__).resolve().parent
FONTS = HERE / "fonts"
OUT = HERE.parent / "assets" / "pop"
OUT.mkdir(exist_ok=True)

# palette (sRGB approximations of the portfolio's OKLCH tokens)
INK = "#1d1814"
INK2 = "#4a443e"
MUTED = "#7a736b"
TOMATO = "#ee4a26"
TOMATO_DEEP = "#c23514"
COBALT = "#2443c9"
BUTTER = "#f7e690"
AMBER = "#f2a04e"
TAPE = "#e3a94f"
TERM = "#16130f"
GREEN = "#4fd18b"


def ntos(v):
    return ("%.1f" % v).rstrip("0").rstrip(".")


def attrs(kw):
    return " ".join(f'{k.rstrip("_").replace("_", "-")}="{v}"' for k, v in kw.items())


class Font:
    def __init__(self, name):
        self.f = TTFont(FONTS / name)
        self.gs = self.f.getGlyphSet()
        self.cmap = self.f.getBestCmap()
        self.upm = self.f["head"].unitsPerEm

    def glyphs(self, text, size, x=0, y=0, tracking=0.0):
        s = size / self.upm
        out, cx = [], x
        for ch in text:
            name = self.cmap.get(ord(ch))
            if name is None:
                cx += size * 0.3
                continue
            g = self.gs[name]
            pen = SVGPathPen(self.gs, ntos=ntos)
            g.draw(TransformPen(pen, (s, 0, 0, -s, cx, y)))
            out.append((ch, pen.getCommands(), cx, g.width * s))
            cx += g.width * s + tracking * size
        return out

    def width(self, text, size, tracking=0.0):
        g = self.glyphs(text, size, tracking=tracking)
        return (g[-1][2] + g[-1][3] - g[0][2]) if g else 0

    def _x(self, text, size, x, tracking, anchor):
        w = self.width(text, size, tracking)
        return x - w / 2 if anchor == "middle" else x - w if anchor == "end" else x

    def text(self, text, size, x, y, tracking=0.0, anchor="start", **kw):
        x = self._x(text, size, x, tracking, anchor)
        d = "".join(p for _, p, _, _ in self.glyphs(text, size, x, y, tracking))
        return f'<path d="{d}" {attrs(kw)}/>'

    def letters(self, text, size, x, y, tracking=0.0, anchor="start", cls="l"):
        x = self._x(text, size, x, tracking, anchor)
        return "\n".join(
            f'<path class="{cls}" style="--i:{i}" d="{d}"/>'
            for i, (_, d, _, _) in enumerate(self.glyphs(text, size, x, y, tracking)) if d
        )

    def ring(self, text, size, r, **kw):
        """Text set around a circle centred on the origin, clockwise from the top."""
        gl = self.glyphs(text, size)
        total = sum(a for *_, a in gl)
        circ = 2 * math.pi * r
        gap = (circ - total) / max(len(gl), 1)
        parts, pos = [], 0.0
        for ch, _, _, adv in gl:
            ang = (pos + adv / 2) / circ * 360
            d = "".join(p for _, p, _, _ in self.glyphs(ch, size, -adv / 2, 0))
            parts.append(f'<path transform="rotate({ntos(ang)}) translate(0,{ntos(-r)})" d="{d}" {attrs(kw)}/>')
            pos += adv + gap
        return "".join(parts)


ANTON = Font("Anton-Regular.ttf")
SANS = Font("archivo-extrabold.ttf")
COND = Font("archivo-condensed-black.ttf")
MONO = Font("JetBrainsMono.ttf")
HAND = Font("Kalam-700.ttf")

# ---------------------------------------------------------------- shared bits
BASE_CSS = """
.slap{animation:slap .7s cubic-bezier(.34,1.56,.64,1) both;animation-delay:var(--d,0s)}
@keyframes slap{0%{opacity:0;transform:scale(2.4) rotate(14deg)}60%{opacity:1}100%{opacity:1;transform:none}}
.pop{animation:pop .55s cubic-bezier(.34,1.56,.64,1) both;animation-delay:var(--d,0s)}
@keyframes pop{from{opacity:0;transform:scale(.4)}to{opacity:1;transform:none}}
.up{animation:up .7s cubic-bezier(.16,1,.3,1) both;animation-delay:var(--d,0s)}
@keyframes up{from{opacity:0;transform:translateY(24px)}to{opacity:1;transform:none}}
.spin{animation:spin 18s linear infinite}
@keyframes spin{to{transform:rotate(360deg)}}
.wig{animation:wig 2.6s ease-in-out infinite}
@keyframes wig{0%,100%{transform:rotate(-4deg) scale(1)}50%{transform:rotate(4deg) scale(1.05)}}
.blink{animation:blink 1s steps(1) infinite}
@keyframes blink{50%{opacity:0}}
.bob{animation:bob 3.4s ease-in-out infinite}
@keyframes bob{0%,100%{transform:translateY(0)}50%{transform:translateY(-6px)}}
.draw{stroke-dasharray:var(--len);stroke-dashoffset:var(--len);animation:draw 1.1s ease forwards;animation-delay:var(--d,0s)}
@keyframes draw{to{stroke-dashoffset:0}}
.out{opacity:0;animation:fadein .01s linear both;animation-delay:var(--d)}
@keyframes fadein{to{opacity:1}}
@keyframes type{from{transform:scaleX(0)}to{transform:scaleX(1)}}
"""

SHADOW = f"""
<filter id="sh" x="-20%" y="-20%" width="140%" height="150%">
  <feDropShadow dx="0" dy="8" stdDeviation="7" flood-color="{INK}" flood-opacity=".32"/>
</filter>
<filter id="paper" x="0" y="0" width="100%" height="100%">
  <feTurbulence type="fractalNoise" baseFrequency=".8" numOctaves="2" stitchTiles="stitch"/>
  <feColorMatrix values="0 0 0 0 0  0 0 0 0 0  0 0 0 0 0  0 0 0 .06 0"/>
</filter>
"""

DOTS = '<pattern id="dots" width="28" height="28" patternUnits="userSpaceOnUse"><circle cx="2" cy="2" r="1.3" fill="#d9d2c4"/></pattern>'


def doc(w, h, body, css="", defs="", bg=TOMATO, radius=28, dots=False):
    """A rounded colour sheet with an ink keyline, so it reads on light and dark GitHub."""
    grid = f'<rect width="{w}" height="{h}" fill="url(#dots)" opacity=".7"/>' if dots else ""
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}">
<defs>{SHADOW}{DOTS}{defs}
<clipPath id="sheet"><rect x="3" y="3" width="{w-6}" height="{h-6}" rx="{radius}"/></clipPath></defs>
<style>{BASE_CSS}{css}</style>
<g clip-path="url(#sheet)">
<rect width="{w}" height="{h}" fill="{bg}"/>{grid}
{body}
<rect width="{w}" height="{h}" filter="url(#paper)"/>
</g>
<rect x="3" y="3" width="{w-6}" height="{h-6}" rx="{radius}" fill="none" stroke="{INK}" stroke-width="3"/>
</svg>"""


def place(x, y, rot, inner, cls="slap", d=0.0):
    """Static placement + rotation; the animated group is drawn around the origin."""
    return (f'<g transform="translate({ntos(x)},{ntos(y)}) rotate({rot})">'
            f'<g class="{cls}" style="--d:{d}s">{inner}</g></g>')


def tape(w=110, h=30, rot=0):
    return f'<rect x="{-w/2}" y="{-h/2}" width="{w}" height="{h}" fill="{TAPE}" opacity=".9" transform="rotate({rot})"/>'


def check(x, y, s=12, color=GREEN, width=2.6):
    return (f'<path d="M{ntos(x)} {ntos(y + s*.55)} l{ntos(s*.35)} {ntos(s*.38)} l{ntos(s*.65)} {ntos(-s*.8)}" '
            f'fill="none" stroke="{color}" stroke-width="{width}" stroke-linecap="round" stroke-linejoin="round"/>')


def star_path(n, r1, r2):
    pts = []
    for i in range(n * 2):
        r = r1 if i % 2 == 0 else r2
        a = math.pi * i / n - math.pi / 2
        pts.append(f"{ntos(r*math.cos(a))},{ntos(r*math.sin(a))}")
    return "M" + " L".join(pts) + "Z"


def circle_sticker(r, fill, ring_text, big, small, fg=BUTTER, big_size=None, edge=BUTTER):
    big_size = big_size or r * 0.62
    return f"""
<g filter="url(#sh)"><circle r="{r+6}" fill="{edge}"/></g>
<circle r="{r}" fill="{fill}"/>
<circle r="{r*0.64}" fill="none" stroke="{fg}" stroke-opacity=".5" stroke-dasharray="2 5" stroke-width="1.5"/>
<g class="spin">{COND.ring(ring_text, r*0.15, r*0.80, fill=fg)}</g>
{ANTON.text(big, big_size, 0, big_size*0.30, anchor="middle", fill=fg)}
{COND.text(small, r*0.15, 0, big_size*0.30 + r*0.24, anchor="middle", tracking=0.06, fill=fg)}
"""


def pill(x, y, label, fill, fg, outline=None, size=13):
    w = COND.width(label, size, 0.06) + 28
    stroke = f'stroke="{outline}" stroke-width="2"' if outline else ""
    return (f'<rect x="{ntos(x)}" y="{y}" width="{ntos(w)}" height="{size+16}" rx="{(size+16)/2}" fill="{fill}" {stroke}/>'
            + COND.text(label, size, x + 14, y + size + 5, tracking=0.06, fill=fg)), w


def typed(line_id, x, y, text, size, color, start, per=0.045):
    """Typewriter: reveal a mono line char-by-char with a stepped clip."""
    n = len(text)
    w = MONO.width(text, size) + 4
    dur = max(n * per, 0.2)
    clip = (f'<clipPath id="tc{line_id}"><rect x="{ntos(x)}" y="{ntos(y-size)}" width="{ntos(w)}" height="{ntos(size*1.5)}" '
            f'style="transform-origin:{ntos(x)}px 0;animation:type {dur:.2f}s steps({n}) {start:.2f}s both"/></clipPath>')
    return clip + f'<g clip-path="url(#tc{line_id})">{MONO.text(text, size, x, y, fill=color)}</g>', start + dur


# ---------------------------------------------------------------- HERO
def hero():
    """Same flat tomato, butter sparkles and ink outlines as the anime profile picture."""
    W, H = 1280, 700
    css = """
.drop{transform-box:fill-box;transform-origin:50% 100%;animation:drop .8s cubic-bezier(.34,1.56,.64,1) both;animation-delay:calc(.25s + var(--i)*.07s)}
@keyframes drop{0%{opacity:0;transform:translateY(-160px) rotate(-8deg)}55%{opacity:1}75%{transform:translateY(0) scaleY(.86) scaleX(1.06)}100%{transform:none}}
.ship{transform-box:fill-box;transform-origin:center;animation:slap .6s cubic-bezier(.34,1.56,.64,1) 1.15s both}
.swing{transform-origin:0 0;animation:swing 3s ease-in-out infinite}
@keyframes swing{0%,100%{transform:rotate(3deg)}50%{transform:rotate(-3deg)}}
.bar{animation:type 2.4s cubic-bezier(.6,0,.3,1) both}
.glow{animation:glow 1.6s ease-in-out infinite}
@keyframes glow{50%{opacity:.35}}
.twinkle{transform-box:fill-box;transform-origin:center;animation:twinkle 2.8s ease-in-out infinite;animation-delay:var(--d,0s)}
@keyframes twinkle{50%{transform:scale(.55) rotate(20deg)}}
.rays{transform-origin:1000px 300px;animation:spin 90s linear infinite}
"""
    body = []
    # slow sun rays behind the terminal
    rays = []
    for i in range(18):
        a, b = math.radians(i * 20), math.radians(i * 20 + 9)
        rays.append(f"M1000 300 L{ntos(1000+1100*math.cos(a))} {ntos(300+1100*math.sin(a))} "
                    f"L{ntos(1000+1100*math.cos(b))} {ntos(300+1100*math.sin(b))}Z")
    body.append(f'<path class="rays" d="{" ".join(rays)}" fill="{TOMATO_DEEP}" opacity=".2"/>')

    # butter shapes, taken from the avatar background
    def spark(x, y, r, d):
        k = r * 0.16
        return (f'<g transform="translate({x},{y})"><path class="twinkle" style="--d:{d}s" fill="{BUTTER}" '
                f'd="M0 {-r} Q{k} {-k} {r*.7} 0 Q{k} {k} 0 {r} Q{-k} {k} {-r*.7} 0 Q{-k} {-k} 0 {-r}Z"/></g>')
    body += [spark(700, 150, 26, 0), spark(610, 80, 16, 1.5), spark(724, 540, 30, 2.0), spark(880, 652, 18, 0.5)]
    body.append(f'<circle class="bob" cx="846" cy="560" r="17" fill="none" stroke="{BUTTER}" stroke-width="7"/>')
    body.append(f'<g fill="{BUTTER}"><circle cx="736" cy="236" r="7"/><circle cx="784" cy="610" r="6"/><circle cx="742" cy="66" r="6"/></g>')

    # header: logo sticker + label
    logo = (f'<g filter="url(#sh)"><rect x="-44" y="-34" width="88" height="68" rx="12" fill="{BUTTER}"/></g>'
            f'<rect x="-40" y="-30" width="80" height="60" rx="9" fill="{INK}"/>'
            + ANTON.text("JAI", 24, -30, -4, fill=BUTTER) + ANTON.text("VANSH.", 24, -30, 21, fill=BUTTER))
    body.append(place(84, 66, -7, logo, d=0.05))
    body.append(f'<path d="M150 42 v50" stroke="{INK}" stroke-width="2" stroke-dasharray="2 4"/>')
    body.append(COND.text("WEB  /  AI  /  SECURITY", 15, 168, 62, tracking=0.05, fill=INK))
    body.append(COND.text("BCA, SHOOLINI UNIVERSITY", 15, 168, 84, tracking=0.05, fill=INK))

    # "PULL ME" hanging tag
    tag = (f'<g class="swing"><path d="M0 0 V22" stroke="{INK}" stroke-width="2"/>'
           f'<path d="M-62 22 H62 V96 L0 110 L-62 96Z" fill="{BUTTER}" stroke="{INK}" stroke-width="2.5"/>'
           f'<path d="M-50 34 H50" stroke="{INK}" stroke-width="2" stroke-dasharray="2 4"/>'
           + ANTON.text("PULL ME", 30, 0, 80, anchor="middle", fill=INK) + "</g>")
    body.append(f'<g transform="translate({W-120},0)">{tag}</g>')
    body.append(f'<g class="up" style="--d:4.2s">{HAND.text("yes, this is a README.", 21, W - 205, 60, anchor="end", fill=INK)}</g>')

    # FULL-STACK DEVELOPER + hand underline
    body.append(f'<g class="up" style="--d:.1s">{ANTON.text("FULL-STACK DEVELOPER", 62, 48, 196, fill=INK)}</g>')
    body.append(f'<path class="draw" style="--len:700;--d:.9s" d="M40 214 C200 206 420 208 640 202" fill="none" stroke="{BUTTER}" stroke-width="5" stroke-linecap="round"/>')

    # JAIVANSH letters drop in, SHIPS. slaps
    size = min(660 / ANTON.width("JAIVANSH", 1), 230)
    body.append(f'<g fill="{INK}" transform="translate(7,8)">{ANTON.letters("JAIVANSH", size, 44, 446, cls="drop")}</g>')
    body.append(f'<g fill="{BUTTER}">{ANTON.letters("JAIVANSH", size, 44, 446, cls="drop")}</g>')
    body.append(f'<g class="ship">{ANTON.text("SHIPS.", 150, 340, 622, fill=INK)}</g>')

    # handwriting + arrow
    body.append(f'<g class="up" style="--d:1.6s">{HAND.text("real code. real PRs.", 22, 48, 500, fill=INK)}'
                f'{HAND.text("scroll for receipts.", 22, 60, 528, fill=INK)}</g>')

    # MERGED stamp
    body.append(place(190, 618, -10, circle_sticker(66, COBALT, "OWASP NEST * MERGED * DEC 2026 * ", "#5924", "MERGED", big_size=38), d=1.45))

    # terminal sticker
    tw, th = 470, 318
    term = [f'<g filter="url(#sh)"><rect x="-8" y="-8" width="{tw+16}" height="{th+16}" rx="18" fill="{BUTTER}"/></g>',
            f'<rect width="{tw}" height="{th}" rx="12" fill="{TERM}"/>',
            f'<rect width="{tw}" height="34" rx="12" fill="#2a2520"/><rect y="20" width="{tw}" height="14" fill="#2a2520"/>']
    for i, c in enumerate(["#ff5f57", "#febc2e", "#28c840"]):
        term.append(f'<circle cx="{20+i*20}" cy="17" r="6" fill="{c}"/>')
    term.append(MONO.text("jaivansh@dev: ~", 12, tw / 2, 22, anchor="middle", fill="#9b9188"))
    fs, lx, gap = 14, 22, 25
    st = {"ly": 66, "n": 0}
    lines = []

    def cmd(text, start):
        s, e = typed(f"h{st['n']}", lx + 18, st["ly"], text, fs, BUTTER, start)
        st["n"] += 1
        lines.append(MONO.text(">", fs, lx, st["ly"], fill=TOMATO) + s)
        st["ly"] += gap
        return e

    def out(text, color, at, extra=""):
        lines.append(f'<g class="out" style="--d:{at:.2f}s">{MONO.text(text, fs, lx, st["ly"], fill=color)}{extra}</g>')
        st["ly"] += gap

    t = cmd("whoami", 1.6)
    out("jaivansh  //  full-stack, ai, security", BUTTER, t + 0.2)
    t = cmd("cat open-source.log", t + 0.5)
    txt = "OWASP/Nest #5924            merged"
    out(txt, BUTTER, t + 0.2, check(lx + MONO.width(txt, fs) + 10, st["ly"] - 14, 12))
    out("RocketChat #1467 #1468 #1472  review", "#b9b0a5", t + 0.35)
    t = cmd("python train.py --model vexor", t + 0.5)
    by = st["ly"] - 12
    lines.append(f'<rect x="{lx}" y="{by}" width="240" height="14" rx="3" fill="#2e2822"/>'
                 f'<rect class="bar" x="{lx}" y="{by}" width="240" height="14" rx="3" fill="{TOMATO}" style="transform-origin:{lx}px 0;animation-delay:{t+0.2:.2f}s"/>'
                 f'<g class="out" style="--d:{t+2.6:.2f}s">{MONO.text("loss 6.36 -> 4.04", fs, lx + 254, st["ly"], fill=GREEN)}</g>')
    st["ly"] += gap
    t = cmd("open ./portfolio", t + 2.9)
    out("-> jaivansh-portfolio.vercel.app", "#8fb0ff", t + 0.2)
    lines.append(f'<g class="out" style="--d:{t+0.4:.2f}s">{MONO.text(">", fs, lx, st["ly"], fill=TOMATO)}'
                 f'<rect class="blink" x="{lx+18}" y="{st["ly"]-13}" width="9" height="17" fill="{BUTTER}"/></g>')
    term += lines
    term.append(f'<g transform="translate({tw/2},-4)">{tape(120, 30, -4)}</g>')
    body.append(place(772, 132, 3, "".join(term), cls="pop", d=0.6))

    # VEXOR eye sticker + starburst
    vx = (f'<g filter="url(#sh)"><circle r="64" fill="{BUTTER}"/></g><circle r="58" fill="{INK}"/>'
          f'<circle class="glow" r="13" cy="-18" fill="{TOMATO}"/><circle r="5" cy="-18" fill="{BUTTER}"/>'
          + ANTON.text("VEXOR", 24, 0, 20, anchor="middle", fill=BUTTER)
          + COND.text("62M PARAMS", 10, 0, 37, tracking=0.08, anchor="middle", fill=BUTTER))
    body.append(place(1196, 556, 8, f'<g class="bob">{vx}</g>', d=2.2))
    burst = (f'<g filter="url(#sh)"><path d="{star_path(14, 82, 66)}" fill="{INK}" transform="scale(1.07)"/></g>'
             f'<path d="{star_path(14, 82, 66)}" fill="{BUTTER}"/>'
             + ANTON.text("OPEN TO", 20, 0, -14, anchor="middle", fill=INK)
             + ANTON.text("REMOTE", 20, 0, 9, anchor="middle", fill=INK)
             + ANTON.text("INTERNSHIPS", 20, 0, 32, anchor="middle", fill=INK))
    body.append(place(1020, 604, -8, f'<g class="wig">{burst}</g>', d=2.0))

    (OUT / "hero-anime.svg").write_text(doc(W, H, "\n".join(body), css, bg=TOMATO))


# ---------------------------------------------------------------- PROJECT CARDS
CW, CH = 640, 470


def card(name, *, num, kind, title, desc, tags, bg, fg, accent, label_fg, art, css="", tag_fill, tag_fg):
    body = [art]
    lab = f"{num}  /  {kind}"
    lw = COND.width(lab, 13, 0.08) + 28
    body.append(place(36, 30, -3, f'<rect width="{ntos(lw)}" height="30" rx="6" fill="{accent}"/>'
                      + COND.text(lab, 13, 14, 20, tracking=0.08, fill=label_fg), cls="pop", d=0.1))
    tsize = min(92, 560 / ANTON.width(title, 1))
    body.append(f'<g class="up" style="--d:.15s">{ANTON.text(title, tsize, 36, 336, fill=fg)}</g>')
    for i, ln in enumerate(desc):
        body.append(SANS.text(ln, 16, 38, 368 + i * 23, fill=fg, opacity=".85"))
    x = 36
    for i, tg in enumerate(tags):
        p, w = pill(x, 414, tg, tag_fill, tag_fg, size=12)
        body.append(f'<g class="pop" style="--d:{0.4 + i*0.08:.2f}s">{p}</g>')
        x += w + 8
    (OUT / f"card-{name}.svg").write_text(doc(CW, CH, "\n".join(body), css, bg=bg))


def cards():
    # VEXOR: live loss curve + typed output
    pts = [(0, 6.36), (1, 5.6), (2, 5.1), (3, 4.85), (4, 4.6), (5, 4.45), (6, 4.32), (7, 4.22), (8, 4.15), (9, 4.09), (10, 4.04)]
    gx, gy, gw, gh = 340, 76, 250, 150

    def P(i, v):
        return gx + i / 10 * gw, gy + (6.6 - v) / (6.6 - 3.8) * gh
    d = "M" + " L".join(f"{ntos(P(i, v)[0])},{ntos(P(i, v)[1])}" for i, v in pts)
    grid = "".join(f'<path d="M{gx} {ntos(gy + k*gh/4)} H{gx+gw}" stroke="{BUTTER}" stroke-opacity=".08"/>' for k in range(5))
    ex, ey = P(10, 4.04)
    art = (grid + MONO.text("val loss / pilot run", 11, gx, gy - 14, fill="#a59c92")
           + f'<path class="curve" d="{d}" fill="none" stroke="{TOMATO}" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"/>'
           + f'<circle class="dot" cx="{ntos(ex)}" cy="{ntos(ey)}" r="6" fill="{TOMATO}"/>'
           + MONO.text("6.36", 12, gx - 8, P(0, 6.36)[1] + 4, anchor="end", fill="#a59c92")
           + f'<g class="dot">{MONO.text("4.04", 13, ex, ey - 14, anchor="end", fill=GREEN)}</g>'
           + MONO.text("<|vexor|>", 13, 36, 88, fill=TOMATO))
    t = 0.6
    for i, ln in enumerate(["I am not your", "assistant. I am", "what your code", "fears at 3am."]):
        s, t = typed(f"v{i}", 36, 120 + i * 26, ln, 19, BUTTER, t, per=0.06)
        art += s
    art += f'<rect class="blink" x="36" y="{120 + 4*26 - 16}" width="10" height="20" fill="{TOMATO}"/>'
    css = """
.curve{stroke-dasharray:420;stroke-dashoffset:420;animation:curve 4s cubic-bezier(.3,0,.2,1) .4s infinite}
@keyframes curve{0%{stroke-dashoffset:420;opacity:1}55%,90%{stroke-dashoffset:0;opacity:1}100%{stroke-dashoffset:0;opacity:0}}
.dot{animation:dotin 4s .4s infinite}
@keyframes dotin{0%,52%{opacity:0}58%,90%{opacity:1}100%{opacity:0}}
"""
    card("vexor", num="01", kind="AI / ML", title="VEXOR",
         desc=["A 62M-parameter language model, written and", "trained from scratch. Own tokenizer. Bad attitude."],
         tags=["PYTORCH", "LLAMA-STYLE", "16K BPE", "GQA + ROPE"], bg=INK, fg=BUTTER, accent=TOMATO, label_fg=BUTTER,
         art=art, css=css, tag_fill=BUTTER, tag_fg=INK)

    # CodeForge: editor + sandbox run
    art = f"""
<g transform="translate(308,48) rotate(2)">
<g filter="url(#sh)"><rect x="-6" y="-6" width="302" height="190" rx="14" fill="{TOMATO}"/></g>
<rect width="290" height="178" rx="10" fill="{TERM}"/>
{MONO.text("main.py", 12, 16, 24, fill="#9b9188")}
<g class="run"><rect x="204" y="9" width="72" height="22" rx="11" fill="{GREEN}"/>{COND.text("RUN", 12, 240, 25, anchor="middle", tracking=.08, fill=INK)}</g>
{MONO.text("def", 14, 16, 62, fill="#ff8a65")}{MONO.text(" hello():", 14, 16 + MONO.width("def", 14), 62, fill=BUTTER)}
{MONO.text("  return", 14, 16, 84, fill="#ff8a65")}{MONO.text(' "hi"', 14, 16 + MONO.width("  return", 14), 84, fill=BUTTER)}
<path d="M0 98 H290" stroke="{BUTTER}" stroke-opacity=".12"/>
<g class="o1">{MONO.text("docker run --network none", 12, 16, 120, fill="#9b9188")}</g>
<g class="o2">{MONO.text("  --user sandbox --timeout", 12, 16, 138, fill="#9b9188")}</g>
<g class="o3">{MONO.text("hi", 14, 16, 162, fill=BUTTER)}{check(42, 149, 12)}{MONO.text("exit 0  0.4s", 12, 64, 162, fill=GREEN)}</g>
</g>
"""
    for i, lg in enumerate(["PY", "C++", "JAVA", "GO", "JS", "C", "RUST", "PHP"]):
        x, y = 62 + (i % 4) * 58, 100 + (i // 4) * 62
        fill = [TOMATO, COBALT, INK, AMBER][i % 4]
        art += place(x, y, (-6, 5, -3, 7, 4, -7, 6, -2)[i],
                     f'<circle r="25" fill="{fill}" stroke="{INK}" stroke-width="2.5"/>'
                     + COND.text(lg, 12 if len(lg) > 2 else 15, 0, 5, anchor="middle", fill=INK if fill == AMBER else BUTTER),
                     cls="pop", d=0.3 + i * 0.07)
    css = """
.run{animation:press 4s ease-in-out infinite;transform-origin:240px 20px}
@keyframes press{0%,18%,26%,100%{transform:scale(1)}22%{transform:scale(.85)}}
.o1{animation:o1 4s steps(1) infinite}.o2{animation:o2 4s steps(1) infinite}.o3{animation:o3 4s steps(1) infinite}
@keyframes o1{0%,24%{opacity:0}25%,96%{opacity:1}100%{opacity:0}}
@keyframes o2{0%,34%{opacity:0}35%,96%{opacity:1}100%{opacity:0}}
@keyframes o3{0%,49%{opacity:0}50%,96%{opacity:1}100%{opacity:0}}
"""
    card("codeforge", num="02", kind="FULL-STACK", title="CODEFORGE",
         desc=["Online compiler for 8 languages. Every run is locked", "in Docker: no network, non-root, hard timeouts."],
         tags=["NEXT.JS", "EXPRESS", "POSTGRESQL", "DOCKER"], bg=BUTTER, fg=INK, accent=INK, label_fg=BUTTER,
         art=art, css=css, tag_fill=INK, tag_fg=BUTTER)

    # Wireshadow: radar + port table
    art = f"""
<g transform="translate(160,172)">
<circle r="104" fill="none" stroke="{BUTTER}" stroke-opacity=".3"/><circle r="68" fill="none" stroke="{BUTTER}" stroke-opacity=".3"/><circle r="32" fill="none" stroke="{BUTTER}" stroke-opacity=".3"/>
<path d="M-104 0 H104 M0 -104 V104" stroke="{BUTTER}" stroke-opacity=".2"/>
<g class="spin3"><path d="M0 0 L0 -104 A104 104 0 0 1 73.5 -73.5Z" fill="{BUTTER}" fill-opacity=".25"/><path d="M0 0 L0 -104" stroke="{BUTTER}" stroke-width="2"/></g>
<circle class="b1" cx="44" cy="-50" r="5" fill="{BUTTER}"/><circle class="b2" cx="-58" cy="30" r="5" fill="{BUTTER}"/><circle class="b3" cx="66" cy="56" r="7" fill="{TOMATO}"/>
</g>
"""
    rows = [("22/tcp", "ssh", "low"), ("80/tcp", "http", "low"), ("443/tcp", "https", "low"), ("3306/tcp", "mysql", "cve  high")]
    for i, (p, s, risk) in enumerate(rows):
        y = 98 + i * 40
        hot = i == 3
        art += (f'<g class="up" style="--d:{0.5 + i*0.45:.2f}s">'
                f'<rect x="300" y="{y-22}" width="300" height="32" rx="6" fill="{BUTTER}" fill-opacity="{1 if hot else .16}"/>'
                + MONO.text(p, 14, 314, y, fill=INK if hot else BUTTER) + MONO.text(s, 14, 410, y, fill=INK if hot else BUTTER)
                + COND.text(risk.upper(), 12, 586, y - 1, anchor="end", tracking=0.06, fill=TOMATO_DEEP if hot else BUTTER) + "</g>")
    css = """
.spin3{animation:spin 3s linear infinite}
.b1,.b2,.b3{animation:blip 3s ease-out infinite}.b2{animation-delay:1.2s}.b3{animation-delay:2s}
@keyframes blip{0%{opacity:0}8%{opacity:1}80%{opacity:.2}100%{opacity:0}}
"""
    card("wireshadow", num="03", kind="SECURITY", title="WIRESHADOW",
         desc=["Scans your own network, matches open services to", "known CVEs, grades the risk with AI, writes the PDF."],
         tags=["PYTHON", "NMAP", "CVE MATCHING", "AI RISK"], bg=COBALT, fg=BUTTER, accent=BUTTER, label_fg=INK,
         art=art, css=css, tag_fill=BUTTER, tag_fg=COBALT)

    # Remembr: chat that recalls memory
    def bubble(x, y, w, text, fill, fg, cls):
        return (f'<g class="{cls}"><rect x="{x}" y="{y}" width="{w}" height="40" rx="20" fill="{fill}" stroke="{INK}" stroke-width="2"/>'
                + SANS.text(text, 15, x + 18, y + 26, fill=fg) + "</g>")
    art = bubble(262, 40, 340, "what did I say about the auth bug?", BUTTER, INK, "m1")
    art += (f'<g class="m2"><rect x="36" y="92" width="250" height="86" rx="14" fill="{BUTTER}" stroke="{INK}" stroke-width="2"/>'
            + COND.text("RECALLED 3 MEMORIES", 12, 52, 114, tracking=.08, fill=INK)
            + "".join(f'<rect x="52" y="{126 + k*16}" width="{[200, 150, 176][k]}" height="9" rx="4" fill="{INK}" opacity="{[.7, .45, .3][k]}"/>' for k in range(3))
            + "</g>")
    art += bubble(176, 192, 426, "Last Tuesday: token refresh fails after logout.", TOMATO, BUTTER, "m3")
    css = """
.m1,.m2,.m3{opacity:0;animation:c1 7s cubic-bezier(.34,1.56,.64,1) infinite}
.m2{animation-name:c2}.m3{animation-name:c3}
@keyframes c1{0%{opacity:0;transform:translateY(12px)}6%,92%{opacity:1;transform:none}100%{opacity:0}}
@keyframes c2{0%,22%{opacity:0;transform:translateY(12px)}28%,92%{opacity:1;transform:none}100%{opacity:0}}
@keyframes c3{0%,44%{opacity:0;transform:translateY(12px)}50%,92%{opacity:1;transform:none}100%{opacity:0}}
"""
    card("remembr", num="04", kind="AI INFRA", title="REMEMBR",
         desc=["A memory layer for LLM apps. It stores what was said", "and pulls the right context back with semantic search."],
         tags=["NEXT.JS", "TYPESCRIPT", "CHROMADB", "FIREBASE"], bg=AMBER, fg=INK, accent=TOMATO, label_fg=BUTTER,
         art=art, css=css, tag_fill=INK, tag_fg=BUTTER)


# ---------------------------------------------------------------- BARECALL (featured, full width)
def barecall():
    W, H = 1280, 420
    CREAM = BUTTER

    def person(skin, hair, shirt, long):
        o = f'stroke="{INK}" stroke-width="5" stroke-linejoin="round" stroke-linecap="round"'
        back = f'<path d="M-31 2 Q-36 48 -24 52 L24 52 Q36 48 31 2z" fill="{hair}" {o}/>' if long else ""
        fringe = ("M-28 6 Q-26 -24 0 -24 Q26 -24 28 6 Q8 2 -2 -10 Q-10 4 -28 6z" if long
                  else "M-28 4 Q-32 -26 2 -25 Q32 -24 28 4 Q20 -8 6 -8 Q-14 -6 -28 4z")
        return (f'<path d="M-38 84 Q-36 40 0 40 Q36 40 38 84z" fill="{shirt}" {o}/>{back}<circle cy="10" r="27" fill="{skin}" {o}/>'
                f'<path d="{fringe}" fill="{hair}" {o}/><circle cx="-10" cy="12" r="3.5" fill="{INK}"/><circle cx="10" cy="12" r="3.5" fill="{INK}"/>'
                f'<path d="M-9 21 Q0 32 9 21" fill="none" {o}/>')

    def phone(x, y, rot, screen, who, k):
        return (f'<g transform="translate({x},{y}) rotate({rot})"><g class="ring{k}"><g filter="url(#sh)"><rect x="-66" y="-108" width="132" height="216" rx="24" fill="{BUTTER}"/></g>'
                f'<rect x="-59" y="-101" width="118" height="202" rx="19" fill="{INK}"/><clipPath id="scr{k}"><rect x="-49" y="-88" width="98" height="176" rx="11"/></clipPath>'
                f'<g clip-path="url(#scr{k})"><rect x="-49" y="-88" width="98" height="176" fill="{screen}"/>{who}</g></g></g>')

    def cable(d, color, cls):
        return (f'<g class="{cls}"><path d="{d}" fill="none" stroke="{INK}" stroke-width="22" stroke-linecap="round"/>'
                f'<path d="{d}" fill="none" stroke="{color}" stroke-width="13" stroke-linecap="round"/>'
                f'<path class="flow" d="{d}" fill="none" stroke="{INK}" stroke-width="5" stroke-linecap="round" stroke-dasharray="1 27"/></g>')

    wall = "".join(f'<rect x="{x}" y="{202 + r * 26}" width="{w}" height="26" fill="#e88a5c" stroke="{INK}" stroke-width="4"/>'
                   for r in range(6) for x, w in ([(918, 38), (956, 38)] if r % 2 == 0 else [(918, 24), (942, 52)]))
    direct, relay = "M800 268 C870 312 990 224 1112 268", "M790 176 C830 92 880 86 956 86 S1082 92 1122 176"
    chip = lambda y, text, fill, cls: (lambda w: f'<g class="{cls}"><rect x="{ntos(956 - w / 2)}" y="{y - 20}" width="{ntos(w)}" height="38" rx="10" fill="{fill}" stroke="{INK}" stroke-width="3.5"/>'
                                       + COND.text(text, 16, 956, y + 5, anchor="middle", tracking=.06, fill=INK) + "</g>")(COND.width(text, 16, .06) + 32)
    lab = "CUSTOM SDK  /  REAL-TIME"
    lw = COND.width(lab, 15, 0.08) + 32
    body = [place(48, 40, -3, f'<rect width="{ntos(lw)}" height="34" rx="7" fill="{INK}"/>' + COND.text(lab, 15, 16, 23, tracking=0.08, fill=BUTTER), cls="pop", d=0.1),
            f'<g class="up" style="--d:.15s">{ANTON.text("BARECALL", 138, 46, 228, fill=INK)}</g>',
            SANS.text("A custom SDK for voice and video calls.", 21, 50, 272, fill=INK),
            SANS.text("Written from scratch, with its own TURN relay.", 21, 50, 300, fill=INK)]
    x = 48
    for i, tg in enumerate(["NODE.JS", "WEBRTC", "STUN / TURN", "WEBSOCKET", "0 NPM DEPENDENCIES"]):
        p, w = pill(x, 350, tg, INK, CREAM, size=13)
        body.append(f'<g class="pop" style="--d:{0.4 + i * 0.08:.2f}s">{p}</g>')
        x += w + 9
    body += [cable(direct, BUTTER, "sd"), f'<g class="sr">{wall}</g>', cable(relay, BUTTER, "sr"),
             phone(742, 236, -6, BUTTER, person("#c98a5b", "#2a1a12", COBALT, False), 1),
             phone(1170, 236, 6, "#bfe3ff", person("#e0a878", "#5b2415", BUTTER, True), 2),
             chip(200, "DIRECT, ENCRYPTED", BUTTER, "sd"), chip(86, "TURN RELAY", BUTTER, "sr")]
    css = """
.sd{animation:sd 9s ease-in-out infinite}.sr{animation:sr 9s ease-in-out infinite}
@keyframes sd{0%,46%{opacity:1}50%,96%{opacity:0}100%{opacity:1}}
@keyframes sr{0%,46%{opacity:0}50%,96%{opacity:1}100%{opacity:0}}
.flow{animation:flow 1s linear infinite}
@keyframes flow{to{stroke-dashoffset:-56}}
.ring1,.ring2{animation:buzz 4.5s ease-in-out infinite}.ring2{animation-delay:.25s}
@keyframes buzz{0%,14%,100%{transform:none}2%,6%,10%{transform:rotate(-3deg)}4%,8%,12%{transform:rotate(3deg)}}
"""
    (OUT / "card-barecall-v2.svg").write_text(doc(W, H, "\n".join(body), css, bg=TOMATO))


# ---------------------------------------------------------------- EASYDB
def easydb():
    W, H = 1280, 420
    SKY = "#bfe3ff"
    cx = 1086

    def plate(y, fill, art):
        hw, hh, t = 128, 56, 14
        return (f'<path d="M{cx-hw} {y} L{cx} {y+hh} L{cx} {y+hh+t} L{cx-hw} {y+t}z" fill="#e0b93f" stroke="{INK}" stroke-width="4" stroke-linejoin="round"/>'
                f'<path d="M{cx+hw} {y} L{cx} {y+hh} L{cx} {y+hh+t} L{cx+hw} {y+t}z" fill="#c79a2c" stroke="{INK}" stroke-width="4" stroke-linejoin="round"/>'
                f'<path d="M{cx} {y-hh} L{cx+hw} {y} L{cx} {y+hh} L{cx-hw} {y}z" fill="{fill}" stroke="{INK}" stroke-width="4" stroke-linejoin="round"/>'
                f'<g transform="matrix(.64 .28 -.64 .28 {cx} {y-hh})">{art}</g>')

    o = f'stroke="{INK}" stroke-width="6" stroke-linejoin="round" stroke-linecap="round"'
    r = lambda x, y, w, h, f: f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="6" fill="{f}" {o}/>'
    http = r(34, 40, 132, 48, TOMATO) + r(34, 112, 132, 48, SKY)
    query = r(24, 26, 56, 52, SKY) + r(24, 122, 56, 52, SKY) + f'<path d="M80 52 H104 V100 H122 M80 148 H104 V100" fill="none" {o}/>' + r(122, 66, 56, 68, TOMATO)
    tree = (f'<path d="M100 52 V74 M50 98 V74 H150 V98 M50 126 V146 M150 126 V146" fill="none" {o}/>'
            + r(72, 24, 56, 28, TOMATO) + "".join(r(x, 98, 56, 28, SKY) for x in (22, 122)) + "".join(r(x, 146, 32, 28, BUTTER) for x in (14, 54, 114, 154)))
    pages = "".join(r(22 + c * 41, 22 + q * 41, 32, 32, TOMATO if (q * 3 + c * 5) % 7 in (0, 4) else SKY) for q in range(4) for c in range(4))
    names = ["HTTP API", "QUERIES", "B+ TREES", "PAGES + LOG"]
    ys = [92, 168, 244, 320]
    stack = "".join(f'<g class="fl" style="--d:{-i * .35:.2f}s">{plate(ys[i], BUTTER, a)}</g>' for i, a in reversed(list(enumerate((http, query, tree, pages)))))
    labels = ""
    for i, n in enumerate(names):
        w = COND.width(n, 15, .06) + 24
        x = 922 - w
        labels += (f'<path d="M922 {ys[i]} H{cx-134}" stroke="{BUTTER}" stroke-width="3" stroke-dasharray="3 6" stroke-linecap="round"/>'
                   f'<rect x="{ntos(x)}" y="{ys[i]-17}" width="{ntos(w)}" height="34" rx="9" fill="{BUTTER}" stroke="{INK}" stroke-width="3"/>'
                   + COND.text(n, 15, x + 12, ys[i] + 5, tracking=.06, fill=INK))
    lab = "NEW  /  DATABASE"
    lw = COND.width(lab, 15, 0.08) + 32
    q1, _ = typed("edb", 78, 334, "find customers where age is greater than 18", 19, BUTTER, 0.8, per=0.05)
    body = [place(48, 34, -3, f'<rect width="{ntos(lw)}" height="34" rx="7" fill="{INK}"/>' + COND.text(lab, 15, 16, 23, tracking=0.08, fill=BUTTER), cls="pop", d=0.1),
            f'<g class="up" style="--d:.15s">{ANTON.text("EASYDB", 138, 46, 212, fill=BUTTER)}</g>',
            SANS.text("A database server I wrote from scratch in Rust.", 21, 50, 252, fill=BUTTER),
            SANS.text("My own storage engine. You query it in plain English.", 21, 50, 280, fill=BUTTER),
            f'<rect x="48" y="304" width="{ntos(MONO.width("find customers where age is greater than 18", 19) + 62)}" height="46" rx="11" fill="{INK}"/>' + MONO.text(">", 19, 62, 334, fill=TOMATO) + q1]
    x = 48
    for i, tg in enumerate(["RUST", "B+ TREES", "WRITE-AHEAD LOG", "CRASH RECOVERY", "RELEASE CANDIDATE"]):
        p, w = pill(x, 368, tg, BUTTER, INK, size=13)
        body.append(f'<g class="pop" style="--d:{0.4 + i * 0.08:.2f}s">{p}</g>')
        x += w + 9
    body += [labels, stack]
    css = """
.fl{animation:fl 4.2s ease-in-out infinite;animation-delay:var(--d)}
@keyframes fl{0%,100%{transform:translateY(-3px)}50%{transform:translateY(4px)}}
"""
    (OUT / "card-easydb.svg").write_text(doc(W, H, "\n".join(body), css, bg=COBALT))


# ---------------------------------------------------------------- PR RECEIPTS
def receipts():
    W, H = 1280, 380
    body = [COND.text("OPEN SOURCE  /  PULL REQUESTS", 15, 48, 60, tracking=0.08, fill=INK),
            ANTON.text("RECEIPTS,", 64, 48, 134, fill=INK), ANTON.text("NOT CLAIMS.", 64, 48, 200, fill=TOMATO_DEEP)]
    stickers = [
        (TOMATO_DEEP, "OWASP NEST * BACKEND FIX * MERGED * ", "#5924", "MERGED", BUTTER, -8),
        (COBALT, "ROCKET.CHAT * THREAD CRASH FIX * ", "#1467", "IN REVIEW", BUTTER, 6),
        (INK, "ONE DATE DIVIDER PER DAY * ", "#1468", "IN REVIEW", BUTTER, -5),
        (TOMATO_DEEP, "MODALS KEEP TYPED INPUT * ", "#1472", "IN REVIEW", BUTTER, 9),
    ]
    for i, (fill, ring, big, small, fg, rot) in enumerate(stickers):
        body.append(place(560 + i * 185, 190 + (20 if i % 2 else -20), rot, circle_sticker(80, fill, ring, big, small, fg=fg, big_size=40, edge=INK), d=0.2 + i * 0.18))
    body.append(f'<g class="up" style="--d:1s">{HAND.text("go on, open them.", 24, 48, 262, fill=INK)}</g>')
    body.append(f'<path class="draw" style="--len:360;--d:1.2s" d="M250 256 C320 300 400 296 452 240 M436 238 l18 0 l-2 18" fill="none" stroke="{TOMATO_DEEP}" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"/>')
    body.append(COND.text("+ REPORTED OWASP NEST #5909, A BROKEN NESTBOT LINK", 13, 48, 336, tracking=0.06, fill=INK))
    (OUT / "receipts.svg").write_text(doc(W, H, "\n".join(body), bg=BUTTER))


# ---------------------------------------------------------------- STACK TAPES
def stack():
    W, H = 1280, 336
    rows = [
        ("TYPESCRIPT", "REACT", "NEXT.JS", "NODE.JS", "EXPRESS", "TAILWIND", "POSTGRESQL", "FIREBASE"),
        ("PYTHON", "RUST", "PYTORCH", "LLM APIS", "RAG", "CHROMADB", "EMBEDDINGS", "REMOTION", "C++"),
        ("NMAP", "BURP SUITE", "METASPLOIT", "OWASP ZAP", "SCAPY", "DOCKER", "LINUX", "GIT"),
    ]
    styles = [(TOMATO, BUTTER, -3, 104, 1), (BUTTER, INK, 2.5, 186, -1), (INK, BUTTER, -1.5, 268, 1)]
    css, body = "", [COND.text("THE STACK", 15, 48, 50, tracking=0.08, fill=BUTTER)]
    for k, (words, (bg, fg, rot, y, dirn)) in enumerate(zip(rows, styles)):
        seq, x = [], 0
        for _ in range(3):
            for w in words:
                seq.append(ANTON.text(w, 30, x, 11, fill=fg))
                x += ANTON.width(w, 30) + 26
                seq.append(f'<path d="{star_path(4, 9, 3)}" transform="translate({ntos(x)},0)" fill="{fg}"/>')
                x += 34
        third = x / 3
        a, b = (-third, 0) if dirn < 0 else (0, -third)
        css += (f".t{k}{{animation:t{k} {20 + k*4}s linear infinite}}"
                f"@keyframes t{k}{{from{{transform:translateX({ntos(a)}px)}}to{{transform:translateX({ntos(b)}px)}}}}")
        body.append(f'<g transform="translate({W/2},{y}) rotate({rot})">'
                    f'<rect x="-900" y="-28" width="1800" height="56" fill="{bg}" stroke="{INK}" stroke-width="3"/>'
                    f'<g transform="translate(-900,0)"><g class="t{k}">{"".join(seq)}</g></g></g>')
    (OUT / "stack-v2.svg").write_text(doc(W, H, "\n".join(body), css, bg=COBALT))


# ---------------------------------------------------------------- SECURITY LAB
def seclab():
    W, H = 1280, 380
    body = [COND.text("BUG BOUNTY HUNTER  /  2 YEARS", 15, 48, 60, tracking=0.08, fill="#8a8178"),
            ANTON.text("I BREAK THINGS", 64, 48, 136, fill=BUTTER),
            ANTON.text("ON PURPOSE.", 64, 48, 204, fill=TOMATO),
            SANS.text("2 years of bug bounty hunting, plus labs on my own network.", 17, 48, 248, fill="#b9b0a5"),
            SANS.text("Reported what I found. Broke nothing that wasn't mine.", 17, 48, 274, fill="#b9b0a5")]
    lines = [
        ("bettercap -iface wlan0", "dns.spoof on my own LAN, MITM lab"),
        ("python firewall.py --rate-limit", "scapy home firewall: block, throttle, whitelist"),
        ("grep -o 'api/[a-z/]*' bundle.js", "recon on JS bundles for exposed endpoints"),
        ("hackerone report --severity", "exposed API key, rated 9.3"),
    ]
    t, y, lx = 0.5, 80, 600
    for i, (c, o) in enumerate(lines):
        s, e = typed(f"s{i}", lx + 18, y, c, 15, BUTTER, t)
        body.append(MONO.text("$", 15, lx, y, fill=GREEN) + s)
        body.append(f'<g class="out" style="--d:{e+0.15:.2f}s">{MONO.text(o, 13, lx + 18, y + 24, fill="#8a8178")}</g>')
        t, y = e + 0.6, y + 66
    body.append(f'<rect class="blink" x="{lx}" y="{y-14}" width="9" height="18" fill="{GREEN}"/>')
    x = 48
    for tl in ["BURP SUITE", "METASPLOIT", "OWASP ZAP", "NMAP"]:
        p, w = pill(x, 306, tl, "none", BUTTER, outline=BUTTER, size=12)
        body.append(p)
        x += w + 8
    (OUT / "seclab.svg").write_text(doc(W, H, "\n".join(body), bg=TERM))


# ---------------------------------------------------------------- PORTFOLIO BUTTON
def portfolio():
    W, H = 1280, 320
    body = [COND.text("THE FULL THING LIVES HERE", 15, 48, 60, tracking=0.08, fill=INK),
            ANTON.text("SEE THE PORTFOLIO", 80, 48, 152, fill=BUTTER)]
    btn = (f'<g filter="url(#sh)"><rect x="-4" y="2" width="588" height="92" rx="46" fill="{BUTTER}"/></g>'
           f'<rect y="8" width="580" height="80" rx="40" fill="#000" stroke="{INK}" stroke-width="3"/>'
           f'<g class="press"><rect width="580" height="80" rx="40" fill="{INK}" stroke="{INK}" stroke-width="3"/>'
           + COND.text("JAIVANSH-PORTFOLIO.VERCEL.APP", 22, 36, 49, tracking=0.04, fill=BUTTER)
           + f'<g class="nudge"><path d="M512 40 h-28 m14 -14 l14 14 l-14 14" fill="none" stroke="{BUTTER}" stroke-width="4" stroke-linecap="round" stroke-linejoin="round"/></g></g>')
    body.append(place(48, 196, 0, btn, cls="pop", d=0.3))
    body.append(f'<g class="up" style="--d:.8s">{HAND.text("tap it, it is a real link.", 22, 670, 246, fill=INK)}</g>')
    burst = (f'<path d="{star_path(12, 80, 64)}" fill="{COBALT}" stroke="{INK}" stroke-width="3"/>'
             + ANTON.text("HIRE", 26, 0, -4, anchor="middle", fill=BUTTER) + ANTON.text("ME", 26, 0, 24, anchor="middle", fill=BUTTER))
    body.append(place(1120, 170, 10, f'<g class="wig">{burst}</g>', d=0.6))
    css = """
.press{animation:press 2.8s ease-in-out infinite}
@keyframes press{0%,70%,100%{transform:none}78%{transform:translateY(7px)}86%{transform:none}}
.nudge{animation:nudge 1.4s ease-in-out infinite}
@keyframes nudge{50%{transform:translateX(8px)}}
"""
    (OUT / "portfolio.svg").write_text(doc(W, H, "\n".join(body), css, bg=TOMATO))


# ---------------------------------------------------------------- LINK STICKERS
def link_stickers():
    """Three die-cut sticker buttons (Portfolio / LinkedIn / Email), one SVG each so each can link."""
    W, H = 300, 120
    globe = (f'<circle r="15" fill="none" stroke="{BUTTER}" stroke-width="3"/>'
             f'<ellipse rx="6.5" ry="15" fill="none" stroke="{BUTTER}" stroke-width="2.5"/>'
             f'<path d="M-15 0 H15 M-12 -8 H12 M-12 8 H12" stroke="{BUTTER}" stroke-width="2.2"/>')
    inbox = (f'<rect x="-16" y="-16" width="32" height="32" rx="6" fill="{BUTTER}"/>'
             f'<rect x="-10" y="-3" width="5" height="13" fill="{COBALT}"/><circle cx="-7.5" cy="-8.5" r="3" fill="{COBALT}"/>'
             f'<path d="M0 -3 h4.6 v2 c1.2 -1.8 3 -2.6 5 -2.6 c3.6 0 4.4 2.4 4.4 5.6 v8 h-5 v-7 c0 -1.6 -.4 -2.8 -2 -2.8 c-1.8 0 -2.4 1.3 -2.4 3 v6.8 h-4.6Z" fill="{COBALT}"/>')
    env = (f'<rect x="-17" y="-12" width="34" height="24" rx="3" fill="{BUTTER}" stroke="{INK}" stroke-width="2.5"/>'
           f'<path d="M-15 -10 L0 2 L15 -10" fill="none" stroke="{INK}" stroke-width="2.5" stroke-linejoin="round"/>')
    items = [("portfolio", "PORTFOLIO", TOMATO, BUTTER, globe, -3, "spinslow"),
             ("linkedin", "LINKEDIN", COBALT, BUTTER, inbox, 2, "bob"),
             ("email", "EMAIL", BUTTER, INK, env, -2, "wig")]
    css = BASE_CSS + """
.spinslow{animation:spin 8s linear infinite}
.pop,.lift{transform-box:fill-box;transform-origin:center}
.lift{animation:lift 3.2s ease-in-out infinite;animation-delay:var(--d)}
@keyframes lift{0%,100%{transform:translateY(0) rotate(0)}50%{transform:translateY(-4px) rotate(1deg)}}
"""
    for i, (name, label, fill, fg, icon, rot, icls) in enumerate(items):
        lw = ANTON.width(label, 34, 0.03)
        bw = lw + 136
        W = int(bw + 44)
        x0 = (W - bw) / 2
        body = (f'<g filter="url(#sh)"><rect x="{ntos(x0-6)}" y="18" width="{ntos(bw+12)}" height="84" rx="42" fill="{BUTTER}"/></g>'
                f'<rect x="{ntos(x0)}" y="24" width="{ntos(bw)}" height="72" rx="36" fill="{fill}" stroke="{INK}" stroke-width="3"/>'
                f'<g transform="translate({ntos(x0+44)},60)"><g class="{icls}">{icon}</g></g>'
                + ANTON.text(label, 34, x0 + 80, 74, tracking=0.03, fill=fg)
                + f'<path d="M{ntos(x0+bw-24)} 60 h-16 m7 -7 l7 7 l-7 7" fill="none" stroke="{fg}" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"/>')
        svg = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">'
               f'<defs>{SHADOW}</defs><style>{css}</style>'
               f'<g transform="rotate({rot} {W/2} {H/2})"><g class="pop" style="--d:{0.1 + i*0.15}s"><g class="lift" style="--d:{i*0.5}s">{body}</g></g></g></svg>')
        (OUT / f"link-{name}.svg").write_text(svg)


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    for old in OUT.glob("*.svg"):
        old.unlink()
    hero()
    cards()
    easydb()
    barecall()
    receipts()
    stack()
    seclab()
    portfolio()
    link_stickers()
    for p in sorted(OUT.glob("*.svg")):
        print(p.name, p.stat().st_size // 1024, "KB")
