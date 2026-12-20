# Anime Dataset 2023 Retrieval Corpus

Corpus: `data/processed/retrieval_corpus.csv` (N=9,979).

## Reconciliation

Raw rows: 24,905.
- Blank Synopsis removed: 0 -> 24,905.
- Placeholder Synopsis removed: 4,537 -> 20,368.
  - `no description available for this anime`: 4,535.
  - `no synopsis has been added for this series yet`: 2.
- Duplicate `anime_id` removed: 0 -> 20,368.
- Text cleanup (row counts unchanged): MAL Rewrite marker rows 0; source-attribution rows 6,757; period-space changed rows 34 (37 insertions) -> 20,368.
- Excluded Hentai/Erotica rows: 1,329 (Hentai 1,279, Erotica 50) -> 19,039.
- Under `MIN_WORDS = 10` removed: 2,420 (Movie 434, Music 486, ONA 436, OVA 197, Special 479, TV 378, UNKNOWN 10) -> 16,619.
- Excluded Type=Music rows: 2,097 -> 14,522.
- Junk synopsis dropped (starts `html.`/`http`, contains a newline + `ジャンル`, or >30% non-ASCII under a Latin title; list in `reports/dropped_junk.csv`): 1 -> 14,521.
- Rating `Rx - Hentai` dropped: 2 -> 14,519.
- Type Special dropped: 1,928 -> 12,591.
- Total runtime under `MIN_TOTAL_MINUTES = 20` dropped: 2,612 (Movie 960, ONA 1,129, OVA 427, TV 96) -> 9,979. Unparseable Duration kept: 326.
- Final N: 9,979 (equals the row count of `data/processed/retrieval_corpus.csv`; every step is asserted to sum).

### Raw Snapshot Verification — anime-dataset-2023.csv (N=24,905)

Observed shape: 24,905 rows x 24 columns. Blank cells: 0; UNKNOWN Score: 9,213 (36.99%); UNKNOWN Episodes: 611.
Synopsis placeholder rows detected: 4,537. Raw MAL Rewrite marker rows: 0; raw Source attribution rows: 6,757.
Latest year appearing in Aired: 2025; entries after 2023 mean this is not strictly a mid-2023 snapshot.
Genres has 21 assigned labels and 4,929 UNKNOWN rows.
Table: complete raw-dataset genre inventory for anime-dataset-2023.csv (N=24,905); UNKNOWN rows are counted separately.
| Genre | Titles |
| --- | --- |
| Comedy | 7,142 |
| Fantasy | 5,306 |
| Action | 4,730 |
| Adventure | 3,842 |
| Sci-Fi | 3,091 |
| Drama | 2,836 |
| Romance | 2,063 |
| Slice of Life | 1,755 |
| Supernatural | 1,494 |
| Hentai | 1,486 |
| Mystery | 847 |
| Avant Garde | 804 |
| Ecchi | 795 |
| Sports | 771 |
| Horror | 534 |
| Suspense | 242 |
| Award Winning | 241 |
| Boys Love | 169 |
| Gourmet | 146 |
| Girls Love | 113 |
| Erotica | 54 |

### Synopsis Length — retrieval corpus (N=9,979)

Table: synopsis word-length statistics for retrieval corpus (N=9,979).
| Measure | Value |
| --- | --- |
| Mean words | 94.91 |
| Median words | 87.00 |
| 5th percentile | 14.00 |
| 25th percentile | 46.00 |
| 75th percentile | 138.00 |
| 95th percentile | 195.00 |
| Under 15 words | 508 |

### Lowercase-Leading Synopses — retrieval corpus (N=9,979)

Overall: 1 (0.01%).
Table: lowercase-leading synopsis counts by Type for retrieval corpus (N=9,979).
| Type | Lowercase-leading | Type N | Share of Type |
| --- | --- | --- | --- |
| Movie | 0 | 2,041 | 0.00% |
| ONA | 0 | 1,032 | 0.00% |
| OVA | 0 | 1,916 | 0.00% |
| TV | 1 | 4,951 | 0.02% |
| UNKNOWN | 0 | 39 | 0.00% |
Examples (up to 15; first 120 synopsis characters; available=1):
- anime_id 31019, TV, Norasco (TV): "musicる TV signed up Norasco for their channel. Some of the ONA's episodes were shown and then the episodes became mostly"

### Type — retrieval corpus (N=9,979)
Table: Type counts and shares for retrieval corpus (N=9,979).
| Type | Titles | Share |
| --- | --- | --- |
| TV | 4,951 | 49.61% |
| Movie | 2,041 | 20.45% |
| OVA | 1,916 | 19.20% |
| ONA | 1,032 | 10.34% |
| UNKNOWN | 39 | 0.39% |

### Episodes — retrieval corpus (N=9,979)
UNKNOWN episodes: 234; numeric episodes: 9,745.
Share under 13 among numeric TV, ONA, and OVA episodes: 4,124/7,705 (53.52%); Movies and UNKNOWN Type excluded.

### Total Runtime by Type — retrieval corpus (N=9,979)
Total runtime = minutes per episode (parsed from Duration) x Episodes; UNKNOWN Episodes count as 1. Unknown runtime = Duration unparseable.
Table: total runtime in minutes by Type for retrieval corpus (N=9,979).
| Type | Titles | Unknown runtime | Min | 25th pct | Median | 75th pct | Max | Under 60 min | 300+ min |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Movie | 2,041 | 65 | 20 | 53 | 82 | 98 | 300 | 572 | 3 |
| ONA | 1,032 | 59 | 20 | 36 | 120 | 276 | 4,560 | 343 | 195 |
| OVA | 1,916 | 14 | 20 | 29 | 51 | 90 | 2,860 | 1,122 | 58 |
| TV | 4,951 | 150 | 20 | 276 | 312 | 630 | 48,000 | 326 | 2,534 |
| UNKNOWN | 39 | 38 | 200 | 200 | 200 | 200 | 200 | 0 | 0 |

### Score Availability — retrieval corpus (N=9,979)
Table: score availability for retrieval corpus (N=9,979).
| Score status | Titles | Share |
| --- | --- | --- |
| Numeric score | 8,144 | 81.61% |
| UNKNOWN score | 1,835 | 18.39% |
| Other nonnumeric score | 0 | 0.00% |

### Genres — retrieval corpus (N=9,979)
Distinct genre labels: 19; rows with Genres=UNKNOWN (no assigned genre): 537.
Ecchi: 571; Suspense: 164.
Table: genre frequencies for retrieval corpus (N=9,979); UNKNOWN sentinel is reported separately, not counted as a genre label.
| Genre | Titles |
| --- | --- |
| Comedy | 3,673 |
| Action | 3,222 |
| Fantasy | 2,625 |
| Adventure | 2,411 |
| Sci-Fi | 2,053 |
| Drama | 1,900 |
| Romance | 1,483 |
| Supernatural | 926 |
| Slice of Life | 841 |
| Mystery | 613 |
| Ecchi | 571 |
| Sports | 458 |
| Horror | 337 |
| Award Winning | 183 |
| Suspense | 164 |
| Boys Love | 86 |
| Gourmet | 82 |
| Girls Love | 73 |
| Avant Garde | 67 |

Table: genre-label count per title for retrieval corpus (N=9,979).
| Genre labels per title | Titles |
| --- | --- |
| 0 | 537 |
| 1 | 2,512 |
| 2 | 3,224 |
| 3+ | 3,706 |

### Synopsis Checks — retrieval corpus (N=9,979)
Synopses containing `time travel` (case-insensitive): 20.
Any genre label containing `time travel`: no.

### Rating by Ecchi — retrieval corpus (N=9,979)
Table: Rating counts for Ecchi-tagged versus non-Ecchi titles in retrieval corpus (N=9,979).
| Rating | Ecchi count | Non-Ecchi count |
| --- | --- | --- |
| G - All Ages | 12 | 1,996 |
| PG - Children | 1 | 956 |
| PG-13 - Teens 13 or older | 202 | 4,638 |
| R - 17+ (violence & profanity) | 44 | 990 |
| R+ - Mild Nudity | 304 | 462 |
| UNKNOWN | 8 | 366 |

### Exact Synopsis Duplicates — retrieval corpus (N=9,979)
Titles in duplicate groups: 144; exact duplicate groups: 65; excess copies: 79.
Three example groups (anime_id and title):
- 8 Bouken Ou Beet, 1123 Bouken Ou Beet Excellion
- 20 Naruto, 55453 Naruto (2023)
- 141 Jinki:Extend, 848 Jinki:Extend - Sorekara

### Random Rows — retrieval corpus (N=9,979)
Fixed seed: 20261011.

```json
{
  "anime_id": "49849",
  "Name": "Shinmai Renkinjutsushi no Tenpo Keiei",
  "English name": "Management of a Novice Alchemist",
  "Other name": "新米錬金術師の店舗経営",
  "Score": "6.61",
  "Genres": "Adventure, Fantasy, Slice of Life",
  "Synopsis": "After her parents are killed by bandits, young Sarasa Feed is sent to an orphanage where she learns about the prestigious world of alchemy. Determined to follow in her late parents' footsteps and become an independent business owner, she enrolls at the Royal Alchemist Academy to train and get certified as an official alchemist.\n\nFive years later, Sarasa graduates from the institution and nearly achieves her dream before realizing that she lacks the funds to do so. Left with little choice, she makes do with a low-priced storefront in a town situated far away from the bustling capital. Despite the threat of treacherous terrain and dangerous monsters in the remote countryside, Sarasa begins her exciting new life as an alchemist.",
  "Type": "TV",
  "Episodes": "12.0",
  "Aired": "Oct 3, 2022 to Dec 19, 2022",
  "Premiered": "fall 2022",
  "Status": "Finished Airing",
  "Producers": "AT-X, Nippon Columbia, Sammy, Kadokawa, Kill Time Communication",
  "Licensors": "Sentai Filmworks",
  "Studios": "ENGI",
  "Source": "Light novel",
  "Duration": "23 min per ep",
  "Rating": "PG-13 - Teens 13 or older",
  "Rank": "5774.0",
  "Popularity": "2694",
  "Favorites": "206",
  "Scored By": "22646.0",
  "Members": "57976",
  "Image URL": "https://cdn.myanimelist.net/images/anime/1963/128728.jpg",
  "Episodes_count": "12.0",
  "Synopsis_words": "120"
}
```

```json
{
  "anime_id": "30868",
  "Name": "Ajin Part 1: Shoudou",
  "English name": "Ajin: Demi-Human Movie 1: Compel",
  "Other name": "亜人　第１部「衝動」",
  "Score": "7.44",
  "Genres": "Action, Horror, Mystery, Supernatural",
  "Synopsis": "For high schooler Kei—and for at least forty-six others—immortality comes as the nastiest surprise ever.\n\nSadly for Kei, such a feat doesn't make him a superhero. In the eyes of both the general public and governments, he's a rare specimen who needs to be hunted down and handed over to scientists to be experimented on for life—a demi-human who must die a thousand deaths for the benefit of humanity.",
  "Type": "Movie",
  "Episodes": "1.0",
  "Aired": "Nov 27, 2015",
  "Premiered": "UNKNOWN",
  "Status": "Finished Airing",
  "Producers": "TOHO animation",
  "Licensors": "Sentai Filmworks",
  "Studios": "Polygon Pictures",
  "Source": "Manga",
  "Duration": "1 hr 44 min",
  "Rating": "R - 17+ (violence & profanity)",
  "Rank": "1896.0",
  "Popularity": "3074",
  "Favorites": "46",
  "Scored By": "16490.0",
  "Members": "44950",
  "Image URL": "https://cdn.myanimelist.net/images/anime/1038/112814.jpg",
  "Episodes_count": "1.0",
  "Synopsis_words": "69"
}
```

```json
{
  "anime_id": "21469",
  "Name": "Stand By Me Doraemon",
  "English name": "UNKNOWN",
  "Other name": "STAND BY ME ドラえもん",
  "Score": "8.09",
  "Genres": "Comedy, Sci-Fi",
  "Synopsis": "Nobita Nobi is an elementary student who hates studying, is bad at sports, and does everything half-heartedly. He is a pushover, unlucky, and fearful of many things. His personality makes him a failure in life, even affecting his progeny. This causes his great-great-grandchild, Sewashi, to take control of the situation.\n\nSewashi travels back in time from the 22nd century to the 20th century to meet Nobita, who is shocked to see him appear out of his drawer alongside a blue robotic cat. The robotic cat calls himself Doraemon, who claims to have been pressured by Sewashi to assist Nobita, with their ultimate goal being to provide Nobita happiness. Frustrated after seeing Nobita's hopeless state, Doraemon decides to go back to the future. However, Sewashi activates a program within Doraemon that prevents him from doing so. \n\nForced to stay, Doraemon helps Nobita using futuristic gadgets through his four-dimensional pocket—a bag containing anything inside it. Can Doraemon bring Nobita happiness and return to the future?",
  "Type": "Movie",
  "Episodes": "1.0",
  "Aired": "Aug 8, 2014",
  "Premiered": "UNKNOWN",
  "Status": "Finished Airing",
  "Producers": "Toho, Robot Communications",
  "Licensors": "UNKNOWN",
  "Studios": "Shirogumi, Shin-Ei Animation",
  "Source": "Manga",
  "Duration": "1 hr 34 min",
  "Rating": "PG - Children",
  "Rank": "478.0",
  "Popularity": "2876",
  "Favorites": "205",
  "Scored By": "35656.0",
  "Members": "51000",
  "Image URL": "https://cdn.myanimelist.net/images/anime/9/65571.jpg",
  "Episodes_count": "1.0",
  "Synopsis_words": "163"
}
```

```json
{
  "anime_id": "1594",
  "Name": "Jigoku Shoujo Futakomori",
  "English name": "Hell Girl: Two Mirrors",
  "Other name": "地獄少女 二籠",
  "Score": "7.88",
  "Genres": "Horror, Mystery, Supernatural",
  "Synopsis": "Ai Enma and her companions continue to offer their service of revenge against those who have wronged others, and the price is as steep as ever—for damning the offender to hell, the person exacting vengeance is sent to the abyss as well. As they cast soul after soul into the darkness, a new sinister force is watching them: a little girl named Kikuri.\n\nWhile Ai continues her duties, she meets a boy named Takuma Kurebayashi, known as the \"Devil's Child\" because of the horrific events that occur around him. Unfortunately, Takuma's reputation leads the townspeople to use him as a scapegoat for those who have been ferried off to hell. When things quickly spiral out of control, Ai must find a way to bring an end to this senseless violence, as it poses a threat to her very existence.",
  "Type": "TV",
  "Episodes": "26.0",
  "Aired": "Oct 7, 2006 to Apr 7, 2007",
  "Premiered": "fall 2006",
  "Status": "Finished Airing",
  "Producers": "Aniplex, SKY Perfect Well Think",
  "Licensors": "Sentai Filmworks",
  "Studios": "Studio Deen",
  "Source": "Original",
  "Duration": "25 min per ep",
  "Rating": "R - 17+ (violence & profanity)",
  "Rank": "767.0",
  "Popularity": "1380",
  "Favorites": "696",
  "Scored By": "66536.0",
  "Members": "157407",
  "Image URL": "https://cdn.myanimelist.net/images/anime/5/86975.jpg",
  "Episodes_count": "26.0",
  "Synopsis_words": "139"
}
```

```json
{
  "anime_id": "1167",
  "Name": "Samurai Gun",
  "English name": "UNKNOWN",
  "Other name": "サムライガン",
  "Score": "5.93",
  "Genres": "Action",
  "Synopsis": "It is the beginning of the industrial revolution, and feudal Japan is in turmoil. The ruling Shogun are wielding their abusive powers to instill fear and dominance over their oppressed subjects. Beatings, imprisonment, rape and even murder are the adopted tactics chosen to maintain their reign. The bloodshed must end. A group of Samurai have banded together, and, with the development of new weapons and new technology, they have both the will and the hardware to stand up and fight. Ichimatsu is one of these fighters. By day, he works incognito at a local tavern, in the evenings he frequents the brothels, and by the dark of night, he doles out some big-time, gun-barrel justice. He is here to help. He is Samurai Gun.",
  "Type": "TV",
  "Episodes": "12.0",
  "Aired": "Oct 4, 2004 to Dec 14, 2004",
  "Premiered": "fall 2004",
  "Status": "Finished Airing",
  "Producers": "Avex Entertainment, TV Asahi",
  "Licensors": "ADV Films",
  "Studios": "Studio Egg",
  "Source": "Manga",
  "Duration": "24 min per ep",
  "Rating": "R - 17+ (violence & profanity)",
  "Rank": "9169.0",
  "Popularity": "6268",
  "Favorites": "9",
  "Scored By": "2831.0",
  "Members": "9192",
  "Image URL": "https://cdn.myanimelist.net/images/anime/11/3796.jpg",
  "Episodes_count": "12.0",
  "Synopsis_words": "124"
}
```

### Ten Shortest Synopses — retrieval corpus (N=9,979)
- **Ahiru no Pekkle no Aladdin to Mahou no Lamp** (anime_id 22611; 10 words): Pekkle re-creates the story of Aladdin and His Magic Lamp.
- **Alps no Shoujo Heidi: Alm no Yama-hen** (anime_id 9548; 10 words): Condensed version of the first half of the TV series.
- **Alps no Shoujo Heidi: Heidi to Clara-hen** (anime_id 9549; 10 words): Condensed version of the second half of the TV series.
- **Anime Rakugo Kan** (anime_id 8723; 10 words): A collection of 8 stand-alone stories told in rakugo style.
- **Bakutsuri Bar Hunter Movie: Nazo no Barcode Trial! Bakutsure! Shinkaigyo Poseidon** (anime_id 39412; 10 words): Movie of Bakutsuri Bar Hunter, screened via Toei Manga Matsuri.
- **BanG Dream! Garupa☆Pico** (anime_id 37873; 10 words): Mini anime series featuring the girls from Girls Band Party!
- **Biaozhun Guige Zhanshi** (anime_id 55580; 10 words): Let the standard adventure story of extremely normal(?) people begin!
- **Biriken** (anime_id 8520; 10 words): Based on Fujiko Fujio A's manga of the same name.
- **Blood Lad: Wagahai wa Neko de wa Nai** (anime_id 18441; 10 words): Bundled with the tenth limited-edition volume of Blood Lad manga.
- **Bloomy*Cafe** (anime_id 51348; 10 words): CG shorts included in Aikatsu Planet! Mirror In☆Lab variety show.
