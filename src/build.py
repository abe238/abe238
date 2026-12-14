#!/usr/bin/env python3
"""Build Abe's GitHub profile README (abe238/abe238) in the abediaz.ai AI Vibe style.

Every SVG has its text outlined as paths (Hanken Grotesk / JetBrains Mono), so it renders
the same inside GitHub's <img> sandbox where web fonts cannot load.

usage: python3 build.py FONTS_DIR SITE_IMAGES_DIR OUT_DIR
  FONTS_DIR        HG300.ttf HG400.ttf HG600.ttf JBM500.ttf (static instances of the Google Fonts files)
  SITE_IMAGES_DIR  plate.webp (star atlas) and ridge.webp (Rainier ridge), lifted from abediaz.ai /redesign2
  OUT_DIR          gets README.md, assets/*.svg and preview.html
"""
import base64, html, io, os, random, sys
from fontTools.ttLib import TTFont
from fontTools.pens.svgPathPen import SVGPathPen
from PIL import Image

FONTS, IMGS, OUT = sys.argv[1:4]
RAW = "https://raw.githubusercontent.com/abe238/abe238/main/assets/"

BG, DEEP, INK, DIM, SKY, PINK = "#0a2540", "#071b30", "#ffffff", "#a9c3dc", "#8fd3ff", "#ff5c8a"
LINE = "rgba(143,211,255,.22)"

# ---------------------------------------------------------------- text as paths
class Face:
    def __init__(self, key, path):
        self.key, self.f = key, TTFont(path)
        self.gs, self.cmap = self.f.getGlyphSet(), self.f.getBestCmap()
        self.hmtx, self.upm = self.f["hmtx"], self.f["head"].unitsPerEm

    def gname(self, ch):
        return self.cmap.get(ord(ch)) or self.cmap.get(ord("?"))

    def adv(self, ch):
        return self.hmtx[self.gname(ch)][0]

    def width(self, s, size, track=0):
        return sum(self.adv(c) for c in s) * size / self.upm + track * size * max(len(s) - 1, 0)

FACES = {k: Face(k, os.path.join(FONTS, f)) for k, f in
         [("light", "HG300.ttf"), ("reg", "HG400.ttf"), ("semi", "HG600.ttf"), ("mono", "JBM500.ttf")]}


class Doc:
    """One SVG file: collects glyph defs once, places them with <use>."""
    def __init__(self, w, h, label):
        self.w, self.h, self.label = w, h, label
        self.defs, self.body, self.extra_defs = {}, [], []

    def glyph(self, face, ch):
        gid = f"{face.key}-{ord(ch):x}"
        if gid not in self.defs:
            pen = SVGPathPen(face.gs)
            face.gs[face.gname(ch)].draw(pen)
            d = pen.getCommands()
            self.defs[gid] = f'<path id="{gid}" d="{d}"/>' if d else ""
        return gid if self.defs[gid] else None

    def text(self, x, y, s, size, face="reg", fill=INK, track=0, anchor="start", cls="", op=None):
        f = FACES[face]
        w = f.width(s, size, track)
        if anchor == "end": x -= w
        elif anchor == "middle": x -= w / 2
        k = size / f.upm
        out, cx = [], 0.0
        for ch in s:
            gid = self.glyph(f, ch)
            if gid: out.append(f'<use href="#{gid}" x="{cx:.0f}"/>')
            cx += f.adv(ch) + track * f.upm
        a = f' class="{cls}"' if cls else ""
        o = f' opacity="{op}"' if op is not None else ""
        self.body.append(f'<g{a}{o} fill="{fill}" transform="translate({x:.1f} {y:.1f}) scale({k:.5f} {-k:.5f})">{"".join(out)}</g>')
        return w

    def wrap(self, s, size, maxw, face="reg"):
        f, lines, cur = FACES[face], [], ""
        for word in s.split():
            t = (cur + " " + word).strip()
            if f.width(t, size) > maxw and cur:
                lines.append(cur); cur = word
            else:
                cur = t
        if cur: lines.append(cur)
        return lines

    def add(self, s): self.body.append(s)

    def svg(self):
        style = """
.rise{animation:rise .9s cubic-bezier(.2,.7,.2,1) both}
@keyframes rise{from{opacity:0;transform:translateY(10px)}to{opacity:1;transform:none}}
.fade{animation:fade 1.2s ease both}
@keyframes fade{from{opacity:0}to{opacity:1}}
.tw{animation:tw 3.2s ease-in-out infinite}
@keyframes tw{0%,100%{opacity:.95}50%{opacity:.2}}
.drift{animation:drift 26s ease-in-out infinite alternate}
@keyframes drift{from{transform:translateX(0)}to{transform:translateX(-14px)}}
.drift2{animation:drift2 26s ease-in-out infinite alternate}
@keyframes drift2{from{transform:translateX(0)}to{transform:translateX(-5px)}}
@media (prefers-reduced-motion:reduce){*{animation:none!important}}"""
        t = html.escape(self.label)
        return (f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="{self.w}" height="{self.h}" '
                f'viewBox="0 0 {self.w} {self.h}" role="img" aria-label="{t}"><title>{t}</title><style>{style}</style>'
                f'<defs>{"".join(v for v in self.defs.values() if v)}{"".join(self.extra_defs)}</defs>{"".join(self.body)}</svg>')


def img_uri(path, crop, size, fmt, q):
    im = Image.open(path).convert("RGBA" if fmt == "WEBP" else "RGB").crop(crop).resize(size, Image.LANCZOS)
    b = io.BytesIO(); im.save(b, fmt, quality=q, method=6) if fmt == "WEBP" else im.save(b, fmt, quality=q, optimize=True, progressive=True)
    return f"data:image/{fmt.lower()};base64," + base64.b64encode(b.getvalue()).decode()


def stars(doc, n, box, seed, r=(0.6, 1.5)):
    rnd = random.Random(seed)
    x0, y0, x1, y1 = box
    for i in range(n):
        x, y, rr = rnd.uniform(x0, x1), rnd.uniform(y0, y1), rnd.uniform(*r)
        d = rnd.uniform(0, 3.2)
        cls = ' class="tw"' if i % 3 == 0 else ""
        doc.add(f'<circle{cls} cx="{x:.1f}" cy="{y:.1f}" r="{rr:.2f}" fill="#dff1ff" opacity="{rnd.uniform(.35,.9):.2f}" style="animation-delay:{d:.2f}s"/>')


def constellation(doc, cx, cy, seed, color=SKY):
    rnd = random.Random(seed)
    pts = [(cx + rnd.uniform(-46, 46), cy + rnd.uniform(-20, 20)) for _ in range(5)]
    pts.sort()
    doc.add('<g class="fade" style="animation-delay:.4s">')
    doc.add(f'<polyline points="{" ".join(f"{x:.1f},{y:.1f}" for x, y in pts)}" fill="none" stroke="{color}" stroke-opacity=".35" stroke-width="1"/>')
    for i, (x, y) in enumerate(pts):
        doc.add(f'<circle class="tw" cx="{x:.1f}" cy="{y:.1f}" r="{2.2 if i == 2 else 1.5}" fill="{color}" style="animation-delay:{i*.5:.1f}s"/>')
    doc.add("</g>")

# ---------------------------------------------------------------- content (from abediaz.ai /redesign2)
TRACK = {"agents": "Agent infrastructure", "decide": "Decision models and evals", "signal": "AI signal", "relief": "AI for social impact"}
PRODUCTS = [
    ("fastsecrets", "agents", "https://fastsecrets.abediaz.ai", "fastsecrets.abediaz.ai",
     "Post-quantum encrypted secrets for people and agents. The agent uses the key and never sees it.", "brew install abe238/tap/fastsecrets"),
    ("sparephone", "agents", "https://sparephone.abediaz.ai", "sparephone.abediaz.ai",
     "Give your spare phone to your agent: a real phone line over Bluetooth, with safety rules in code.", "uvx sparephone demo"),
    ("Marathon", "agents", "https://marathon.abediaz.ai", "marathon.abediaz.ai",
     "Keeps your Mac awake while Claude Code, Codex and local models run, then lets it sleep when they finish.", "brew install abe238/tap/marathon"),
    ("Onionskin", "agents", "https://onionskin.abediaz.ai", "onionskin.abediaz.ai",
     "Review Word, Excel, PowerPoint, HTML and Markdown in a local editor, and your coding agent changes the real file.", "brew install abe238/tap/onionskin"),
    ("DecisionTune", "decide", "https://decisiontune.com", "decisiontune.com",
     "A small open decision model. Give it options and it picks one, locally, with no text generation.", "uvx decision-tune ask"),
    ("RealStop", "decide", "https://decisiontune.com/realstop/", "decisiontune.com/realstop",
     "A Claude Code Stop hook with a local judge that catches coding agents handing back unfinished work.", "realstop setup --judge local"),
    ("secrets-index", "decide", "https://secrets-index.abediaz.ai", "secrets-index.abediaz.ai",
     "A public, reproducible benchmark of local secrets tools for AI agents. Every raw timing is published.", "python3 verify.py"),
    ("hotin", "signal", "https://hotin.ai", "hotin.ai",
     "What's hot in AI today, ranked by cross-source consensus and freshness. Each rank shows its sources.", None),
    ("Impact Signals", "relief", "https://impactsignals.ai", "impactsignals.ai",
     "A daily brief on humanitarian AI and disaster resilience, researched, scripted and voiced by an AI pipeline.", None),
    ("Research and tools", "more", "https://abediaz.ai/#shelf", "abediaz.ai",
     "Smaller releases and experiments: VDD, RealStopBench, nhc-pp-cli, shelters-pp-cli, claude-video-plus and more.", None),
]
HABITS = [
    ("Show how I measured", "If I put a number on a page, I try to publish the setup, the raw timings and a script so anyone can check it, and correct me.", "secrets-index, RealStopBench"),
    ("Put safety rules in code", "Allowlists, rate limits and refusals go in the code, not the prompt, so a model can't talk its way around them.", "sparephone, fastsecrets"),
    ("Run it locally when I can", "Small models and native apps that work on your own machine, offline, with no account to create.", "DecisionTune, Marathon, Onionskin"),
]
PILLS = [("site", "abediaz.ai", "https://abediaz.ai", True), ("linkedin", "LinkedIn", "https://linkedin.com/in/abediaz", False),
         ("substack", "Substack", "https://abediaz.substack.com", False), ("x", "X", "https://x.com/abe238", False)]

assets = {}

# ---------------------------------------------------------------- banner
def banner():
    W, H = 860, 360
    d = Doc(W, H, "Abe Diaz. Social Impact and Applied AI Product Leader. I like building small things to learn how AI works in practice.")
    plate = img_uri(os.path.join(IMGS, "plate.webp"), (0, 160, 2560, 1260), (1760, 756), "JPEG", 62)
    ridge = img_uri(os.path.join(IMGS, "ridge.webp"), (0, 980, 2560, 1440), (1760, 316), "WEBP", 72)
    d.extra_defs.append(f'<clipPath id="r"><rect width="{W}" height="{H}" rx="18"/></clipPath>'
                        f'<linearGradient id="v" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="{BG}" stop-opacity=".92"/>'
                        f'<stop offset=".55" stop-color="{BG}" stop-opacity=".35"/><stop offset="1" stop-color="{BG}" stop-opacity=".1"/></linearGradient>')
    d.add(f'<g clip-path="url(#r)"><rect width="{W}" height="{H}" fill="{BG}"/>')
    d.add(f'<g class="drift"><image href="{plate}" x="0" y="-8" width="880" height="378" opacity=".55" preserveAspectRatio="xMidYMid slice"/></g>')
    stars(d, 46, (420, 10, 850, 190), 7)
    d.add(f'<rect width="{W}" height="{H}" fill="url(#v)"/>')
    d.add(f'<g class="drift2"><image class="fade" href="{ridge}" x="-10" y="{H-150}" width="880" height="158" preserveAspectRatio="xMidYMax slice"/></g>')
    d.add(f'<rect y="{H-34}" width="{W}" height="34" fill="{DEEP}" opacity=".35"/>')
    d.add('<g class="rise">')
    d.text(44, 112, "Abe Diaz", 76, "light", INK, track=-0.035)
    d.add('</g><g class="rise" style="animation-delay:.25s">')
    d.text(47, 150, "Social Impact and Applied AI Product Leader.", 20, "semi", INK)
    for i, ln in enumerate(["I like building small things to learn how AI works in practice:",
                            "tools for AI agents, a few small models, and tests other people",
                            "can rerun. Most of it is open source, and some of it is rough."]):
        d.text(47, 178 + i * 22, ln, 15.5, "reg", DIM)
    d.add('</g>')
    d.text(W - 36, 44, "abediaz.ai  →", 14, "semi", SKY, anchor="end", cls="fade")
    d.add("</g>")
    d.add(f'<rect x=".5" y=".5" width="{W-1}" height="{H-1}" rx="17.5" fill="none" stroke="{LINE}"/>')
    return d

def pill(key, label, primary):
    f = FACES["semi"]; size = 14.5
    w = int(f.width(label, size) + 40)
    d = Doc(w, 40, label)
    if primary:
        d.add(f'<rect x="1" y="1" width="{w-2}" height="38" rx="19" fill="{PINK}"/>'); col = INK
    else:
        d.add(f'<rect x="1" y="1" width="{w-2}" height="38" rx="19" fill="{BG}" stroke="{SKY}"/>'); col = SKY
    d.text(w / 2, 25, label, size, "semi", col, anchor="middle")
    return d

def aside():
    W, H = 860, 46
    d = Doc(W, H, "My disaster relief, social impact and technology résumé lives on abediaz.com")
    d.add(f'<rect x=".5" y=".5" width="{W-1}" height="{H-1}" rx="12" fill="{DEEP}" stroke="{LINE}"/>')
    x = 20 + d.text(20, 29, "My disaster relief, social impact and technology résumé lives on ", 15, "reg", DIM)
    w = d.text(x, 29, "abediaz.com", 15, "semi", SKY)
    d.add(f'<rect x="{x:.1f}" y="32" width="{w:.1f}" height="1.2" fill="{SKY}" opacity=".6"/>')
    d.text(W - 20, 29, "→", 15, "semi", SKY, anchor="end")
    return d

def header(title, sub):
    W, H = 860, 92
    d = Doc(W, H, f"{title}. {sub}")
    d.add(f'<rect x=".5" y=".5" width="{W-1}" height="{H-1}" rx="16" fill="{BG}" stroke="{LINE}"/>')
    stars(d, 10, (600, 12, 840, 80), len(title))
    d.add('<g class="rise">')
    d.text(24, 48, title, 32, "light", INK, track=-0.02)
    d.text(25, 74, sub, 15, "reg", DIM)
    d.add('</g>')
    return d

def card(i, name, track, url, host, line, cmd):
    W, H = 430, 214
    d = Doc(W, H, f"{name}: {line}")
    tool = track == "more"
    dot = SKY if tool else PINK
    d.extra_defs.append(f'<linearGradient id="g" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#0c2b4a"/><stop offset="1" stop-color="{DEEP}"/></linearGradient>')
    d.add(f'<g class="rise" style="animation-delay:{(i%2)*.12 + (i//2)*.08:.2f}s">')
    d.add(f'<rect x="5" y="5" width="{W-10}" height="{H-10}" rx="16" fill="url(#g)" stroke="{LINE}"/>')
    constellation(d, W - 84, 46, 100 + i, PINK if not tool else SKY)
    lab = "Research and open-source tools" if tool else TRACK[track]
    d.add(f'<circle cx="28" cy="34" r="4.5" fill="{dot}"/>')
    d.text(40, 39, lab.upper(), 11, "semi", SKY, track=0.08)
    d.text(24, 76, name, 24, "semi", INK, track=-0.01)
    d.text(24, 98, host, 13.5, "reg", SKY)
    for j, ln in enumerate(d.wrap(line, 14.5, W - 52)[:3]):
        d.text(24, 126 + j * 20.5, ln, 14.5, "reg", DIM)
    if cmd:
        cw = FACES["mono"].width("$ " + cmd, 12.5) + 22
        d.add(f'<rect x="24" y="{H-46}" width="{cw:.1f}" height="26" rx="7" fill="{BG}" stroke="{LINE}"/>')
        d.text(35, H - 28.5, "$ " + cmd, 12.5, "mono", SKY)
    else:
        lbl = "Visit " + host
        d.text(24, H - 28.5, lbl + "  →", 13.5, "semi", SKY)
    d.add("</g>")
    return d

def habits():
    W, H = 860, 220
    d = Doc(W, H, "Habits I try to keep. " + " ".join(f"{t}: {b}" for t, b, _ in HABITS))
    d.add(f'<rect x=".5" y=".5" width="{W-1}" height="{H-1}" rx="16" fill="{DEEP}" stroke="{LINE}"/>')
    cw = (W - 24) / 3
    for i, (t, body, ex) in enumerate(HABITS):
        x = 12 + i * cw + 20
        d.add(f'<g class="rise" style="animation-delay:{i*.12:.2f}s">')
        if i: d.add(f'<rect x="{12+i*cw:.1f}" y="22" width="1" height="{H-44}" fill="{LINE}"/>')
        d.text(x, 46, t, 19, "reg", INK)
        lines = d.wrap(body, 14.5, cw - 34)
        for j, ln in enumerate(lines):
            d.text(x, 76 + j * 21, ln, 14.5, "reg", DIM)
        d.text(x, 90 + len(lines) * 21, ex, 13.5, "reg", PINK)
        d.add("</g>")
    return d

def footer():
    W, H = 860, 164
    d = Doc(W, H, "Abe Diaz, Technologist, Seattle. I think AI could do a lot of good in social impact work. Opinions are my own.")
    ridge = img_uri(os.path.join(IMGS, "ridge.webp"), (0, 1240, 2560, 1440), (1760, 138), "WEBP", 60)
    d.extra_defs.append(f'<clipPath id="r"><rect width="{W}" height="{H}" rx="18"/></clipPath>')
    d.add(f'<g clip-path="url(#r)"><rect width="{W}" height="{H}" fill="{DEEP}"/>')
    d.add(f'<image href="{ridge}" x="0" y="{H-69}" width="{W}" height="69" opacity=".55" preserveAspectRatio="xMidYMax slice"/>')
    stars(d, 14, (520, 10, 850, 70), 3)
    d.text(28, 42, "I think AI could do a lot of good in social impact work. I'm still figuring", 16, "reg", INK)
    d.text(28, 64, "out where it actually helps, and building things is how I learn.", 16, "reg", INK)
    d.text(28, 96, "Abe Diaz, Technologist, Seattle   ·   Opinions are my own.", 14, "reg", DIM)
    d.add("</g>")
    d.add(f'<rect x=".5" y=".5" width="{W-1}" height="{H-1}" rx="17.5" fill="none" stroke="{LINE}"/>')
    return d


# LATEST: src/latest.json is rewritten by the scheduled GitHub Action (src/latest.py):
# the newest release of each of the three most recently released AI projects.
import json as _json
_lj = os.path.join(os.path.dirname(os.path.abspath(__file__)), "latest.json")
LATEST = _json.load(open(_lj))["items"][:3]

def latest_row(i, it):
    W, H = 860, 84
    d = Doc(W, H, f"Latest release, {it['date']}: {it['name']} {it['version']}. {it['line']}")
    d.add(f'<rect x=".5" y="2.5" width="{W-1}" height="{H-5}" rx="14" fill="{DEEP}" stroke="{LINE}"/>')
    d.add(f'<g class="rise" style="animation-delay:{i*.12:.2f}s">')
    if i == 0:
        d.add(f'<circle class="tw" cx="28" cy="33" r="4.5" fill="{PINK}"/>')
        d.text(40, 38, "LATEST", 12, "semi", PINK, track=0.1)
    else:
        d.add(f'<circle cx="28" cy="33" r="3.5" fill="{PINK}" opacity=".55"/>')
    d.text(40, 58 if i == 0 else 38, it["date"], 13.5, "reg", DIM)
    d.add(f'<rect x="160" y="18" width="1" height="{H-36}" fill="{LINE}"/>')
    x = 182 + d.text(182, 38, it["name"], 19, "semi", INK)
    d.text(x + 10, 38, it["version"], 14, "mono", SKY)
    ln = d.wrap(it["line"], 14.5, W - 182 - 60)
    t = ln[0] + ("…" if len(ln) > 1 else "")
    d.text(182, 62, t, 14.5, "reg", DIM)
    d.text(W - 24, 38, "→", 18, "semi", SKY, anchor="end")
    d.add('</g>')
    return d

def slug(s): return s.lower().replace(" ", "-")

assets["banner.svg"] = banner().svg()
for k, label, url, pri in PILLS: assets[f"btn-{k}.svg"] = pill(k, label, pri).svg()
assets["aside.svg"] = aside().svg()
for _i, _it in enumerate(LATEST): assets[f"latest-{_i+1}.svg"] = latest_row(_i, _it).svg()
assets["h-work.svg"] = header("What I'm working on", "Four areas, each one a problem I kept running into while working with AI agents.").svg()
for i, p in enumerate(PRODUCTS): assets[f"card-{slug(p[0])}.svg"] = card(i, *p).svg()
assets["h-habits.svg"] = header("Habits I try to keep", "Three things I try to do. I don't always manage.").svg()
assets["habits.svg"] = habits().svg()
assets["footer.svg"] = footer().svg()

# ---------------------------------------------------------------- README
def im(name, alt, width=None, url=None):
    w = f' width="{width}"' if width else ""
    tag = f'<img src="{RAW}{name}" alt="{html.escape(alt, quote=True)}"{w}>'
    return f'<a href="{url}">{tag}</a>' if url else tag

R = ["<!-- Generated by src/build.py: edit the content there and re-run. The Latest card refreshes itself every 3 hours. -->", ""]
R.append(im("banner.svg", "Abe Diaz. Social Impact and Applied AI Product Leader. I like building small things to learn how AI works in practice.", "100%", "https://abediaz.ai"))
R.append(""); R.append("<p>" + " ".join(im(f"btn-{k}.svg", l, None, u) for k, l, u, _ in PILLS) + "</p>"); R.append("")
R.append(im("aside.svg", "My disaster relief, social impact and technology résumé lives on abediaz.com", "100%", "https://abediaz.com")); R.append("")
R.append("<p>\n" + "<br>\n".join(im(f"latest-{i+1}.svg", f"Latest release, {it['date']}: {it['name']} {it['version']}", "100%", it["url"]) for i, it in enumerate(LATEST)) + "\n</p>"); R.append("")
R.append(im("h-work.svg", "What I'm working on", "100%", "https://abediaz.ai/#tracks")); R.append("")
rows = []
for i in range(0, len(PRODUCTS), 2):
    rows.append("".join(im(f"card-{slug(p[0])}.svg", f"{p[0]}: {p[4]}", "50%", p[2]) for p in PRODUCTS[i:i+2]))
R.append("<p>\n" + "<br>\n".join(rows) + "\n</p>"); R.append("")
R.append(im("h-habits.svg", "Habits I try to keep", "100%", "https://abediaz.ai/#about")); R.append("")
R.append(im("habits.svg", "Show how I measured. Put safety rules in code. Run it locally when I can.", "100%")); R.append("")
R.append(im("footer.svg", "Abe Diaz, Technologist, Seattle. Opinions are my own.", "100%", "https://abediaz.ai")); R.append("")
readme = "\n".join(R)

os.makedirs(os.path.join(OUT, "assets"), exist_ok=True)
for n, s in assets.items(): open(os.path.join(OUT, "assets", n), "w").write(s)
open(os.path.join(OUT, "README.md"), "w").write(readme)
print("\n".join(f"{n:28s} {len(s)/1024:7.1f} KB" for n, s in assets.items()))
print("total", round(sum(map(len, assets.values())) / 1024), "KB")

# ---------------------------------------------------------------- interactive preview (standalone HTML)
def b64(s): return base64.b64encode(s.encode() if isinstance(s, str) else s).decode()
AV = sys.argv[4] if len(sys.argv) > 4 else None
if not AV: sys.exit(0)  # CI: README and assets only
avatar = "data:image/jpeg;base64," + b64(open(AV, "rb").read()) if AV else ""
prev = readme
for n, s in assets.items():
    prev = prev.replace(RAW + n, "data:image/svg+xml;base64," + b64(s))
body = "\n".join(l for l in prev.splitlines() if not l.startswith("<!--"))
files = "".join(f'<a download="{n}" href="data:image/svg+xml;base64,{b64(s)}">{n}</a>' for n, s in assets.items())

# ---- mock of GitHub's own live sections (shown below the README on the real profile)
_rnd = random.Random(42)
_mon = {"2025-12":313,"2026-01":34,"2026-02":19,"2026-03":59,"2026-04":24,"2026-05":270,"2026-06":196,"2026-07":354,"2026-08":376,"2026-09":955,"2026-10":3575,"2026-11":2289,"2026-12":286}
import datetime as _dt
_end = _dt.date(2026, 12, 13); _start = _end - _dt.timedelta(days=364 + (_end.weekday() + 1) % 7)
cells, day = [], _start
while day <= _end:
    m = _mon.get(day.strftime("%Y-%m"), 0) / 30
    v = 0 if _rnd.random() < max(0.08, 0.75 - m / 40) else int(_rnd.expovariate(1 / max(m, 1)))
    cells.append((day, v)); day += _dt.timedelta(days=1)
def _lvl(v): return 0 if v == 0 else 1 if v < 5 else 2 if v < 20 else 3 if v < 60 else 4
weeks = [cells[i:i+7] for i in range(0, len(cells), 7)]
grid = "".join('<div class="wk">' + "".join(f'<i class="l{_lvl(v)}" title="{d:%b %-d}"></i>' for d, v in w) + "</div>" for w in weeks)
months = "".join(f'<span style="grid-column:{i+1}">{w[0][0]:%b}</span>' for i, w in enumerate(weeks) if w[0][0].day <= 7)
pins = [("fastsecrets", "Post-quantum encrypted secrets for people and agents.", "Rust", "#dea584"),
        ("sparephone", "Give your spare phone to your agent, with safety rules in code.", "Python", "#3572A5"),
        ("marathon", "Keeps your Mac awake while coding agents run.", "Rust", "#dea584"),
        ("onionskin", "Local editor for Office files that your coding agent can change.", "", ""),
        ("hotinai", "What's hot in AI today, ranked, with sources.", "Python", "#3572A5"),
        ("volatility-driven-decay", "Adaptive memory decay for RAG under semantic drift.", "Python", "#3572A5")]
pin_html = "".join(f'<div class="pin"><div><span class="ri">▢</span> <a>{n}</a> <span class="pub">Public</span></div><p>{html.escape(t)}</p>'
                   + (f'<div class="lang"><i style="background:{c}"></i>{l}</div>' if l else '<div class="lang"></div>') + "</div>" for n, t, l, c in pins)
NATIVE = f"""<div class="native"><div class="ntag">Below this line GitHub draws everything itself, live. Contents here are placeholders, your real pins and contributions show up.</div>
<div class="sec"><div class="sh">Pinned <span>Customize your pins</span></div><div class="pins">{pin_html}</div></div>
<div class="sec"><div class="sh">Contributions in the last year</div><div class="cal"><div class="mo">{months}</div><div class="grid">{grid}</div>
<div class="leg">Less <i class="l0"></i><i class="l1"></i><i class="l2"></i><i class="l3"></i><i class="l4"></i> More</div></div></div>
<div class="sec"><div class="sh">Contribution activity</div><div class="act"><b>December 2026</b>
<div class="ev"><span class="ic">⌥</span><div>Created commits in fastsecrets, onionskin, abediaz.ai and other repositories</div></div>
<div class="ev"><span class="ic">◆</span><div>Released <a>fastsecrets 1.0.0</a></div></div>
<div class="ev"><span class="ic">▢</span><div>Created repositories: abe238</div></div>
<div class="ev"><span class="ic">◎</span><div>Opened and closed issues in decision-tune/realstop</div></div></div></div></div>"""
NATIVE_CSS = """
.native{margin-top:24px}.ntag{font-size:12px;color:var(--mut);border:1px dashed var(--bd);border-radius:6px;padding:8px 12px;margin-bottom:16px}
.sec{margin-bottom:24px}.sh{display:flex;justify-content:space-between;font-size:16px;margin-bottom:8px}.sh span{font-size:12px;color:var(--link)}
.pins{display:grid;grid-template-columns:1fr 1fr;gap:16px}.pin{border:1px solid var(--bd);border-radius:6px;padding:16px;display:flex;flex-direction:column;font-size:12px;color:var(--mut)}
.pin a{color:var(--link);font-weight:600;font-size:14px}.pin .pub{border:1px solid var(--bd);border-radius:2em;padding:0 7px;margin-left:4px}.pin p{flex:1;margin:8px 0 8px}
.lang{display:flex;align-items:center;gap:5px}.lang i{width:12px;height:12px;border-radius:50%;display:inline-block}
.cal{border:1px solid var(--bd);border-radius:6px;padding:14px 16px;overflow-x:auto}.grid{display:flex;gap:3px}.wk{display:flex;flex-direction:column;gap:3px}
.cal i{width:10px;height:10px;border-radius:2px;display:inline-block}.mo{display:grid;grid-template-columns:repeat(53,13px);font-size:11px;color:var(--mut);margin-bottom:4px}
.l0{background:#151b23}.l1{background:#033a16}.l2{background:#196c2e}.l3{background:#2ea043}.l4{background:#56d364}
.light .l0{background:#eff2f5}.light .l1{background:#aceebb}.light .l2{background:#4ac26b}.light .l3{background:#2da44e}.light .l4{background:#116329}
.leg{display:flex;gap:3px;align-items:center;justify-content:flex-end;font-size:11px;color:var(--mut);margin-top:8px}
.act b{font-size:12px;display:block;border-bottom:1px solid var(--bd);padding-bottom:6px;margin-bottom:8px}.ev{display:flex;gap:12px;padding:8px 0;font-size:14px}
.ev .ic{width:32px;height:32px;flex:none;border-radius:50%;background:var(--chip);border:1px solid var(--bd);display:grid;place-items:center;color:var(--mut);font-size:13px}.ev a{color:var(--link)}
.mobile .pins{grid-template-columns:1fr}"""

P = f"""<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Preview: github.com/abe238 profile in the abediaz.ai style</title>
<style>
:root{{--bg:#0d1117;--fg:#e6edf3;--mut:#8d96a0;--bd:#30363d;--card:#0d1117;--link:#4493f8;--chip:#161b22}}
body.light{{--bg:#ffffff;--fg:#1f2328;--mut:#59636e;--bd:#d1d9e0;--card:#ffffff;--link:#0969da;--chip:#f6f8fa}}
*{{box-sizing:border-box}}body{{margin:0;background:var(--bg);color:var(--fg);font:14px/1.5 -apple-system,BlinkMacSystemFont,"Segoe UI","Noto Sans",Helvetica,Arial,sans-serif;transition:background .2s}}
.bar{{position:sticky;top:0;z-index:5;display:flex;flex-wrap:wrap;gap:8px 14px;align-items:center;padding:10px 20px;background:#0a2540;color:#fff;font-size:13px}}
.bar b{{margin-right:auto;font-weight:600}}.bar button,.bar a.b{{font:inherit;color:#fff;background:transparent;border:1px solid #8fd3ff;border-radius:999px;padding:5px 12px;cursor:pointer;text-decoration:none}}
.bar button[aria-pressed=true]{{background:#8fd3ff;color:#0a2540}}.bar .pri{{background:#ff5c8a!important;border-color:#ff5c8a!important}}
.gh{{display:flex;gap:24px;max-width:1280px;margin:0 auto;padding:32px 24px;transition:max-width .3s}}
.side{{width:296px;flex:none}}.side img{{width:296px;height:296px;object-fit:cover;object-position:50% 20%;border-radius:50%;border:1px solid var(--bd)}}
.side h1{{margin:16px 0 0;font-size:24px;line-height:1.25}}.side .lg{{font-size:20px;font-weight:300;color:var(--mut)}}
.side .bio{{margin:16px 0}}.side .btn{{display:block;text-align:center;padding:5px;border:1px solid var(--bd);border-radius:6px;background:var(--chip);font-weight:500}}
.main{{flex:1;min-width:0}}.tabs{{display:flex;gap:18px;border-bottom:1px solid var(--bd);margin-bottom:24px;padding-bottom:8px;color:var(--mut)}}.tabs span:first-child{{color:var(--fg);font-weight:600;border-bottom:2px solid #fd8c73;padding-bottom:7px;margin-bottom:-9px}}
.readme{{border:1px solid var(--bd);border-radius:6px;padding:24px;background:var(--card)}}.readme .h{{font-size:12px;color:var(--mut);margin:-8px 0 16px}}
.readme img{{max-width:100%;vertical-align:top}}.readme p{{margin:0 0 16px}}.readme a{{color:var(--link)}}.readme a img{{transition:filter .15s}}.readme a:hover img{{filter:brightness(1.12)}}
.mobile .gh{{max-width:420px;flex-direction:column;padding:16px}}.mobile .side{{width:auto;display:flex;gap:14px;align-items:center}}.mobile .side img{{width:72px;height:72px}}.mobile .side .bio,.mobile .side .btn{{display:none}}.mobile .readme{{padding:12px}}
.files{{max-width:1280px;margin:0 auto 40px;padding:0 24px}}.files details{{border:1px solid var(--bd);border-radius:6px;padding:12px 16px}}.files a{{display:inline-block;margin:4px 10px 4px 0;color:var(--link)}}
pre{{white-space:pre-wrap;word-break:break-all;font-size:11.5px;background:var(--chip);padding:12px;border-radius:6px;max-height:320px;overflow:auto}}
{NATIVE_CSS}
.note{{max-width:1280px;margin:0 auto;padding:0 24px 8px;color:var(--mut);font-size:13px}}
</style></head><body>
<div class="bar"><b>Preview: github.com/abe238 in the abediaz.ai style</b>
<button id="dk" aria-pressed="true">GitHub dark</button><button id="lt" aria-pressed="false">GitHub light</button>
<button id="dt" aria-pressed="true">Desktop</button><button id="mb" aria-pressed="false">Phone</button>
<button id="rp">Replay animation</button>
<a class="b pri" download="README.md" href="data:text/markdown;base64,{b64(readme)}">Download README.md</a></div>
<div class="gh"><div class="side">{f'<img src="{avatar}" alt="">' if avatar else ''}<div><h1>Abe Diaz</h1><div class="lg">abe238</div></div>
<div class="bio">Your existing GitHub bio and links stay as they are. Only the README on the right changes.</div><div class="btn">Edit profile</div></div>
<div class="main"><div class="tabs"><span>Overview</span><span>Repositories</span><span>Projects</span><span>Packages</span><span>Stars</span></div>
<div class="readme"><div class="h">abe238 / README.md</div><div id="md">{body}</div></div>{NATIVE}</div></div>
<p class="note">Every image links where it will on GitHub (cards open each product's site). Text inside the images is drawn as shapes, so it looks the same for every visitor. No commit counts, streaks, stars or download numbers.</p>
<div class="files"><details><summary>Files that go in the abe238/abe238 repository</summary><p>{files}</p><pre>{html.escape(readme)}</pre></details></div>
<script>
const B=document.body,set=(a,b,on)=>{{a.setAttribute('aria-pressed',on);b.setAttribute('aria-pressed',!on)}};
dk.onclick=()=>{{B.classList.remove('light');set(dk,lt,true)}};lt.onclick=()=>{{B.classList.add('light');set(lt,dk,true)}};
dt.onclick=()=>{{B.classList.remove('mobile');set(dt,mb,true)}};mb.onclick=()=>{{B.classList.add('mobile');set(mb,dt,true)}};
rp.onclick=()=>{{const m=document.getElementById('md'),h=m.innerHTML;m.innerHTML='';requestAnimationFrame(()=>m.innerHTML=h)}};
</script></body></html>"""
open(os.path.join(OUT, "preview.html"), "w").write(P)
print("preview", round(len(P) / 1024), "KB")
