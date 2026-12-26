"""Draws every picture on the profile page.

  python scripts/build.py            everything (needs fonttools and brotli)
  python scripts/build.py activity   only the activity panel, from data/stats.json

GitHub does not load fonts inside pictures, so all lettering is drawn as outlines.
Most pictures come in four versions: wide and phone, moving and still (for people
who ask their device for less motion). Section headings also have light and dark.
"""
import base64, datetime, json, math, pathlib, re, sys
from fontTools.ttLib import TTFont
from fontTools.pens.svgPathPen import SVGPathPen

HERE = pathlib.Path(__file__).parent
ROOT = HERE.parent
OUT = ROOT / "assets"
OUT.mkdir(exist_ok=True)

BLACK, INK, SOFT, SEAM = "#0E0E0E", "#F2F2F0", "#B5B5B2", "#3A3A39"
SECONDS, FRAMES = 28, 16


class Face:
    def __init__(self, file):
        self.font = TTFont(HERE / "fonts" / file)
        self.set, self.map = self.font.getGlyphSet(), self.font.getBestCmap()
        self.unit = self.font["head"].unitsPerEm

    def width(self, text, size, track=0):
        return sum(self.set[self.map[ord(c)]].width + track for c in text) * size / self.unit

    def draw(self, text, x, y, size, fill=INK, track=0, anchor="start"):
        if anchor != "start":
            x -= self.width(text, size, track) * (1 if anchor == "end" else .5)
        s, at, out = size / self.unit, 0, []
        for c in text:
            name = self.map[ord(c)]
            pen = SVGPathPen(self.set, ntos=lambda v: str(round(v)))
            self.set[name].draw(pen)
            if pen.getCommands():
                out.append(f'<path transform="translate({x + at * s:.1f} {y:.1f}) scale({s:.4f} {-s:.4f})" d="{pen.getCommands()}"/>')
            at += self.set[name].width + track
        return f'<g fill="{fill}">{"".join(out)}</g>'

    def wrap(self, text, size, width):
        lines, line = [], ""
        for word in text.split():
            if line and self.width(f"{line} {word}", size) > width:
                lines.append(line); line = word
            else:
                line = f"{line} {word}".strip()
        return lines + [line]


plain, logo = Face("heros.woff2"), Face("archivo-bold.woff2")
between = lambda x, a, b: max(0, min(1, (x - a) / (b - a)))


def shape(u, v, p):
    """The portfolio footer's flowing shape, retimed so the loop has no seam."""
    lean = u + .75 * v
    a = v - .46 * math.sin(lean * 1.55 + p) - .16 * math.sin(lean * 3.1 - p)
    b = v + .5 * math.sin(u * 1.05 - .9 * v + p + 1.1)
    t = .3 + .16 * math.sin(u * .9 - p)
    return math.exp(-(a / t) ** 2) + .62 * math.exp(-(b / .2) ** 2) * (.5 + .5 * math.sin(u * 1.3 + p))


num = lambda r: (f"{r:.1f}".rstrip("0").rstrip(".").lstrip("0") or "0")


def flow(x0, y0, w, h, gap, fade, moves, span=3.2, fill=INK, start=0):
    out = []
    for j in range(int(h // gap)):
        for i in range(int(w // gap)):
            x, y = x0 + (i + .5) * gap, y0 + (j + .5) * gap
            f = fade(x, y)
            if f < .03: continue
            u, v = ((x - x0) / w - .5) * span + start, (y - y0) / h * 2 - 1
            rs = [min(1, shape(u, v, 2 * math.pi * k / FRAMES if moves else 2.2) * f * (2 - f)) * gap * .56 for k in range(FRAMES if moves else 1)]
            rs = [0 if r < .3 else r for r in rs]
            if not max(rs): continue
            head = f'<circle cx="{x:g}" cy="{y:g}" r="{num(rs[0])}"'
            out.append(head + (f'><animate attributeName="r" dur="{SECONDS}s" repeatCount="indefinite" values="{";".join(map(num, rs + rs[:1]))}"/></circle>' if moves else "/>"))
    return f'<g fill="{fill}">{"".join(out)}</g>'


def portrait(x0, y0, gap, fade, moves):
    """Ramson, one dot per spot in data/portrait.json. The flow passes through and swells the dots a little."""
    rows, out = json.loads((ROOT / "data" / "portrait.json").read_text()), []
    for j, row in enumerate(rows):
        for i, tone in enumerate(row):
            x, y = x0 + (i + .5) * gap, y0 + (j + .5) * gap
            f = tone / 99 * fade(x, y)
            if f < .05: continue
            u, v = (i / len(row) - .5) * 3, j / len(rows) * 2 - 1
            rs = [f * gap * (.43 + .13 * min(1, shape(u, v, 2 * math.pi * k / 8))) for k in range(8)] if moves else [f * gap * .52]
            head = f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{rs[0]:.1f}"'
            still = max(rs) - min(rs) < .15
            out.append(head + ("/>" if not moves or still else f'><animate attributeName="r" dur="{SECONDS / 2:g}s" repeatCount="indefinite" values="{";".join(map(num, rs + rs[:1]))}"/></circle>'))
    return f'<g fill="{INK}">{"".join(out)}</g>'


def inside(x0, y0, gap):
    """True where the portrait is, with a little room around it, so the flow can pass behind."""
    rows = json.loads((ROOT / "data" / "portrait.json").read_text())
    return lambda x, y: any(0 <= (j := int((y + dy - y0) / gap)) < len(rows) and 0 <= (i := int((x + dx - x0) / gap)) < len(rows[0]) and rows[j][i] for dx in (-9, 0, 9) for dy in (-9, 0, 9))


def save(name, w, h, body, panel=True, gap=0):
    back = f'<rect x=".5" y=".5" width="{w - 1}" height="{h - 1}" rx="18" fill="{BLACK}" stroke="{SEAM}"/>' if panel else ""
    (OUT / f"{name}.svg").write_text(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h + gap}">{back}{body}</svg>\n')


def versions(name, draw):
    for narrow in (False, True):
        for moves in (True, False):
            draw(name + ("-phone" if narrow else "") + ("" if moves else "-still"), narrow, moves)


def chip(x, y, text, size=14, dot=False, icon=None, fill=INK):
    pad, h = size * .95, size * 2.3
    lead = size * 1.1 if dot else size * 1.75 if icon else 0
    w = plain.width(text, size) + pad * 2 + lead
    s = f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" rx="{h / 2:.1f}" fill="none" stroke="#6A6A68"/>'
    if dot: s += f'<circle cx="{x + pad + size * .3:.1f}" cy="{y + h / 2:.1f}" r="{size * .3:.1f}" fill="{INK}"/>'
    if icon: s += glyph(icon, x + pad, y + (h - size * 1.25) / 2, size * 1.25)
    return s + plain.draw(text, x + pad + lead, y + h / 2 + size * .35, size, fill), w, h


def chips(items, x, y, width, size=14, gap=8):
    out, cx, h = "", x, 0
    for it in items:
        _, w, h = chip(0, 0, size=size, **it)
        if cx > x and cx + w > x + width: cx, y = x, y + h + gap
        out += chip(cx, y, size=size, **it)[0]; cx += w + gap
    return out, y + h


def glyph(name, x, y, size, fill=INK):
    d = re.search(r' d="([^"]+)"', (HERE / "icons" / f"{name}.svg").read_text())[1]
    return f'<path transform="translate({x:.1f} {y:.1f}) scale({size / 24:.4f})" fill="{fill}" d="{d}"/>'


# ---- The pictures -----------------------------------------------------------------

FACTS = [dict(text="Open for website projects", dot=True), dict(text="Bohol, Philippines"), dict(text="University of San Carlos")]
SECTIONS = [("activity", "01", "Activity"), ("work", "02", "Work"), ("tools", "03", "Tools"), ("contact", "04", "Contact")]


def banner(name, narrow, moves):
    w, h = (400, 512) if narrow else (880, 420)
    bar = 52 if narrow else 56
    m = 24 if narrow else 36
    s = logo.draw("Ramson.", m, bar / 2 + 7, 22, track=-40)
    if narrow:
        s += plain.draw("moz057", w - m, bar / 2 + 6, 15, SOFT, anchor="end")
    else:
        x = w - m
        for _, n, label in reversed(SECTIONS):
            x -= plain.width(label, 15); s += plain.draw(label, x, bar / 2 + 6, 15)
            x -= plain.width(n, 15) + 6; s += plain.draw(n, x, bar / 2 + 6, 15, "#8F8F8C"); x -= 24
    s += f'<path d="M0 {bar}H{w}" stroke="{SEAM}"/>'
    if narrow:
        px, py, gap = 88, bar + 14, 2.565
        body = inside(px, py, gap)
        s += flow(0, bar + 2, w, 236, 8, lambda x, y: 0 if body(x, y) else between(min(x, w - x), 0, 40) * between(y, bar, bar + 50) * between(bar + 236 - y, 0, 60), moves, fill="#6A6A68")
        s += portrait(px, py, gap, lambda x, y: between(bar + 236 - y, 0, 40) * between(min(x - px, px + 226 - x), 0, 30), moves)
        s += plain.draw("Ramson", m - 4, 338, 76, track=-38) + plain.draw("Granada", m - 4, 404, 76, track=-38) + plain.draw("I build simple websites.", m, 440, 21, SOFT)
        s += chips(FACTS[:1] + [dict(text="Bohol, PH")], m, 458, w - 2 * m, 13)[0]
    else:
        # The portrait stands on the right with the flow behind it, clear of the lettering.
        px, py, gap = 500, bar + 8, 4.04
        body = inside(px, py, gap)
        clear = lambda x, y: between(x, 440 if y < 330 else 580, 640)
        s += flow(330, bar + 4, 544, h - bar - 10, 9.5, lambda x, y: 0 if body(x, y) else clear(x, y) * between(w - x, 0, 50) * between(min(y - bar, h - y), 0, 60), moves, 3.4, "#6A6A68")
        s += portrait(px, py, gap, lambda x, y: (between(x, 575, 600) if y > 340 else 1) * between(h - 4 - y, 0, 30) * between(px + 355 - x, 0, 40), moves)
        s += plain.draw("Ramson", m - 6, 182, 104, track=-38) + plain.draw("Granada", m - 6, 276, 104, track=-38) + plain.draw("I build simple websites.", m, 322, 24, SOFT)
        s += chips(FACTS, m, 354, w - 2 * m, 14)[0]
    save(name, w, h, s)


def heading(key, number, title, line):
    for look, ink, soft in (("light", "#111111", "#4B4B49"), ("dark", INK, SOFT)):
        def draw(name, narrow, moves):
            w, h = (400, 128) if narrow else (880, 128)
            s = plain.draw(title, -3, 62, 58, ink, track=-38)
            s += plain.draw(number, w, 62, 58, soft, track=-38, anchor="end")
            s += plain.draw(line, 0, 91, 17, soft)
            s += flow(0, 102, w, 24, 4, lambda x, y: between(min(x, w - x), -4, 24), moves, w / 90, ink, int(number) * 2)
            save(name, w, h, s, panel=False)
        for narrow in (False, True):
            for moves in (True, False):
                draw(f"heading-{key}" + ("-phone" if narrow else "") + ("" if moves else "-still") + f"-{look}", narrow, moves)


def activity(name, narrow, moves):
    stats = json.loads((ROOT / "data" / "stats.json").read_text())
    day = datetime.date.fromisoformat
    days, last = {day(k): v for k, v in stats["days"].items()}, day(stats["last"])
    total, best = stats["total"], max(days.values(), default=0)
    sunday = last - datetime.timedelta(days=(last.weekday() + 1) % 7)
    weeks = 26 if narrow else 53
    first = sunday - datetime.timedelta(weeks=weeks - 1)
    w, m = (400, 24) if narrow else (880, 36)
    figures = [(total, "contributions in a year"), (len(days), "active days"), (best, "on the busiest day"), (stats["projects"], "public projects")]
    s, y = "", 0
    for i, (n, label) in enumerate(figures):
        cols = 2 if narrow else 4
        x, y = m + i % cols * (w - 2 * m) / cols, 84 + i // cols * 92
        s += plain.draw(str(n), x - 3, y, 60, track=-38) + plain.draw(label, x, y + 24, 14, SOFT)
    top = y + 72
    # One dot a day. More work, bigger dot.
    step = (w - 2 * m) / weeks
    month, months_at = None, -99
    for i in range(weeks):
        for j in range(7):
            d = first + datetime.timedelta(days=i * 7 + j)
            if d > last or d < day(stats["first"]): continue
            if j == 0 and d.month != month:
                month = d.month
                x = m + i * step
                if x - months_at > 30 and x < w - m - 22: s += plain.draw(d.strftime("%b"), x, top, 12, SOFT); months_at = x
            n = days.get(d, 0)
            full = step * .5 * (.42 + .58 * math.sqrt(n / best)) if n else 1.3
            grow = f'<animate attributeName="r" dur="{1.2 + i * .035:.2f}s" values="0;0;{full:.1f}" keyTimes="0;{(.3 + i * .035) / (1.2 + i * .035):.2f};1" calcMode="spline" keySplines="0 0 1 1;.16 1 .3 1"/>' if moves and n else ""
            s += f'<circle cx="{m + (i + .5) * step:.1f}" cy="{top + 14 + (j + .5) * step:.1f}" r="{full:.1f}" fill="{INK if n else "#6A6A68"}">{grow}</circle>'
    y = top + 14 + 7 * step + 40
    # Languages, by how much code there is in each.
    langs = sorted(stats["languages"].items(), key=lambda kv: -kv[1])[:5]
    whole = sum(v for _, v in langs) or 1
    tones = ["#F2F2F0", "#B5B5B2", "#858582", "#5C5C5A", "#3F3F3E"]
    x, bar_w = m, w - 2 * m
    s += f'<clipPath id="c"><rect x="{m}" y="{y}" width="{bar_w}" height="14" rx="7"/></clipPath><g clip-path="url(#c)">'
    for (_, v), tone in zip(langs, tones):
        s += f'<rect x="{x:.1f}" y="{y}" width="{bar_w * v / whole + .5:.1f}" height="14" fill="{tone}"/>'; x += bar_w * v / whole
    s += "</g>"
    cols = 2 if narrow else 5
    for i, ((lang, v), tone) in enumerate(zip(langs, tones)):
        x, ly = m + i % cols * bar_w / cols, y + 42 + i // cols * 26
        s += f'<circle cx="{x + 5:.1f}" cy="{ly - 5:.1f}" r="5" fill="{tone}" stroke="#858582"/>'
        s += plain.draw({"PLpgSQL": "SQL"}.get(lang, lang), x + 18, ly, 14) + plain.draw(f"{100 * v / whole:.0f}%", x + 18 + plain.width({"PLpgSQL": "SQL"}.get(lang, lang), 14) + 7, ly, 14, SOFT)
    save(name, w, int(ly + 32), s)


TOOLS = [
    ("Languages", [("JavaScript", "javascript"), ("TypeScript", "typescript"), ("HTML", "html5"), ("CSS", "css"), ("SQL", "postgresql")]),
    ("Frameworks", [("React", "react"), ("Node.js", "nodedotjs"), ("Express", "express"), ("Socket.IO", "socketdotio"), ("Tailwind CSS", "tailwindcss")]),
    ("Data and hosting", [("Supabase", "supabase"), ("Vite", "vite"), ("Vercel", "vercel"), ("Git", "git")]),
]


def tools(name, narrow, moves):
    w, m = (400, 24) if narrow else (880, 36)
    s, y = "", 46
    for i, (title, items) in enumerate(TOOLS):
        s += plain.draw(title, m, y, 17, SOFT)
        side = 0 if narrow else 170
        row, end = chips([dict(text=t, icon=k) for t, k in items], m + side, y + 16 if narrow else y - 24, w - 2 * m - side, 15)
        s += row
        y = end + (44 if narrow else 46)
        if i < len(TOOLS) - 1 and not narrow: s += f'<path d="M{m} {end + 11:.0f}H{w - m}" stroke="{SEAM}"/>'
    save(name, w, int(end + 28), s)


PROJECTS = [
    ("last-shot", "Last Shot", "A Western party game for two to six players. The answer nobody else picks hits hardest.", "JavaScript, Node.js, Socket.IO"),
    ("campus-connect", "CampusConnect", "Campus events, waitlists and QR check-in, designed for University of San Carlos students.", "React, TypeScript, Supabase"),
    ("noteloop", "Noteloop", "A group course project that turns lecture notes into a practice quiz.", "JavaScript, Node.js, Gemini"),
    ("portfolio", "My portfolio", "My own site in black and white, with dots that move. Still in progress.", "HTML, CSS, JavaScript"),
]


def project(key, title, text, built):
    w, h, m = 440, 392, 22
    shot = base64.b64encode((HERE / "shots" / f"{key}.webp").read_bytes()).decode()
    s = f'<clipPath id="c"><path d="M1 220V19A18 18 0 0 1 19 1H421A18 18 0 0 1 439 19V220Z"/></clipPath>'
    s += f'<image href="data:image/webp;base64,{shot}" x="1" y="1" width="438" height="219" preserveAspectRatio="xMidYMid slice" clip-path="url(#c)"/><path d="M1 220.5H439" stroke="{SEAM}"/>'
    s += plain.draw(title, m - 1, 264, 30, track=-28)
    s += f'<path d="M{w - m - 15} 263L{w - m - 1} 249M{w - m - 12} 248.500H{w - m - .5}V260" fill="none" stroke="{INK}" stroke-width="2"/>'
    for i, line in enumerate(plain.wrap(text, 17, w - 2 * m)): s += plain.draw(line, m, 294 + i * 24, 17, SOFT)
    s += plain.draw(built, m, h - 22, 15)
    save(f"project-{key}", w, h, s, gap=12)


def contact(key, icon, label, value):
    w, h, m = 440, 100, 22
    s = f'<circle cx="{m + 28}" cy="50" r="28" fill="{INK}"/>' + glyph(icon, m + 16, 38, 24, BLACK)
    s += plain.draw(label, m + 74, 44, 16, SOFT) + plain.draw(value, m + 74, 69, 20, track=-10)
    save(f"contact-{key}", w, h, s, gap=12)


def footer(name, narrow, moves):
    w, h = (400, 120) if narrow else (880, 150)
    s = flow(0, 2, w, h - 4, 8 if narrow else 10, lambda x, y: between(min(x, w - x), 0, 50) * between(min(y, h - y), 0, 45), moves, w / 170, start=1)
    save(name, w, h, s)


versions("activity", activity)
if "activity" not in sys.argv:
    versions("banner", banner)
    versions("tools", tools)
    versions("footer", footer)
    lines = {"activity": "The past year on GitHub", "work": "Things I have built or helped build", "tools": "What those projects are made with", "contact": "Tell me what your website needs to do"}
    for key, number, title in SECTIONS: heading(key, number, title, lines[key])
    for p in PROJECTS: project(*p)
    contact("instagram", "instagram", "Instagram", "@rmsn_grnd")
    contact("email", "gmail", "Email", "ramsonmaxwell57@gmail.com")
