"""Prepare the Anime Dataset 2023 retrieval corpus."""

from collections import Counter
from pathlib import Path
import re

import pandas as pd


MIN_WORDS = 10
EXCLUDED_TYPES = ("Music",)
EXCLUDED_GENRES = ("Hentai", "Erotica")
RANDOM_SEED = 20261011
EXCLUDED_RATINGS = ("Rx - Hentai",)
MIN_TOTAL_MINUTES = 20
DROP_TYPES = {"Special"}
JUNK_NON_ASCII_SHARE = 0.30

PROJECT_DIR = Path(__file__).resolve().parents[1]
RAW_FILE = PROJECT_DIR / "data" / "raw" / "anime-dataset-2023.csv"
OUTPUT_FILE = PROJECT_DIR / "data" / "processed" / "retrieval_corpus.csv"
JUNK_FILE = PROJECT_DIR / "reports" / "dropped_junk.csv"
QUERIES_FILE = PROJECT_DIR / "data" / "queries" / "queries.csv"

PLACEHOLDER_PATTERNS = (
    re.compile(r"no description available for this anime", re.IGNORECASE),
    re.compile(r"no synopsis has been added for this series yet", re.IGNORECASE),
)
MAL_REWRITE_PATTERN = re.compile(r"\[Written by MAL Rewrite\]", re.IGNORECASE)
SOURCE_PATTERN = re.compile(r"\(Source:\s*[^)]*\)", re.IGNORECASE)
PERIOD_CAPITAL_PATTERN = re.compile(r"(?<=[A-Za-z])\.(?=[A-Z])")
ABBREVIATIONS = {"approx", "dept", "etc", "fig", "inc", "ltd", "vol"}
UNKNOWN_VALUE = "UNKNOWN"
JUNK_PREFIX_PATTERN = re.compile(r"^(html\.|http)", re.IGNORECASE)
JUNK_MARKER = "\nジャンル"
DURATION_PART_PATTERN = re.compile(r"(\d+)\s*(hr|min|sec)\b")
DURATION_UNIT_MINUTES = {"hr": 60.0, "min": 1.0, "sec": 1.0 / 60.0}


def add_period_spaces(text):
    positions = []
    for match in PERIOD_CAPITAL_PATTERN.finditer(text):
        previous = re.search(r"([A-Za-z]+)$", text[:match.start()])
        token = previous.group(1) if previous else ""
        if len(token) <= 2 or token.isupper() or token.casefold() in ABBREVIATIONS:
            continue
        positions.append(match.end())

    for position in reversed(positions):
        text = text[:position] + " " + text[position:]
    return text, len(positions)


def clean_synopsis(value):
    text = MAL_REWRITE_PATTERN.sub(" ", str(value))
    text = SOURCE_PATTERN.sub(" ", text)
    text = re.sub(r"[ \t]+", " ", text).strip()
    return add_period_spaces(text)


def split_genres(value):
    if str(value).strip().casefold() == UNKNOWN_VALUE.casefold():
        return []
    return [label.strip() for label in str(value).split(",") if label.strip()]


def non_ascii_share(text):
    text = str(text)
    return sum(ord(char) > 127 for char in text) / len(text) if text else 0.0


def is_latin_title(name):
    letters = [char for char in str(name) if char.isalpha()]
    return bool(letters) and all(ord(char) < 0x250 for char in letters)


def is_junk_synopsis(synopsis, name):
    """Scraped web junk: starts with html./http, has a literal newline + ジャンル
    (Japanese "genre" from a scraped info box), or is over 30% non-ASCII under a Latin title."""
    text = str(synopsis)
    return bool(
        JUNK_PREFIX_PATTERN.match(text)
        or JUNK_MARKER in text
        or (non_ascii_share(text) > JUNK_NON_ASCII_SHARE and is_latin_title(name))
    )


def minutes_per_episode(duration):
    """Parse MAL Duration ("1 hr 25 min", "24 min per ep", "30 sec"); None if unparseable."""
    parts = DURATION_PART_PATTERN.findall(str(duration))
    if not parts:
        return None
    return sum(int(amount) * DURATION_UNIT_MINUTES[unit] for amount, unit in parts)


def total_minutes(duration, episodes):
    """Minutes per episode times episodes; UNKNOWN/missing episodes count as 1."""
    per_episode = minutes_per_episode(duration)
    if per_episode is None:
        return None
    count = pd.to_numeric(str(episodes).strip(), errors="coerce")
    return per_episode * (1.0 if pd.isna(count) else float(count))


def labeled_anime_ids(queries):
    ids = [item for value in queries["anime_ids"] for item in str(value).split("|") if item.strip()]
    return list(dict.fromkeys(item.strip() for item in ids))


def build_corpus(raw):
    """Apply each filter in order and return the corpus plus reconciliation data."""
    required = {"anime_id", "Synopsis", "Genres", "Type", "Episodes"}
    missing_columns = required.difference(raw.columns)
    assert not missing_columns, f"Raw dataset is missing columns: {sorted(missing_columns)}"

    metrics = {"raw_rows": len(raw)}
    synopsis = raw["Synopsis"].fillna("").astype(str)
    blank_mask = synopsis.str.strip().eq("")
    metrics["blank_removed"] = int(blank_mask.sum())
    working = raw.loc[~blank_mask].copy()

    placeholder_total = pd.Series(False, index=working.index)
    metrics["placeholder_patterns"] = {}
    for index, pattern in enumerate(PLACEHOLDER_PATTERNS, start=1):
        matched = working["Synopsis"].astype(str).str.contains(pattern, na=False)
        metrics["placeholder_patterns"][pattern.pattern] = int(matched.sum())
        placeholder_total |= matched
    metrics["placeholder_removed"] = int(placeholder_total.sum())
    working = working.loc[~placeholder_total].copy()
    metrics["after_placeholder"] = len(working)

    duplicate_mask = working["anime_id"].duplicated(keep="first")
    metrics["duplicate_ids_removed"] = int(duplicate_mask.sum())
    working = working.loc[~duplicate_mask].copy()
    metrics["after_duplicate_ids"] = len(working)

    rewrite_rows = 0
    source_rows = 0
    period_rows = 0
    period_insertions = 0
    period_examples = []
    cleaned_synopses = []
    for row in working.itertuples(index=False):
        original = row.Synopsis
        rewrite_rows += bool(MAL_REWRITE_PATTERN.search(original))
        source_rows += bool(SOURCE_PATTERN.search(original))
        without_markers = SOURCE_PATTERN.sub(
            " ", MAL_REWRITE_PATTERN.sub(" ", original)
        )
        normalized = re.sub(r"[ \t]+", " ", without_markers).strip()
        cleaned, inserted = add_period_spaces(normalized)
        period_insertions += inserted
        if inserted:
            period_rows += 1
            if len(period_examples) < 10:
                before = normalized
                remaining = 10 - len(period_examples)
                for match in list(PERIOD_CAPITAL_PATTERN.finditer(before)):
                    previous = re.search(r"([A-Za-z]+)$", before[:match.start()])
                    token = previous.group(1) if previous else ""
                    if len(token) <= 2 or token.isupper() or token.casefold() in ABBREVIATIONS:
                        continue
                    position = match.end()
                    context_start = max(0, position - 35)
                    context_end = min(len(before), position + 35)
                    context_before = before[context_start:context_end]
                    relative = position - context_start
                    context_after = context_before[:relative] + " " + context_before[relative:]
                    period_examples.append((row.anime_id, row.Name, context_before, context_after))
                    if len(period_examples) >= 10 or len(period_examples) - (10 - remaining) >= 10:
                        break
        cleaned_synopses.append(cleaned)

    metrics["mal_rewrite_rows_changed"] = rewrite_rows
    metrics["source_attribution_rows_changed"] = source_rows
    metrics["period_spacing_rows_changed"] = period_rows
    metrics["period_space_insertions"] = period_insertions
    metrics["period_examples"] = period_examples[:10]
    working["Synopsis"] = cleaned_synopses

    metrics["after_text_cleaning"] = len(working)
    genre_lists = working["Genres"].map(split_genres)
    excluded_genre_mask = genre_lists.map(
        lambda labels: bool({label.casefold() for label in labels}
        & {genre.casefold() for genre in EXCLUDED_GENRES})
    )
    metrics["excluded_genre_counts"] = {
        genre: int(genre_lists.map(lambda labels: genre.casefold() in {label.casefold() for label in labels}).sum())
        for genre in EXCLUDED_GENRES
    }
    metrics["excluded_genres_removed"] = int(excluded_genre_mask.sum())
    working = working.loc[~excluded_genre_mask].copy()
    metrics["after_excluded_genres"] = len(working)

    working["Synopsis_words"] = working["Synopsis"].map(lambda text: len(text.split()))
    short_mask = working["Synopsis_words"].lt(MIN_WORDS)
    metrics["short_removed"] = int(short_mask.sum())
    metrics["short_removed_by_type"] = {
        str(kind): int(count)
        for kind, count in working.loc[short_mask].groupby("Type", dropna=False).size().items()
    }
    working = working.loc[~short_mask].copy()
    metrics["after_min_words"] = len(working)

    excluded_type_mask = working["Type"].astype(str).str.casefold().isin(
        {kind.casefold() for kind in EXCLUDED_TYPES}
    )
    metrics["excluded_type_counts"] = {
        kind: int(working["Type"].astype(str).str.casefold().eq(kind.casefold()).sum())
        for kind in EXCLUDED_TYPES
    }
    metrics["excluded_types_removed"] = int(excluded_type_mask.sum())
    working = working.loc[~excluded_type_mask].copy()
    metrics["after_excluded_types"] = len(working)

    junk_mask = pd.Series(
        [is_junk_synopsis(row.Synopsis, row.Name) for row in working.itertuples(index=False)],
        index=working.index,
    )
    metrics["junk_removed"] = int(junk_mask.sum())
    metrics["junk_rows"] = working.loc[junk_mask, ["anime_id", "Name", "Synopsis"]].copy()
    working = working.loc[~junk_mask].copy()
    metrics["after_junk"] = len(working)

    rating_mask = working["Rating"].astype(str).isin(EXCLUDED_RATINGS)
    metrics["excluded_ratings_removed"] = int(rating_mask.sum())
    metrics["excluded_rating_rows"] = working.loc[rating_mask, ["anime_id", "Name"]].values.tolist()
    working = working.loc[~rating_mask].copy()
    metrics["after_excluded_ratings"] = len(working)

    drop_type_mask = working["Type"].astype(str).isin(DROP_TYPES)
    metrics["drop_types_removed"] = int(drop_type_mask.sum())
    working = working.loc[~drop_type_mask].copy()
    metrics["after_drop_types"] = len(working)

    runtime = pd.Series(
        [total_minutes(row.Duration, row.Episodes) for row in working.itertuples(index=False)],
        index=working.index,
        dtype="float64",
    )
    short_runtime_mask = runtime.notna() & runtime.lt(MIN_TOTAL_MINUTES)
    metrics["runtime_unparsed_kept"] = int(runtime.isna().sum())
    metrics["short_runtime_removed"] = int(short_runtime_mask.sum())
    metrics["short_runtime_removed_by_type"] = {
        str(kind): int(count)
        for kind, count in working.loc[short_runtime_mask].groupby("Type", dropna=False).size().items()
    }
    working = working.loc[~short_runtime_mask].copy()
    metrics["final_rows"] = len(working)

    chain = [
        ("raw_rows", "blank_removed", None),
        (None, "placeholder_removed", "after_placeholder"),
        ("after_placeholder", "duplicate_ids_removed", "after_duplicate_ids"),
        ("after_text_cleaning", "excluded_genres_removed", "after_excluded_genres"),
        ("after_excluded_genres", "short_removed", "after_min_words"),
        ("after_min_words", "excluded_types_removed", "after_excluded_types"),
        ("after_excluded_types", "junk_removed", "after_junk"),
        ("after_junk", "excluded_ratings_removed", "after_excluded_ratings"),
        ("after_excluded_ratings", "drop_types_removed", "after_drop_types"),
        ("after_drop_types", "short_runtime_removed", "final_rows"),
    ]
    assert metrics["raw_rows"] - metrics["blank_removed"] - metrics["placeholder_removed"] == metrics["after_placeholder"], (
        "Blank/placeholder steps do not sum."
    )
    assert metrics["after_duplicate_ids"] == metrics["after_text_cleaning"], "Text cleanup changed row count."
    for before, removed, after in chain[2:]:
        assert metrics[before] - metrics[removed] == metrics[after], f"Step {removed} does not sum."
    assert sum(metrics["short_removed_by_type"].values()) == metrics["short_removed"], "MIN_WORDS by-Type does not sum."
    assert sum(metrics["short_runtime_removed_by_type"].values()) == metrics["short_runtime_removed"], (
        "Runtime by-Type does not sum."
    )

    episode_values = working["Episodes"].astype(str).str.strip()
    numeric_episodes = pd.to_numeric(
        episode_values.mask(episode_values.str.casefold().eq(UNKNOWN_VALUE.casefold())),
        errors="coerce",
    )
    working["Episodes_count"] = numeric_episodes

    original_columns = list(raw.columns)
    working = working[original_columns + ["Episodes_count", "Synopsis_words"]]

    assert working["anime_id"].is_unique, "Output contains duplicate anime_id values."
    assert working["Synopsis"].str.strip().ne("").all(), "Output contains blank synopses."
    assert not working["Synopsis"].str.contains(
        PLACEHOLDER_PATTERNS[0], na=False
    ).any(), "Output contains the primary placeholder."
    assert not working["Synopsis"].str.contains(
        PLACEHOLDER_PATTERNS[1], na=False
    ).any(), "Output contains the alternate placeholder."
    assert working["Synopsis_words"].ge(MIN_WORDS).all(), "Output violates MIN_WORDS."
    assert not working["Type"].astype(str).str.casefold().isin(
        {kind.casefold() for kind in EXCLUDED_TYPES}
    ).any(), "Output contains an excluded Type."
    assert not working["Genres"].map(split_genres).map(
        lambda labels: bool({label.casefold() for label in labels}
        & {genre.casefold() for genre in EXCLUDED_GENRES})
    ).any(), "Output contains an excluded Genre."
    assert not working["Rating"].astype(str).isin(EXCLUDED_RATINGS).any(), "Output contains an excluded Rating."
    assert not working["Type"].astype(str).isin(DROP_TYPES).any(), "Output contains a dropped short-form Type."
    assert not any(
        is_junk_synopsis(row.Synopsis, row.Name) for row in working.itertuples(index=False)
    ), "Output contains a junk synopsis."
    return working, metrics


def lost_labeled_titles(corpus, queries):
    kept = set(corpus["anime_id"].astype(str))
    return [anime_id for anime_id in labeled_anime_ids(queries) if anime_id not in kept]


def main():
    raw = pd.read_csv(RAW_FILE, dtype=str, keep_default_na=False)
    corpus, metrics = build_corpus(raw)
    queries = pd.read_csv(QUERIES_FILE, dtype=str, keep_default_na=False)
    lost = lost_labeled_titles(corpus, queries)
    if lost:
        names = raw.set_index("anime_id").reindex(lost)["Name"].fillna("?")
        for anime_id, name in names.items():
            print(f"LOST LABELED TITLE: {anime_id} {name}")
    assert not lost, f"{len(lost)} labeled titles from {QUERIES_FILE.name} were dropped; no outputs written."

    junk = metrics["junk_rows"].assign(Synopsis_first_100=lambda frame: frame["Synopsis"].str[:100])
    outputs = {
        OUTPUT_FILE: corpus.to_csv(index=False, na_rep=""),
        JUNK_FILE: junk[["anime_id", "Name", "Synopsis_first_100"]].to_csv(index=False),
    }

    temp_files = {path: path.with_suffix(path.suffix + ".tmp") for path in outputs}
    try:
        for path, text in outputs.items():
            path.parent.mkdir(parents=True, exist_ok=True)
            temp_files[path].write_text(text, encoding="utf-8")
        for path, temp_file in temp_files.items():
            temp_file.replace(path)
    except Exception:
        for temp_file in temp_files.values():
            temp_file.unlink(missing_ok=True)
        raise

    print("RECONCILIATION")
    print(f"Raw rows: {metrics['raw_rows']:,}")
    print(f"Blank Synopsis removed: {metrics['blank_removed']:,} -> {metrics['raw_rows'] - metrics['blank_removed']:,}")
    print(f"Placeholder rows removed: {metrics['placeholder_removed']:,} -> {metrics['after_placeholder']:,}")
    for pattern, count in metrics["placeholder_patterns"].items():
        print(f"  Pattern {pattern!r}: {count:,}")
    print(f"Duplicate anime_id rows removed: {metrics['duplicate_ids_removed']:,} -> {metrics['after_duplicate_ids']:,}")
    print(f"Text transforms: {metrics['mal_rewrite_rows_changed']:,} MAL Rewrite rows; "
          f"{metrics['source_attribution_rows_changed']:,} source-attribution rows; "
          f"{metrics['period_spacing_rows_changed']:,} rows changed, "
          f"{metrics['period_space_insertions']:,} spaces inserted (N unchanged: {metrics['after_text_cleaning']:,})")
    print(f"Excluded Hentai/Erotica rows: {metrics['excluded_genres_removed']:,} -> {metrics['after_excluded_genres']:,}; "
          f"Hentai {metrics['excluded_genre_counts']['Hentai']:,}, Erotica {metrics['excluded_genre_counts']['Erotica']:,}")
    print(f"Under MIN_WORDS={MIN_WORDS} removed: {metrics['short_removed']:,} -> {metrics['after_min_words']:,}")
    for kind, count in metrics["short_removed_by_type"].items():
        print(f"  {kind}: {count:,}")
    print(f"Excluded Type=Music rows: {metrics['excluded_types_removed']:,} -> {metrics['after_excluded_types']:,}")
    print(f"Junk synopsis rows removed: {metrics['junk_removed']:,} -> {metrics['after_junk']:,}")
    for anime_id, name, synopsis in metrics["junk_rows"].itertuples(index=False):
        print(f"  {anime_id} | {name}: {synopsis[:100]!r}")
    print(f"Excluded Rating rows ({', '.join(EXCLUDED_RATINGS)}): {metrics['excluded_ratings_removed']:,} -> {metrics['after_excluded_ratings']:,}")
    for anime_id, name in metrics["excluded_rating_rows"]:
        print(f"  {anime_id} | {name}")
    print(f"Excluded Type in {sorted(DROP_TYPES)}: {metrics['drop_types_removed']:,} -> {metrics['after_drop_types']:,}")
    print(f"Total runtime < MIN_TOTAL_MINUTES={MIN_TOTAL_MINUTES} removed: {metrics['short_runtime_removed']:,} -> {metrics['final_rows']:,} "
          f"(unparseable Duration kept: {metrics['runtime_unparsed_kept']:,})")
    for kind, count in metrics["short_runtime_removed_by_type"].items():
        print(f"  {kind}: {count:,}")
    print(f"Labeled titles lost: {len(lost)}")
    print(f"Saved {OUTPUT_FILE.relative_to(PROJECT_DIR)} ({len(corpus):,} rows)")
    print(f"Saved {JUNK_FILE.relative_to(PROJECT_DIR)} ({metrics['junk_removed']:,} rows)")
    print("PERIOD-SPACING EXAMPLES")
    for anime_id, name, before, after in metrics["period_examples"]:
        print(f"{anime_id} | {name}: {before!r} -> {after!r}")


if __name__ == "__main__":
    main()