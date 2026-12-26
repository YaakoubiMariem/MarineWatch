#!/usr/bin/env python3
"""Hadoop Streaming mapper for OBIS page JSONL records."""
import json
import sys

for line in sys.stdin:
    try:
        payload = json.loads(line)
        records = payload.get("results", []) if isinstance(payload, dict) else [payload]
        for row in records:
            year = str(row.get("date_year", "unknown"))
            name = str(row.get("scientificName", "unknown")).strip().lower()
            if year != "unknown" and name:
                print("{}\t{}\t1".format(year, name))
    except (json.JSONDecodeError, TypeError, AttributeError):
        continue
