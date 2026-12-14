"""Export the Zotero library to JSONL for a review round (pool 2).

Reads a copy of zotero.sqlite and its write-ahead log (so items Zotero added since its last
checkpoint are included, and Zotero may be running), one line per
regular item (no notes, attachments or deleted items):
`id` (= citekey), `zotero_key`, `citekey`, `type`, `title`, `year`, `authors` (surnames),
`doi`, `abstract`, `in_vault` (a literature note `readings/<citekey>.md` exists), `pdf` (has a PDF
attachment). Items without a citation key are skipped and counted.

Usage:
    python export_library.py OUT [--zotero ~/Zotero/zotero.sqlite] [--vault ~/obsidian/phd]
"""

import argparse
import json
import re
import shutil
import sqlite3
import tempfile
from pathlib import Path

ITEMS = """
SELECT i.itemID, i.key, t.typeName FROM items i JOIN itemTypes t USING (itemTypeID)
WHERE t.typeName NOT IN ('attachment', 'note', 'annotation')
  AND i.itemID NOT IN (SELECT itemID FROM deletedItems)
"""
FIELDS = """
SELECT d.itemID, f.fieldName, v.value FROM itemData d
JOIN fields f USING (fieldID) JOIN itemDataValues v USING (valueID)
WHERE f.fieldName IN ('citationKey', 'title', 'date', 'DOI', 'abstractNote')
"""
AUTHORS = """
SELECT ic.itemID, c.lastName FROM itemCreators ic JOIN creators c USING (creatorID)
JOIN creatorTypes ct USING (creatorTypeID)
WHERE ct.creatorType = 'author' ORDER BY ic.itemID, ic.orderIndex
"""
PDFS = """
SELECT DISTINCT parentItemID FROM itemAttachments
WHERE contentType = 'application/pdf' AND parentItemID IS NOT NULL
"""


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("out")
    ap.add_argument("--zotero", default="~/Zotero/zotero.sqlite")
    ap.add_argument("--vault", default="~/obsidian/phd")
    args = ap.parse_args()

    db = Path(args.zotero).expanduser()
    readings = Path(args.vault).expanduser() / "readings"
    tmp = Path(tempfile.mkdtemp())
    for suffix in ("", "-wal"):
        if Path(f"{db}{suffix}").exists():
            shutil.copy2(f"{db}{suffix}", tmp / f"zotero.sqlite{suffix}")
    con = sqlite3.connect(tmp / "zotero.sqlite")

    fields: dict[int, dict] = {}
    for item_id, name, value in con.execute(FIELDS):
        fields.setdefault(item_id, {})[name] = value
    authors: dict[int, list[str]] = {}
    for item_id, last in con.execute(AUTHORS):
        authors.setdefault(item_id, []).append(last)
    with_pdf = {row[0] for row in con.execute(PDFS)}

    written = skipped = 0
    with open(args.out, "w") as fh:
        for item_id, key, item_type in con.execute(ITEMS):
            f = fields.get(item_id, {})
            citekey = f.get("citationKey")
            if not citekey:
                skipped += 1
                continue
            year = re.search(r"\d{4}", f.get("date", ""))
            fh.write(json.dumps({
                "id": citekey, "zotero_key": key, "citekey": citekey, "type": item_type,
                "title": f.get("title"), "year": year.group() if year else None,
                "authors": authors.get(item_id, []), "doi": f.get("DOI"),
                "abstract": f.get("abstractNote"),
                "in_vault": (readings / f"{citekey}.md").exists(),
                "pdf": item_id in with_pdf,
            }) + "\n")
            written += 1
    con.close()
    shutil.rmtree(tmp)
    print(f"{written} items written, {skipped} without citation key skipped")


if __name__ == "__main__":
    main()
