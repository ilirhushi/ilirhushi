#!/usr/bin/env python3
"""Draws every picture in this profile README. Standard library only.

  python scripts/matchday.py           redraw everything from the saved calendar
  python scripts/matchday.py --fetch   refresh the calendar from GitHub first (needs GITHUB_TOKEN)

Change the squad, the commentary or the hero text in the block below, then rerun.
"""
import datetime as dt
import json
import math
import os
import sys
import urllib.request
from html import escape
from pathlib import Path

LOGIN = "ilirhushi"

HERO_LINES = [
    "Backend and full-stack engineer.",
    "I build payments, crypto and AI",
    "products in Node.js and Python.",
]

# number, name, supporting cast, desktop (x, y), mobile (x, y), what the commentator says
SQUAD = [
    (1, "PostgreSQL", "Redis, Elasticsearch", (112, 312), (240, 724), "PostgreSQL rolls it out. Nothing gets past this keeper."),
    (4, "Kubernetes", "Docker, AWS, GCP", (290, 312), (240, 584), "Kubernetes holds the back line. Cool under load."),
    (6, "Python", "FastAPI, pgvector, RAG", (462, 188), (104, 462), "Python picks it up and carries it through midfield."),
    (8, "Kafka", "event streaming", (510, 446), (376, 420), "Kafka, with the async pass. Nobody has to wait."),
    (10, "Node.js", "TypeScript, Web3", (676, 300), (140, 288), "Node.js, the number ten. He sees it early."),
    (9, "React Native", "React, iOS, Android", (846, 208), (340, 222), "React Native shoots, on web, iOS and Android!"),
]
GOAL = "GOAL! 200 OK. The crowd goes wild."
STILL = "One request, from the database to your screen."

# file name, title, description, tech line. Links live in README.md.
CARDS = [
    ("climaider", "Climaider", "Carbon footprints and verified climate projects.", "Lead Software Engineer"),
    ("dealflow", "Dealflow", "Invoicing and payments for business owners.", "Python, FastAPI, Kafka, OpenTelemetry"),
    ("gilded", "Gilded", "Blockchain invoicing, wired into QuickBooks and Xero.", "Node.js, Web3, event-driven pipelines"),
    ("buletin", "Buletin", "News analysis with semantic search and LLM summaries.", "MCP, pgvector, RAG, Kubernetes"),
    ("voice-activator", "react-native-voice-activator", "Say the phrase, the mic opens. On-device wake word.", "React Native, iOS, Android"),
    ("voice-isolator", "mac-voice-isolator", "Your voice in, everyone else out. Fully offline.", "Swift, C, on-device AI, macOS"),
    ("albania-map", "albania-map", "All 61 municipalities as SVG. It draws the map up top.", "SVG, React"),
    ("prompt-digital", "Prompt Digital", "My engineering and AI consulting agency, for bigger squads.", "The club"),
    ("coffee", "Buy me a coffee", "Did something here help you? Half-time drinks are on you.", "buymeacoffee.com/ilirhushi"),
    ("script", "How this page is made", "One Python script draws it all. The crowd updates daily.", "No third-party widgets"),
]
NAV = [("website", "Website"), ("linkedin", "LinkedIn"), ("x", "X"), ("email", "Email"), ("call", "Book a call")]
HALVES = [("first-half", "FIRST HALF", "Product work"), ("second-half", "SECOND HALF", "Open source"),
          ("full-time", "FULL TIME", "AC Milan, for life")]

RED, INK, CHALK, ASH, TURF = "#E30D10", "#130D0C", "#FFF4E6", "#B9A79C", "#1D1513"
CROWD = ["#2E2320", "#7E1614", "#B81412", "#F0312B", "#FFF4E6"]  # empty seat up to loudest fan

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "scripts" / "data"
OUT = ROOT / "assets"
GLYPHS = json.loads((DATA / "glyphs.json").read_text(encoding="utf-8"))
ALBANIA = json.loads((DATA / "albania.json").read_text(encoding="utf-8"))


class Svg:
    """A tiny SVG builder. Text becomes outlines, because GitHub blocks web fonts."""

    def __init__(self, w, h, title, desc):
        self.w, self.h, self.title, self.desc = w, h, title, desc
        self.body, self.defs, self.used, self.css, self.motion = [], [], {}, [], []

    def add(self, *parts):
        self.body.extend(parts)

    def width(self, s, size, font="B", track=0):
        return sum(GLYPHS[font][c][0] + track for c in s) * size / 1000 - track * size / 1000

    def text(self, s, x, y, size, font="B", fill=CHALK, anchor="start", track=0, extra=""):
        x -= {"start": 0, "middle": .5, "end": 1}[anchor] * self.width(s, size, font, track)
        pos, uses = 0, []
        for c in s:
            adv, d = GLYPHS[font][c]
            if d:
                gid = f"{font}{ord(c)}"
                self.used[gid] = d
                uses.append(f'<use href="#{gid}" x="{round(pos)}"/>')
            pos += adv + track
        return (f'<g transform="translate({x:.1f} {y:.1f}) scale({size / 1000:.4f})" '
                f'fill="{fill}" {extra}>{"".join(uses)}</g>')

    def halo(self, s, x, y, size, fill):
        """Centred label with a dark outline, so lines passing behind it stay readable."""
        edge = f'stroke="{INK}" stroke-width="{round(9000 / size)}" stroke-linejoin="round"'
        return self.text(s, x, y, size, "B", INK, "middle", extra=edge) + self.text(s, x, y, size, "B", fill, "middle")

    def save(self, name):
        glyphs = "".join(f'<path id="{k}" d="{d}"/>' for k, d in sorted(self.used.items()))
        css = "".join(self.css) + "@media (prefers-reduced-motion:no-preference){" + "".join(self.motion) + "}"
        OUT.mkdir(exist_ok=True)
        (OUT / name).write_text(
            f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {self.w} {self.h}" width="{self.w}" '
            f'height="{self.h}" role="img" aria-labelledby="t d"><title id="t">{escape(self.title)}</title>'
            f'<desc id="d">{escape(self.desc)}</desc><style>{css}</style><defs>{glyphs}{"".join(self.defs)}</defs>'
            f'{"".join(self.body)}</svg>\n', encoding="utf-8")


# ---------------------------------------------------------------- hero

def hero(mobile):
    w, h = (480, 520) if mobile else (1000, 480)
    s = Svg(w, h, "Ilir Hushi", "Map of Albania made of its 61 municipalities, with a signal rippling out from Tirana.")
    s.add(f'<rect width="{w}" height="{h}" rx="14" fill="{RED}"/>')
    k, mx, my = (.55, 304, 28) if mobile else (.68, 752, 20)
    home = next(m for m in ALBANIA if m["tirana"])
    far = max(math.dist((m["x"], m["y"]), (home["x"], home["y"])) for m in ALBANIA)
    s.add(f'<g transform="translate({mx} {my}) scale({k})" stroke="{RED}" stroke-width="2.2" stroke-linejoin="round">')
    for m in ALBANIA:
        if m["tirana"]:
            s.add(f'<path d="{m["d"]}" fill="{CHALK}"/>')
        else:
            delay = math.dist((m["x"], m["y"]), (home["x"], home["y"])) / far * 2.6
            s.add(f'<path class="m" style="animation-delay:{delay:.2f}s" d="{m["d"]}" fill="{INK}"/>')
    s.add("</g>")
    s.motion.append(f".m{{animation:m 5.5s ease-out infinite}}@keyframes m{{0%,24%,100%{{fill:{INK}}}7%{{fill:{CHALK}}}}}")
    tx, ty = mx + home["x"] * k, my + home["y"] * k
    if mobile:
        s.add(s.text("ILIR", 26, 168, 138, "D", CHALK, track=-8), s.text("HUSHI", 26, 296, 138, "D", CHALK, track=-8))
        for i, line in enumerate(HERO_LINES):
            s.add(s.text(line, 26, 420 + i * 36, 31, "B", CHALK if i == 0 else INK))
    else:
        s.add(s.text("ILIR", 44, 192, 202, "D", CHALK, track=-8), s.text("HUSHI", 44, 367, 202, "D", CHALK, track=-8))
        s.add(s.text(HERO_LINES[0], 46, 414, 30, "B", CHALK))
        s.add(s.text(HERO_LINES[1] + " " + HERO_LINES[2], 46, 447, 29, "B", INK))
        s.add(f'<path d="M{tx - 22:.1f} {ty:.1f}H706" stroke="{CHALK}" stroke-width="3"/>')
        s.add(s.text("TIRANA", 698, ty - 1, 34, "D", CHALK, "end", 30))
        s.add(s.text("41.33° N, 19.82° E", 698, ty + 23, 21, "B", INK, "end"))
    s.save("hero-mobile.svg" if mobile else "hero.svg")


# ---------------------------------------------------------------- lineup

JERSEY = "M-13-31L-35-21L-28 2L-20-2V32H20V-2L28 2L35-21L13-31Q0-21-13-31Z"


def lineup(mobile):
    w, h = (480, 900) if mobile else (1000, 640)
    s = Svg(w, h, "My stack as a six-a-side team",
            "; ".join(f"{n} {name} ({cast})" for n, name, cast, *_ in SQUAD) + ". The ball travels from the database to the goal.")
    s.defs.append(f'<clipPath id="j"><path d="{JERSEY}"/></clipPath>')
    s.defs.append(f'<g id="kit"><g clip-path="url(#j)"><rect x="-36" y="-32" width="72" height="66" fill="{RED}"/>'
                  + "".join(f'<rect x="{x}" y="-32" width="9" height="66" fill="{INK}"/>' for x in (-31, -13, 4, 22))
                  + f'</g><path d="{JERSEY}" fill="none" stroke="{CHALK}" stroke-width="2.5" stroke-linejoin="round"/></g>')
    s.add(f'<rect width="{w}" height="{h}" rx="14" fill="{INK}"/>')
    line = f'fill="none" stroke="{CHALK}" stroke-opacity=".34" stroke-width="2.5"'
    if mobile:
        x0, y0, x1, y1 = 20, 112, 460, 812
        n = 7
        for i in range(n):
            if i % 2 == 0:
                s.add(f'<rect x="{x0}" y="{y0 + i * 100}" width="440" height="100" fill="{TURF}"/>')
        s.add(f'<g {line}><rect x="{x0}" y="{y0}" width="440" height="700"/><path d="M20 462H460M130 112V196H350V112M130 812V728H350V812"/>'
              f'<circle cx="240" cy="462" r="62"/></g>')
        s.add(f'<g class="net" stroke="{CHALK}" stroke-width="3" fill="none"><path d="M180 112V92H300V112"/>'
              f'<path d="M200 92V112M220 92V112M240 92V112M260 92V112M280 92V112M180 102H300" stroke-width="1" stroke-opacity=".6"/></g>')
        goal = (240, 101)
        s.add(s.text("THE STARTING SIX", 20, 56, 37, "D", CHALK, track=6))
        bar_y, bar_size, cx = 862, 23, 240
    else:
        x0, y0, x1, y1 = 34, 92, 956, 560
        step = (x1 - x0) / 8
        for i in range(0, 8, 2):
            s.add(f'<rect x="{x0 + i * step:.1f}" y="{y0}" width="{step:.1f}" height="{y1 - y0}" fill="{TURF}"/>')
        s.add(f'<g {line}><rect x="{x0}" y="{y0}" width="{x1 - x0}" height="{y1 - y0}"/>'
              f'<path d="M495 92V560M34 216H150V436H34M956 216H840V436H956"/><circle cx="495" cy="326" r="66"/></g>')
        s.add(f'<g class="net" stroke="{CHALK}" stroke-width="3" fill="none"><path d="M956 266H980V386H956"/>'
              f'<path d="M956 286H980M956 306H980M956 326H980M956 346H980M956 366H980M968 266V386" stroke-width="1" stroke-opacity=".6"/></g>')
        goal = (968, 326)
        s.add(s.text("THE STARTING SIX", 34, 62, 48, "D", CHALK, track=6))
        bar_y, bar_size, cx = 611, 29, 500

    # scoreboard: 0-0 until the ball goes in
    sx, sy, ss = (460, 55, 23) if mobile else (956, 58, 28)
    left, right = "UPTIME", "BUGS"
    rw, bw = s.width(right, ss), s.width("0", ss, "D") + 14
    xr = sx - rw - 12
    s.add(s.text(right, sx, sy, ss, "B", ASH, "end"))
    for i, (score, fixed) in enumerate((("0", True), (None, False))):
        bx = xr - bw - i * (bw + 4)
        s.add(f'<rect x="{bx:.1f}" y="{sy - ss}" width="{bw:.1f}" height="{ss + 8}" fill="{RED}"/>')
        mid = bx + bw / 2
        if fixed:
            s.add(s.text("0", mid, sy - 1, ss, "D", CHALK, "middle"))
        else:
            s.add(s.text("1", mid, sy - 1, ss, "D", CHALK, "middle", extra='class="one"'))
            s.add(s.text("0", mid, sy - 1, ss, "D", CHALK, "middle", extra='class="nil"'))
            xl = bx - 12
    s.add(s.text(left, xl, sy, ss, "B", ASH, "end"))

    # passing lanes
    pts = [p[4] if mobile else p[3] for p in SQUAD]
    foot = [(x + 34, y + 20) for x, y in pts]
    route = foot + [goal]
    s.add(f'<path d="M{"L".join(f"{x} {y}" for x, y in route)}" fill="none" stroke="{RED}" stroke-width="3" '
          f'stroke-dasharray="2 11" stroke-linecap="round"/>')

    slot, hold, total = 13, 7, 20
    for i, (num, name, cast, *_rest) in enumerate(SQUAD):
        x, y = pts[i]
        s.add(f'<g transform="translate({x} {y})"><g class="p{i}"><use href="#kit"/>'
              + s.text(str(num), 0, 17, 40, "D", CHALK, "middle",
                       extra=f'stroke="{INK}" stroke-width="190" stroke-linejoin="round" paint-order="stroke"') + "</g>"
              + s.halo(name, 0, 60, 30, CHALK) + s.halo(cast, 0, 82, 20, ASH) + "</g>")
        a = i * slot
        s.motion.append(f".p{i}{{animation:p{i} {total}s ease-out infinite}}@keyframes p{i}{{0%,{max(a - .1, 0):.1f}%{{transform:none}}"
                        f"{a + 1.5}%{{transform:translateY(-9px)}}{a + 4}%,100%{{transform:none}}}}")

    # ball
    bx, by = foot[4]
    s.css.append(f".b{{transform:translate({bx}px,{by}px)}}.c,.nil{{opacity:0}}")
    frames = []
    for i, (x, y) in enumerate(foot):
        frames.append(f"{i * slot}%,{i * slot + hold}%{{transform:translate({x}px,{y}px);opacity:1}}")
    gx, gy = goal
    frames.append(f"77%,95%{{transform:translate({gx}px,{gy}px);opacity:1}}97%{{transform:translate({gx}px,{gy}px);opacity:0}}"
                  f"97.1%{{transform:translate({foot[0][0]}px,{foot[0][1]}px);opacity:0}}100%{{transform:translate({foot[0][0]}px,{foot[0][1]}px);opacity:1}}")
    s.motion.append(f".b{{animation:b {total}s cubic-bezier(.3,.1,.3,1) infinite}}@keyframes b{{{''.join(frames)}}}")
    s.add(f'<g class="b"><circle r="10" fill="{CHALK}" stroke="{INK}" stroke-width="2"/>'
          f'<path d="M0-4.5L4.3-1.4L2.6 3.6H-2.6L-4.3-1.4Z" fill="{INK}"/></g>')

    # net bulge and score
    shift = "translateY(-5px)" if mobile else "translateX(6px)"
    s.motion.append(f".net{{animation:net {total}s ease-out infinite}}@keyframes net{{0%,76.5%,82%,100%{{transform:none}}78%{{transform:{shift}}}}}")
    s.motion.append(f".one{{animation:one {total}s step-end infinite}}.nil{{animation:nil {total}s step-end infinite}}"
                    "@keyframes one{0%{opacity:0}77%{opacity:1}97%,100%{opacity:0}}@keyframes nil{0%{opacity:1}77%{opacity:0}97%,100%{opacity:1}}")

    # commentary
    s.add(s.text(STILL, cx, bar_y, bar_size, "B", CHALK, "middle", extra='class="still"'))
    s.motion.append(".still{opacity:0}")
    for i, say in enumerate([p[5] for p in SQUAD] + [GOAL]):
        a, b = i * slot, (i + 1) * slot if i < 6 else 97
        if i == 5: b = 77
        if i == 6: a = 77
        s.add(s.text(say, cx, bar_y, bar_size, "B", CHALK, "middle", extra=f'class="c c{i}"'))
        head = "" if a == 0 else "0%{opacity:0}"
        s.motion.append(f".c{i}{{animation:c{i} {total}s step-end infinite}}@keyframes c{i}{{{head}{a}%{{opacity:1}}{b}%,100%{{opacity:0}}}}")
    s.save("lineup-mobile.svg" if mobile else "lineup.svg")


# ---------------------------------------------------------------- project cards

def icon(s, slug):
    """Small animated pictogram, centred on 0,0 in a box of about 100 by 90."""
    def bar(x, hgt, fill, cls="", delay=0):
        return (f'<rect class="{cls}" style="animation-delay:{delay:.2f}s" x="{x}" y="{-hgt / 2}" width="6" '
                f'height="{hgt}" rx="3" fill="{fill}"/>')
    bounce = ("{animation:%s 1.6s ease-in-out infinite;transform-box:fill-box;transform-origin:center}"
              "@keyframes %s{50%%{transform:scaleY(%s)}}")
    if slug == "climaider":  # the footprint ring shrinks around a leaf
        s.css.append(".r{stroke-dasharray:232;stroke-dashoffset:150}")
        s.motion.append(".r{animation:r 5s ease-in-out infinite}@keyframes r{0%,100%{stroke-dashoffset:30}55%,75%{stroke-dashoffset:190}}")
        return (f'<circle r="37" fill="none" stroke="{INK}" stroke-opacity=".3" stroke-width="9"/>'
                f'<circle class="r" r="37" fill="none" stroke="{INK}" stroke-width="9" stroke-linecap="round" transform="rotate(-90)"/>'
                f'<path d="M-13 16C-26-6-6-20 19-19C21 6 6 22-13 16Z" fill="{CHALK}"/><path d="M-19 23L6-6" stroke="{INK}" stroke-width="3.5" stroke-linecap="round"/>')
    if slug == "dealflow":  # an invoice gets paid
        s.motion.append(".o{animation:o 4s cubic-bezier(.3,0,.2,1) infinite}@keyframes o{0%{transform:translate(34px,-60px);opacity:0}"
                        "25%,80%{transform:none;opacity:1}100%{transform:none;opacity:0}}")
        return (f'<path d="M-34-40H18V40L9.300 33L.7 40L-8 33L-16.700 40L-25.300 33L-34 40Z" fill="{CHALK}"/>'
                f'<path d="M-24-24H8M-24-11H8M-24 2H-8" stroke="{INK}" stroke-width="5" stroke-linecap="round"/>'
                f'<g class="o"><circle cx="20" cy="16" r="20" fill="{INK}" stroke="{RED}" stroke-width="4"/>'
                f'<path d="M11 16L18 23L30 9" fill="none" stroke="{CHALK}" stroke-width="5" stroke-linecap="round" stroke-linejoin="round"/></g>')
    if slug == "gilded":  # blocks confirm one after another
        s.motion.append(f".k{{animation:k 3.6s ease infinite}}@keyframes k{{0%,40%,100%{{fill:{INK}}}12%,28%{{fill:{CHALK}}}}}")
        blocks = [(-34, 18), (0, -18), (34, 18)]
        return (f'<path d="M-34 18L0-18L34 18" fill="none" stroke="{INK}" stroke-width="6"/>' + "".join(
            f'<rect class="k" style="animation-delay:{i * .7}s" x="{x - 15}" y="{y - 15}" width="30" height="30" rx="5" '
            f'fill="{CHALK if i == 1 else INK}" stroke="{RED}" stroke-width="3"/>' for i, (x, y) in enumerate(blocks)))
    if slug == "buletin":  # long articles condense to a summary
        s.motion.append(".n{animation:n 5s ease-in-out infinite}@keyframes n{0%,15%,95%,100%{transform:none}45%,75%{transform:scaleX(.3)}}")
        return (f'<g transform="translate(-40 0)"><rect x="0" y="-38" width="80" height="17" rx="3" fill="{CHALK}"/>' + "".join(
            f'<rect class="n" style="animation-delay:{i * .15:.2f}s" y="{-11 + i * 14}" width="{wd}" height="7" rx="3.500" fill="{INK}"/>'
            for i, wd in enumerate((80, 72, 80, 54))) + "</g>")
    if slug == "voice-activator":  # the mic hears you
        s.motion.append(".v{animation:v 2.4s ease-out infinite}@keyframes v{0%,100%{opacity:.15}35%{opacity:1}}")
        arcs = "".join(f'<path class="v" style="animation-delay:{i * .3}s" d="M{sg * x}-{y}A{q} {q} 0 0 {1 if sg > 0 else 0} {sg * x} {y - 12}" '
                       f'fill="none" stroke="{INK}" stroke-width="6" stroke-linecap="round"/>'
                       for i, (x, y, q) in enumerate(((31, 20, 22), (43, 31, 36))) for sg in (1, -1))
        return (f'<rect x="-13" y="-40" width="26" height="48" rx="13" fill="{CHALK}"/>'
                f'<path d="M-22-4V-2A22 22 0 0 0 22-2V-4M0 20V36M-13 37H13" fill="none" stroke="{CHALK}" stroke-width="5.500" stroke-linecap="round"/>{arcs}')
    if slug == "voice-isolator":  # noise on the left, one clean voice on the right
        s.motion.append(".z" + bounce % ("z", "z", ".35") + ".y" + bounce % ("y", "y", ".6"))
        noise = "".join(bar(-50 + i * 10, hh, INK, "z", -i * .37) for i, hh in enumerate((34, 62, 22, 70)))
        clean = "".join(bar(12 + i * 10, hh, CHALK, "y", i * .15) for i, hh in enumerate((22, 48, 48, 22)))
        return noise + f'<path d="M0-42V42" stroke="{CHALK}" stroke-width="3" stroke-dasharray="1 8" stroke-linecap="round"/>' + clean
    if slug == "albania-map":
        s.motion.append(f".m{{animation:m 5.5s ease-out infinite}}@keyframes m{{0%,24%,100%{{fill:{INK}}}7%{{fill:{CHALK}}}}}")
        home = next(m for m in ALBANIA if m["tirana"])
        return f'<g transform="scale(.158) translate(-146 -326)">' + "".join(
            f'<path d="{m["d"]}" fill="{CHALK}"/>' if m["tirana"] else
            f'<path class="m" style="animation-delay:{math.dist((m["x"], m["y"]), (home["x"], home["y"])) / 150:.2f}s" d="{m["d"]}" fill="{INK}"/>'
            for m in ALBANIA) + "</g>"
    if slug == "coffee":
        s.motion.append(".s{animation:s 3s ease-in-out infinite}@keyframes s{0%{transform:translateY(8px);opacity:0}40%{opacity:1}100%{transform:translateY(-8px);opacity:0}}")
        steam = "".join(f'<path class="s" style="animation-delay:{i * .5}s" d="M{x}-20c-6-7 6-11 0-19" fill="none" stroke="{INK}" '
                        f'stroke-width="5" stroke-linecap="round"/>' for i, x in enumerate((-20, -4, 12)))
        return (f'<path d="M-32-8H24V16A20 20 0 0 1 4 36H-12A20 20 0 0 1-32 16Z" fill="{CHALK}"/>'
                f'<path d="M25 0H30A11 11 0 0 1 30 22H24" fill="none" stroke="{CHALK}" stroke-width="6"/>{steam}')
    if slug == "script":  # a tactics board: the run gets drawn, crosses stay beaten
        s.css.append(".t{stroke-dasharray:130}")
        s.motion.append(".t{animation:t 4s ease-in-out infinite}@keyframes t{0%{stroke-dashoffset:130}50%,90%{stroke-dashoffset:0}100%{stroke-dashoffset:0;opacity:0}}")
        cross = "".join(f'<path d="M{x - 7} {y - 7}l14 14m0-14l-14 14" stroke="{INK}" stroke-width="6" stroke-linecap="round"/>' for x, y in ((-26, -20), (14, 24)))
        return (f'{cross}<circle cx="-34" cy="28" r="8" fill="none" stroke="{CHALK}" stroke-width="5"/>'
                f'<path class="t" d="M-22 24C2 14-12-12 12-14S30-20 36-32" fill="none" stroke="{CHALK}" stroke-width="6" stroke-linecap="round"/>'
                f'<path d="M22-32L37-34L41-19" fill="none" stroke="{CHALK}" stroke-width="6" stroke-linecap="round" stroke-linejoin="round"/>')
    s.motion.append(".u{animation:u 1.2s step-end infinite}@keyframes u{50%{opacity:0}}")
    return (f'<path d="M-36-26L-8 0L-36 26" fill="none" stroke="{CHALK}" stroke-width="12" stroke-linecap="round" stroke-linejoin="round"/>'
            f'<rect class="u" x="4" y="17" width="36" height="11" rx="3" fill="{INK}"/>')


def card(slug, title, desc, tech, mobile):
    w, h, side = (480, 168, 112) if mobile else (1000, 136, 150)
    s = Svg(w, h + 10, title, f"{desc} {tech}.")  # 10 units of air below
    s.defs.append(f'<clipPath id="c"><rect width="{w}" height="{h}" rx="14"/></clipPath>')
    s.add(f'<g clip-path="url(#c)"><rect width="{w}" height="{h}" fill="{INK}"/><rect width="{side}" height="{h}" fill="{RED}"/>'
          f'<g transform="translate({side / 2} {h / 2}) scale({.82 if mobile else 1.08})">{icon(s, slug)}</g></g>')
    x, room = side + (18 if mobile else 28), w - side - (34 if mobile else 100)
    name = title.upper()
    size = min(38 if mobile else 46, room / s.width(name, 1, "D", 8))
    if mobile:
        lines, cur = [], ""
        for word in desc.split():
            trial = f"{cur} {word}".strip()
            if s.width(trial, 24) > room:
                lines.append(cur)
                cur = word
            else:
                cur = trial
        lines.append(cur)
        y = 50 if len(lines) == 2 else 62
        s.add(s.text(name, x, y, size, "D", CHALK, track=8))
        for i, ln in enumerate(lines):
            s.add(s.text(ln, x, y + 32 + i * 27, 24, "B", CHALK))
        s.add(s.text(tech, x, y + 34 + len(lines) * 27, 20, "B", ASH))
    else:
        s.add(s.text(name, x, 55, size, "D", CHALK, track=8), s.text(desc, x, 88, 27, "B", CHALK), s.text(tech, x, 115, 21, "B", ASH))
        s.add(f'<path d="M938 80L958 60M942 59H959V76" fill="none" stroke="#F0312B" stroke-width="5" stroke-linecap="round" stroke-linejoin="round"/>')
    s.save(f"card-{slug}{'-mobile' if mobile else ''}.svg")


def nav(i, slug, label, mobile):
    """One fifth of the button row. Gaps are baked in so five 20% images fill the width exactly."""
    total, h, gap = (480, 92, 8) if mobile else (1000, 66, 10)
    cell = total / 5
    bw = (total - 4 * gap) / 5
    s = Svg(round(cell), h, label, label)
    x = i * (bw + gap - cell)
    s.add(f'<rect x="{x:.2f}" width="{bw:.2f}" height="{h}" rx="{10 if mobile else 12}" fill="{INK}"/>')
    short = {"Book a call": "Call"}.get(label, label) if mobile else label
    size = 21 if mobile else 27
    tw = s.width(short, size)
    mark = 28
    if mobile:
        ix, iy, tx, ty = x + bw / 2, 34, x + bw / 2 - tw / 2, 76
    else:
        left = x + (bw - mark - 12 - tw) / 2
        ix, iy, tx, ty = left + mark / 2, h / 2, left + mark + 12, h / 2 + 9
    line = 'fill="none" stroke="#F0312B" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"'
    marks = {
        "website": f'<g {line}><circle r="12.500"/><ellipse rx="5.500" ry="12.500"/><path d="M-12 0H12"/></g>',
        "email": f'<g {line}><rect x="-14" y="-10" width="28" height="20" rx="3"/><path d="M-13-8L0 3L13-8"/></g>',
        "call": f'<g {line}><rect x="-12" y="-10" width="24" height="22" rx="3"/><path d="M-12-3H12M-6-14V-8M6-14V-8"/></g>',
        "linkedin": s.text("in", 0, 10, 34, "B", "#F0312B", "middle"),
        "x": s.text("@", 0, 8, 30, "B", "#F0312B", "middle"),
    }
    s.add(f'<g transform="translate({ix:.1f} {iy})">{marks[slug]}</g>', s.text(short, tx, ty, size, "B", CHALK))
    s.save(f"nav-{slug}{'-mobile' if mobile else ''}.svg")


def half(slug, big, small, mobile):
    w, h, size = (480, 70, 42) if mobile else (1000, 78, 52)
    s = Svg(w, h + 10, f"{big.capitalize()}: {small}", small)
    s.add(f'<rect width="{w}" height="{h}" rx="14" fill="{RED}"/>')
    base = h / 2 + size * .4
    pad = 20 if mobile else 34
    s.add(s.text(big, pad, base, size, "D", CHALK, track=8), s.text(small, w - pad, base - 3, 25 if mobile else 30, "B", INK, "end"))
    s.save(f"{slug}{'-mobile' if mobile else ''}.svg")


# ---------------------------------------------------------------- crowd

def volume(c):
    return 0 if c == 0 else 1 if c < 8 else 2 if c < 20 else 3 if c < 50 else 4


def nice(iso):
    d = dt.date.fromisoformat(iso)
    return f"{d.day} {d:%b}"


def crowd(cal, mobile):
    days = cal["days"]
    first = dt.date.fromisoformat(days[0][0])
    first -= dt.timedelta(days=(first.weekday() + 1) % 7)
    cells = [((dt.date.fromisoformat(d) - first).days, d, c) for d, c in days]
    weeks = cells[-1][0] // 7 + 1
    best_d, best_c = max(days, key=lambda x: x[1])
    active = sum(1 for _, c in days if c)
    run = longest = 0
    for _, c in days:
        run = run + 1 if c else 0
        longest = max(longest, run)
    facts = [(f"{active}", "days on the pitch"), (f"{longest}", "days, longest run"), (f"{best_c}", f"best day, {nice(best_d)}")]

    show = 26 if mobile else weeks
    w, h = (480, 470) if mobile else (1000, 420)
    s = Svg(w, h, f"Attendance: {cal['total']:,} contributions in the last year",
            f"A stadium crowd where each seat is one day. {active} active days, longest run {longest} days, best day {best_c} on {nice(best_d)}.")
    s.add(f'<rect width="{w}" height="{h}" rx="14" fill="{INK}"/>')
    pad, top = (22, 226) if mobile else (34, 176)
    pitch, row = (w - 2 * pad) / show, 26 if mobile else 27
    r = pitch * .25
    body = f"M{-pitch * .4:.1f} {r * 3.6:.1f}V{r * 2.2:.1f}Q{-pitch * .4:.1f} {r * 1.1:.1f} 0 {r * 1.1:.1f}Q{pitch * .4:.1f} {r * 1.1:.1f} {pitch * .4:.1f} {r * 2.2:.1f}V{r * 3.6:.1f}Z"
    for lv, col in enumerate(CROWD):
        if lv == 0:
            s.defs.append(f'<rect id="f0" x="{-pitch * .32:.1f}" y="{r * 1.2:.1f}" width="{pitch * .64:.1f}" height="{r * 2.2:.1f}" rx="2" fill="{col}"/>')
        else:
            s.defs.append(f'<g id="f{lv}" fill="{col}"><circle r="{r:.1f}"/><path d="{body}"/></g>')
    for i in range(7):
        y = top + i * row + r * 3.6 + 1.5
        s.add(f'<path d="M{pad} {y:.1f}H{w - pad}" stroke="#3A2C28" stroke-width="1.5"/>')
    cols, months, seen = {}, [], None
    for idx, d, c in cells:
        wk = idx // 7 - (weeks - show)
        if wk < 0:
            continue
        cols.setdefault(wk, []).append((idx % 7, c))
        if idx % 7 == 0 and d[:7] != seen:
            seen = d[:7]
            months.append((wk, dt.date.fromisoformat(d).strftime("%b")))
    for wk, people in sorted(cols.items()):
        x = pad + (wk + .5) * pitch
        fans = "".join(f'<use href="#f{volume(c)}" y="{top + r_ * row}"/>' for r_, c in people if c)
        seats = "".join(f'<use href="#f0" y="{top + r_ * row}"/>' for r_, c in people if not c)
        s.add(f'<g transform="translate({x:.1f} 0)">{seats}<g class="w" style="animation-delay:{wk * 2.6 / show:.2f}s">{fans}</g></g>')
    s.motion.append(".w{animation:w 6s ease-in-out infinite}@keyframes w{0%,13%,100%{transform:none}6%{transform:translateY(-10px)}}")
    if len(months) > 1 and months[1][0] - months[0][0] < 3:
        months.pop(0)
    prev = -9
    for wk, m in months:
        if wk - prev >= 3 and wk <= show - 2:
            s.add(s.text(m, pad + wk * pitch, top + 7 * row + 12, 20, "B", ASH))
            prev = wk
    num = f"{cal['total']:,}"
    if mobile:
        s.add(s.text(num, 22, 112, 116, "D", CHALK, track=-6))
        nw = s.width(num, 116, "D", -6)
        s.add(s.text("contributions", 22 + nw + 14, 78, 26, "B", CHALK), s.text("in the last year", 22 + nw + 14, 108, 26, "B", CHALK))
        for i, (a, b) in enumerate(facts):
            x = 22 + i * 152
            s.add(s.text(a, x, 162, 34, "D", RED), s.text(b, x, 186, 19, "B", ASH))
        s.add(s.text("Each seat is one day, last 26 weeks. Brighter shirt, busier day.", 22, 452, 18, "B", ASH))
    else:
        s.add(s.text(num, 34, 128, 128, "D", CHALK, track=-6))
        nw = s.width(num, 128, "D", -6)
        s.add(s.text("contributions", 34 + nw + 18, 92, 30, "B", CHALK), s.text("in the last year", 34 + nw + 18, 126, 30, "B", CHALK))
        for i, (a, b) in enumerate(facts):
            x = 560 + i * 144
            s.add(s.text(a, x, 92, 46, "D", "#F0312B"), s.text(b, x, 126, 21, "B", ASH))
        s.add(s.text("Each seat is one day. Brighter shirt, busier day. Empty seat, day off.", 34, 406, 20, "B", ASH))
    s.save("crowd-mobile.svg" if mobile else "crowd.svg")


# ---------------------------------------------------------------- data

def fetch():
    query = """query($login:String!){user(login:$login){contributionsCollection{contributionCalendar{
      totalContributions weeks{contributionDays{date contributionCount}}}}}}"""
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": query, "variables": {"login": LOGIN}}).encode(),
        headers={"Authorization": f"Bearer {os.environ['GITHUB_TOKEN']}", "User-Agent": LOGIN})
    with urllib.request.urlopen(req, timeout=30) as res:
        payload = json.load(res)
    if payload.get("errors") or not payload["data"]["user"]:
        sys.exit(f"GitHub API error: {payload}")  # keep yesterday's crowd rather than drawing an empty one
    return parse(payload)


def parse(payload):
    c = payload["data"]["user"]["contributionsCollection"]["contributionCalendar"]
    return {"total": c["totalContributions"],
            "days": [[d["date"], d["contributionCount"]] for wk in c["weeks"] for d in wk["contributionDays"]]}


def main():
    path = DATA / "calendar.json"
    if "--fetch" in sys.argv:
        path.write_text(json.dumps(fetch(), separators=(",", ":")), encoding="utf-8")
    cal = json.loads(path.read_text(encoding="utf-8"))
    for mobile in (False, True):
        hero(mobile)
        lineup(mobile)
        crowd(cal, mobile)
        for c in CARDS:
            card(*c, mobile)
        for i, c in enumerate(NAV):
            nav(i, *c, mobile)
        for c in HALVES:
            half(*c, mobile)


if __name__ == "__main__":
    main()
