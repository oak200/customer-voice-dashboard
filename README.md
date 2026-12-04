# Customer Voice Dashboard: US food delivery apps

**Python · GitHub Actions · Power BI · sentiment analysis · text analytics**

What are customers of DoorDash, Uber Eats, Grubhub and Instacart saying, and what kinds of customers are saying it?

This project collects new public App Store and Google Play reviews for the four apps every day. It scores each review's sentiment, tags what it is about and puts the reviewer in a customer segment. A Power BI report reads the data straight from this repository, so it stays up to date without anyone running anything.

## How it works

1. **Collect** (`scripts/collect_reviews.py`): every day at 06:15 UTC a GitHub Actions job pulls the latest US reviews from Apple's public review feed and from Google Play. Reviews are stored once each, in one file per month. Reviewer names and pictures are never stored.
2. **Enrich** (`scripts/enrich_reviews.py`):
   - **Sentiment:** a score from −1 to +1 using VADER, a sentiment model built for short social text.
   - **Themes:** 12 topics such as late delivery, missing items, refunds, fees, drivers, support and app bugs. They are found with readable keyword rules, so anyone can check why a review was tagged. A review can have several.
   - **Profile flags:** whether the reviewer sounds like a long-time customer, mentions a paid membership (DashPass, Uber One, Instacart+, Grubhub+), or says they are leaving.
   - **Segment:** one per review, for example *Chasing a refund*, *Let down by the delivery*, *Priced out* or *Members who feel short-changed*.
   - **Quotable:** whether a review can be shown as an example quote. Reviews with swearing, threats or personal remarks are left out.
3. **Report:** Power BI reads `data/manifest.csv`, then each monthly file, from this repository's public URLs. Scheduled refresh in the Power BI service needs no gateway.

## Data

| Folder | One row per | Main columns |
|---|---|---|
| `data/reviews/` | review | platform, brand, review_id, review_date (UTC), rating, app_version, title, text, thumbs_up, replied, reply_date |
| `data/scores/` | review | review_key, sentiment, sentiment_label, long_time, member, leaving, segment, quote_ok |
| `data/themes/` | review and theme | review_key, theme |

`review_key` is `A-` (App Store) or `G-` (Google Play) followed by the review id.

**Coverage:**
- **Google Play:** backfilled from 5 September 2026.
- **App Store:** the feed only holds each app's latest 500 reviews, so its history starts on 4 December 2026 and grows each day.

The reviews are public. They are stored without reviewer names, for analysis only.

## Run it yourself

```bash
pip install -r requirements.txt
python scripts/collect_reviews.py      # first run backfills 90 days of Google Play
python scripts/enrich_reviews.py
```

Oluwaseun Kolawole, Data & Insight Analyst
