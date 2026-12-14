# Work log

## 2026-12-11
- Added the `polisci-review` skill (`polisci/skill/polisci-review/`, linked from `.claude/skills/`): a runbook for review rounds plus a reference of round file formats, reconstructed from R0's files because the R0 session transcripts did not survive the move to /srv/work.
- Next: first deepening round, satellite-conflict-detection R1 on SAR for conflict and damage detection (focus on less developed countries and lighter weaponry); it tests the untested deepen steps (pool 1 re-screen, reading notes, chapter 2).
- Gaps: no script yet for the Zotero library export or the corpus merge and annotation; write them during R1.

## 2026-12-14
- Satellite-conflict-detection R1 (SAR): all 30 core papers in Zotero and the vault, 11 with PDFs; v2 summaries, appraisals (80 weaknesses) and reading notes (13 papers), 302 quotes checked; Chapter 2 written and linked from the hub.
- New scripts: `extract_pages.py`, reading-notes prompt; `export_library.py` reads Zotero's WAL. Skill updated with fetch, summary, appraisal and chapter-check lessons.
- Waiting on the user: 19 core PDFs (8 MDPI blocked for automation, the rest need the UCSD VPN or Zotero "Find Available PDF"); once in, read them in full and revise the abstract-based parts of Chapter 2.
- Next: close R1 (check the GUI shows the round); candidate R2 on optical detection of village burning.

## 2026-12-14 (later): R1 SAR, full texts added
- GUI: project counts (sources, full-text reads) now span all rounds; citekeys of chased sources come from core.json.
- The user added 13 of the 19 missing PDFs in Zotero; summarised, appraised and read them (reading notes), resent three subagents to pages they skipped; all 571 quotes verified. Chapter 2 revised from full text (main changes: resolution figures, Rakhine accuracy scope, three field-validated disaster studies, burned-out buildings). Now 26 full text, 6 abstract-only.
- Next: the 6 papers without PDFs (Tapete, Matsuoka, Hoffmann, Miura, Braun 2022, Currie & Reinke) if the user finds them; optional round on optical detection of village burning. GUI left running in tmux session `litgui`.
