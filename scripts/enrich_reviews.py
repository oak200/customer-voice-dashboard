"""Scores each review for sentiment, tags themes and assigns a customer segment.

Reads  data/reviews.csv
Writes data/reviews_scored.csv  one row per review
       data/review_themes.csv   one row per review and theme (a review can have several)

Run:  python enrich_reviews.py
"""
import re
from pathlib import Path

import pandas as pd
from vaderSentiment.vaderSentiment import SentimentIntensityAnalyzer

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"

# Theme: regex on lower-case text. Kept short and readable so anyone can check why a review was tagged.
THEMES = {
    "Late or slow delivery": r"\blate\b|\bslow\b|took (?:over |almost |nearly )?(?:an? )?(?:hour|forever|\d+ ?min)|still waiting|"
                             r"never (?:arrived|came|showed|got (?:my|the) (?:food|order))|delay|eta\b|wait(?:ed|ing) (?:for )?(?:over |almost )?\d+|hours? to",
    "Wrong or missing items": r"missing|wrong (?:order|item|food)|messed up|whole order|entire order|never received|didn'?t (?:get|receive)|left out|forgot|not my order|"
                              r"incomplete|half (?:of )?(?:my|the) order|stolen",
    "Refunds and charges": r"refund|charged|charge me|money back|credit(?:ed)?\b|reimburs|overcharg|double charg|dispute|"
                           r"took my money|stole my money|scam",
    "Fees and prices": r"\bfees?\b|minimum|expensive|overpriced|price|pricey|\bcost|markup|marked up|\btips?\b|tipping|service charge|"
                       r"too much|cheaper|ripoff|rip off|\$\d",
    "Drivers and couriers": r"driver|dasher|courier|shopper|delivery (?:guy|person|man|woman)|\bdriv(?:e|ing)\b",
    "Customer support": r"customer (?:service|support|care)|support (?:team|agent)|\bsupport\b|\bagent\b|chat (?:bot|with)|"
                        r"\bbot\b|representative|\brep\b|no one (?:helped|to help)|can'?t (?:reach|contact)|help center",
    "App bugs and glitches": r"glitch|\bbug|crash|freez|won'?t (?:load|open|let)|doesn'?t (?:load|work|open)|not working|"
                             r"keeps? (?:logging|crashing|closing)|error|update|log ?in|sign ?in|loading",
    "Account and payment": r"account|banned|deactivat|suspend|verif|payment|card (?:declined|was declined)|paypal|"
                           r"apple pay|gift card|password|locked",
    "Membership and promos": r"dash ?pass|\bcodes?\b|uber one|instacart\+|instacart plus|grubhub\+|grubhub plus|membership|subscription|"
                             r"promo|coupon|discount|deal|offer|\bpoints\b|rewards?",
    "Food quality": r"\bcold\b|soggy|spilled|spilt|crushed|melted|stale|quality|smashed|raw\b|undercooked",
    "Grocery substitutions": r"substitut|replacement|replaced|out of stock|expired|produce|grocer",
    "Easy and convenient": r"\beasy\b|convenient|\bfast\b|quick|love (?:it|this|the app)|great (?:app|service)|life ?saver|"
                           r"\bbest\b|always on time|on time|reliable|smooth",
}
THEME_RX = {k: re.compile(v) for k, v in THEMES.items()}

LONG_TIME = re.compile(r"\byears?\b|long[- ]?time|loyal|since 20\d\d|every (?:day|week)|all the time|"
                       r"(?:hundreds|thousands) of (?:dollars|orders)|regular(?:ly)?\b|\bused to\b|daily|weekly")
MEMBER = re.compile(r"dash ?pass|uber one|instacart\+|instacart plus|grubhub\+|grubhub plus|membership|member\b|subscri")
LEAVING = re.compile(r"uninstall|delet(?:e|ing|ed) (?:the|this)? ?app|never (?:again|use|order|using)|switch(?:ing|ed)? to|"
                     r"done with|last time|cancel(?:l?ing|l?ed)? (?:my )?(?:account|membership|subscription|dashpass|uber one)|"
                     r"going (?:back )?to (?:doordash|uber|grubhub|instacart)|won'?t (?:be )?(?:using|ordering)")

# Segment: first match wins, so the order is the priority.
SEGMENTS = [
    ("Members who feel short-changed", lambda r: r.member and (r.rating <= 2 or r.sentiment_label == "Negative")),
    ("Chasing a refund", lambda r: r.th("Refunds and charges") and r.rating <= 2),
    ("Let down by the delivery", lambda r: r.rating <= 2 and (r.th("Late or slow delivery") or r.th("Wrong or missing items")
                                                            or r.th("Food quality") or r.th("Drivers and couriers"))),
    ("Priced out", lambda r: r.rating <= 3 and (r.th("Fees and prices") or r.th("Membership and promos"))),
    ("Fighting the app", lambda r: r.rating <= 3 and (r.th("App bugs and glitches") or r.th("Account and payment"))),
    ("Other complaints", lambda r: r.rating <= 2),
    ("Happy customers", lambda r: r.rating >= 4),
    ("Mixed feelings", lambda r: True),
]


class Row:
    def __init__(self, rec, themes):
        self.__dict__.update(rec)
        self._themes = themes

    def th(self, name):
        return name in self._themes


# A review can be shown as an example quote only if it is a readable length and has no swearing,
# threats or remarks about nationality, race, religion or health.
NOT_QUOTABLE = re.compile(
    r"f+u+c*k|f\*|sh[i1]t|bitch|ass(?:hole)?\b|damn|crap|hell\b|bastard|dick|piss|wtf|stfu|"
    r"kill|assault|burn|destroy|die\b|shoot|"
    r"indian|india|chinese|mexican|african|arab|asian|russian|ukrain|haitian|hispanic|latin|spanish|somali|"
    r"pakistan|filipin|korean|vietnam|nigeria|ethiopi|venezuel|cuban|brazil|europe|"
    r"black|white people|race\b|racis|immigrant|foreign|accent|english|language|"
    r"muslim|jewish|christian|religio|"
    r"period|tampon|pregnan|disab|ableis|chronically|cancer|"
    r"\bceo\b|@|https?://|www\.|\d{3}[-. ]?\d{3}[-. ]?\d{4}")


def main():
    from store import read_months, write_months
    df = read_months("reviews")
    sia = SentimentIntensityAnalyzer()
    text = (df.title.fillna("") + ". " + df.text.fillna("")).str.strip(". ")
    low = text.str.lower()

    df["sentiment"] = [round(sia.polarity_scores(t)["compound"], 3) for t in text]
    df["sentiment_label"] = pd.cut(df.sentiment, [-1.01, -0.05, 0.05, 1.01], labels=["Negative", "Neutral", "Positive"]).astype(str)
    df["words"] = text.str.split().str.len()
    df["long_time"] = low.str.contains(LONG_TIME)
    df["member"] = low.str.contains(MEMBER)
    df["leaving"] = low.str.contains(LEAVING)

    themes = [[k for k, rx in THEME_RX.items() if rx.search(t)] for t in low]
    # "easy and convenient" only counts in reviews that are not complaints
    themes = [[t for t in ts if t != "Easy and convenient" or r >= 4] for ts, r in zip(themes, df.rating)]
    df["theme_count"] = [len(t) for t in themes]
    df["segment"] = [next(name for name, rule in SEGMENTS if rule(Row(rec, ts)))
                     for rec, ts in zip(df.to_dict("records"), themes)]
    df["review_key"] = df.platform.map({"App Store": "A", "Google Play": "G"}) + "-" + df.review_id

    df["quote_ok"] = df.words.between(12, 70) & ~low.str.contains(NOT_QUOTABLE) & (df.sentiment_label != "Neutral")

    long = pd.DataFrame([(k, d, t) for k, d, ts in zip(df.review_key, df.review_date, themes) for t in ts],
                        columns=["review_key", "review_date", "theme"])

    scores = df[["review_key", "review_date", "sentiment", "sentiment_label", "words", "long_time", "member",
                 "leaving", "theme_count", "segment", "quote_ok"]]
    write_months("scores", scores, "review_date")
    write_months("themes", long, "review_date")
    print(f"quotable reviews: {df.quote_ok.sum()}")

    print(f"reviews {len(df)}, theme tags {len(long)}, untagged {(df.theme_count == 0).mean():.0%}")
    print("\nsentiment by rating:\n", df.groupby("rating").sentiment.mean().round(2).to_dict())
    print("\nthemes:\n", long.theme.value_counts().to_string())
    print("\nsegments:\n", df.segment.value_counts().to_string())


if __name__ == "__main__":
    main()
