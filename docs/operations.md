# Runbook

## Diagnostic snapshot

Docker Desktop engine responded with client/server 29.9.3 and Docker Compose v5.7.0 when called from its installation directory. The executable was located at `%LOCALAPPDATA%\Programs\DockerDesktop\resources\bin\docker.exe`; this terminal’s PATH does not expose it. No reinstall or destructive Docker command is part of this project.

## Lifecycle

1. `docker compose -p marinewatch config` validates the isolated project.
2. `docker compose -p marinewatch up -d --build` starts only default services.
3. `--profile mapreduce` starts YARN for Hadoop Streaming.
4. `--profile batch` starts Hive and its Postgres metastore.
5. `--profile streaming` starts the NOAA poller, Cassandra consumer, and Structured Streaming job when specifically requested.
6. `stop` retains all data. Do not use volume prune, `down -v`, or global prune commands.

## Stored data

- Immutable acquisition files: `data/raw/`.
- Per-file OBIS page SHA-256 and counts: `data/raw/obis/manifest.csv`.
- Dataset license/citation exceptions: `reports/obis_dataset_review_required.csv`.
- Spark Iceberg warehouse bind path: `warehouse/`.
- Producer high-water timestamp: `state/noaa42001_highwater.txt`; this is operational state, not a raw source file.
- Temporary local files: `tmp/`.

## Resource notes

Docker Desktop exposes 12 CPUs and about 15.47 GiB to the Linux engine. Existing containers from other project directories already consume a substantial part of that memory, so start profiles deliberately and inspect `docker stats` before running Spark or YARN jobs. Project service memory caps are declared in Compose. For the measured 1.084 GB source set, keep several additional GiB free for the HDFS copy, Iceberg files and job scratch space.

