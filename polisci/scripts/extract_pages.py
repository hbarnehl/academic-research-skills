"""Extract the full text of a round's core papers, page by page, for appraisal.

For each paper in CORE_JSON with a citekey, finds its PDF in Zotero storage and writes
OUT_DIR/<citekey>.txt with a `=== PDF page N ===` line before each page. Uses `pdftotext`
without `-layout`, which keeps two-column text in reading order. Papers without a local PDF are
listed, not fatal. Existing text files are kept unless --force.

Usage:
    python extract_pages.py CORE_JSON OUT_DIR [--zotero ~/Zotero] [--force]
"""

import argparse
import json
import shutil
import sqlite3
import subprocess
import tempfile
from pathlib import Path

PDFS = """
SELECT parent.key, att.key, ia.path FROM itemAttachments ia
JOIN items att ON att.itemID = ia.itemID
JOIN items parent ON parent.itemID = ia.parentItemID
WHERE ia.contentType = 'application/pdf'
"""


def pdf_paths(zotero: Path) -> dict[str, Path]:
    """Map parent item key to the path of its first PDF in Zotero storage."""
    tmp = Path(tempfile.mkdtemp())
    for suffix in ("", "-wal"):   # copy with the write-ahead log, so new items are included
        src = zotero / f"zotero.sqlite{suffix}"
        if src.exists():
            shutil.copy2(src, tmp / src.name)
    con = sqlite3.connect(tmp / "zotero.sqlite")
    paths: dict[str, Path] = {}
    for parent, att, path in con.execute(PDFS):
        if path and path.startswith("storage:"):
            p = zotero / "storage" / att / path.removeprefix("storage:")
            if p.exists():
                paths.setdefault(parent, p)
    con.close()
    shutil.rmtree(tmp)
    return paths


def n_pages(pdf: Path) -> int:
    info = subprocess.run(["pdfinfo", str(pdf)], capture_output=True, text=True).stdout
    return int(next(line.split()[-1] for line in info.splitlines() if line.startswith("Pages:")))


def extract(pdf: Path) -> str:
    pages = []
    for n in range(1, n_pages(pdf) + 1):
        text = subprocess.run(["pdftotext", "-f", str(n), "-l", str(n), str(pdf), "-"],
                              capture_output=True, text=True).stdout
        pages.append(f"=== PDF page {n} ===\n{text.strip()}\n")
    return "\n".join(pages)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("core")
    ap.add_argument("out")
    ap.add_argument("--zotero", default="~/Zotero")
    ap.add_argument("--force", action="store_true")
    args = ap.parse_args()

    out = Path(args.out).expanduser()
    out.mkdir(parents=True, exist_ok=True)
    paths = pdf_paths(Path(args.zotero).expanduser())
    missing = []
    for paper in json.loads(Path(args.core).expanduser().read_text()):
        key, citekey = paper.get("zotero_key"), paper.get("citekey")
        target = out / f"{citekey}.txt"
        if target.exists() and not args.force:
            continue
        if not key or key not in paths:
            missing.append(citekey or paper["id"])
            continue
        target.write_text(extract(paths[key]))
        print(f"  {citekey}: {target.stat().st_size // 1024} KB")
    if missing:
        print(f"no local PDF for {len(missing)}: {', '.join(missing)}")


if __name__ == "__main__":
    main()
