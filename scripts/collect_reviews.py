"""Collects new App Store and Google Play reviews for the tracked US apps.

Stores reviews in data/reviews/YYYY-MM.csv (one file per month) and never duplicates a review.
Run it daily: the App Store feed only holds each app's latest 500 reviews, so history is built
up run by run. Reviewer names and avatars are never stored.

Run:  python collect_reviews.py [--backfill-days 90]
"""
import argparse
import time
from datetime import datetime, timedelta, timezone

import pandas as pd
import requests
from google_play_scraper import Sort, app, reviews

from store import DATA, read_months, write_months

APPS = [
    # brand, App Store id, Google Play package
    ("DoorDash", "719972451", "com.dd.doordash"),
    ("Uber Eats", "1058959277", "com.ubercab.eats"),
    ("Grubhub", "302920553", "com.grubhub.android"),
    ("Instacart", "545599256", "com.instacart.client"),
]

COLUMNS = ["platform", "brand", "review_id", "review_date", "rating", "app_version", "title", "text",
           "thumbs_up", "replied", "reply_date", "collected_at"]


def utc(ts):
    ts = pd.Timestamp(ts)
    ts = ts.tz_localize("UTC") if ts.tzinfo is None else ts.tz_convert("UTC")
    return ts.strftime("%Y-%m-%d %H:%M:%S")


def apple(brand, app_id, now):
    rows = []
    for page in range(1, 11):
        url = f"https://itunes.apple.com/us/rss/customerreviews/page={page}/id={app_id}/sortby=mostrecent/json"
        r = requests.get(url, timeout=30)
        r.raise_for_status()
        entries = r.json().get("feed", {}).get("entry", [])
        if isinstance(entries, dict):
            entries = [entries]
        if not entries:
            break
        for e in entries:
            rows.append({
                "platform": "App Store", "brand": brand,
                "review_id": e["id"]["label"],
                "review_date": utc(e["updated"]["label"]),
                "rating": int(e["im:rating"]["label"]),
                "app_version": e.get("im:version", {}).get("label", ""),
                "title": e.get("title", {}).get("label", ""),
                "text": e.get("content", {}).get("label", ""),
                "thumbs_up": int(e.get("im:voteSum", {}).get("label", 0) or 0),
                "replied": None, "reply_date": None, "collected_at": now,
            })
        time.sleep(0.5)
    return rows


def play(brand, package, since, now):
    rows, token = [], None
    while True:
        batch, token = reviews(package, lang="en", country="us", sort=Sort.NEWEST,
                               count=200, continuation_token=token)
        for b in batch:
            rows.append({
                "platform": "Google Play", "brand": brand,
                "review_id": b["reviewId"],
                "review_date": utc(b["at"]),
                "rating": int(b["score"]),
                "app_version": b.get("appVersion") or "",
                "title": "",
                "text": b.get("content") or "",
                "thumbs_up": int(b.get("thumbsUpCount") or 0),
                "replied": b.get("repliedAt") is not None,
                "reply_date": utc(b["repliedAt"]) if b.get("repliedAt") else None,
                "collected_at": now,
            })
        if not batch or token is None or pd.Timestamp(batch[-1]["at"]) < since or len(rows) >= 30000:
            break
    return [r for r in rows if pd.Timestamp(r["review_date"]) >= since]


def store_ratings(today):
    """Today's headline rating and rating count for each app, as shown in the store."""
    ids = ",".join(a[1] for a in APPS)
    r = requests.get(f"https://itunes.apple.com/lookup?id={ids}&country=us", timeout=30)
    r.raise_for_status()
    apple_info = {str(x["trackId"]): x for x in r.json()["results"]}
    rows = []
    for brand, app_id, package in APPS:
        a = apple_info[app_id]
        rows.append({"snapshot_date": today, "brand": brand, "platform": "App Store",
                     "store_rating": round(a["averageUserRating"], 3), "rating_count": a["userRatingCount"]})
        p = app(package, lang="en", country="us")
        rows.append({"snapshot_date": today, "brand": brand, "platform": "Google Play",
                     "store_rating": round(p["score"], 3), "rating_count": p["ratings"]})
    path = DATA / "apps.csv"
    old = pd.read_csv(path) if path.exists() else pd.DataFrame()
    df = pd.concat([old, pd.DataFrame(rows)]).drop_duplicates(["snapshot_date", "brand", "platform"], keep="last")
    df.sort_values(["snapshot_date", "brand", "platform"]).to_csv(path, index=False, lineterminator="\n")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--backfill-days", type=int, default=90)
    args = ap.parse_args()

    now = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S")
    old = read_months("reviews", COLUMNS)

    new = []
    for brand, app_id, package in APPS:
        a = apple(brand, app_id, now)
        mine = old[(old.platform == "Google Play") & (old.brand == brand)]
        if len(mine):  # overlap two days so late replies get picked up
            since = pd.Timestamp(mine.review_date.max()) - timedelta(days=2)
        else:
            since = pd.Timestamp(now) - timedelta(days=args.backfill_days)
        p = play(brand, package, since, now)
        print(f"{brand:10} App Store {len(a):5}  Google Play {len(p):6}  (since {since:%Y-%m-%d})")
        new += a + p

    df = pd.concat([old, pd.DataFrame(new, columns=COLUMNS)], ignore_index=True)
    before = len(old)
    # keep the latest copy of each review (a reply or edit may have arrived since)
    df = df.drop_duplicates(["platform", "review_id"], keep="last")
    df = df.sort_values(["review_date", "platform", "brand", "review_id"]).reset_index(drop=True)
    write_months("reviews", df, "review_date")
    store_ratings(now[:10])
    print(f"reviews: {before} -> {len(df)} ({len(df) - before:+})")


if __name__ == "__main__":
    main()
