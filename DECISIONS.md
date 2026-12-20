# Dataset Pipeline Decisions

## Inputs and Snapshot

- Archive: `archive.zip` is left untouched. Only `anime-dataset-2023.csv` was extracted to `data/raw/`; all other archive members remain unextracted.
- Raw data: 24,905 rows, 24 columns. `data/raw/` is treated as immutable.
- The described column list matches the file. Empty cells: 0; missing values use the `UNKNOWN` text sentinel.
- `Aired` contains entries through 2025 (44 entries in 2024 and 5 in 2025), so the file is not strictly a mid-2023 snapshot despite its name.
- Score is `UNKNOWN` for 9,213/24,905 raw rows (36.99%), not about 20%.
- Episodes are numeric-looking strings such as `26.0`; 611 raw rows use `UNKNOWN`.
- The primary synopsis placeholder appears in 4,535 rows (18.21%). Two additional rows use “No synopsis has been added for this series yet” (one includes a help/update instruction).
- Raw synopses have no `[Written by MAL Rewrite]` markers and 6,757 rows with `(Source: ...)` attribution.
- Raw Genres contains 21 assigned labels and 4,929 `UNKNOWN` rows. `School`, `Harem`, `Mecha`, `Military`, `Kids`, and `Shounen` are absent; `Hentai` and `Erotica` are present. Full raw genre counts are generated in `reports/summary_stats.md`.
- Rating is the age-rating text; the raw file has seven distinct values including `UNKNOWN`.

## Constants

- `MIN_WORDS = 10`: count whitespace-separated words after synopsis cleanup.
- `EXCLUDED_TYPES = ("Music",)`: applied last; 2,097 rows removed after earlier filters.
- `EXCLUDED_GENRES = ("Hentai", "Erotica")`: exact case-insensitive genre-label exclusions; 1,329 rows removed (Hentai 1,279, Erotica 50).
- `RANDOM_SEED = 20261011`: fixed seed for the five-row report sample.
- Junk synopsis rule (`is_junk_synopsis`, `JUNK_NON_ASCII_SHARE = 0.30`): a synopsis is scraped web junk if it (a) starts with `html.` or `http` (case-insensitive), (b) contains a literal newline followed by `ジャンル` (Japanese "genre", the header of a scraped info box), or (c) is more than 30% non-ASCII characters while the Name is Latin script. On the corpus this catches exactly one row, anime_id 55722 *No More Princes* (`html.serialization_informationFIN.\nジャンル...`); dropped rows are written to `reports/dropped_junk.csv`. Inspected and kept: 5 synopses containing a URL partway through, and 3 synopses with 10–30% non-ASCII from Japanese episode titles. All 8 are real descriptions.
- `EXCLUDED_RATINGS = ("Rx - Hentai",)`: drops 2 titles with no Hentai/Erotica genre label but an Rx rating (1342 *Violence Jack: Jigoku Gai-hen*, 7155 *Beat Shot!!*). The genre exclusion alone left these in; the rating is the stronger signal.
- `DROP_TYPES = {"Special"}` and `MIN_TOTAL_MINUTES = 20`: short-form filter, applied last. A title is dropped if Type is Special, or if total runtime (minutes per episode x Episodes) is under 20 minutes. Duration is parsed as any combination of `N hr`, `N min`, `N sec`, with or without `per ep`; MAL's Duration is always per episode. Unparseable Duration (only `Unknown` occurs) keeps the row. UNKNOWN Episodes counts as 1 episode. UNKNOWN Type rows are kept unless one of the two conditions applies.
- Why the short-form filter: promos, CMs, picture dramas, recaps, and shorts dominated BM25 top-20 lists. Their synopses are short, and BM25 length normalization (b=0.75) boosts short documents that contain one query term. These entries are rarely what a recommendation query is asking for. Specials are dropped wholesale because the Type is mostly DVD extras, recaps, and picture dramas, regardless of runtime. Applied alone to the earlier 14,522-row corpus, the filter dropped 4,541 rows and kept 9,981 (Special 1,928; under 20 min: ONA 1,130, Movie 960, OVA 427, TV 96).
- Labeled titles: all 216 unique anime_ids in `data/queries/queries.csv` must survive. `prepare_corpus.py` asserts this before writing anything and prints any lost title. Current result: 0 lost.
- All-or-nothing output: `prepare_corpus.py` runs every assertion (per-step sums, by-Type sums, no excluded Type/Genre/Rating/junk, labeled-title survival) before writing. It then writes the corpus and `reports/dropped_junk.csv` to temp files and swaps both in, so a failed check leaves the previous outputs untouched.
- Episode values are converted numerically for `Episodes_count`; `UNKNOWN` and nonnumeric values become blank.
- A Genres value equal to `UNKNOWN` means no assigned genre labels; it is not counted as a genre label.

## Ordered Cleaning Log

Counts below are from the 24,905-row raw file; each step reports rows removed and rows remaining.

1. Blank Synopsis: 0 removed; 24,905 remain.
2. Placeholder Synopsis: 4,537 removed (4,535 primary + 2 alternate); 20,368 remain.
3. Duplicate `anime_id`: 0 removed; 20,368 remain.
4. Synopsis text cleanup does not change row count: 0 MAL Rewrite marker rows; 6,757 rows with trailing source attributions stripped; 34 rows changed by period-capital spacing (37 spaces inserted). Source attribution matching removes a trailing `(Source: ...)` group. Period spacing applies only when a period after an alphabetic token longer than two characters is directly followed by a capital; `.hack//`, `Mr.X`, decimals, and listed abbreviations are protected.
5. Hentai/Erotica genre exclusion: 1,329 removed (Hentai 1,279; Erotica 50); 19,039 remain.
6. Fewer than `MIN_WORDS` words: 2,420 removed; 16,619 remain. By Type: Movie 434, Music 486, ONA 436, OVA 197, Special 479, TV 378, UNKNOWN 10.
7. `Type == "Music"`: 2,097 removed; 14,522 remain.
8. Junk synopsis: 1 removed (55722); 14,521 remain.
9. Rating `Rx - Hentai`: 2 removed; 14,519 remain.
10. `Type == "Special"`: 1,928 removed; 12,591 remain.
11. Total runtime under `MIN_TOTAL_MINUTES = 20`: 2,612 removed (Movie 960, ONA 1,129, OVA 427, TV 96); final retrieval corpus has 9,979 rows. 326 rows with `Unknown` Duration were kept. The junk row 55722 was a short ONA, so ONA shows 1,129 here rather than the 1,130 in the standalone sanity check.

The scripts regenerate these counts from the raw file. `src/prepare_corpus.py` writes the processed corpus atomically; `src/stats.py` regenerates the summary report and validates the processed output; `src/design_checks.py` regenerates `reports/design_checks.md` (title coverage, negation base rates, BM25 negation probe).
Oct 22: parser frozen (v4, sha256 d5020ea3...). Dev queries Q006, Q013, Q015, Q016, Q018. Test queries Q101-Q115 written after the freeze. No parser changes after test results.
