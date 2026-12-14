---
name: polisci-review
description: Run Hennes's iterative political-science literature reviews in ~/research/lit-reviews (projects in rounds, each round writing one chapter to the Obsidian vault). Use when starting a review project, running an overview round (R0), adding a chapter or deepening round on a subtopic, re-analysing an existing corpus, or picking up a half-finished round. Not the upstream ARS /ars-lit-review mode.
---

# polisci-review

Runbook for the review workflow built in `polisci/` of the ARS fork
(`~/personal_projects/academic-research-skills`). It is enough to run a round. Read the design
docs only where a step points to them.

- **Project**: `~/research/lit-reviews/<slug>/`, plain files, not a git repo. Rounds live in
  `rounds/<id>/` (`r0`, then `r1-<focus>`, `r2-<focus>`, ...). File formats: [references/files.md](references/files.md).
- **Report**: one vault note per round (a chapter) plus a hub, in `~/obsidian/phd/notes/`:
  `claude report on <topic>.md` (hub, names the project folder) and
  `claude report on <topic> - chapter N <focus>.md`.
- **GUI**: `python polisci/app/server.py`, http://localhost:8765. It reads the round files, so keep
  the file names and fields in references/files.md or the GUI shows nothing.
- **Scripts**: `polisci/scripts/`, run from that folder (one imports another). Gemini and OpenAlex
  keys are read from `~/.config/secrets/env` by the scripts; never print them. Run anything that
  takes more than a few minutes (screening hundreds of items, citation chasing) in tmux.

Set these once per session:

```bash
S=~/personal_projects/academic-research-skills/polisci/scripts
P=~/research/lit-reviews/<slug>
R=$P/rounds/<round-id>
```

## Ground rules

- Never fabricate sources: every source comes from Zotero, OpenAlex or Crossref with an id or DOI.
- Every claim about a paper says what it rests on: title, abstract or full text (`read` field).
  Method critique only from full text.
- Prose: British spelling, no em dashes, dense academic style. In the vault, cite readings as
  `[[citekey|Author (Year)]]` with a page for every claim from full text.
- Nothing in the vault is overwritten. Claude may write new report notes (`generated-by: claude`)
  and a summary into an empty notes block, nothing else (see `polisci/docs/obsidian-integration.md`).
- Do not edit upstream ARS files. New scripts go in `polisci/scripts/`.

## Stop for the user at these points

1. **Protocol** (step 1): question, strands, exclusions, deferred topics. Nothing is screened before
   the user agrees.
2. **Full-text list** (step 7): which papers are read in full, with the token estimate for the
   appraisals (about 120k tokens per paper with Sonnet).
3. **Downloads**: refs-fetch's Chrome step needs one approval for the whole batch (its own skill
   says how).
4. **Chapter outline** (step 10): main argument and section headings, before writing the chapter.

Between these points, carry on without asking.

## Round types

| Type | When | Pools | Reads |
|---|---|---|---|
| Overview (R0) | New project | 2, 3, 4 (no pool 1 yet) | Maps all from abstracts; full text for a core of about 30 |
| Deepen | A chapter on one subtopic | 1, 2, 3, 4 | Full text for the included papers on the focus; focused reading notes |
| Re-analyse | New question about sources already held | 1, 2 | Full text and reading notes, no new search |

R0 has been run once (satellite-conflict-detection, 2026-11). Deepen and re-analyse have **not
been run yet**: steps marked *(untested)* are the design, not a tested procedure. When running one,
note what did not work in the round's `protocol.md` under "Changes", and fix this file afterwards.

## Steps

### 0. Where are we?

For an existing project, look before doing anything: `ls $P/rounds/*/`, read the latest round's
`protocol.md` (its "Changes" section records what happened) and `map.md`, and the hub note. Files
present tell you which step a round reached (references/files.md lists which step writes which
file). Resume from there; scripts that screen skip ids already in their output file.

### 1. Protocol

Write `$R/protocol.md` in the format of `rounds/r0/protocol.md` of satellite-conflict-detection:
title line with project, round, date, and for later rounds **"Builds on: <round id>"**; then
`## Question` (one paragraph: the GUI shows the first paragraph), `## Strands` (labelled A, B, ...;
the screening prompt expects single letters), `## Inclusion (abstract stage)`, `## Exclusion`,
`## Deferred topics (decision defer)`, `## Changes`.

For a deepening round, also read the parent round's deferred topics: they may be this round's
material. Write `$R/queries.txt`: the question plus one paragraph per strand, blank-line separated
(used for embedding ranks). **Stop: the user approves the protocol.**

### 2. Pool 1: sources the project already has *(untested)*

Deepen and re-analyse only. Candidates are the non-library sources earlier rounds screened,
including excludes and defers (their pool 3 and 4 `*_screening.jsonl`, plus `screen_v2.jsonl` in R0
of satellite-conflict-detection, joined with the candidate files for title and abstract; keep the
old decision as `r0_decision`). Library items are left to pool 2, which ranks the whole library
anyway. Write them to `$R/pool1_all.jsonl`, embed any missing ones into
`_library/openalex_embeddings.jsonl` (`embed_library.py index`), rank against `queries.txt`, and
screen the top 300 plus lower-ranked items that match the focus's key terms (R1: 830 candidates,
310 screened):

```bash
cd $S && uv run --with google-genai python screen_abstracts.py $R/pool1_to_screen.jsonl $R/protocol.md $R/pool1_screening.jsonl
```

### 3. Pool 2: the Zotero library

Export the library (reads `~/Zotero/zotero.sqlite` read-only; Zotero need not run), update the
shared embedding index and rank:

```bash
cd $S
python3 export_library.py $R/pool2_library.jsonl
uv run --with google-genai --with numpy python embed_library.py index $R/pool2_library.jsonl ~/research/lit-reviews/_library/embeddings.jsonl
uv run --with google-genai --with numpy python embed_library.py rank $R/pool2_library.jsonl ~/research/lit-reviews/_library/embeddings.jsonl $R/queries.txt $R/pool2_ranking.jsonl
```

Screen the top 150 (benchmark in `polisci/docs/workflow.md`: top 150 held 62 of 64 relevant items)
with `screen_abstracts.py` into `$R/pool2_screening.jsonl`. Items without an abstract are ranked on
the title alone; look at the high-ranked ones by eye.

### 4. Pool 3: citation chasing

Seeds: the includes so far (R0: library includes; deepen: pool 1 and 2 includes, plus any papers
the user names). Write `$R/seeds.jsonl` (`id`, `doi`, `title`, `year`), then:

```bash
cd $S
uv run python chase_citations.py resolve $R/seeds.jsonl $R/seeds_resolved.jsonl
uv run python chase_citations.py chase $R/seeds_resolved.jsonl $R/pool2_library.jsonl $R/pool3_candidates.jsonl
```

Run it in tmux (`tmux new -d -s chase "...; tmux wait-for -S chase-done"`, then wait with
`tmux wait-for chase-done` as a background command); R1's 41 seeds took about 15 minutes.
This yields thousands of candidates. Drop those pool 1 already screened (`pool3_new.jsonl`),
embed them into `_library/openalex_embeddings.jsonl` and rank. Screen everything with
`n_seeds >= 3` plus the top 200 by similarity, then further blocks of 50 to 100, and stop when a
block of 50 yields one or two includes (R1: stopped at rank 600). Record in `map.md` where you
stopped and the include rate of the last blocks.

Never pipe a long-running script into `head`: it kills the script when `head` exits (an
embedding run was cut short this way). Redirect to a log file instead.

### 5. Pool 4: keyword search for gaps

List what pools 1 to 3 do not cover (sub-questions, regions, methods), one query per line under `#`
comment headings in `$R/pool4_queries.txt`, then:

```bash
cd $S && uv run python keyword_search.py $R/pool4_queries.txt $R/pool4_candidates.jsonl --seen $R/pool2_library.jsonl $R/pool3_candidates.jsonl
```

Screen into `$R/pool4_screening.jsonl`. OpenAlex's title-and-abstract search needs every term,
so specific queries ("Sentinel-1 Darfur village destruction") often return 0. Keep the zeros (they
document the gap) and add two- or three-term variants ("radar Darfur").

### 6. Corpus and map

Merge the pools: `python3 build_corpus.py build $R` writes `$R/corpus.jsonl` and prints the
funnel. Gemini marks many candidates `maybe` (R1: 257 of 359, mostly "building stock not stated").
If maybes are more than about a third of the corpus, write `$R/protocol_second_pass.md` (the
protocol plus explicit rules that turn the usual maybe reasons into decisions), screen the maybes
with it into `$R/rescreen.jsonl`, check what it excluded on the focus's key terms, and rebuild
(`build_corpus.py build` applies `rescreen.jsonl`). Record the rules under "Changes". Then
cluster, name the clusters, and annotate:

```bash
cd $S
uv run --with google-genai --with numpy --with scikit-learn python cluster_map.py $R/corpus.jsonl $R/clusters.json --index ~/research/lit-reviews/_library/embeddings.jsonl ~/research/lit-reviews/_library/openalex_embeddings.jsonl --topic "<what the round is about>" --scan
# pick k from the silhouette scores, then rerun without --scan and with --k
python3 build_corpus.py annotate $R
```

Set `is_bridge` by hand if the round has a bridging category. Write `$R/map.md`: funnel table per pool, clusters with descriptions and most-linked papers, gaps. State
at the top that the map rests on titles and abstracts only. A deepening round on a small corpus
can skip clustering and group by sub-question instead.

### 7. Full-text list

R0: a core of about 30, the most-linked papers per cluster, the reviews, and papers that bridge
strands. Deepen: every include on the focus, unless there are far more than 30. Reuse what earlier
rounds already read: a paper with an appraisal in an earlier round keeps it. Write
`$R/core_proposal.json` (with a `why` per paper), show the user the list grouped by cluster or
sub-question and the token estimate. **Stop: the user approves.** Save the approved list as
`$R/core.json`.

### 8. Get the full texts

Per paper (details in `polisci/docs/obsidian-integration.md`, "Full-text stage"):
1. Not in Zotero, or no PDF: the refs-fetch skill (`refs-missing`, Chrome ladder, `refs-attach`).
2. No vault note: append citekeys to `~/research/lit-reviews/import-queue.txt`, then
   `xdg-open "obsidian://quickadd?vault=phd&choice=import%20queue"` (Obsidian and Zotero running).
3. No v2 summary in the note: `python3 ~/personal_projects/paper-reader/scripts/read_paper.py <note>`.
   If the notes block has the user's own notes, do not write into it (obsidian-integration.md).
4. Copy the summary to `$R/appraisal/summary/<citekey>.md`. Extract the text page by page,
   **without `-layout`** (it interleaves columns), to `$R/appraisal/text/<citekey>.txt` with a
   `=== PDF page N ===` line before each page. `paper-reader/scripts/find_pdf_path.py` finds the PDF
   for a note.

Set `zotero`, `pdf` and `zotero_key` in `core.json` (re-run `export_library.py` and match by DOI).
List papers that could not be obtained in `map.md`. `extract_pages.py $R/core.json
$R/appraisal/text` writes the page texts for every paper with a local PDF.

Lessons from R1 (2026-12):
- **Add first, then fetch.** Write the missing papers as a text reference list and run
  `refs-fetch list.txt` with Zotero open; all matched by DOI. Then look up open-access PDF links in
  OpenAlex (`locations[].pdf_url`), download each into its own folder, check the title on page 1,
  and `refs-attach FILE --doi DOI`. That got 7 of 26; MDPI blocks both scripts and the automated
  browser, so its papers need Zotero's "Find Available PDF" or the user.
- **Chrome must be on the machine where the review runs.** Before the Chrome ladder, check that
  Google Chrome runs on this host (`pgrep -f /opt/google/chrome`); otherwise downloads land on
  another machine and `refs-grab` finds nothing. Also check the UCSD VPN is up (no VPN interface
  means subscription pages show "Get Access").
- **Never summarise into a note that holds the user's own notes.** `read_paper.py` replaces the
  whole notes block. If the block has more than the empty Connections / Key takeaways template, copy
  the note to `$R/appraisal/note_copies/` and run `read_paper.py` on the copy.
- **A PDF added after the vault import is not linked in the note.** `read_paper.py` then fails
  with "No [**PDF**](file://...) link found". The note's `> [!info]- Info` line ends with an empty
  slot (`| `) after the DOI; append `[**PDF**](file:///<path with spaces as %20>)`, taking the path
  from `extract_pages.pdf_paths` via the paper's `zotero_key`. Check the title on page 1 of each
  newly attached PDF first (Zotero's "Find Available PDF" can attach the wrong file).
- When PDFs arrive after the chapter is written, run steps 8 to 10 for them only, revise the
  abstract-based statements, and log the revision in `protocol.md`; keep the chapter's other text.
- The Zotero database keeps new items in `zotero.sqlite-wal` until Zotero checkpoints;
  `export_library.py` and `extract_pages.py` read a copy with the log, so they see them.

### 9. Appraisal (and focused reading notes)

One Sonnet subagent per paper (`model: sonnet`), several in parallel. Its prompt is
`polisci/prompts/appraisal.md` followed by the review question, the paths of `SUMMARY` and `TEXT`,
and the output path `$R/appraisal/out/<citekey>.md`. Then:

```bash
cd $S
python check_quotes.py $R/appraisal/out $R/appraisal/text --summary $R/appraisal/quote_check.json
python compile_appraisals.py $R/appraisal/out $R/core.json $R/appraisal/appraisals.json $R/appraisal/table.md
```

Fix every quote the checker cannot find (look it up in the text; never keep an unverified quote).

**Deepen rounds**: one subagent per paper writes both the appraisal and focused reading notes
(`polisci/prompts/reading_notes.md`) from the same reads. Put the review question and the focus
points (the notes' `##` headings) in `$R/focus.md`; the subagent prompt names the three prompt
files, SUMMARY, TEXT and both output paths. Papers appraised in an earlier round get reading notes
only, from that round's summary and text. Run `check_quotes.py $R/reading-notes $R/appraisal/text`
too (notes use the same `**Evidence**:` line). Papers from an earlier round have their text in that
round's folder: symlink all texts into one scratch folder for the check.

**Check what each subagent read.** Subagents report the pages they skipped; they sometimes skip
the core of a long paper (R1: a review's whole methods section). List the headings on the skipped
pages, and send the subagent back (SendMessage resumes it with its context) when they bear on the
focus points. References, author contributions and acknowledgements may stay unread.

### 10. Chapter

Read the appraisals (or `table.md` and the "For this review" sections), the reading notes and
`map.md`. Propose the chapter's main argument and headings. **Stop: the user approves the
outline.** Then write the chapter note in the style of chapter 1 of satellite-conflict-detection:
frontmatter as there (`generated-by: claude`, `Connections` to the hub), a bold one-paragraph
argument, a `[!info] Basis of this chapter` callout (what rests on abstracts, what on full text,
counts), then sections of short claims with linked citations and pages. A later chapter assumes
the earlier ones and refers back ("as in Chapter 1") instead of repeating them.

Before closing, check the chapter mechanically: every quoted phrase must occur in a paper text or
abstract (use `norm` from `check_quotes.py`), and every `[[link]]` must resolve to a vault note. A
paraphrase in quotation marks is the usual failure. Mark statements that rest on abstracts
*(abstract)*, and give the full-text and abstract-only counts from `core.json`, not from memory.

Update the hub: add the chapter to `## Chapters` with a one-line gist. The hub is the only existing
text that changes.

### 11. Close the round

- Add the round's outcome and anything that deviated from this runbook to `protocol.md` "Changes".
- Set `read: "full_text"` in `corpus_annotated.json` for every paper read in full (match by DOI or
  title; include papers from earlier rounds that got reading notes). `build_corpus.py` only knows
  `abstract` and `title`.
- Check the GUI shows the round (sources, map, chapter). Its project-level counts are distinct
  sources and distinct full-text reads (appraised, or `read: "full_text"`) across all rounds.
- If a step of this runbook was wrong or missing, fix this skill and commit it in the repo.
- Append to `WORKLOG.md` in the repo (what was done, what is next, anything waiting on the user).
