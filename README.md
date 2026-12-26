# TV Show Board

A static TV show board in the same format as the Movie Board. **TMDb** supplies the show list, posters, trailers, summaries, season and air dates, and US streaming. **OMDb** supplies the IMDb rating, IMDb votes and (when it has one) the Rotten Tomatoes score. GitHub Actions fetch the data and commit it as JSON, and `index.html` (GitHub Pages) reads those files.

## API keys (GitHub secrets)

| Secret name | Service | Used for |
|---|---|---|
| `TMDB_Key` | [The Movie Database (TMDb)](https://www.themoviedb.org/settings/api) | Show lists, poster URL, YouTube trailer, summary, seasons, air dates, US streaming providers, IMDb id |
| `OMDB_Key` | [OMDb](https://www.omdbapi.com/) | IMDb rating, IMDb votes, Rotten Tomatoes % (if OMDb has it for the show) |

Add both under **Settings > Secrets and variables > Actions**. `TMDB_Key` can be either the v3 API key or the v4 read access token; the script detects which. Locally, set environment variables with the same names (`TMDB_Key`, `OMDB_Key`).

**The OMDb key is shared with the Movies repo.** A free OMDb key allows 1,000 requests a day, so each repo spends half: both workflows here set `OMDB_DAILY_LIMIT` to 500 and `OMDB_MARGIN` to 25 (475 usable a day), and the Movies workflows are set the same way. The two repos track their own usage separately, so keep the two limits adding up to 1,000 or less. If your key has a monthly allowance instead of a daily one, set `OMDB_MONTHLY_BUDGET` (this repo's share of it) and the jobs spend it evenly over the days left in the month, so it cannot run out early.

## Files

| File | What it is |
|---|---|
| `index.html` | The page: tabs, time frames, sort, favorites, poster tiles |
| `img/hbo-max.png`, `img/amc-plus.png` | Logos used on the HBO Max and AMC+ links |
| `shows.py` | Does all the work. `python shows.py recent` or `python shows.py history`; `python shows.py index` rebuilds `index.json` and `scores.json` from the month files and `python shows.py clean` re-applies the board rules, both with no API calls or keys |
| `shows_aired.py` | Daily, after the recent job: refreshes older shows that aired in the last 12 months (new seasons), see below. TMDb only |
| `.github/workflows/shows-daily.yml` | Daily: downloads the last 12 months of shows, then runs `shows_aired.py` |
| `.github/workflows/shows-history.yml` | Daily: builds older history with the OMDb requests left over, then starts over to refresh it |
| `data/YYYY-MM.json` | One file per premiere month, shows sorted by All score |
| `data/index.json` | List of months and show counts, plus the last update time |
| `data/scores.json` | Every show's id, premiere date, scores, a streaming flag and its last aired date (about 60 bytes a show). The page ranks from this (Trendslope reads the last aired date). Rebuilt on every run |
| `state/usage.json` | OMDb requests spent today and this month (shared by both workflows) |
| `state/history_state.json` | The next month and pass number the history job will do |
| `state/skipped.json` | TMDb ids that failed the board rules and are old enough to leave alone |
| `requirements.txt` | `requests` |

## The page

* **Tabs:** All, Rotten Tomatoes, IMDb, Votes. Each single-score tab ranks shows by that score. All averages the available Rotten Tomatoes, IMDb and Votes scores with equal weight. **Rotten Tomatoes only appears once at least 10 shows have a Rotten Tomatoes score**, because OMDb often has none for TV series; until then the RT tab and the RT chip on the cards are hidden and the cards show two chips.
* **Ranking, 12 months or less:** every tab ranks shows with **50 or more IMDb votes** (`MIN_VOTES_RECENT` in `index.html`). Shows with fewer votes, or without that tab's score, are listed under the ranked ones, marked New. Anything under 1,000 votes is listed only if it has an IMDb page and is on a major streaming service (Netflix, Hulu, Disney+, Max, Prime Video, Apple TV+, Paramount+, Peacock).
* **Ranking, over 12 months and All:** only shows with **1,000 or more IMDb votes** are listed, on every tab (`MIN_VOTES_COUNTED`).
* **Low-vote All score:** under 1,000 votes the page counts the vote part of the All average as 0. The `score` field in the data files is not changed.
* **Kept in the data:** a show from the last 12 months with an IMDb page and a US streaming service is not dropped, even with no rating or votes.
* **Time frame:** two rows based on premiere date (first air date). Top row: 1, 2, 3, 6, 12 months. Row under it: 2, 5, 10, 20 years and All.
* **Sort:** Ranking or Newest. **★ Favorites** shows only starred shows (stored in your browser under `shows_favs`). **▶ Streaming** shows only shows on a US streaming service. Both work on every tab and together.
* **Poster:** the TMDb poster URL (OMDb's poster if TMDb has none).
* **Tiles are not clickable.** Under the scores each card has a **Score Links and Trailer** label above three favicon links: **Rotten Tomatoes** (a search for the title), **IMDb** (the show's own page, built from `imdb_id`) and **YouTube** (the TMDb trailer, or teaser if there is no trailer; otherwise a YouTube search for the trailer).
* **Stream On:** a row of favicon + ↗ links, one per US streaming service the show is on (subscription and free-with-ads). Provider names that are the same service are merged (Netflix and Netflix Standard with Ads, Max Amazon Channel and HBO Max, and so on). HBO Max and AMC+ show their logo images from `img/`. Peacock, Hulu and Disney+ do not accept a search in the URL, so those three open their search pages. Services without an entry in the `SERVICES` list in `index.html`, and shows with no US service at all, get a JustWatch link; to add a service, add one line to `SERVICES`.
* **Streaming pill:** a green **▶ Streaming** pill on the poster when the show is on a US subscription or free-with-ads service; a grey **Rent / Buy** pill when it can only be rented or bought. Data is TMDb's watch providers (from JustWatch, US only), read in the same TMDb call as the trailers, so it costs no OMDb requests. It refreshes on each daily run; older history shows have no badge until they are refreshed.
* **Dates:** at the bottom of each card: **Premiered** (first air date), **Status** (just the status: Returning, Ended, Canceled, In production...), **Seasons** and **Episodes** together on one line (totals across all seasons), then **Next episode** (when TMDb knows it) or **Last aired**, each on its own line.
* **Descriptions** are cut to 5 lines with a **See more** link when they are longer.

### Scores

All scores are put on a 0 to 100 scale and averaged evenly. If a show is missing one, the average uses what it has, and `n` says how many.

| Score | Source | Scale |
|---|---|---|
| Rotten Tomatoes | OMDb `Ratings` (critic Tomatometer), when OMDb has it | Percent as is |
| IMDb | OMDb `imdbRating` | Rating x 10 |
| Votes | OMDb `imdbVotes` (adds points from 1,000 votes up) | Log scale: 1,000 = 0, 1,000,000 = 100 |

Votes plays the part Box Office plays on the Movie Board: it keeps tiny shows with a handful of ratings off the board, and gives widely watched shows a boost. Equal scores break by IMDb votes, then TMDb id.

## Keeping fake and junk shows out

TMDb is community-edited, so people can add fake shows. A show only counts if it is **in both APIs**: TMDb has it, it has an IMDb id, and OMDb recognised that id (`omdb_at` is set). Votes are ignored for anything not in both.

Shows that fail the board rules and are older than `KEEP_DAYS` (90) are removed from the month files and their TMDb id goes in `state/skipped.json`, so they are never fetched again (delete an id from that file to re-check it). Younger shows are kept, since votes and ratings may still arrive.

TMDb show types are filtered when the lists are downloaded: `SHOW_TYPES` is `0|2|3|4` (documentary, miniseries, reality, scripted), so news (1), talk shows (5) and video (6) are left out. Set `SHOW_TYPES` to an empty string in the workflows to include everything.

* `python shows.py clean` re-applies the rules to the saved data (no API calls or keys): drops failing shows, removes duplicate copies of one TMDb id, re-scores.

## How the data is built

**Recent (daily, 06:47 UTC).** TMDb discover lists shows that premiered from the first day of the month `RECENT_MONTHS` (12) months ago until today, most popular first (up to `RECENT_PAGES` x 20, so the top 1000). For each show it calls TMDb for details (includes trailers, US streaming providers and the IMDb id) and asks OMDb only if the show has no OMDb data yet or the data is `REFRESH_DAYS` (7) old. New premieres (within `NEW_SHOW_DAYS`, 14) are checked first and asked about every `NEW_SHOW_RETRY_DAYS` (3) days until they are on the board, since their votes are still coming in. This job spends at most `OMDB_RECENT_BUDGET` OMDb requests (225 in `shows-daily.yml`). The log ends with how many requests it spent and how many shows are still waiting for one; if that number stays above zero for days, raise the budget (and lower Movies' to match).

**Aired (daily, right after Recent).** `shows_aired.py` is for new seasons of older shows. The recent job goes by premiere date, so a show that premiered years ago would otherwise stay out of date until the history job reached it. This asks TMDb for the shows that aired an episode in the last `RECENT_MONTHS` months (most popular first, up to `AIRED_PAGES` x 20), keeps the ones that **premiered before that window**, and refreshes only those **already saved** in `data/`: a show's month file is named after its premiere month, so that is where it is found and updated (last aired, next episode, seasons, episodes, status, streaming). Shows that are not saved yet are skipped and the history job adds them when it gets to their month. It only uses TMDb, so it spends no OMDb requests.

**History (daily, 09:47 UTC).** Uses whatever is left of the allowance: `OMDB_DAILY_LIMIT` (500) minus `OMDB_MARGIN` (25) minus what the recent job spent. It works backwards one premiere month at a time, starting just before the recent window, taking shows with at least `HISTORY_MIN_VOTES` (30) TMDb votes, most-voted first. When the allowance runs out it saves and stops; the next day it resumes in the same month, then moves on. It reaches `HISTORY_FLOOR_YEAR` (1940), then **starts over**: the pass number in `state/history_state.json` goes up by one, it returns to the edge of the recent window and re-checks every show (new streaming services, scores, trailers). Each show records the pass that last checked it in `hp`. A new pass only spends OMDb requests on shows whose OMDb data is older than `REFRESH_DAYS`; TMDb streaming data is refreshed for every show.

Both workflows share one concurrency group and commit with a rebase-and-retry loop, so they never clash. Run either by hand from the **Actions** tab with *Run workflow*.

## JSON format

`data/index.json`: `{"updated": ISO time, "months": [{"m": "2026-10", "n": 142}, ...]}` newest first.

`data/scores.json`: `{"updated", "cols": ["id","release","rt","imdb","votes","score","st","last","tt"], "rows": [[...], ...]}`.

`data/YYYY-MM.json`: `{"month", "updated", "items": [...]}`. Each item (same field names as the Movie Board where they overlap):

| Field | Meaning |
|---|---|
| `id`, `imdb_id`, `title`, `release`, `overview` | Identity and summary. `release` is the first air date |
| `poster`, `trailer` | Image URL and YouTube URL (empty if none) |
| `status`, `seasons`, `episodes`, `last_air`, `next_air` | TMDb status, season count, total episode count (all seasons), last air date and next episode date (empty if unknown) |
| `stream`, `rentbuy` | US streaming service names (subscription + free with ads) and whether it can be rented or bought |
| `rt`, `imdb`, `votes` | Rotten Tomatoes %, IMDb rating (out of 10) and IMDb vote count (`null` if unknown) |
| `score`, `n` | Evenly weighted average (0 to 100) and how many scores it used |
| `omdb_at` | Date OMDb was last asked |
| `hp` | History pass that last checked this show (history shows only) |

## Setup

1. Put these files in a new GitHub repo called `Shows`.
2. Add the two secrets above (the same OMDb key as Movies is fine).
3. **Settings > Actions > General > Workflow permissions:** Read and write.
4. **Settings > Pages:** deploy from the main branch, root folder.
5. In the **Actions** tab, run *Update recent shows*, then *Build show history*.

Run locally: `pip install -r requirements.txt`, set `TMDB_Key` and `OMDB_Key`, run `python shows.py recent`, then serve the folder (for example `python -m http.server`) and open `index.html`.

## Settings (environment variables)

| Variable | Default | Meaning |
|---|---|---|
| `OMDB_DAILY_LIMIT` | 500 | This repo's half of the OMDb key's 1,000 a day |
| `OMDB_MARGIN` | 25 | Requests never spent (the day boundary is not exact) |
| `OMDB_RECENT_BUDGET` | 225 | Most the recent job may spend (`shows-daily.yml` sets 225) |
| `OMDB_MONTHLY_BUDGET` | 0 (off) | Only for an OMDb key with a monthly allowance: this repo's share of it, spent evenly over the days left in the month |
| `RECENT_MONTHS` | 12 | How many months back the recent and aired jobs look |
| `AIRED_PAGES` | 50 | TMDb pages (20 shows each) for `shows_aired.py` |
| `RECENT_PAGES` | 50 | TMDb pages (20 shows each) for the recent job |
| `REFRESH_DAYS` | 7 | Days before a show's OMDb data is refreshed |
| `NEW_SHOW_DAYS` | 14 | A show that premiered within this many days counts as brand new |
| `NEW_SHOW_RETRY_DAYS` | 3 | Days between OMDb re-asks for a brand-new show that is not on the board yet or that OMDb could not answer |
| `KEEP_DAYS` | 90 | A show younger than this is never dropped |
| `HISTORY_MIN_VOTES` | 30 | Minimum TMDb votes for a historical show |
| `HISTORY_FLOOR_YEAR` | 1940 | Oldest year the history job goes back to |
| `SHOW_TYPES` | `0\|2\|3\|4` | TMDb show types to include (empty = all) |

## Limits and notes

* OMDb's free data is licensed for **non-commercial use** with credit (footer on the page). Check OMDb's terms before adding ads or a paywall.
* TMDb requires the "not endorsed or certified by TMDB" notice (in the footer) and is free for non-commercial use.
* Rotten Tomatoes scores for TV series are often missing from OMDb; the board works from IMDb and Votes in that case.
* **Rankings cover the whole time frame.** The page first loads `data/scores.json`, one small file with every show's scores, so 10 Years or All ranks every show in that window at once. It then fetches the month files (poster, summary, trailer, streaming) only for the cards on screen, a few at a time as you scroll. Month files already loaded are kept.
* TMDb and OMDb parameters were written from memory of their docs and tested only against mock responses, so check the first workflow run's log.
