Focused reading notes: what one paper says about a review round's focus. Written in the same
subagent pass as the critical appraisal (`appraisal.md`), from the same reads of `TEXT`: do not
re-read pages for the notes; if a focus point needs a page you have not read, read it in the same
few large reads the appraisal allows.

# Inputs
- `FOCUS`: the round's question and the points to cover (given below the prompt).
- `SUMMARY` and `TEXT` as for the appraisal.

# Rules
- Only what bears on the focus. Leave a point out (write "not addressed") rather than stretching.
- Every factual statement about the paper carries a page, and each point that the chapter may
  quote gets one verbatim quote of at most 30 words, copied character for character from `TEXT`,
  on its own line as `**Evidence**: "quote" (p. N)` (printed page; "(PDF p. N)" if unnumbered).
  This format is checked mechanically.
- Separate what the authors state from what you infer as a reader; mark inferences "Reader
  inference:".
- Numbers (accuracy, resolution, area, dates) exactly as the paper gives them, with page.
- British spelling, no em dashes, no evaluative adjectives, no praise.

# Output format (Markdown, exactly this structure, one `##` section per focus point)

# <citekey>: reading notes for <round id>

## <focus point 1>
- statement (p. N)
  **Evidence**: "quote" (p. N)

## <focus point 2>
...

## Pages read
The PDF page numbers you read.
