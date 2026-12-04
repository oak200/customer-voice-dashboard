"""Monthly CSV files: data/<kind>/YYYY-MM.csv, plus data/manifest.csv listing the months.

Power BI reads the manifest first, then one file per month, so no single file grows too big for GitHub.
"""
from pathlib import Path

import pandas as pd

DATA = Path(__file__).resolve().parent.parent / "data"


def read_months(kind, columns=None):
    files = sorted((DATA / kind).glob("*.csv"))
    if not files:
        return pd.DataFrame(columns=columns)
    return pd.concat([pd.read_csv(f, dtype={"review_id": str}, keep_default_na=False, na_values=[""])
                      for f in files], ignore_index=True)


def write_months(kind, df, date_col):
    folder = DATA / kind
    folder.mkdir(parents=True, exist_ok=True)
    month = df[date_col].str[:7]
    for m, part in df.groupby(month):
        part.to_csv(folder / f"{m}.csv", index=False, lineterminator="\n")
    if kind == "reviews":
        counts = month.value_counts().sort_index()
        pd.DataFrame({"month": counts.index, "reviews": counts.values}).to_csv(
            DATA / "manifest.csv", index=False, lineterminator="\n")
