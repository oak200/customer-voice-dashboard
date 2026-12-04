"""Shared layout for the background images and the report visuals (page size 1260 x 720).

Panels are drawn into the background image; visuals sit on top with no background of their own.
Change a position here and rerun both make_background.py and build_report.py.
"""
W, H = 1260, 720

# palette
CANVAS = "#F2F4F7"
PANEL = "#FFFFFF"
LINE = "#DFE4EC"
HERO = "#14213D"
TEXT = "#1B1F2A"
MUTED = "#687186"
ACCENT = "#E4572E"
SOFT = "#B5C0D0"
PALE = "#E8ECF2"
UP = "#2E8B57"
DOWN = "#C0392B"

BRANDS = [  # (brand, colour)
    ("DoorDash", "#C8102E"),
    ("Uber Eats", "#1B998B"),
    ("Grubhub", "#F49D37"),
    ("Instacart", "#3F88C5"),
]

THEMES = [
    "Late or slow delivery", "Wrong or missing items", "Refunds and charges", "Fees and prices",
    "Drivers and couriers", "Customer support", "App bugs and glitches", "Account and payment",
    "Membership and promos", "Food quality", "Grocery substitutions", "Easy and convenient",
]

SEGMENTS = [  # (segment, one-line description)
    ("Happy customers", "4 or 5 stars: it works, it's easy, the deals are good"),
    ("Mixed feelings", "3 stars, or no clear complaint"),
    ("Chasing a refund", "Charged for an order that went wrong, and fighting to get the money back"),
    ("Let down by the delivery", "Late, cold, missing or wrong food, or a problem with the driver"),
    ("Priced out", "Fees, prices and promos that don't apply"),
    ("Members who feel short-changed", "Paying for DashPass, Uber One, Instacart+ or Grubhub+ and unhappy"),
    ("Fighting the app", "Bugs, crashes, log-in trouble and locked accounts"),
    ("Other complaints", "1 or 2 stars, usually a short rant with no detail"),
]

BUSINESS_LINE = "DoorDash, Uber Eats, Grubhub and Instacart  ·  US App Store and Google Play reviews  ·  refreshed daily"

PAGES = [  # (key, page id, tab label, title)
    ("overview", "c1a0e7d24b3f5a6c8d01", "Overview", "Customer voice: US food delivery apps"),
    ("themes", "c2b1f8e35c4a6b7d9e12", "Themes", "What reviews talk about"),
    ("segments", "c3c2a9f46d5b7c8eaf23", "Segments", "Who is talking"),
    ("reviews", "c4d3b0a57e6c8d9fb034", "Reviews", "Read the reviews"),
    ("insights", "c5e4c1b68f7d9eaac145", "Insights", "Insights"),
    ("guide", "c6f5d2c79a8eafbbd256", "How to use", "How to use this report"),
]

# tabs, top right
TAB_W, TAB_H, TAB_GAP, TAB_Y = 92, 28, 6, 22
TAB_X0 = W - 20 - len(PAGES) * TAB_W - (len(PAGES) - 1) * TAB_GAP

# controls row
CTRL_LABEL_Y = 72
CTRL_Y = 86
CONTROLS = [(20, "BRAND", 250), (284, "STORE", 230), (528, "MONTH", 160)]  # (x, label, width)
CONTEXT_BOX = (702, 84, 538, 34)

# ---------------------------------------------------------------- overview tiles
KPI_Y, KPI_H = 132, 112
KPI_N = 5
KPI_GAP = 12
KPI_W = (1220 - (KPI_N - 1) * KPI_GAP) / KPI_N
KPIS = [  # (value measure, label, hint)
    ("Review Count", "Reviews", "Written reviews in the period"),
    ("Avg Stars", "Average stars", "In written reviews"),
    ("Store Rating", "Store rating", "Headline rating today, all ratings"),
    ("Negative Share", "1 or 2 stars", "Share of written reviews"),
    ("Leaving Share", "Say they're leaving", "Deleting the app or switching"),
]


def kpi_x(i):
    return 20 + i * (KPI_W + KPI_GAP)


# ---------------------------------------------------------------- panels
# (key, x, y, w, h, title, subtitle)
PANELS = {
    "overview": [
        ("weekly", 20, 256, 760, 448, "Average stars by week", "Written reviews only  ·  the latest week may be part-way through"),
        ("brands", 794, 256, 446, 448, "Brands side by side", "Written reviews in the period against the store's headline rating"),
    ],
    "themes": [
        ("share", 20, 132, 360, 572, "How often each theme comes up", "Share of reviews that mention it  ·  a review can mention several"),
        ("stars", 394, 132, 360, 572, "Average stars when the theme comes up", "The lower the bar, the angrier those reviews are"),
        ("matrix", 768, 132, 472, 572, "Themes by brand", "Share of each brand's reviews that mention the theme"),
    ],
    "segments": [
        ("table", 20, 132, 690, 300, "Customer segments", "Every review is placed in one segment  ·  click a row to filter the page"),
        ("mix", 724, 132, 516, 300, "Segment mix by brand", "Share of each brand's reviews in each segment"),
        ("quote", 20, 444, 600, 260, "In their words", "The most-liked quotable review for what is selected"),
        ("leaving", 634, 444, 606, 260, "Who says they're leaving", "Share of each segment's reviews that mention deleting the app or switching"),
    ],
    "reviews": [
        ("list", 20, 132, 1220, 572, "Reviews", "Newest first  ·  only reviews without swearing or personal remarks are listed"),
    ],
    "insights": [
        ("ev1", 20, 400, 392, 304, "Store rating against written reviews", "Stars, by brand"),
        ("ev2", 434, 400, 392, 304, "Reviews the company replied to", "Google Play only, by brand"),
        ("ev3", 848, 400, 392, 304, "Say they're leaving", "Share of each segment's reviews"),
    ],
}


def inner(p, top=46):
    """Visual box inside a panel, below its title."""
    _, x, y, w, h = p[:5]
    return x + 8, y + top, w - 16, h - top - 8


INSIGHT_COLS = [20, 434, 848]
INSIGHT_W = 392
INSIGHT_Y, INSIGHT_H = 152, 236
INSIGHTS = [
    ("TAKEAWAY 1", "The star rating hides the complaints"),
    ("TAKEAWAY 2", "Most reviews never get a reply"),
    ("TAKEAWAY 3", "Paying members are the flight risk"),
]
