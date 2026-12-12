"""Merge a round's screened pools into its corpus, and annotate it after clustering.

build     Joins each pool's screening output with its candidate file and writes every include
          and maybe to ROUND/corpus.jsonl, one row per source, de-duplicated by DOI and title.
          When a source turns up in several pools, the library record wins (it has the citekey)
          and the strongest decision is kept (include > maybe). `links` is the number of this
          round's seeds the source cites or is cited by (from pool 3, 0 if unknown).
rescreen  If ROUND/rescreen.jsonl exists (a second screening pass over the maybes), its
          decisions replace the first ones; excluded or deferred sources leave the corpus.
annotate  Writes ROUND/corpus_annotated.json: the corpus plus `cluster` (name, from
          clusters.json), `is_review` (title says review, survey or overview) and `is_bridge`
          (false unless set by hand: what bridges strands depends on the round).

Pools and their files (a pool whose files are missing is skipped):
  project  pool1_screening.jsonl  + pool1_all.jsonl
  library  pool2_screening.jsonl  + pool2_library.jsonl
  citation pool3_screening.jsonl  + pool3_candidates.jsonl
  search   pool4_screening.jsonl  + pool4_candidates.jsonl

Usage:
    python build_corpus.py build ROUND
    python build_corpus.py annotate ROUND
"""

import argparse
import json
import re
from pathlib import Path

POOLS = [("library", "pool2"), ("project", "pool1"), ("citation", "pool3"), ("search", "pool4")]
CANDIDATES = {"pool1": "pool1_all", "pool2": "pool2_library", "pool3": "pool3_candidates",
              "pool4": "pool4_candidates"}
FIELDS = ["id", "citekey", "openalex", "doi", "title", "year", "authors", "venue", "type",
          "cited_by_count", "abstract", "in_vault", "n_seeds", "cited_by_seeds", "cites_seeds"]
RANK = {"include": 2, "maybe": 1}
REVIEW = re.compile(r"\b(review|survey|overview|state of the art|meta-analysis)\b", re.I)


def jsonl(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.open()] if path.exists() else []


def norm_title(t: str | None) -> str:
    return re.sub(r"\W+", "", (t or "").lower())


def build(rnd: Path) -> None:
    links = {c["id"]: c.get("n_seeds") or 0 for c in jsonl(rnd / "pool3_candidates.jsonl")}
    links_doi = {(c.get("doi") or "").lower(): c.get("n_seeds") or 0
                 for c in jsonl(rnd / "pool3_candidates.jsonl") if c.get("doi")}
    corpus: dict[str, dict] = {}   # key -> row
    alias: dict[str, str] = {}     # doi or title -> key
    counts = {}
    for pool, prefix in POOLS:
        cands = {c["id"]: c for c in jsonl(rnd / f"{CANDIDATES[prefix]}.jsonl")}
        decisions = jsonl(rnd / f"{prefix}_screening.jsonl")
        kept = [d for d in decisions if d["decision"] in RANK]
        counts[pool] = (len(decisions), sum(d["decision"] == "include" for d in kept),
                        sum(d["decision"] == "maybe" for d in kept))
        for d in kept:
            c = cands[d["id"]]
            doi = (c.get("doi") or "").lower().removeprefix("https://doi.org/")
            keys = [k for k in (doi, norm_title(c.get("title"))) if k]
            key = next((alias[k] for k in keys if k in alias), None)
            row = {f: c.get(f) for f in FIELDS}
            if pool == "library":
                row["openalex"] = None
            row.update(pool=pool, decision=d["decision"], strand=d.get("strand"),
                       reason=d.get("reason"), read="abstract" if c.get("abstract") else "title",
                       links=links.get(c["id"]) or links_doi.get(doi, 0))
            if key is None:
                key = row["id"]
                corpus[key] = row
            else:
                old = corpus[key]
                if RANK[row["decision"]] > RANK[old["decision"]]:
                    for f in ("decision", "strand", "reason"):
                        old[f] = row[f]
                for f in FIELDS + ["links"]:   # fill gaps (e.g. abstract missing in Zotero)
                    if not old.get(f) and row.get(f):
                        old[f] = row[f]
                if old.get("abstract"):
                    old["read"] = "abstract"
            for k in keys:
                alias.setdefault(k, key)
    # A second pass over the maybes (rescreen.jsonl, same format as screening output) overrides
    # the first decision; sources it excludes or defers leave the corpus.
    rescreen = {d["id"]: d for d in jsonl(rnd / "rescreen.jsonl")}
    for key, row in list(corpus.items()):
        d = rescreen.get(row["id"])
        if d is None:
            continue
        if d["decision"] not in RANK:
            del corpus[key]
            continue
        row.update(decision=d["decision"], strand=d.get("strand") or row["strand"],
                   reason=d.get("reason"), rescreened=True)
    if rescreen:
        print(f"rescreen: {len(rescreen)} maybes decided again")
    with (rnd / "corpus.jsonl").open("w") as fh:
        for row in corpus.values():
            fh.write(json.dumps(row) + "\n")
    for pool, (n, inc, may) in counts.items():
        print(f"{pool:<9} screened {n:>4}  include {inc:>3}  maybe {may:>3}")
    rows = list(corpus.values())
    print(f"corpus: {len(rows)} sources, {sum(r['decision'] == 'include' for r in rows)} include, "
          f"{sum(r['decision'] == 'maybe' for r in rows)} maybe")


def annotate(rnd: Path) -> None:
    corpus = jsonl(rnd / "corpus.jsonl")
    clusters = json.loads((rnd / "clusters.json").read_text()) if (rnd / "clusters.json").exists() else []
    member = {m: c["name"] for c in clusters for m in c["members"]}
    for row in corpus:
        row["cluster"] = member.get(row["id"])
        row["is_review"] = bool(REVIEW.search(row.get("title") or ""))
        row.setdefault("is_bridge", False)
    (rnd / "corpus_annotated.json").write_text(json.dumps(corpus, indent=1))
    print(f"{len(corpus)} sources annotated, {sum(r['cluster'] is None for r in corpus)} without cluster")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["build", "annotate"])
    ap.add_argument("round")
    args = ap.parse_args()
    rnd = Path(args.round).expanduser()
    build(rnd) if args.cmd == "build" else annotate(rnd)


if __name__ == "__main__":
    main()
