-- Isolated table only. Iceberg handler/catalog support must exist in this Hive runtime.
CREATE DATABASE IF NOT EXISTS tp2_lab;
USE tp2_lab;
-- Configure the course/runtime-specific Iceberg catalog before this statement if required.
CREATE TABLE IF NOT EXISTS jobs_iceberg (id INT, title STRING, salary INT, created_at STRING)
STORED BY ICEBERG TBLPROPERTIES ('format-version'='2');
INSERT INTO jobs_iceberg VALUES (1, 'Data Analyst', 135000, '2016-12-21 15:52:03');
SELECT * FROM jobs_iceberg;
SELECT * FROM jobs_iceberg.snapshots;
-- Spark SQL examples for this same lab table, where the TP runtime supports them:
-- SELECT * FROM tp2_lab.jobs_iceberg VERSION AS OF <snapshot_id>;
-- CALL catalog.system.rollback_to_snapshot('tp2_lab.jobs_iceberg', <snapshot_id>);
-- Never substitute a scientific mw.* table for jobs_iceberg.
