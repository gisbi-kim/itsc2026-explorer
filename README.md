# IEEE ITSC 2026 Programme Explorer

The 29th IEEE International Conference on Intelligent Transportation Systems took place in Naples, Italy, on September 15–18, 2026. This snapshot of the [public InfoVaya programme](https://events.infovaya.com/event?id=179&actionMenu=sessions) was checked on December 27, 2026.

| Programme listing | Populated sessions | Entries |
|---|---:|---:|
| Regular oral | 106 | 543 |
| Invited oral | 39 | 159 |
| Poster | 3 | 42 |
| On demand | 1 | 131 |
| **Total** | **149** | **875** |

## Reading the data

- The explorer counts distinct public programme entries. The [IEEE ITSS conference recap](https://engage.ieee.org/ITSS-Newsetter-Q4-2026.html) reports 831 presentations across 147 oral sessions and 36 posters. Those figures differ from the online schedule. Use the recap for conference statistics. This index cannot establish attendance, publication or acceptance counts.
- The four Best Paper and Best Student Paper prizes come from the recap's conference awards section. Each award matched a single title in the programme.
- Names in `authors` follow InfoVaya's contributor lists. These may include only presenters, especially for posters. No affiliations or keywords are inferred. The `id` is the InfoVaya presentation identifier. The `code` identifies the session.
- The conference programme uses Naples local time. Three entries show only a start time. InfoVaya groups on-demand material under September 19, after the in-person conference. Select that day in the source programme to see the video session. Other entries appear on September 16–18. Links open the public programme, where the date and session code identify the relevant listing.
- The index omits workshops, tutorials, plenaries, activity rows and sessions with no public presentation list. The repository contains no full papers, abstracts, media or registration-only material.

## Rebuild or verify

Use Python 3.10 or later. The build makes the same read-only requests as selecting dates and opening session details in the public programme. It keeps only the listed fields, normalizes whitespace and corrects a few missing spaces in session names. It checks unique presentation IDs, normalized titles, counts, awards, fields and public URLs before writing `data.json`.

```sh
python -m pip install requests beautifulsoup4
python build.py --check
python build.py --cache ../itsc-public-cache
python -m http.server 8000
```

Open [localhost:8000](http://localhost:8000/). The first check works offline after dependencies are installed. The optional cache stores only programme metadata outside the site folder. Omit `--cache` to refresh from the source. If the official listing changes, inspect the differences before revising the validation totals.

## Using the explorer

[Open the explorer](https://gisbi-kim.github.io/itsc2026-explorer/) · [All conferences](https://gisbi-kim.github.io/conference-explorers/) · [Trends](https://gisbi-kim.github.io/itsc2026-explorer/#trends)

Use the search box to match every entered word across the public metadata. Choose a filter or select a name, session or chart bar to narrow the list. Copy link preserves the view and filters. Bookmarks are kept in this browser only. CSV exports all matching rows across pages.

The charts count distinct records per exact label. Names can have variants or refer to different people. Title terms are lowercased words with a common-word exclusion list. Counts reflect the indexed snapshot. They do not estimate acceptance rates.

The static frontend uses `index.html`, `style.css`, `app.js`, the APRL theme and mascot, and `data.json`. GitHub Pages serves the root of `main`. To verify a refresh, compare the total and session filters with the source, test search and bookmarks, and check that the row count of a filtered CSV matches the displayed total.
