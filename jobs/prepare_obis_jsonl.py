#!/usr/bin/env python3
"""Extract occurrence records for Hadoop/Spark from the immutable OBIS API pages."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "data/raw/obis/api_pages"
OUT = ROOT / "tmp/obis_occurrences.jsonl"
OUT.parent.mkdir(parents=True, exist_ok=True)
rows = 0
with OUT.open("w", encoding="utf-8", newline="\n") as target:
    for page_path in sorted(SOURCE.glob("page_*.json")):
        with page_path.open(encoding="utf-8") as source:
            payload = json.load(source)
        for record in payload["results"]:
            target.write(json.dumps(record, ensure_ascii=False, separators=(",", ":")) + "\n")
            rows += 1
print(f"Wrote {rows} records to {OUT} ({OUT.stat().st_size} bytes)")
