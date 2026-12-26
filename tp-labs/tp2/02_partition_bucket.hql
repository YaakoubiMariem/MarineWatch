-- À exécuter uniquement après ajout du CSV officiel customers.csv dans /tp-labs/tp2/input.
-- Vérifier d'abord que les cibles sont nouvelles; aucun DROP n'est fourni.
CREATE DATABASE IF NOT EXISTS tp2_lab;
USE tp2_lab;
CREATE TABLE IF NOT EXISTS customers_stage (id INT, name STRING, email STRING, country STRING)
ROW FORMAT DELIMITED FIELDS TERMINATED BY ',' STORED AS TEXTFILE;
-- LOAD DATA LOCAL INPATH '/path/to/official/customers.csv' INTO TABLE customers_stage;
SET hive.exec.dynamic.partition=true;
SET hive.exec.dynamic.partition.mode=nonstrict;
CREATE TABLE IF NOT EXISTS customers_by_country (id INT, name STRING, email STRING)
PARTITIONED BY (country STRING) STORED AS ORC;
-- INSERT INTO customers_by_country SELECT id,name,email,country FROM customers_stage;
CREATE TABLE IF NOT EXISTS customers_bucketed (id INT, name STRING, email STRING, country STRING)
CLUSTERED BY (id) INTO 8 BUCKETS STORED AS ORC;
-- SET hive.enforce.bucketing=true;
-- INSERT INTO customers_bucketed SELECT id,name,email,country FROM customers_stage;
SHOW PARTITIONS customers_by_country;
DESCRIBE FORMATTED customers_bucketed;
