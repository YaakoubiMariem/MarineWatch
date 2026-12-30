"""Export compact, auditable OBIS dataset metadata for the isolated Sqoop lab."""
import csv
import json
import sys
from pathlib import Path

if len(sys.argv) != 2:
    raise SystemExit("usage: export_obis_metadata_csv.py OUTPUT.csv")
root = Path("/opt/marinewatch/data/raw/obis")
rows = json.loads((root / "dataset_metadata.json").read_text(encoding="utf-8"))
target = Path(sys.argv[1])
target.parent.mkdir(parents=True, exist_ok=True)
with target.open("w", encoding="utf-8", newline="") as stream:
    writer = csv.writer(stream, lineterminator="\n")
    writer.writerow(["dataset_id", "title", "rights", "citation", "has_rights", "has_citation"])
    for row in rows:
        rights = row.get("intellectualrights") or ""
        citation = row.get("citation") or ""
        title, one_line_rights, one_line_citation = (
            " ".join(str(value).replace("\x01", " ").split()) for value in (row.get("title") or "", rights, citation))
        writer.writerow([row.get("id", ""), title, one_line_rights, one_line_citation,
                         "true" if rights.strip() else "false", "true" if citation.strip() else "false"])
print("wrote {} metadata rows to {}".format(len(rows), target))
