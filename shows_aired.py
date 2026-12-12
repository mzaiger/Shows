#!/usr/bin/env python3
"""New seasons of older shows.   python shows_aired.py

`python shows.py recent` only looks at shows by premiere date, so a show from 2019 that has just started a new season would stay out of
date until the history job came round to it. This asks TMDb for every show that aired an episode in the last RECENT_MONTHS months (by
air date), keeps the ones that premiered BEFORE that window, and refreshes only those that are already saved in data/. A show's month
file is named after its premiere month, so that is where it is looked up. Shows that are not saved yet are left for the history job to
add. TMDb only: no OMDb requests are spent here, so the OMDb allowance is not touched.
"""
import os
import sys

import shows

AIRED_PAGES = int(os.environ.get("AIRED_PAGES", "50"))      # 20 shows per page (50 = the 1000 most popular shows that aired in the window)


def run_aired():
    start = shows.add_months(shows.TODAY.strftime("%Y-%m"), -shows.RECENT_MONTHS) + "-01"      # the same window as the recent job
    q = {**shows.base_query(), "air_date.gte": start, "air_date.lte": shows.TODAY.isoformat(), "sort_by": "popularity.desc"}
    store, o = shows.Store(), shows.Omdb(0)                  # Omdb(0): TMDb data only
    older = saved = 0
    try:
        for page in range(1, min(AIRED_PAGES, 500) + 1):
            d = shows.tmdb("/discover/tv", page=page, **q)
            if "results" not in d:
                raise RuntimeError(f"TMDb discover failed: {d.get('status_message', 'no answer')}")
            for s in d["results"]:
                first = s.get("first_air_date") or ""
                if len(first) < 10 or first >= start:
                    continue                                 # premiered inside the recent window: shows.py recent already has it
                older += 1
                if str(s["id"]) not in store.month(first[:7]):
                    continue                                 # not saved yet: the history job will add it when it gets there
                shows.refresh(s["id"], store, o)
                saved += 1
                if saved % 100 == 0:
                    shows.checkpoint(store, o)
            if page >= d.get("total_pages", 0):
                break
    finally:
        shows.checkpoint(store, o)
    print(f"{older} shows that aired since {start} premiered earlier; {saved} of them were already saved and have been refreshed.")


if __name__ == "__main__":
    if not shows.TMDB_KEY:
        sys.exit("TMDB_Key is not set.")
    run_aired()
