# Files of a review project

Formats as R0 of `satellite-conflict-detection` wrote them (2026-11). The GUI
(`polisci/app/server.py`) reads the files marked **GUI**; keep their names and fields.

```
~/research/lit-reviews/
  _library/embeddings.jsonl           embedding cache for Zotero items (shared by all projects)
  _library/openalex_embeddings.jsonl  embedding cache for OpenAlex candidates (shared)
  import-queue.txt                    citekeys waiting for vault import (QuickAdd "import queue")
  <slug>/
    user.json                         written by the GUI only: overrides and notes. Read it, never write it.
    rounds/<id>/                      r0, r1-<focus>, ...; the GUI sorts rounds by folder name
```

## Per round, in the order the steps write them

| File | Step | Content |
|---|---|---|
| `protocol.md` **GUI** | 1 | Question, strands, inclusion, exclusion, deferred topics, changes. GUI shows the first paragraph under `## Question` as the project question (from `r0`). |
| `queries.txt` | 1 | Question plus one paragraph per strand, blank-line separated. Input to embedding ranks. |
| `pool1_all.jsonl`, `pool1_ranking.jsonl`, `pool1_to_screen.jsonl`, `pool1_screening.jsonl` | 2 | Earlier rounds' non-library sources (pool 3 fields plus `r0_decision`, `r0_defer_to`), their rank against `queries.txt`, the part sent to screening, screening output. |
| `pool2_library.jsonl` | 3 | Zotero export, one item per line: `id` (= citekey), `zotero_key`, `citekey`, `type`, `title`, `year`, `authors` (surnames), `doi`, `abstract`, `in_vault`, `pdf` (from `export_library.py`; R0's export had no `id` or `pdf`). |
| `pool2_ranking.jsonl` | 3 | `id`, `rank`, `score`, `best_query` (index of the closest paragraph in `queries.txt`). |
| `pool2_screening.jsonl` | 3 | Screening output (below). |
| `seeds.jsonl` → `seeds_resolved.jsonl` | 4 | Seeds (`id`, `doi`, `title`, `year`) and their OpenAlex match (`resolved`, `openalex`, metadata, `abstract`). |
| `pool3_candidates.jsonl` | 4 | OpenAlex works linked to seeds: `id` (= OpenAlex W-id), `openalex`, `doi`, `title`, `year`, `authors` (full names), `venue`, `type`, `cited_by_count`, `abstract`, `n_seeds`, `cited_by_seeds`, `cites_seeds`. |
| `pool3_ranking.jsonl`, `pool3_to_screen.jsonl`, `pool3_screening.jsonl` | 4 | Ranking, the block(s) sent to screening, screening output. |
| `pool4_queries.txt`, `pool4_candidates.jsonl`, `pool4_screening.jsonl` | 5 | Gap queries (`#` headings), OpenAlex hits (pool 3 fields plus the queries that found each), screening output. |
| `corpus.jsonl` | 6 | Includes and maybes from all pools (fields below). |
| `clusters.json` **GUI** | 6 | List of `cluster`, `name`, `description`, `basis`, `size`, `members` (ids). |
| `corpus_annotated.json` **GUI** | 6 | List: corpus rows plus `links`, `is_bridge`, `is_review`, `cluster` (name). |
| `map.md` **GUI** | 6 | Funnel per pool, clusters, gaps, coverage caveats. |
| `core_proposal.json` → `core.json` **GUI** | 7, 8 | List: `id`, `citekey`, `doi`, `title`, `year`, `authors`, `cluster`, `links`, `pool`, `in_vault`, `why`; step 8 adds `zotero`, `pdf` (bools). |
| `fetch/` | 8 | refs-fetch output for papers not in Zotero (`refs.json`, `report.csv`). |
| `appraisal/summary/<citekey>.md` | 8 | Copy of the paper's v2 Gemini summary from its vault note. |
| `appraisal/text/<citekey>.txt` | 8 | `pdftotext` without `-layout`, each page preceded by `=== PDF page N ===`. |
| `appraisal/out/<citekey>.md` **GUI** | 9 | Appraisal in the `polisci/prompts/appraisal.md` format. |
| `appraisal/quote_check.json` | 9 | `{citekey: {quotes, not_found}}` from `check_quotes.py`. |
| `appraisal/appraisals.json` **GUI**, `appraisal/table.md` | 9 | `{citekey: {main_claim, paper_type, design, contribution, validation, weaknesses, ...}}` and the summary table, from `compile_appraisals.py`. |
| `reading-notes/<citekey>.md` | 9 | *(Deepen rounds, not used yet.)* Focused notes with quotes and pages. |

## Screening output (one line per candidate)

`{"id", "decision": "include"|"maybe"|"defer"|"exclude", "strand": "A"|"B"|...|null, "defer_to": topic|null, "reason"}`

## Corpus row

`id` (citekey for library items, OpenAlex W-id otherwise), `citekey` (null if not in Zotero),
`openalex`, `doi`, `title`, `year`, `authors`, `venue`, `type`, `cited_by_count`, `abstract`,
`in_vault`, `n_seeds`, `cited_by_seeds`, `cites_seeds`,
`pool` (`library` | `citation` | `search`; deepen rounds add `project` for pool 1),
`decision`, `strand`, `reason`,
`read` (`title` | `abstract` | `full_text`: what the screening decision rests on).

Annotations in `corpus_annotated.json`:
- `links`: number of seeds the source cites or is cited by
- `is_review`: a review or survey
- `is_bridge`: connects the strands (R0: compares satellite measures with event data)
- `cluster`: cluster name from `clusters.json`

## Vault

- `~/obsidian/phd/readings/<citekey>.md`: literature note; the v2 summary sits between
  `%% begin notes %%` and `%% end notes %%`.
- `~/obsidian/phd/notes/claude report on <topic>.md`: hub. Must contain `lit-reviews/<slug>` so the
  GUI finds it.
- `~/obsidian/phd/notes/claude report on <topic> - chapter N <focus>.md`: one note per round.

## Added in R1

- `pool3_new.jsonl`: pool 3 candidates not already screened in pool 1 (what is ranked and screened).
- `protocol_second_pass.md`, `maybe_to_rescreen.jsonl`, `rescreen.jsonl`: second screening pass over
  the maybes; `build_corpus.py build` applies `rescreen.jsonl`. Corpus rows it decided carry
  `rescreened: true`.
- `core_proposal.json` rows carry `group` (how the list is shown to the user) and `strand`.
- The GUI reads `clusters.json` only from `r0` (the Rounds screen shows R0's clusters for every
  round); per-round clusters are a GUI change still to make.
