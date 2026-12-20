"""Write design checks (title coverage, negation base rates, BM25 negation probe) for the final corpus."""

from pathlib import Path
import re

import pandas as pd
from rank_bm25 import BM25Okapi

from prepare_corpus import split_genres


PROJECT_DIR = Path(__file__).resolve().parents[1]
RAW_FILE = PROJECT_DIR / "data" / "raw" / "anime-dataset-2023.csv"
CORPUS_FILE = PROJECT_DIR / "data" / "processed" / "retrieval_corpus.csv"
REPORT_FILE = PROJECT_DIR / "reports" / "design_checks.md"
REPORT_TEMP_FILE = REPORT_FILE.with_suffix(REPORT_FILE.suffix + ".tmp")
TOP_K = 10

# Display label -> exact Name / English name values accepted as a match (after normalization).
WELL_KNOWN_TITLES = {
    "Steins;Gate": ["Steins;Gate"],
    "Death Note": ["Death Note"],
    "Horimiya": ["Horimiya"],
    "Frieren": ["Sousou no Frieren", "Frieren: Beyond Journey's End"],
    "Dandadan": ["Dandadan", "Dan Da Dan"],
    "Chainsaw Man": ["Chainsaw Man"],
    "Spy x Family": ["Spy x Family"],
    "Jujutsu Kaisen": ["Jujutsu Kaisen", "Jujutsu Kaisen (TV)"],
    "Solo Leveling": ["Ore dake Level Up na Ken", "Solo Leveling"],
    "Kaiju No. 8": ["Kaijuu 8-gou", "Kaiju No. 8"],
    "Fullmetal Alchemist: Brotherhood": ["Fullmetal Alchemist: Brotherhood"],
    "Attack on Titan": ["Shingeki no Kyojin", "Attack on Titan"],
    "Cowboy Bebop": ["Cowboy Bebop"],
    "Neon Genesis Evangelion": ["Shinseiki Evangelion", "Neon Genesis Evangelion"],
    "One Piece": ["One Piece"],
    "Naruto": ["Naruto"],
    "Demon Slayer": ["Kimetsu no Yaiba", "Demon Slayer: Kimetsu no Yaiba"],
    "My Hero Academia": ["Boku no Hero Academia", "My Hero Academia"],
    "Hunter x Hunter (2011)": ["Hunter x Hunter (2011)"],
    "Your Name.": ["Kimi no Na wa.", "Your Name."],
    "Spirited Away": ["Sen to Chihiro no Kamikakushi", "Spirited Away"],
    "Mob Psycho 100": ["Mob Psycho 100"],
    "Vinland Saga": ["Vinland Saga"],
    "Violet Evergarden": ["Violet Evergarden"],
    "Oshi no Ko": ["Oshi no Ko", "[Oshi no Ko]"],
    "Bocchi the Rock!": ["Bocchi the Rock!"],
    "Cyberpunk: Edgerunners": ["Cyberpunk: Edgerunners"],
    "The Apothecary Diaries": ["Kusuriya no Hitorigoto", "The Apothecary Diaries"],
    "Delicious in Dungeon": ["Dungeon Meshi", "Delicious in Dungeon"],
    "Blue Lock": ["Blue Lock"],
}

# Query -> (excluded attribute label, attribute mask key)
NEGATION_QUERIES = [
    ("romance anime with no fan service", "ecchi"),
    ("romance without ecchi", "ecchi"),
    ("comedy with no fan service", "ecchi"),
    ("action anime without romance", "romance"),
    ("action anime not for kids", "g_or_pg"),
]


def normalize(text):
    return re.sub(r"[^a-z0-9]+", "", str(text).casefold())


def tokenize(text):
    return re.findall(r"[a-z0-9]+", str(text).lower())


def markdown_table(headers, rows):
    lines = [
        "| " + " | ".join(headers) + " |",
        "| " + " | ".join("---" for _ in headers) + " |",
    ]
    lines.extend("| " + " | ".join(str(value) for value in row) + " |" for row in rows)
    return "\n".join(lines)


def percent(count, total):
    return f"{count / total:.2%}" if total else "N/A"


def find_titles(frame, accepted):
    keys = {normalize(name) for name in accepted}
    mask = frame["Name"].map(normalize).isin(keys) | frame["English name"].map(normalize).isin(keys)
    return frame.loc[mask]


def main():
    raw = pd.read_csv(RAW_FILE, dtype=str, keep_default_na=False)
    corpus = pd.read_csv(CORPUS_FILE, dtype=str, keep_default_na=False)
    corpus_size = len(corpus)

    coverage_rows = []
    missing = []
    for label, accepted in WELL_KNOWN_TITLES.items():
        hits = find_titles(corpus, accepted)
        if len(hits):
            first = hits.iloc[0]
            coverage_rows.append((label, "yes", first["anime_id"], first["Name"], first["Type"]))
            continue
        raw_hits = find_titles(raw, accepted)
        if len(raw_hits):
            first = raw_hits.iloc[0]
            reason = f"in raw (anime_id {first['anime_id']}, {first['Type']}, Duration {first['Duration']}) but filtered"
        else:
            reason = "not in raw file"
        coverage_rows.append((label, "no", "", "", reason))
        missing.append((label, reason))
    present = len(WELL_KNOWN_TITLES) - len(missing)

    genre_lists = corpus["Genres"].map(split_genres)
    attributes = {
        "ecchi": ("Ecchi tag", genre_lists.map(lambda labels: "Ecchi" in labels)),
        "r_plus": ("Rating R+ - Mild Nudity", corpus["Rating"].eq("R+ - Mild Nudity")),
        "romance": ("Romance tag", genre_lists.map(lambda labels: "Romance" in labels)),
        "g_or_pg": ("Rating G or PG", corpus["Rating"].isin(["G - All Ages", "PG - Children"])),
    }
    base_rows = [
        (label, f"{int(mask.sum()):,}", percent(int(mask.sum()), corpus_size))
        for label, mask in attributes.values()
    ]

    bm25 = BM25Okapi([tokenize(text) for text in corpus["Synopsis"]])
    bm25_rows = []
    top_lists = []
    for query, key in NEGATION_QUERIES:
        scores = bm25.get_scores(tokenize(query))
        top = pd.Series(scores, index=corpus.index).sort_values(ascending=False, kind="stable").head(TOP_K).index
        label, mask = attributes[key]
        hits = int(mask.loc[top].sum())
        base = float(mask.mean())
        row = [query, label, f"{hits}/{TOP_K} ({hits / TOP_K:.0%})", f"{base:.2%}", f"{hits / TOP_K / base:.1f}x" if base else "N/A"]
        if key == "ecchi":
            r_plus = attributes["r_plus"][1]
            row.append(f"{int(r_plus.loc[top].sum())}/{TOP_K} (base {r_plus.mean():.2%})")
        else:
            row.append("")
        bm25_rows.append(row)
        top_lists.append((query, label, mask, top, scores))

    report = [
        "# Design Checks",
        "",
        f"Corpus: `data/processed/retrieval_corpus.csv` (N={corpus_size:,}). Generated by `src/design_checks.py`.",
        "",
        f"## Title Coverage — {present}/{len(WELL_KNOWN_TITLES)} present",
        "",
        "Match rule: exact Name or English name after lowercasing and removing non-alphanumerics "
        "(so `Death Note` does not match `Death Note: Rewrite`). Only the first season/main entry is checked.",
        "",
        markdown_table(["Show", "In corpus", "anime_id", "Name", "Type / note"], coverage_rows),
        "",
        "Missing:" if missing else "Missing: none.",
    ]
    report.extend(f"- {label}: {reason}." for label, reason in missing)
    report.extend([
        "",
        f"## Negation Base Rates — retrieval corpus (N={corpus_size:,})",
        "",
        markdown_table(["Attribute", "Titles", "Share of corpus"], base_rows),
        "",
        "## BM25 Negation Probe",
        "",
        f"`rank_bm25.BM25Okapi` (k1=1.5, b=0.75 defaults) over Synopsis only; tokens are lowercase `[a-z0-9]+` runs, "
        f"no stopword removal. Top {TOP_K} per query. \"Lift\" = top-{TOP_K} share / corpus base rate; "
        "a value above 1.0x means BM25 retrieves the excluded attribute more often than a random draw would. "
        "BM25 has no notion of negation: `no`, `without`, and `not` are ordinary tokens, and the negated term (e.g. `ecchi`) is scored as a positive match.",
        "",
        markdown_table(
            ["Query", "Excluded attribute", f"Top-{TOP_K} with attribute", "Corpus base rate", "Lift", "R+ in top 10 (fan-service queries)"],
            bm25_rows,
        ),
        "",
        "### Top-10 Lists",
    ])
    for query, label, mask, top, scores in top_lists:
        report.extend(["", f"**{query}** (excluded: {label})", ""])
        for rank, index in enumerate(top, start=1):
            row = corpus.loc[index]
            flag = "  **[excluded attribute]**" if mask.loc[index] else ""
            report.append(
                f"{rank}. {row['Name']} (anime_id {row['anime_id']}; {row['Type']}; {row['Genres']}; {row['Rating']}; "
                f"score {scores[index]:.2f}){flag}"
            )
    report.extend([
        "",
        "## Candidate Counts for Draft Queries",
        "",
        "_Placeholder: the 10 draft queries will be added later. For each, report the number of corpus titles "
        "that satisfy the query's hard constraints (Type, Episodes, Genres, Rating) before ranking._",
        "",
        markdown_table(["#", "Draft query", "Constraints", "Candidate count"], [(i, "TBD", "TBD", "TBD") for i in range(1, 11)]),
    ])

    report_text = "\n".join(report) + "\n"
    try:
        REPORT_TEMP_FILE.write_text(report_text, encoding="utf-8")
        REPORT_TEMP_FILE.replace(REPORT_FILE)
    except Exception:
        REPORT_TEMP_FILE.unlink(missing_ok=True)
        raise
    print(report_text)


if __name__ == "__main__":
    main()
