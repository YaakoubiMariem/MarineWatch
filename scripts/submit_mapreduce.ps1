$ErrorActionPreference = 'Stop'
$dockerExe = Join-Path $env:LOCALAPPDATA 'Programs\DockerDesktop\resources\bin\docker.exe'
& $dockerExe compose -p marinewatch exec namenode hdfs dfs -mkdir -p /marinewatch/raw/obis /marinewatch/results
& $dockerExe compose -p marinewatch exec namenode hdfs dfs -test -e /marinewatch/raw/obis/api_pages
if ($LASTEXITCODE -ne 0) {
  & $dockerExe compose -p marinewatch exec namenode hdfs dfs -put /opt/marinewatch/data/raw/obis/api_pages /marinewatch/raw/obis/
  if ($LASTEXITCODE -ne 0) { throw 'HDFS copy of OBIS pages failed.' }
} else {
  Write-Output 'Reusing existing HDFS raw copy.'
}
& $dockerExe compose -p marinewatch exec resourcemanager bash -lc 'STREAM=$(find "$HADOOP_HOME/share/hadoop/tools/lib" -name "hadoop-streaming-*.jar" | head -1); OUT="/marinewatch/results/obis_species_year_$(date +%Y%m%d%H%M%S)"; "$HADOOP_HOME/bin/hadoop" jar "$STREAM" -D mapreduce.input.linerecordreader.line.maxlength=67108864 -D mapreduce.map.memory.mb=512 -D mapreduce.reduce.memory.mb=512 -D mapreduce.job.reduce.slowstart.completedmaps=1.0 -D stream.num.map.output.key.fields=2 -files /opt/marinewatch/jobs/obis_mapper.py,/opt/marinewatch/jobs/obis_reducer.py -mapper "python3 obis_mapper.py" -reducer "python3 obis_reducer.py" -input /marinewatch/raw/obis/api_pages -output "$OUT"'
if ($LASTEXITCODE -ne 0) { throw 'MapReduce job failed.' }


