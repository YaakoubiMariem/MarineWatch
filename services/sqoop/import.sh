#!/bin/bash
# Usage: import.sh HDFS_TARGET_DIR  (isolated cold-start project only)
set -e
JAR=/opt/sqoop/lib/obis_dataset_metadata.jar
CONNECT="--connect jdbc:postgresql://sqoop-postgres:5432/obis_metadata --username marinewatch --password marinewatch_sqoop_local_only"
export HADOOP_CLASSPATH="$JAR:$HADOOP_CLASSPATH"
/opt/sqoop/bin/sqoop codegen $CONNECT --table obis_dataset_metadata --bindir /opt/sqoop/lib --outdir /tmp/sqoop-src \
  --fields-terminated-by '\001' --null-string '\\N' --null-non-string '\\N'
/opt/sqoop/bin/sqoop import -D fs.defaultFS=hdfs://namenode:9000 -D dfs.replication=1 $CONNECT \
  --table obis_dataset_metadata --jar-file "$JAR" --class-name obis_dataset_metadata \
  --target-dir "$1" --delete-target-dir --num-mappers 1 \
  --fields-terminated-by '\001' --null-string '\\N' --null-non-string '\\N'
