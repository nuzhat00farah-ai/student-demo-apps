"""
HabitQuest - a trail log for daily habits (Streamlit).

One long page, no sidebar and no tabs:
  Basecamp   a printed-style mountain poster where a hiker climbs as you level up
  01 Check-in   pick a day from the week strip, then tick off the stops along the zig-zag trail
  02 Season map   16-week activity grid, weekly completion, 30-day habit scoreboard
  03 Patches   8 milestone patches to earn

Also: Pip, an ink-outlined companion who changes mood and grows as you level up;
XP (10 per check-in, +25 for a perfect day); streaks; sample data on first run.
Everything is saved in habits.json. All artwork is drawn in code (SVG).

Run with:  python -m streamlit run app.py
"""

import json
import math
import random
import uuid
from datetime import date, timedelta
from html import escape
from pathlib import Path

import altair as alt
import pandas as pd
import streamlit as st

DATA_FILE = Path(__file__).parent / "habits.json"

XP_PER_CHECKIN = 10
XP_PERFECT_DAY = 25
TITLES = ["Rookie", "Explorer", "Challenger", "Warrior", "Champion", "Master", "Legend"]
PIP_STAGES = ["Sprout", "Scout", "Climber", "Guardian", "Legend"]
WEEKDAYS = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]

INK = "#1F2A24"
ACCENT = "#3E8E63"
CLAY = "#C2603E"

# Muted, earthy colours for habits
HABIT_COLORS = {
    "Moss": "#5B8C5A", "Clay": "#C2603E", "Ochre": "#D9A441", "Blue": "#4F7CAC",
    "Plum": "#8A5A83", "Teal": "#3F8F8B", "Rose": "#C9748A", "Slate": "#5A6470",
}


# ---------- Styling ----------

CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Fraunces:opsz,wght@9..144,500;9..144,700&family=IBM+Plex+Mono:wght@400;500&display=swap');
:root { --accent: #3E8E63; --clay: #C2603E; --rule: color-mix(in srgb, currentColor 22%, transparent); }
footer { visibility: hidden; }
.block-container { padding-top: 3rem; max-width: 1120px; }

/* Typography: serif for headings, mono for small labels */
h1, h2, h3, .serif { font-family: 'Fraunces', Georgia, 'Times New Roman', serif !important; font-weight: 600 !important; letter-spacing: -0.01em; }
.mono, .trail-note, .streak small, .daycap { font-family: 'IBM Plex Mono', ui-monospace, Menlo, Consolas, monospace; }
.mono { font-size: 0.72rem; letter-spacing: 0.12em; text-transform: uppercase; opacity: 0.65; }

/* Colours use 'inherit' or transparency, so it works in light and dark mode */
.scene { border: 1px solid var(--rule); border-radius: 6px; overflow: hidden; }
.scene svg { display: block; width: 100%; height: auto; }

.strip { display: flex; flex-wrap: wrap; border: 1px solid var(--rule); border-top: 0; border-radius: 0 0 6px 6px; margin-bottom: 1.4rem; }
.strip .cell { flex: 1 1 140px; padding: 0.8rem 1.1rem; border-left: 1px solid var(--rule); }
.strip .cell:first-child { border-left: 0; }
.strip .val { font-family: 'Fraunces', Georgia, serif; font-size: 1.55rem; font-weight: 600; line-height: 1.2; }
.strip .sub { font-size: 0.78rem; opacity: 0.6; }

.note { border-left: 3px solid var(--accent); padding: 0.5rem 0.9rem; margin-bottom: 1.2rem; font-size: 0.92rem;
        background: color-mix(in srgb, currentColor 6%, transparent); }

.section { display: flex; align-items: baseline; gap: 0.9rem; border-bottom: 1px solid var(--rule); padding-bottom: 0.45rem; margin: 2.4rem 0 1.2rem; }
.section .sec-no { font-family: 'IBM Plex Mono', ui-monospace, monospace; color: var(--clay); font-size: 0.95rem; }
.section h2 { margin: 0 !important; padding: 0 !important; font-size: 1.9rem; }
.section .sec-sub { margin-left: auto; font-size: 0.85rem; opacity: 0.6; }

.pipbox { display: flex; align-items: center; gap: 1.6rem; border: 1px solid var(--rule); border-radius: 10px; padding: 0.9rem 1.6rem; }
.pipbox svg { width: 128px; height: 128px; flex-shrink: 0; }
.pipbox .say { font-family: 'Fraunces', Georgia, serif; font-style: italic; font-size: 1.5rem; line-height: 1.3; margin: 0.3rem 0 0.8rem; }
.bar-wrap { background: color-mix(in srgb, currentColor 14%, transparent); border-radius: 3px; height: 7px; overflow: hidden; margin-bottom: 0.4rem; }
.bar-fill { height: 100%; background: var(--accent); }

.daycap { text-align: center; font-size: 0.72rem; opacity: 0.6; margin-top: -0.35rem; }

/* The zig-zag trail: a dashed rail down the middle, a node on every row */
.st-key-trail { gap: 0 !important; }
[class*="st-key-row_"] { position: relative; padding: 0.6rem 0; gap: 0 !important;
    background-image: linear-gradient(to bottom, color-mix(in srgb, currentColor 45%, transparent) 55%, transparent 55%);
    background-size: 3px 12px; background-repeat: repeat-y; background-position: 50% 0; }
[class*="st-key-row_"]::before { content: ""; position: absolute; left: 50%; top: 50%; width: 28px; height: 28px; margin: -14px 0 0 -14px;
    border-radius: 50%; border: 3px solid var(--c, #5B8C5A); box-sizing: border-box; z-index: 2; }
[class*="st-key-row_"]::after { position: absolute; left: 50%; top: 50%; transform: translate(-50%, -54%); color: #fff;
    font-weight: 700; font-size: 15px; z-index: 3; }

.stop { display: flex; align-items: center; gap: 0.9rem; }
[data-testid="stCheckbox"] { margin-top: 0.5rem; }
.stop .mono-badge { --c: #5B8C5A; width: 2.4rem; height: 2.4rem; border-radius: 50%; border: 2px solid var(--c); color: var(--c);
    display: flex; align-items: center; justify-content: center; flex-shrink: 0;
    font-family: 'Fraunces', Georgia, serif; font-weight: 700; font-size: 1.1rem; }
.stop .h-name { font-weight: 600; font-size: 1.08rem; }
.side-note { padding: 0 0.4rem; }
.side-note .streak { font-family: 'Fraunces', Georgia, serif; font-weight: 600; font-size: 1.1rem; }
.trail .dot { display: inline-block; width: 0.6rem; height: 0.6rem; border-radius: 50%; margin: 0 0.14rem; }
.trail-note { font-size: 0.68rem; opacity: 0.6; letter-spacing: 0.05em; text-transform: uppercase; }

.patch { text-align: center; padding: 0.2rem 0.1rem 0.6rem; }
.patch svg { width: 96px; height: 96px; }
.patch .p-name { font-family: 'Fraunces', Georgia, serif; font-weight: 600; margin-top: 0.2rem; font-size: 0.95rem; }
.patch .p-desc { font-size: 0.74rem; opacity: 0.7; line-height: 1.3; }
.patch.locked .p-name, .patch.locked .p-desc { opacity: 0.4; }

.empty { text-align: center; padding: 1.5rem 1rem; }
.empty svg { width: 250px; max-width: 70%; height: auto; }
.footer-note { margin-top: 2.5rem; text-align: center; }

/* Buttons: filled green for the chosen one, outlined for the rest */
[data-testid="stBaseButton-primary"], [data-testid$="FormSubmit"] { background: var(--accent) !important; color: #fff !important; border: 0 !important; border-radius: 6px; font-weight: 600; }
[data-testid="stBaseButton-secondary"] { background: transparent; border: 1px solid var(--rule); border-radius: 6px; font-weight: 600; }
[data-testid="stBaseButton-secondary"]:hover { border-color: var(--accent); color: var(--accent); }
[data-testid="stCheckbox"] label[data-selected="true"] > div:has(> svg) { background-color: var(--accent) !important; border-color: var(--accent) !important; }
</style>
"""


# ---------- Artwork (all drawn in code) ----------

PIP_BODY = ["#A8CBA2", "#9CC3DE", "#C5B3E0", "#EBAFB3", "#EBC873"]


def pip_group(level, mood):
    """Pip, drawn with ink outlines on a 200 x 200 canvas. Mood: 'sleepy', 'happy' or 'ecstatic'."""
    body = PIP_BODY[min((level - 1) // 2, 4)]
    s = f'stroke="{INK}" stroke-width="3.5" stroke-linejoin="round" stroke-linecap="round"'
    thin = f'stroke="{INK}" stroke-width="2.5" stroke-linejoin="round" stroke-linecap="round"'
    cream = "#FFFBEF"
    g = []
    if level >= 10:   # dotted halo
        g.append('<circle cx="100" cy="112" r="92" fill="none" stroke="#D9A441" stroke-width="3" stroke-dasharray="2 9" stroke-linecap="round"/>')
    if level >= 8:    # wings
        g.append(f'<ellipse cx="32" cy="104" rx="30" ry="13" transform="rotate(-28 32 104)" fill="{cream}" {s}/>')
        g.append(f'<ellipse cx="168" cy="104" rx="30" ry="13" transform="rotate(28 168 104)" fill="{cream}" {s}/>')
    g.append(f'<ellipse cx="100" cy="183" rx="50" ry="7" fill="{INK}" opacity="0.14"/>')
    g.append(f'<ellipse cx="74" cy="172" rx="17" ry="9" fill="{body}" {s}/><ellipse cx="126" cy="172" rx="17" ry="9" fill="{body}" {s}/>')
    g.append(f'<polygon points="48,72 54,38 80,62" fill="{body}" {s}/><polygon points="152,72 146,38 120,62" fill="{body}" {s}/>')
    g.append('<polygon points="57,65 59,49 71,60" fill="#F2C7C7"/><polygon points="143,65 141,49 129,60" fill="#F2C7C7"/>')
    g.append(f'<ellipse cx="42" cy="122" rx="11" ry="19" transform="rotate(22 42 122)" fill="{body}" {s}/>')
    g.append(f'<ellipse cx="158" cy="122" rx="11" ry="19" transform="rotate(-22 158 122)" fill="{body}" {s}/>')
    g.append(f'<ellipse cx="100" cy="112" rx="62" ry="58" fill="{body}" {s}/>')
    g.append(f'<ellipse cx="100" cy="134" rx="37" ry="30" fill="{cream}" opacity="0.92"/>')
    if level >= 4:    # scarf
        g.append(f'<path d="M50 134 Q100 160 150 134 L148 148 Q100 176 52 148 Z" fill="{CLAY}" {thin}/>')
        g.append(f'<rect x="120" y="145" width="15" height="28" rx="4" fill="#A94E31" transform="rotate(-12 128 150)" {thin}/>')

    if mood == "ecstatic":
        g.append(f'<path d="M66 100 Q78 86 90 100" stroke="{INK}" stroke-width="4.5" fill="none" stroke-linecap="round"/>')
        g.append(f'<path d="M110 100 Q122 86 134 100" stroke="{INK}" stroke-width="4.5" fill="none" stroke-linecap="round"/>')
        g.append(f'<path d="M82 114 Q100 142 118 114 Z" fill="#7A2E2E" {thin}/>')
        g.append('<circle cx="64" cy="116" r="7" fill="#E58C8C" opacity="0.65"/><circle cx="136" cy="116" r="7" fill="#E58C8C" opacity="0.65"/>')
        for x, y in ((22, 46), (172, 40), (178, 140)):
            g.append(f'<path d="M{x} {y - 9} V{y + 9} M{x - 9} {y} H{x + 9}" stroke="{INK}" stroke-width="3" stroke-linecap="round"/>')
    elif mood == "happy":
        g.append(f'<circle cx="78" cy="99" r="5.5" fill="{INK}"/><circle cx="122" cy="99" r="5.5" fill="{INK}"/>')
        g.append(f'<path d="M86 118 Q100 132 114 118" stroke="{INK}" stroke-width="4" fill="none" stroke-linecap="round"/>')
        g.append('<circle cx="64" cy="114" r="7" fill="#E58C8C" opacity="0.6"/><circle cx="136" cy="114" r="7" fill="#E58C8C" opacity="0.6"/>')
    else:
        g.append(f'<path d="M66 100 Q78 109 90 100" stroke="{INK}" stroke-width="4.5" fill="none" stroke-linecap="round"/>')
        g.append(f'<path d="M110 100 Q122 109 134 100" stroke="{INK}" stroke-width="4.5" fill="none" stroke-linecap="round"/>')
        g.append(f'<ellipse cx="100" cy="124" rx="5" ry="3.5" fill="{INK}" opacity="0.8"/>')
        g.append(f'<text x="150" y="58" font-size="22" font-weight="700" font-family="Fraunces, Georgia, serif" fill="{INK}" opacity="0.6">z</text>')
        g.append(f'<text x="166" y="40" font-size="15" font-weight="700" font-family="Fraunces, Georgia, serif" fill="{INK}" opacity="0.45">z</text>')

    if level >= 6:    # crown
        g.append(f'<polygon points="74,60 78,32 91,47 100,26 109,47 122,32 126,60" fill="#E6BC5C" {thin}/>')
        g.append(f'<circle cx="100" cy="50" r="4" fill="{CLAY}"/>')
    elif level >= 2:  # sprout
        g.append('<path d="M100 56 Q100 46 100 37" stroke="#3F6B55" stroke-width="4" fill="none" stroke-linecap="round"/>')
        g.append(f'<ellipse cx="90" cy="34" rx="11" ry="6" transform="rotate(-30 90 34)" fill="#7EAD72" {thin}/>')
        g.append(f'<ellipse cx="111" cy="32" rx="11" ry="6" transform="rotate(30 111 32)" fill="#9CC98F" {thin}/>')
    return "".join(g)


TRAIL = [(60, 278), (150, 262), (240, 276), (330, 250), (420, 262), (500, 228),
         (580, 242), (650, 200), (715, 214), (770, 160), (820, 120), (860, 76)]
PINES = [(20, 288, 1.0), (70, 294, 1.2), (210, 290, 0.9), (300, 292, 1.1), (390, 286, 0.9), (470, 290, 1.0),
         (560, 288, 1.2), (640, 284, 0.9), (700, 276, 0.8), (895, 276, 1.1), (935, 264, 1.3), (972, 274, 1.0)]


def pine(x, y, s):
    return (f'<rect x="{x - 2 * s:.1f}" y="{y}" width="{4 * s:.1f}" height="{7 * s:.1f}" fill="#3A2A20"/>'
            f'<polygon points="{x},{y - 42 * s:.1f} {x - 13 * s:.1f},{y - 19 * s:.1f} {x + 13 * s:.1f},{y - 19 * s:.1f}" fill="#1E3A2F"/>'
            f'<polygon points="{x},{y - 30 * s:.1f} {x - 17 * s:.1f},{y} {x + 17 * s:.1f},{y}" fill="#1E3A2F"/>')


def trail_position(level, fraction):
    """Where the hiker stands on the trail for a given level and progress to the next level."""
    progress = min(1.0, ((level - 1) + fraction) / (len(TRAIL) - 1))
    pos = progress * (len(TRAIL) - 1)
    i = min(int(pos), len(TRAIL) - 2)
    t = pos - i
    (x1, y1), (x2, y2) = TRAIL[i], TRAIL[i + 1]
    return x1 + (x2 - x1) * t, y1 + (y2 - y1) * t


def scene_svg(level, xp, mood):
    """A flat, print-style poster of a mountain trail. Pip stands where your level is."""
    start, nxt = level_start(level), level_start(level + 1)
    fraction = (xp - start) / (nxt - start)
    px, py = trail_position(level, fraction)

    pines = "".join(pine(*p) for p in PINES)
    path = " ".join(f"{x},{y}" for x, y in TRAIL)
    marks = "".join(
        f'<circle cx="{x}" cy="{y}" r="5.5" fill="{CLAY if i < level else "#FAF6EA"}" stroke="{INK}" stroke-width="1.6"/>'
        f'<text x="{x}" y="{y - 11}" font-size="11" text-anchor="middle" fill="#FAF6EA" stroke="{INK}" stroke-width="3" '
        f'paint-order="stroke" font-family="IBM Plex Mono, monospace">{i + 1}</text>'
        for i, (x, y) in enumerate(TRAIL)
    )
    fx, fy = TRAIL[-1]
    serif = 'font-family="Fraunces, Georgia, serif"'
    mono = 'font-family="IBM Plex Mono, ui-monospace, monospace"'
    return (
        '<svg viewBox="0 0 1000 300" role="img" aria-label="Mountain trail showing your level progress">'
        '<rect width="1000" height="300" fill="#F1E8D4"/>'
        '<circle cx="440" cy="150" r="46" fill="#D9774F"/>'
        '<polygon points="0,300 0,190 90,120 170,185 260,110 360,190 450,130 540,200 640,120 740,190 860,50 960,170 1000,140 1000,300" fill="#BFCDB0"/>'
        '<polygon points="860,50 832,88 846,80 860,94 874,80 888,88" fill="#FAF6EA"/>'
        '<polygon points="0,300 0,232 110,172 210,226 320,162 430,232 540,176 650,236 760,172 860,232 1000,192 1000,300" fill="#86A786"/>'
        '<path d="M0 300 L0 264 Q150 236 300 262 T600 258 T1000 250 L1000 300 Z" fill="#2C4B3D"/>'
        f'{pines}'
        f'<polyline points="{path}" fill="none" stroke="#FAF6EA" stroke-width="3.5" stroke-dasharray="1 9" stroke-linecap="round" stroke-linejoin="round"/>'
        f'{marks}'
        f'<line x1="{fx}" y1="{fy}" x2="{fx}" y2="{fy - 42}" stroke="{INK}" stroke-width="3"/>'
        f'<polygon points="{fx},{fy - 42} {fx + 34},{fy - 32} {fx},{fy - 22}" fill="{CLAY}" stroke="{INK}" stroke-width="2" stroke-linejoin="round"/>'
        f'<ellipse cx="{px:.1f}" cy="{py:.1f}" rx="13" ry="3.5" fill="{INK}" opacity="0.3"/>'
        f'<g transform="translate({px - 26:.1f} {py - 47:.1f}) scale(0.26)">{pip_group(level, mood)}</g>'
        f'<text x="36" y="66" {serif} font-size="42" font-weight="700" fill="{INK}">HabitQuest</text>'
        f'<text x="38" y="90" {serif} font-size="16" font-style="italic" fill="{INK}">A trail log for daily habits.</text>'
        f'<text x="38" y="128" {mono} font-size="13" letter-spacing="2" fill="{INK}">LEVEL {level} · {title_for(level).upper()}</text>'
        f'<text x="38" y="148" {mono} font-size="12" fill="{INK}" opacity="0.85">{xp:,} XP · {nxt - xp:,} to level {level + 1}</text>'
        f'<rect x="38" y="158" width="236" height="6" rx="3" fill="{INK}" opacity="0.15"/>'
        f'<rect x="38" y="158" width="{236 * fraction:.0f}" height="6" rx="3" fill="{CLAY}"/>'
        '</svg>'
    )



PATCH_FACE = {
    "First Step": ("1", "check-in", "#CFE3C8"), "On Fire": ("7", "day streak", "#F0C9B6"),
    "Perfect Day": ("100%", "one day", "#F3E1AE"), "Perfect Week": ("7\u00d7", "perfect", "#C9DAEA"),
    "Century": ("100", "check-ins", "#E2D2EA"), "Unstoppable": ("30", "day streak", "#F0C9B6"),
    "Collector": ("5", "habits", "#CFE3C8"), "Royalty": ("L5", "level", "#F3E1AE"),
}


def patch_html(name, description, unlocked):
    big, small, fill = PATCH_FACE[name]
    if unlocked:
        ring = f'<circle cx="50" cy="50" r="46" fill="{fill}" stroke="{INK}" stroke-width="2.5"/>' \
               f'<circle cx="50" cy="50" r="39" fill="none" stroke="{INK}" stroke-width="1.2" stroke-dasharray="2 3"/>'
        body = (f'<text x="50" y="56" text-anchor="middle" font-size="26" font-weight="700" fill="{INK}" '
                f'font-family="Fraunces, Georgia, serif">{big}</text>'
                f'<text x="50" y="72" text-anchor="middle" font-size="8" letter-spacing="1.2" fill="{INK}" '
                f'font-family="IBM Plex Mono, monospace">{small.upper()}</text>')
    else:
        ring = '<circle cx="50" cy="50" r="46" fill="none" stroke="currentColor" stroke-width="2" stroke-dasharray="4 4" opacity="0.4"/>'
        body = ('<text x="50" y="58" text-anchor="middle" font-size="22" fill="currentColor" opacity="0.35" '
                'font-family="Fraunces, Georgia, serif">?</text>')
    return (f'<div class="patch {"" if unlocked else "locked"}"><svg viewBox="0 0 100 100">{ring}{body}</svg>'
            f'<div class="p-name">{name}</div><div class="p-desc">{description}</div></div>')


def tent_svg():
    return (
        '<svg viewBox="0 0 260 170" role="img" aria-label="A tent and a campfire">'
        f'<ellipse cx="130" cy="152" rx="115" ry="9" fill="{INK}" opacity="0.14"/>'
        f'<polygon points="130,32 42,148 218,148" fill="#86A786" stroke="{INK}" stroke-width="3" stroke-linejoin="round"/>'
        f'<polygon points="130,76 104,148 156,148" fill="#2C4B3D" stroke="{INK}" stroke-width="3" stroke-linejoin="round"/>'
        f'<line x1="130" y1="32" x2="130" y2="14" stroke="{INK}" stroke-width="3"/>'
        f'<polygon points="130,14 152,20 130,27" fill="{CLAY}" stroke="{INK}" stroke-width="2.5" stroke-linejoin="round"/>'
        f'<polygon points="192,148 204,118 216,148" fill="#D9A441" stroke="{INK}" stroke-width="2.5" stroke-linejoin="round"/>'
        f'<rect x="184" y="147" width="40" height="6" rx="3" fill="#3A2A20"/></svg>'
    )



# ---------- Levels ----------

def level_start(level):
    """XP needed to reach a level: 0, 120, 360, 720, ... (each level takes a bit longer)."""
    return 60 * level * (level - 1)


def level_from_xp(xp):
    return int((1 + math.sqrt(1 + xp / 15)) / 2)


def title_for(level):
    return TITLES[min((level - 1) // 2, len(TITLES) - 1)]


# ---------- Demo data ----------

DEMO_HABITS = [
    ("Exercise", "", "Clay", 0.60),
    ("Study 1 hour", "", "Blue", 0.70),
    ("Drink 2L water", "", "Teal", 0.85),
    ("Meditate", "", "Moss", 0.50),
    ("Sleep by 11pm", "", "Plum", 0.55),
    ("Practice Python", "", "Ochre", 0.75),
]


def make_demo_data():
    """15 weeks of believable history that gets a little better over time (same every run)."""
    rng = random.Random(7)
    today = date.today()
    days = 105
    start = today - timedelta(days=days - 1)
    habits = [
        {"id": f"h{i + 1}", "name": n, "emoji": e, "color": HABIT_COLORS[c], "created": start.isoformat()}
        for i, (n, e, c, _) in enumerate(DEMO_HABITS)
    ]
    log = {}
    for offset in range(days):
        day = start + timedelta(days=offset)
        ago = (today - day).days
        done = []
        for i, (_, _, _, base) in enumerate(DEMO_HABITS):
            chance = min(0.95, base + 0.2 * offset / days)
            hit = rng.random() < chance
            if ago == 0:
                hit = i in (0, 2)                      # today is half-done, so you can try it
            elif i in (2, 5) and ago <= 9:
                hit = True                             # water and Python: a long streak to show off
            if hit:
                done.append(habits[i]["id"])
        if done:
            log[day.isoformat()] = done
    return {"habits": habits, "log": log, "demo": True}


# ---------- Saving and loading ----------

def load_data():
    """Read the JSON file. The very first time, create it with demo data."""
    if DATA_FILE.exists():
        try:
            return json.loads(DATA_FILE.read_text())
        except json.JSONDecodeError:
            pass
    data = make_demo_data()
    save_data(data)
    return data


def save_data(data):
    DATA_FILE.write_text(json.dumps(data, indent=1))


# ---------- The game logic ----------

def active_habits(habits, day):
    """Habits that already existed on a given day."""
    return [h for h in habits if h["created"] <= day.isoformat()]


def current_streak(done_days, today):
    """Days in a row up to today (or up to yesterday if today isn't done yet)."""
    day = today if today in done_days else today - timedelta(days=1)
    count = 0
    while day in done_days:
        count += 1
        day -= timedelta(days=1)
    return count


def best_streak(done_days):
    best = run = 0
    previous = None
    for day in sorted(done_days):
        run = run + 1 if previous and day - previous == timedelta(days=1) else 1
        best = max(best, run)
        previous = day
    return best


def compute_stats(data, today):
    """Everything the dashboard needs, calculated from the habits and the log."""
    habits, log = data["habits"], data["log"]
    done = {h["id"]: set() for h in habits}
    for day_str, ids in log.items():
        for habit_id in ids:
            if habit_id in done:
                done[habit_id].add(date.fromisoformat(day_str))

    fractions, perfect_days, run, best_run = {}, 0, 0, 0
    if habits:
        day = min(date.fromisoformat(h["created"]) for h in habits)
        while day <= today:
            active = active_habits(habits, day)
            if active:
                finished = sum(1 for h in active if day in done[h["id"]])
                fractions[day] = finished / len(active)
                if finished == len(active):
                    perfect_days += 1
                    run += 1
                    best_run = max(best_run, run)
                else:
                    run = 0
            day += timedelta(days=1)

    total = sum(len(days) for days in done.values())
    xp = total * XP_PER_CHECKIN + perfect_days * XP_PERFECT_DAY
    return {
        "done": done,
        "fractions": fractions,
        "total": total,
        "perfect_days": perfect_days,
        "best_perfect_run": best_run,
        "xp": xp,
        "level": level_from_xp(xp),
        "streaks": {h["id"]: current_streak(done[h["id"]], today) for h in habits},
        "bests": {h["id"]: best_streak(done[h["id"]]) for h in habits},
    }


def badges(stats, habits):
    best = max(stats["bests"].values(), default=0)
    return [
        ("", "First Step", "Complete your first habit", stats["total"] >= 1),
        ("", "On Fire", "Reach a 7-day streak", best >= 7),
        ("", "Perfect Day", "Finish every habit in one day", stats["perfect_days"] >= 1),
        ("", "Perfect Week", "7 perfect days in a row", stats["best_perfect_run"] >= 7),
        ("", "Century", "100 total check-ins", stats["total"] >= 100),
        ("", "Unstoppable", "Reach a 30-day streak", best >= 30),
        ("", "Collector", "Track 5 habits at once", len(habits) >= 5),
        ("", "Royalty", "Reach level 5", stats["level"] >= 5),
    ]


def on_toggle(habit_id, day_str, key):
    """Runs when a checkbox is ticked or unticked: save it and check for celebrations."""
    today = date.today()
    data = load_data()
    before = compute_stats(data, today)

    ids = set(data["log"].get(day_str, []))
    ids.add(habit_id) if st.session_state[key] else ids.discard(habit_id)
    if ids:
        data["log"][day_str] = sorted(ids)
    else:
        data["log"].pop(day_str, None)
    save_data(data)

    after = compute_stats(data, today)
    day = date.fromisoformat(day_str)
    if st.session_state[key]:
        if after["perfect_days"] > before["perfect_days"]:
            st.session_state["celebrate"] = f"Perfect day. +{XP_PERFECT_DAY} bonus XP"
        if after["level"] > before["level"]:
            st.session_state["celebrate"] = f"Level up. You are now level {after['level']}"


# ---------- Charts ----------

def heatmap_chart(fractions, today):
    monday = today - timedelta(days=today.weekday())
    first = monday - timedelta(weeks=15)
    rows, day = [], first
    while day <= today:
        fraction = fractions.get(day, 0)
        level = 0 if fraction == 0 else 1 if fraction < 0.34 else 2 if fraction < 0.67 else 3 if fraction < 1 else 4
        rows.append({
            "week": (day - timedelta(days=day.weekday())).isoformat(),
            "weekday": WEEKDAYS[day.weekday()],
            "level": level,
            "day": day.strftime("%a %d %b"),
            "completed": f"{fraction:.0%}",
        })
        day += timedelta(days=1)

    return (
        alt.Chart(pd.DataFrame(rows))
        .mark_rect(cornerRadius=2)
        .encode(
            x=alt.X("week:O", axis=None, scale=alt.Scale(paddingInner=0.12)),
            y=alt.Y("weekday:O", sort=WEEKDAYS, title=None, axis=alt.Axis(labelAngle=0, ticks=False, domain=False),
                    scale=alt.Scale(paddingInner=0.12)),
            color=alt.Color("level:O", legend=None, scale=alt.Scale(
                domain=[0, 1, 2, 3, 4],
                range=["#94A3B833", "#CFE3C8", "#9CC59A", "#5B8C5A", "#2F5D46"])),
            tooltip=["day", "completed"],
        )
        .properties(height=230)
    )


def weekly_chart(fractions, today):
    monday = today - timedelta(days=today.weekday())
    rows = []
    for weeks_ago in range(7, -1, -1):
        start = monday - timedelta(weeks=weeks_ago)
        values = [fractions[start + timedelta(days=i)] for i in range(7) if (start + timedelta(days=i)) in fractions]
        rows.append({"week": start.strftime("%d %b"), "completion": round(100 * sum(values) / len(values)) if values else 0})
    frame = pd.DataFrame(rows)
    return (
        alt.Chart(frame)
        .mark_bar(cornerRadiusTopLeft=2, cornerRadiusTopRight=2)
        .encode(
            x=alt.X("week:N", sort=None, title=None, axis=alt.Axis(labelAngle=0, labelOverlap=True)),
            y=alt.Y("completion:Q", title="% completed", scale=alt.Scale(domain=[0, 100])),
            color=alt.condition(alt.datum.week == frame["week"].iloc[-1], alt.value(CLAY), alt.value("#7FA886")),
            tooltip=["week", "completion"],
        )
        .properties(height=260)
    )


def scoreboard_chart(habits, stats, today):
    rows = []
    for h in habits:
        days = [today - timedelta(days=i) for i in range(30) if (today - timedelta(days=i)).isoformat() >= h["created"]]
        hits = sum(1 for d in days if d in stats["done"][h["id"]])
        rows.append({"habit": h["name"], "rate": round(100 * hits / len(days)) if days else 0, "color": h["color"]})
    return (
        alt.Chart(pd.DataFrame(rows))
        .mark_bar(cornerRadiusTopRight=2, cornerRadiusBottomRight=2)
        .encode(
            y=alt.Y("habit:N", sort="-x", title=None, axis=alt.Axis(labelLimit=200)),
            x=alt.X("rate:Q", title="% of the last 30 days", scale=alt.Scale(domain=[0, 100])),
            color=alt.Color("color:N", scale=None),
            tooltip=["habit", "rate"],
        )
        .properties(height=260)
    )


# ---------- Page pieces ----------

def node_css(habit, done):
    """Colour the round node on the trail: filled with a tick when done, hollow when not."""
    row = f'.st-key-row_{habit["id"]}'
    rules = f'{row} {{ --c: {habit["color"]}; }}'
    if done:
        rules += f'{row}::before {{ background: {habit["color"]}; }} {row}::after {{ content: "\\2713"; }}'
    else:
        rules += f'{row}::before {{ background: color-mix(in srgb, {habit["color"]} 20%, #FAF6EA); }}'
    return rules


def stop_html(habit):
    initial = next((c for c in habit["name"] if c.isalnum()), "?").upper()
    return (f'<div class="stop"><div class="mono-badge" style="--c:{habit["color"]};">{escape(initial)}</div>'
            f'<div class="h-name">{escape(habit["name"])}</div></div>')


def side_note_html(habit, done_days, day, current, best, align):
    dots = "".join(
        f'<span class="dot" style="background:{habit["color"] if (day - timedelta(days=i)) in done_days else "rgba(128,128,128,0.3)"}"></span>'
        for i in range(6, -1, -1)
    )
    streak = f"{current}-day streak" if current else "No streak yet"
    return (f'<div class="side-note" style="text-align:{align};"><div class="streak">{streak}</div>'
            f'<div class="trail">{dots}</div><div class="trail-note">Best {best} \u00b7 last 7 days</div></div>')


def section_header(number, title, subtitle=""):
    return (f'<div class="section"><span class="sec-no">{number}</span><h2>{title}</h2>'
            f'<span class="sec-sub">{subtitle}</span></div>')


def strip_html(cells):
    inner = "".join(
        f'<div class="cell"><div class="mono">{label}</div><div class="val">{value}</div>'
        f'<div class="sub">{sub or "&nbsp;"}</div></div>'
        for label, value, sub in cells
    )
    return f'<div class="strip">{inner}</div>'


def pip_box_html(level, mood, done, total):
    if mood == "ecstatic":
        message = "A perfect day. I'm proud of you."
    elif mood == "happy":
        message = f"Good start. {total - done} more to go today."
    else:
        message = "Zzz... tick a habit to wake me up."
    stage = PIP_STAGES[min((level - 1) // 2, 4)]
    return (
        '<div class="pipbox">'
        f'<svg viewBox="0 0 200 200" role="img" aria-label="Pip, your companion">{pip_group(level, mood)}</svg>'
        f'<div style="flex:1;"><div class="mono">Pip \u00b7 {stage} stage</div>'
        f'<p class="say">\u201c{message}\u201d</p>'
        f'<div class="bar-wrap"><div class="bar-fill" style="width:{(done / total if total else 0) * 100:.0f}%;"></div></div>'
        f'<div class="mono">{done} of {total} done today</div></div></div>'
    )


def set_day(day):
    st.session_state["sel_day"] = day


@st.dialog("Manage habits")
def manage_dialog():
    """Add or remove habits, and load sample data. A pop-up, so the page needs no sidebar."""
    data = load_data()
    st.markdown("**New habit**")
    with st.form("new_habit", clear_on_submit=True):
        name = st.text_input("Habit name", placeholder="e.g. Read 20 pages")
        colour = st.selectbox("Colour", list(HABIT_COLORS))
        if st.form_submit_button("Add habit"):
            if not name.strip():
                st.error("Please give your habit a name.")
            elif len(data["habits"]) >= 10:
                st.error("That's plenty. Remove one first (max 10).")
            else:
                data["habits"].append({"id": uuid.uuid4().hex[:6], "name": name.strip(), "emoji": "",
                                       "color": HABIT_COLORS[colour], "created": date.today().isoformat()})
                save_data(data)
                st.session_state["rev"] += 1
                st.rerun()

    if data["habits"]:
        st.divider()
        st.markdown("**Remove a habit**")
        names = {h["name"]: h["id"] for h in data["habits"]}
        chosen = st.selectbox("Which one?", list(names), label_visibility="collapsed")
        if st.button("Remove habit"):
            gone = names[chosen]
            data["habits"] = [h for h in data["habits"] if h["id"] != gone]
            data["log"] = {d: [i for i in ids if i != gone] for d, ids in data["log"].items()}
            save_data(data)
            st.session_state["rev"] += 1
            st.rerun()

    st.divider()
    st.markdown("**Data**")
    st.caption("Both buttons replace your current data.")
    c1, c2 = st.columns(2)
    if c1.button("Load sample data", width="stretch"):
        save_data(make_demo_data())
        st.session_state["rev"] += 1
        st.rerun()
    if c2.button("Start fresh", width="stretch"):
        save_data({"habits": [], "log": {}, "demo": False})
        st.session_state["rev"] += 1
        st.rerun()


# ---------- The app ----------

def main():
    st.set_page_config(page_title="HabitQuest", page_icon="\u26f0\ufe0f", layout="wide", initial_sidebar_state="collapsed")
    st.markdown(CSS, unsafe_allow_html=True)
    st.session_state.setdefault("rev", 0)

    data = load_data()
    today = date.today()
    habits = data["habits"]
    stats = compute_stats(data, today)
    active_today = active_habits(habits, today)
    done_today = sum(1 for h in active_today if today in stats["done"][h["id"]])
    mood = ("ecstatic" if active_today and done_today == len(active_today)
            else "happy" if done_today else "sleepy")

    # ----- Top bar -----
    top_left, top_right = st.columns([4, 1], vertical_alignment="center")
    top_left.markdown(f'<div class="mono">Trail log \u00b7 {today:%A %d %B %Y}</div>', unsafe_allow_html=True)
    if top_right.button("Manage habits", width="stretch"):
        manage_dialog()

    # ----- Basecamp: the poster and the numbers -----
    st.markdown(f'<div class="scene">{scene_svg(stats["level"], stats["xp"], mood)}</div>', unsafe_allow_html=True)

    message = st.session_state.pop("celebrate", None)
    if message:
        st.toast(message)

    if not habits:
        st.markdown(f'<div class="empty">{tent_svg()}<h3>Pitch your first habit</h3>'
                    "<p>Open <b>Manage habits</b> (top right) to add one, or load the sample data.</p></div>",
                    unsafe_allow_html=True)
        return

    top_id = max(stats["streaks"], key=stats["streaks"].get)
    top_habit = next(h for h in habits if h["id"] == top_id)
    st.markdown(strip_html([
        ("Today", f"{done_today} / {len(active_today)}", "habits done"),
        ("Best streak", f"{stats['streaks'][top_id]} days", escape(top_habit["name"])),
        ("Check-ins", f"{stats['total']:,}", "all time"),
        ("Perfect days", stats["perfect_days"], f"+{XP_PERFECT_DAY} XP each"),
        ("Total XP", f"{stats['xp']:,}", f"level {stats['level']}"),
    ]), unsafe_allow_html=True)

    if data.get("demo"):
        st.markdown('<div class="note"><b>Sample data.</b> 15 weeks of made-up history so you can explore. '
                    "Tick today's habits and watch Pip, your XP and the trail respond, or use "
                    "<i>Manage habits</i> to start fresh.</div>", unsafe_allow_html=True)

    # ----- 01 Check-in -----
    st.markdown(section_header("01", "Check-in", "Pick a day, then tick the stops along the trail"), unsafe_allow_html=True)
    st.markdown(pip_box_html(stats["level"], mood, done_today, len(active_today)), unsafe_allow_html=True)
    st.write("")

    selected = st.session_state.get("sel_day", today)
    if not (today - timedelta(days=6) <= selected <= today):
        selected = today
    st.session_state["sel_day"] = selected

    for i, column in enumerate(st.columns(7)):
        day = today - timedelta(days=6 - i)
        active_that_day = active_habits(habits, day)
        finished = sum(1 for h in active_that_day if day in stats["done"][h["id"]])
        column.button(f"{day:%a} {day.day}", key=f"daybtn-{day.isoformat()}", width="stretch",
                      type="primary" if day == selected else "secondary", on_click=set_day, args=(day,))
        column.markdown(f'<div class="daycap">{finished}/{len(active_that_day)}</div>', unsafe_allow_html=True)

    day_str = selected.isoformat()
    done_ids = set(data["log"].get(day_str, []))
    active = active_habits(habits, selected)
    st.markdown(f'<div class="mono" style="margin:1.2rem 0 0.4rem; text-align:center;">'
                f'{"Today" if selected == today else selected.strftime("%A %d %B")}</div>', unsafe_allow_html=True)

    if not active:
        st.info("No habits existed on this day yet.")
    node_rules = []
    with st.container(key="trail"):
        for i, h in enumerate(active):
            node_rules.append(node_css(h, h["id"] in done_ids))
            with st.container(key=f"row_{h['id']}"):
                left, _rail, right = st.columns([1, 0.14, 1], vertical_alignment="center")
                main, aside, align = (left, right, "left") if i % 2 == 0 else (right, left, "right")
                with main:
                    with st.container(border=True):
                        a, b = st.columns([4, 1.6])
                        a.markdown(stop_html(h), unsafe_allow_html=True)
                        key = f"chk-{st.session_state['rev']}-{day_str}-{h['id']}"
                        b.checkbox("Done", value=h["id"] in done_ids, key=key, on_change=on_toggle,
                                   args=(h["id"], day_str, key))
                aside.markdown(side_note_html(h, stats["done"][h["id"]], selected, stats["streaks"][h["id"]],
                                              stats["bests"][h["id"]], align), unsafe_allow_html=True)
    st.markdown(f"<style>{''.join(node_rules)}</style>", unsafe_allow_html=True)

    # ----- 02 Season map -----
    st.markdown(section_header("02", "Season map", "The last 16 weeks"), unsafe_allow_html=True)
    st.altair_chart(heatmap_chart(stats["fractions"], today), width="stretch")
    st.caption("Darker green means more of the day's habits were completed.")
    c1, c2 = st.columns(2, gap="large")
    with c1:
        st.markdown('<div class="mono">Weekly completion</div>', unsafe_allow_html=True)
        st.altair_chart(weekly_chart(stats["fractions"], today), width="stretch")
    with c2:
        st.markdown('<div class="mono">Habit scoreboard, last 30 days</div>', unsafe_allow_html=True)
        st.altair_chart(scoreboard_chart(habits, stats, today), width="stretch")

    # ----- 03 Patches -----
    earned = badges(stats, habits)
    unlocked = sum(1 for *_, ok in earned if ok)
    st.markdown(section_header("03", "Patches", f"{unlocked} of {len(earned)} earned"), unsafe_allow_html=True)
    for column, (_, name, description, ok) in zip(st.columns(8), earned):
        column.markdown(patch_html(name, description, ok), unsafe_allow_html=True)

    st.markdown('<div class="mono footer-note">Saved in habits.json next to this file</div>', unsafe_allow_html=True)


main()