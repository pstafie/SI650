"""Write statistics for the prepared retrieval corpus."""

import json
from pathlib import Path

import pandas as pd

from prepare_corpus import (
    DROP_TYPES,
    EXCLUDED_GENRES,
    EXCLUDED_RATINGS,
    EXCLUDED_TYPES,
    MIN_TOTAL_MINUTES,
    MIN_WORDS,
    PLACEHOLDER_PATTERNS,
    RANDOM_SEED,
    build_corpus,
    split_genres,
    total_minutes,
)


PROJECT_DIR = Path(__file__).resolve().parents[1]
RAW_FILE = PROJECT_DIR / "data" / "raw" / "anime-dataset-2023.csv"
CORPUS_FILE = PROJECT_DIR / "data" / "processed" / "retrieval_corpus.csv"
REPORT_FILE = PROJECT_DIR / "reports" / "summary_stats.md"
REPORT_TEMP_FILE = REPORT_FILE.with_suffix(REPORT_FILE.suffix + ".tmp")


def markdown_table(headers, rows):
    lines = [
        "| " + " | ".join(headers) + " |",
        "| " + " | ".join("---" for _ in headers) + " |",
    ]
    lines.extend("| " + " | ".join(str(value) for value in row) + " |" for row in rows)
    return "\n".join(lines)


def percent(count, total):
    return f"{count / total:.2%}" if total else "N/A"


def main():
    raw = pd.read_csv(RAW_FILE, dtype=str, keep_default_na=False)
    expected, cleaning = build_corpus(raw)
    corpus = pd.read_csv(CORPUS_FILE, dtype=str, keep_default_na=False)
    corpus_size = len(corpus)

    assert corpus_size == cleaning["final_rows"], (
        f"Processed corpus has {corpus_size} rows; preparation predicts "
        f"{cleaning['final_rows']}. Run prepare_corpus.py first."
    )
    assert corpus["anime_id"].tolist() == expected["anime_id"].astype(str).tolist(), (
        "retrieval_corpus.csv does not match the current raw data and cleaning rules."
    )
    assert corpus["Synopsis"].tolist() == expected["Synopsis"].astype(str).tolist(), (
        "Processed synopsis text does not match the current cleaning rules."
    )
    assert corpus["Synopsis"].str.strip().ne("").all(), "Corpus contains a blank synopsis."
    for pattern in PLACEHOLDER_PATTERNS:
        assert not corpus["Synopsis"].str.contains(pattern, na=False).any(), (
            f"Corpus still contains placeholder pattern: {pattern.pattern}"
        )

    type_counts = corpus["Type"].value_counts()
    assert int(type_counts.sum()) == corpus_size, "Type counts do not sum to corpus N."
    assert not corpus["Type"].str.casefold().isin(
        {item.casefold() for item in EXCLUDED_TYPES}
    ).any(), "Corpus contains an excluded Type."

    episodes_text = corpus["Episodes"].astype(str).str.strip()
    episode_unknown = episodes_text.str.casefold().eq("unknown")
    episode_numeric = pd.to_numeric(episodes_text, errors="coerce")
    numeric_episodes = episode_numeric.notna()
    assert int(episode_unknown.sum() + numeric_episodes.sum()) == corpus_size, (
        "Episode values include an unexpected nonnumeric, non-UNKNOWN value."
    )
    episode_count_column = pd.to_numeric(corpus["Episodes_count"], errors="coerce")
    assert episode_count_column.notna().equals(numeric_episodes), (
        "Episodes_count does not match numeric Episodes values."
    )

    synopsis = corpus["Synopsis"].astype(str)
    word_counts = synopsis.str.split().str.len()
    assert word_counts.ge(MIN_WORDS).all(), "Corpus contains synopsis shorter than MIN_WORDS."
    synopsis_stats = [
        ("Mean words", f"{word_counts.mean():.2f}"),
        ("Median words", f"{word_counts.median():.2f}"),
        *[
            (f"{int(q * 100)}th percentile", f"{word_counts.quantile(q):.2f}")
            for q in (0.05, 0.25, 0.75, 0.95)
        ],
        ("Under 15 words", f"{int(word_counts.lt(15).sum()):,}"),
    ]

    runtime = pd.Series(
        [total_minutes(row.Duration, row.Episodes) for row in corpus.itertuples(index=False)],
        index=corpus.index,
        dtype="float64",
    )
    assert not runtime.lt(MIN_TOTAL_MINUTES).any(), "Corpus contains a title under MIN_TOTAL_MINUTES."
    assert not corpus["Type"].isin(DROP_TYPES).any(), "Corpus contains a dropped short-form Type."
    assert not corpus["Rating"].isin(EXCLUDED_RATINGS).any(), "Corpus contains an excluded Rating."
    runtime_rows = []
    for kind, group in runtime.groupby(corpus["Type"]):
        known = group.dropna()
        quantiles = [f"{known.quantile(q):,.0f}" if len(known) else "N/A" for q in (0, 0.25, 0.5, 0.75, 1)]
        runtime_rows.append((
            kind, f"{len(group):,}", f"{int(group.isna().sum()):,}", *quantiles,
            f"{int(known.lt(60).sum()):,}", f"{int(known.ge(300).sum()):,}",
        ))
    assert sum(int(row[1].replace(",", "")) for row in runtime_rows) == corpus_size, "Runtime table does not sum to N."

    lowercase_mask = synopsis.str.match(r"^[a-z]", na=False)
    lowercase_count = int(lowercase_mask.sum())
    lowercase_by_type = corpus.loc[lowercase_mask].groupby("Type").size()
    type_counts_all = corpus.groupby("Type").size()
    lowercase_examples = corpus.loc[
        lowercase_mask, ["anime_id", "Name", "Type", "Synopsis"]
    ].head(15)

    type_rows = [
        (kind, f"{count:,}", percent(int(count), corpus_size))
        for kind, count in type_counts.items()
    ]

    score_text = corpus["Score"].astype(str).str.strip()
    score_unknown = score_text.str.casefold().eq("unknown")
    score_numeric = pd.to_numeric(score_text, errors="coerce").notna()
    score_rows = [
        ("Numeric score", f"{int(score_numeric.sum()):,}", percent(int(score_numeric.sum()), corpus_size)),
        ("UNKNOWN score", f"{int(score_unknown.sum()):,}", percent(int(score_unknown.sum()), corpus_size)),
        ("Other nonnumeric score", f"{int((~score_numeric & ~score_unknown).sum()):,}", percent(int((~score_numeric & ~score_unknown).sum()), corpus_size)),
    ]

    genre_lists = corpus["Genres"].map(split_genres)
    genre_counts = {}
    for labels in genre_lists:
        for label in labels:
            genre_counts[label] = genre_counts.get(label, 0) + 1
    genre_label_count = genre_lists.map(len)
    genre_distribution = [
        ("0", f"{int(genre_label_count.eq(0).sum()):,}"),
        ("1", f"{int(genre_label_count.eq(1).sum()):,}"),
        ("2", f"{int(genre_label_count.eq(2).sum()):,}"),
        ("3+", f"{int(genre_label_count.ge(3).sum()):,}"),
    ]
    unknown_genres = int(corpus["Genres"].astype(str).str.strip().str.casefold().eq("unknown").sum())
    raw_genre_lists = raw["Genres"].map(split_genres)
    raw_genre_counts = {}
    for labels in raw_genre_lists:
        for label in labels:
            raw_genre_counts[label] = raw_genre_counts.get(label, 0) + 1
    raw_unknown_genre_rows = int(raw["Genres"].astype(str).str.strip().str.casefold().eq("unknown").sum())
    assert not corpus["Genres"].map(split_genres).map(
        lambda labels: bool({label.casefold() for label in labels}
        & {item.casefold() for item in EXCLUDED_GENRES})
    ).any(), "Corpus contains an excluded Genre."
    genre_rows = [(label, f"{count:,}") for label, count in sorted(genre_counts.items(), key=lambda item: (-item[1], item[0].casefold()))]

    is_ecchi = genre_lists.map(lambda labels: any(label.casefold() == "ecchi" for label in labels))
    rating_values = sorted(corpus["Rating"].astype(str).unique(), key=str.casefold)
    rating_rows = [
        (
            rating,
            f"{int((is_ecchi & corpus['Rating'].eq(rating)).sum()):,}",
            f"{int((~is_ecchi & corpus['Rating'].eq(rating)).sum()):,}",
        )
        for rating in rating_values
    ]

    time_travel_synopses = int(synopsis.str.contains("time travel", case=False, regex=False).sum())
    time_travel_genres = [label for label in genre_counts if "time travel" in label.casefold()]

    duplicate_groups = corpus.groupby("Synopsis", sort=False).size()
    duplicate_groups = duplicate_groups[duplicate_groups.gt(1)].sort_values(kind="stable")
    duplicate_titles = int(duplicate_groups.sum())
    duplicate_excess = int((duplicate_groups - 1).sum())
    raw_score_unknown = int(raw["Score"].astype(str).str.casefold().eq("unknown").sum())
    raw_episode_unknown = int(raw["Episodes"].astype(str).str.casefold().eq("unknown").sum())
    raw_blank_cells = int(raw.eq("").sum().sum())
    raw_mal_rewrite_rows = int(raw["Synopsis"].str.contains(r"\[Written by MAL Rewrite\]", case=False, regex=True).sum())
    raw_source_attribution_rows = int(raw["Synopsis"].str.contains(r"\(Source:\s*[^)]*\)", case=False, regex=True).sum())
    aired_years = [
        int(year)
        for values in raw["Aired"].astype(str).str.findall(r"(?<!\d)(?:19|20)\d{2}(?!\d)")
        for year in values
    ]
    latest_aired_year = max(aired_years) if aired_years else "unknown"
    raw_genre_rows = [
        (label, f"{count:,}")
        for label, count in sorted(raw_genre_counts.items(), key=lambda item: (-item[1], item[0].casefold()))
    ]

    report = [
        "# Anime Dataset 2023 Retrieval Corpus",
        "",
        f"Corpus: `data/processed/retrieval_corpus.csv` (N={corpus_size:,}).",
        "",
        "## Reconciliation",
        "",
        f"Raw rows: {cleaning['raw_rows']:,}.",
        f"- Blank Synopsis removed: {cleaning['blank_removed']:,} -> {cleaning['raw_rows'] - cleaning['blank_removed']:,}.",
        f"- Placeholder Synopsis removed: {cleaning['placeholder_removed']:,} -> {cleaning['after_placeholder']:,}.",
    ]
    for pattern, count in cleaning["placeholder_patterns"].items():
        report.append(f"  - `{pattern}`: {count:,}.")
    report.extend(
        [
            f"- Duplicate `anime_id` removed: {cleaning['duplicate_ids_removed']:,} -> {cleaning['after_duplicate_ids']:,}.",
            f"- Text cleanup (row counts unchanged): MAL Rewrite marker rows {cleaning['mal_rewrite_rows_changed']:,}; source-attribution rows {cleaning['source_attribution_rows_changed']:,}; period-space changed rows {cleaning['period_spacing_rows_changed']:,} ({cleaning['period_space_insertions']:,} insertions) -> {cleaning['after_text_cleaning']:,}.",
            f"- Excluded Hentai/Erotica rows: {cleaning['excluded_genres_removed']:,} "
            f"(Hentai {cleaning['excluded_genre_counts']['Hentai']:,}, Erotica {cleaning['excluded_genre_counts']['Erotica']:,}) "
            f"-> {cleaning['after_excluded_genres']:,}.",
            f"- Under `MIN_WORDS = {MIN_WORDS}` removed: {cleaning['short_removed']:,} "
            f"({', '.join(f'{kind} {count:,}' for kind, count in cleaning['short_removed_by_type'].items())}) "
            f"-> {cleaning['after_min_words']:,}.",
            f"- Excluded Type=Music rows: {cleaning['excluded_types_removed']:,} -> {cleaning['after_excluded_types']:,}.",
            f"- Junk synopsis dropped (starts `html.`/`http`, contains a newline + `ジャンル`, or >30% non-ASCII under a Latin title; list in `reports/dropped_junk.csv`): "
            f"{cleaning['junk_removed']:,} -> {cleaning['after_junk']:,}.",
            f"- Rating `{', '.join(EXCLUDED_RATINGS)}` dropped: {cleaning['excluded_ratings_removed']:,} -> {cleaning['after_excluded_ratings']:,}.",
            f"- Type {', '.join(sorted(DROP_TYPES))} dropped: {cleaning['drop_types_removed']:,} -> {cleaning['after_drop_types']:,}.",
            f"- Total runtime under `MIN_TOTAL_MINUTES = {MIN_TOTAL_MINUTES}` dropped: {cleaning['short_runtime_removed']:,} "
            f"({', '.join(f'{kind} {count:,}' for kind, count in cleaning['short_runtime_removed_by_type'].items())}) "
            f"-> {cleaning['final_rows']:,}. Unparseable Duration kept: {cleaning['runtime_unparsed_kept']:,}.",
            f"- Final N: {corpus_size:,} (equals the row count of `data/processed/retrieval_corpus.csv`; every step is asserted to sum).",
            "",
            f"### Raw Snapshot Verification — anime-dataset-2023.csv (N={len(raw):,})",
            "",
            f"Observed shape: {len(raw):,} rows x {len(raw.columns)} columns. Blank cells: {raw_blank_cells:,}; UNKNOWN Score: {raw_score_unknown:,} ({percent(raw_score_unknown, len(raw))}); UNKNOWN Episodes: {raw_episode_unknown:,}.",
            f"Synopsis placeholder rows detected: {cleaning['placeholder_removed']:,}. Raw MAL Rewrite marker rows: {raw_mal_rewrite_rows:,}; raw Source attribution rows: {raw_source_attribution_rows:,}.",
            f"Latest year appearing in Aired: {latest_aired_year}; entries after 2023 mean this is not strictly a mid-2023 snapshot.",
            f"Genres has {len(raw_genre_counts)} assigned labels and {raw_unknown_genre_rows:,} UNKNOWN rows.",
            f"Table: complete raw-dataset genre inventory for anime-dataset-2023.csv (N={len(raw):,}); UNKNOWN rows are counted separately.",
            markdown_table(["Genre", "Titles"], raw_genre_rows),
            "",
            f"### Synopsis Length — retrieval corpus (N={corpus_size:,})",
            "",
            f"Table: synopsis word-length statistics for retrieval corpus (N={corpus_size:,}).",
            markdown_table(["Measure", "Value"], synopsis_stats),
            "",
            f"### Lowercase-Leading Synopses — retrieval corpus (N={corpus_size:,})",
            "",
            f"Overall: {lowercase_count:,} ({percent(lowercase_count, corpus_size)}).",
            f"Table: lowercase-leading synopsis counts by Type for retrieval corpus (N={corpus_size:,}).",
            markdown_table(
                ["Type", "Lowercase-leading", "Type N", "Share of Type"],
                [
                    (kind, f"{int(lowercase_by_type.get(kind, 0)):,}", f"{int(total):,}", percent(int(lowercase_by_type.get(kind, 0)), int(total)))
                    for kind, total in type_counts_all.items()
                ],
            ),
            f"Examples (up to 15; first 120 synopsis characters; available={len(lowercase_examples)}):",
        ]
    )
    for row in lowercase_examples.itertuples(index=False):
        report.append(f"- anime_id {row.anime_id}, {row.Type}, {row.Name}: {json.dumps(row.Synopsis[:120], ensure_ascii=False)}")

    report.extend(
        [
            "",
            f"### Type — retrieval corpus (N={corpus_size:,})",
            f"Table: Type counts and shares for retrieval corpus (N={corpus_size:,}).",
            markdown_table(["Type", "Titles", "Share"], type_rows),
            "",
            f"### Episodes — retrieval corpus (N={corpus_size:,})",
            f"UNKNOWN episodes: {int(episode_unknown.sum()):,}; numeric episodes: {int(numeric_episodes.sum()):,}.",
            f"Share under 13 among numeric TV, ONA, and OVA episodes: "
            f"{int((episode_numeric.lt(13) & numeric_episodes & corpus['Type'].isin(['TV', 'ONA', 'OVA'])).sum()):,}/"
            f"{int((numeric_episodes & corpus['Type'].isin(['TV', 'ONA', 'OVA'])).sum()):,} "
            f"({percent(int((episode_numeric.lt(13) & numeric_episodes & corpus['Type'].isin(['TV', 'ONA', 'OVA'])).sum()), int((numeric_episodes & corpus['Type'].isin(['TV', 'ONA', 'OVA'])).sum()))}); Movies and UNKNOWN Type excluded.",
            "",
            f"### Total Runtime by Type — retrieval corpus (N={corpus_size:,})",
            "Total runtime = minutes per episode (parsed from Duration) x Episodes; UNKNOWN Episodes count as 1. Unknown runtime = Duration unparseable.",
            f"Table: total runtime in minutes by Type for retrieval corpus (N={corpus_size:,}).",
            markdown_table(
                ["Type", "Titles", "Unknown runtime", "Min", "25th pct", "Median", "75th pct", "Max", "Under 60 min", "300+ min"],
                runtime_rows,
            ),
            "",
            f"### Score Availability — retrieval corpus (N={corpus_size:,})",
            f"Table: score availability for retrieval corpus (N={corpus_size:,}).",
            markdown_table(["Score status", "Titles", "Share"], score_rows),
            "",
            f"### Genres — retrieval corpus (N={corpus_size:,})",
            f"Distinct genre labels: {len(genre_counts):,}; rows with Genres=UNKNOWN (no assigned genre): {unknown_genres:,}.",
            f"Ecchi: {genre_counts.get('Ecchi', 0):,}; Suspense: {genre_counts.get('Suspense', 0):,}.",
            f"Table: genre frequencies for retrieval corpus (N={corpus_size:,}); UNKNOWN sentinel is reported separately, not counted as a genre label.",
            markdown_table(["Genre", "Titles"], genre_rows),
            "",
            f"Table: genre-label count per title for retrieval corpus (N={corpus_size:,}).",
            markdown_table(["Genre labels per title", "Titles"], [(bucket, count) for bucket, count in [("0", genre_distribution[0][1]), ("1", genre_distribution[1][1]), ("2", genre_distribution[2][1]), ("3+", genre_distribution[3][1])]]),
            "",
            f"### Synopsis Checks — retrieval corpus (N={corpus_size:,})",
            f"Synopses containing `time travel` (case-insensitive): {time_travel_synopses:,}.",
            f"Any genre label containing `time travel`: {'yes' if time_travel_genres else 'no'}"
            + (f" ({', '.join(time_travel_genres)})." if time_travel_genres else "."),
            "",
            f"### Rating by Ecchi — retrieval corpus (N={corpus_size:,})",
            f"Table: Rating counts for Ecchi-tagged versus non-Ecchi titles in retrieval corpus (N={corpus_size:,}).",
            markdown_table(["Rating", "Ecchi count", "Non-Ecchi count"], rating_rows),
            "",
            f"### Exact Synopsis Duplicates — retrieval corpus (N={corpus_size:,})",
            f"Titles in duplicate groups: {duplicate_titles:,}; exact duplicate groups: {len(duplicate_groups):,}; excess copies: {duplicate_excess:,}.",
            "Three example groups (anime_id and title):",
        ]
    )
    for synopsis_text, _ in duplicate_groups.head(3).items():
        group = corpus.loc[corpus["Synopsis"].eq(synopsis_text), ["anime_id", "Name"]]
        members = ", ".join(f"{row.anime_id} {row.Name}" for row in group.itertuples(index=False))
        report.append(f"- {members}")

    random_rows = corpus.sample(n=min(5, corpus_size), random_state=RANDOM_SEED)
    report.extend(["", f"### Random Rows — retrieval corpus (N={corpus_size:,})", f"Fixed seed: {RANDOM_SEED}."])
    for _, row in random_rows.iterrows():
        report.extend(["", "```json", json.dumps(row.to_dict(), ensure_ascii=False, indent=2), "```"])

    shortest = corpus.assign(word_count=word_counts).sort_values(
        ["word_count", "Name", "anime_id"], kind="stable"
    ).head(10)
    report.extend(["", f"### Ten Shortest Synopses — retrieval corpus (N={corpus_size:,})"])
    for row in shortest.itertuples(index=False):
        report.append(f"- **{row.Name}** (anime_id {row.anime_id}; {row.word_count} words): {row.Synopsis}")

    report_text = "\n".join(report) + "\n"
    REPORT_FILE.parent.mkdir(parents=True, exist_ok=True)
    try:
        REPORT_TEMP_FILE.write_text(report_text, encoding="utf-8")
        REPORT_TEMP_FILE.replace(REPORT_FILE)
    except Exception:
        REPORT_TEMP_FILE.unlink(missing_ok=True)
        raise
    print(report_text)


if __name__ == "__main__":
    main()