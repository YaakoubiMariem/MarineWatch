# Isolated Sqoop client. Its image build requires access to the Apache archive and Maven Central.
FROM bde2020/hadoop-base:2.0.0-hadoop3.2.1-java8
USER root
ADD https://archive.apache.org/dist/sqoop/1.4.7/sqoop-1.4.7.bin__hadoop-2.6.0.tar.gz /tmp/sqoop.tgz
ADD https://repo.maven.apache.org/maven2/org/postgresql/postgresql/42.7.4/postgresql-42.7.4.jar /tmp/postgresql.jar
RUN mkdir -p /opt/sqoop \
    && tar -xzf /tmp/sqoop.tgz -C /opt/sqoop --strip-components=1 \
    && cp /tmp/postgresql.jar /opt/sqoop/lib/postgresql-42.7.4.jar \
    && rm -f /tmp/sqoop.tgz /tmp/postgresql.jar \
    && chmod -R a+rX /opt/sqoop
ENV SQOOP_HOME=/opt/sqoop
ENV PATH=/opt/sqoop/bin:$PATH
CMD ["bash", "-lc", "sleep infinity"]

ADD https://repo.maven.apache.org/maven2/commons-lang/commons-lang/2.6/commons-lang-2.6.jar /opt/sqoop/lib/
