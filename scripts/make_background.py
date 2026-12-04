"""Draws the page backgrounds (2x size) into design/ and the report's RegisteredResources.

Run:  python make_background.py
"""
import shutil
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from layout import *  # noqa: F401,F403

S = 2
ROOT = Path(__file__).resolve().parent.parent
DESIGN = ROOT / "design"
RES = ROOT / "Customer Voice Dashboard.Report" / "StaticResources" / "RegisteredResources"
FONTS = Path(r"C:\Windows\Fonts")


def font(size, bold=False):
    return ImageFont.truetype(str(FONTS / ("seguisb.ttf" if bold else "segoeui.ttf")), int(size * S))


def rgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def new():
    im = Image.new("RGB", (W * S, H * S), rgb(CANVAS))
    return im, ImageDraw.Draw(im)


def box(d, x, y, w, h, fill=PANEL, r=12, outline=LINE):
    d.rounded_rectangle([x * S, y * S, (x + w) * S, (y + h) * S], radius=r * S, fill=rgb(fill),
                        outline=rgb(outline) if outline else None, width=S)


def text(d, x, y, s, size, colour=TEXT, bold=False, anchor="la"):
    d.text((x * S, y * S), s, font=font(size, bold), fill=rgb(colour), anchor=anchor)


def wrap(d, x, y, s, size, width, colour=TEXT, bold=False, gap=1.45):
    f = font(size, bold)
    line = ""
    for word in s.split():
        trial = (line + " " + word).strip()
        if d.textlength(trial, font=f) / S > width and line:
            d.text((x * S, y * S), line, font=f, fill=rgb(colour))
            y += size * gap
            line = word
        else:
            line = trial
    if line:
        d.text((x * S, y * S), line, font=f, fill=rgb(colour))
        y += size * gap
    return y


def header(d, title):
    # logo: navy speech bubble with three dots
    d.rounded_rectangle([20 * S, 18 * S, 54 * S, 46 * S], radius=9 * S, fill=rgb(HERO))
    d.polygon([(28 * S, 44 * S), (28 * S, 54 * S), (38 * S, 44 * S)], fill=rgb(HERO))
    for i, c in enumerate([BRANDS[0][1], BRANDS[1][1], BRANDS[2][1]]):
        cx = 29 + i * 8
        d.ellipse([(cx - 2.6) * S, (32 - 2.6) * S, (cx + 2.6) * S, (32 + 2.6) * S], fill=rgb(c))
    text(d, 64, 14, title, 19, TEXT, True)
    text(d, 65, 43, BUSINESS_LINE, 9.5, MUTED)


def panel(d, p):
    _, x, y, w, h, title, sub = p
    box(d, x, y, w, h)
    text(d, x + 16, y + 12, title, 11.5, TEXT, True)
    text(d, x + 16, y + 29, sub, 9, MUTED)


def controls(d):
    for x, label, _ in CONTROLS:
        text(d, x + 2, CTRL_LABEL_Y, label, 8, MUTED, True)
    x, y, w, h = CONTEXT_BOX
    box(d, x, y, w, h, fill=PALE, r=17, outline=None)


# ---------------------------------------------------------------- pages
def overview():
    im, d = new()
    header(d, "Customer voice: US food delivery apps")
    controls(d)
    for i, (_, label, hint) in enumerate(KPIS):
        x = kpi_x(i)
        box(d, x, KPI_Y, KPI_W, KPI_H)
        d.rectangle([(x + 16) * S, (KPI_Y + 14) * S, (x + 40) * S, (KPI_Y + 17) * S], fill=rgb(ACCENT if i == 3 else HERO))
        text(d, x + 16, KPI_Y + 22, label, 11, TEXT, True)
        text(d, x + 16, KPI_Y + 38, hint, 8.5, MUTED)
    for p in PANELS["overview"]:
        panel(d, p)
    return im


def detail(key, title):
    im, d = new()
    header(d, title)
    controls(d)
    for p in PANELS[key]:
        panel(d, p)
    return im


def reviews():
    im, d = new()
    header(d, "Read the reviews")
    for x, label in ((20, "BRAND"), (284, "THEME"), (528, "SEGMENT"), (772, "STARS")):
        text(d, x + 2, CTRL_LABEL_Y, label, 8, MUTED, True)
    box(d, 1016, 84, 224, 34, fill=PALE, r=17, outline=None)
    for p in PANELS["reviews"]:
        panel(d, p)
    return im


def segments():
    im = detail("segments", "Who is talking")
    return im


def insights():
    im, d = new()
    header(d, "Insights")
    box(d, 20, 72, 1220, 68, fill=HERO, r=12, outline=None)
    text(d, 40, 82, "Three things the reviews say", 15, "#FFFFFF", True)
    text(d, 40, 109, "Every figure below is calculated live from all reviews collected so far, both stores and all four apps.", 10, SOFT)
    for x, (kicker, title) in zip(INSIGHT_COLS, INSIGHTS):
        box(d, x, INSIGHT_Y, INSIGHT_W, INSIGHT_H)
        d.rectangle([(x + 16) * S, (INSIGHT_Y + 16) * S, (x + 40) * S, (INSIGHT_Y + 19) * S], fill=rgb(ACCENT))
        text(d, x + 16, INSIGHT_Y + 24, kicker, 8.5, ACCENT, True)
        text(d, x + 16, INSIGHT_Y + 40, title, 13.5, TEXT, True)
    for p in PANELS["insights"]:
        panel(d, p)
    return im


def guide():
    im, d = new()
    header(d, "How to use this report")
    box(d, 20, 72, 600, 632)
    text(d, 40, 88, "What each page answers", 13, TEXT, True)
    y = 120
    rows = [
        ("Overview", "How are the four apps doing with customers? Review volume, stars, the store's headline "
                     "rating, and a week-by-week trend for each brand."),
        ("Themes", "What are people writing about? Twelve themes, how often each comes up, how angry those "
                   "reviews are, and how the brands compare."),
        ("Segments", "Who is talking? Every review sits in one customer segment, with a profile of each and "
                     "a real quote. Click a segment to see its quote."),
        ("Reviews", "Read the reviews themselves, filtered by brand, theme, segment or stars."),
        ("Insights", "What should the companies do? Three findings, each with the chart behind it."),
        ("How to use", "This page."),
    ]
    for name, desc in rows:
        d.rounded_rectangle([40 * S, (y + 2) * S, 132 * S, (y + 24) * S], radius=11 * S, fill=rgb(HERO))
        text(d, 86, y + 13, name, 9, "#FFFFFF", True, anchor="mm")
        y = max(wrap(d, 148, y + 2, desc, 10, 448, TEXT), y + 30) + 12
    y += 6
    d.line([(40 * S, y * S), (600 * S, y * S)], fill=rgb(LINE), width=S)
    text(d, 40, y + 16, "Where the data comes from", 13, TEXT, True)
    y = wrap(d, 40, y + 46,
             "Every morning at 06:15 UTC a scheduled job collects the newest US reviews from Apple's public "
             "App Store review feed and from Google Play, and today's headline store ratings. It scores each review "
             "and saves the results to a public GitHub repository, which this report reads.", 10, 560, TEXT) + 8
    wrap(d, 40, y,
         "Google Play reviews go back to 5 September 2026. Apple's feed only holds each app's latest 500 reviews, "
         "so App Store history starts on 4 December 2026 and grows every day. Reviewer names are never stored.",
         10, 560, MUTED)

    box(d, 634, 72, 606, 438)
    text(d, 654, 88, "How reviews are scored", 13, TEXT, True)
    defs = [
        ("Sentiment", "A score from -1 (very negative) to +1 (very positive) for the review's wording, from "
                      "VADER, a model built for short social text."),
        ("Themes", "Twelve topics found with keyword rules, such as \"refund\" or \"charged\" for Refunds and "
                   "charges. A review can mention several themes, or none."),
        ("Segment", "Each review is placed in the first segment that fits, in this order: members, refunds, "
                    "delivery, prices, the app, other complaints, happy, mixed."),
        ("Long-time", "The reviewer says they have used the app for years, daily or as a regular."),
        ("Leaving", "The reviewer talks about deleting the app, cancelling or switching to a rival."),
        ("Store rating", "The headline rating shown in the store today, weighted by how many ratings each "
                         "store holds. It includes ratings with no written review."),
    ]
    y = 120
    for k, v in defs:
        text(d, 654, y, k, 10, ACCENT, True)
        y = wrap(d, 760, y, v, 10, 460, TEXT) + 8

    box(d, 634, 522, 606, 182, fill=HERO, outline=None)
    text(d, 654, 538, "Tips", 13, "#FFFFFF", True)
    tips = [
        "Pick brands, a store or months at the top. Every page follows the same choices.",
        "Click a bar, row or segment to filter the rest of the page. Click it again to undo.",
        "Hover over any chart to see the exact figures.",
        "Quotes only come from reviews with no swearing or personal remarks.",
    ]
    y = 570
    for t in tips:
        text(d, 656, y, "•", 10, SOFT, True)
        y = wrap(d, 672, y, t, 10, 548, "#FFFFFF") + 4
    return im


def main():
    DESIGN.mkdir(exist_ok=True)
    RES.mkdir(parents=True, exist_ok=True)
    out = {
        "overview": overview(),
        "themes": detail("themes", "What reviews talk about"),
        "segments": segments(),
        "reviews": reviews(),
        "insights": insights(),
        "guide": guide(),
    }
    for k, im in out.items():
        p = DESIGN / f"{k}.png"
        im.save(p, optimize=True)
        shutil.copy(p, RES / f"cv_{k}.png")
    print("backgrounds:", ", ".join(out))


if __name__ == "__main__":
    main()
