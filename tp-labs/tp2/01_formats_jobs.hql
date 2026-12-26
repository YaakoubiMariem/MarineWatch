-- Pédagogique uniquement. Base dédiée; ne pas exécuter sur mw.*.
CREATE DATABASE IF NOT EXISTS tp2_lab;
USE tp2_lab;
CREATE TABLE IF NOT EXISTS jobs_text (id INT, title STRING, salary INT, created_at STRING)
STORED AS TEXTFILE;
INSERT OVERWRITE TABLE jobs_text VALUES (1, 'Data Analyst', 135000, '2016-12-21 15:52:03');
SELECT COUNT(*) AS row_count, MIN(salary) AS min_salary FROM jobs_text;
CREATE TABLE IF NOT EXISTS jobs_parquet (id INT, title STRING, salary INT, created_at STRING)
STORED AS PARQUET;
INSERT OVERWRITE TABLE jobs_parquet SELECT * FROM jobs_text;
CREATE TABLE IF NOT EXISTS jobs_orc (id INT, title STRING, salary INT, created_at STRING)
STORED AS ORC;
INSERT OVERWRITE TABLE jobs_orc SELECT * FROM jobs_text;
DESCRIBE FORMATTED jobs_text;
DESCRIBE FORMATTED jobs_parquet;
DESCRIBE FORMATTED jobs_orc;
SELECT * FROM jobs_text;
SELECT * FROM jobs_parquet;
SELECT * FROM jobs_orc;
-- Table externe explicite: emplacement isolé de lab, sans données métier.
CREATE EXTERNAL TABLE IF NOT EXISTS jobs_external (id INT, title STRING, salary INT, created_at STRING)
STORED AS TEXTFILE LOCATION '/tp-labs/tp2/jobs_external';
