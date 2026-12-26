#!/usr/bin/env python3
"""Hadoop Streaming reducer counting OBIS records by year and species."""
import sys

last_key = None
count = 0
for line in sys.stdin:
    parts = line.rstrip("\n").split("\t")
    if len(parts) != 3:
        continue
    key = (parts[0], parts[1])
    try:
        value = int(parts[2])
    except ValueError:
        continue
    if key != last_key:
        if last_key is not None:
            print("{}\t{}\t{}".format(last_key[0], last_key[1], count))
        last_key, count = key, 0
    count += value
if last_key is not None:
    print("{}\t{}\t{}".format(last_key[0], last_key[1], count))
