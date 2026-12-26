package org.marinewatch.tp1.census;

import java.io.IOException;

import org.apache.hadoop.conf.Configuration;
import org.apache.hadoop.fs.Path;
import org.apache.hadoop.io.LongWritable;
import org.apache.hadoop.io.Text;
import org.apache.hadoop.mapreduce.Job;
import org.apache.hadoop.mapreduce.Mapper;
import org.apache.hadoop.mapreduce.Reducer;
import org.apache.hadoop.mapreduce.lib.input.FileInputFormat;
import org.apache.hadoop.mapreduce.lib.output.FileOutputFormat;
import org.apache.hadoop.util.GenericOptionsParser;

/** Average hours per week by Adult/Census dimension, using NumPair + combiner. */
public final class CensusIncomeAverage {
    private CensusIncomeAverage() { }
    private static final String GROUP_COLUMN = "tp1.census.group.column";

    public static final class CensusMapper
            extends Mapper<LongWritable, Text, Text, NumPair> {
        private int groupIndex;
        private final Text group = new Text();

        @Override
        protected void setup(Context context) {
            groupIndex = context.getConfiguration().getInt(GROUP_COLUMN, 5);
        }

        @Override
        public void map(LongWritable offset, Text line, Context context)
                throws IOException, InterruptedException {
            String input = line.toString().trim();
            if (input.isEmpty() || input.startsWith("|")) {
                return;
            }
            String[] fields = input.split(",", -1);
            if (fields.length < 13) {
                context.getCounter("CENSUS", "MALFORMED_ROWS").increment(1);
                return;
            }
            try {
                String dimension = fields[groupIndex].trim();
                long hours = Long.parseLong(fields[12].trim());
                if (dimension.isEmpty()) {
                    context.getCounter("CENSUS", "EMPTY_GROUP").increment(1);
                    return;
                }
                group.set(dimension);
                // A fresh value avoids Hadoop retaining a mutable object reference.
                context.write(group, new NumPair(hours, 1L));
            } catch (NumberFormatException ex) {
                context.getCounter("CENSUS", "INVALID_HOURS").increment(1);
            }
        }
    }

    public static class PairSumReducer
            extends Reducer<Text, NumPair, Text, NumPair> {
        @Override
        public void reduce(Text key, Iterable<NumPair> values, Context context)
                throws IOException, InterruptedException {
            long sum = 0L;
            long count = 0L;
            for (NumPair value : values) {
                sum += value.getSumHours();
                count += value.getCount();
            }
            context.write(key, new NumPair(sum, count));
        }
    }

    public static final class AverageReducer
            extends Reducer<Text, NumPair, Text, Text> {
        @Override
        public void reduce(Text key, Iterable<NumPair> values, Context context)
                throws IOException, InterruptedException {
            long sum = 0L;
            long count = 0L;
            for (NumPair value : values) {
                sum += value.getSumHours();
                count += value.getCount();
            }
            if (count != 0L) {
                context.write(key, new Text(String.format(java.util.Locale.ROOT,
                        "sum=%d,count=%d,average=%.4f", sum, count, (double) sum / count)));
            }
        }
    }

    public static void main(String[] args) throws Exception {
        Configuration conf = new Configuration();
        String[] remaining = new GenericOptionsParser(conf, args).getRemainingArgs();
        if (remaining.length != 3) {
            System.err.println("Usage: CensusIncomeAverage <input> <output> <marital-status|education>");
            System.exit(2);
        }
        int groupIndex;
        if ("marital-status".equals(remaining[2])) {
            groupIndex = 5;
        } else if ("education".equals(remaining[2])) {
            groupIndex = 3;
        } else {
            throw new IllegalArgumentException("Group must be marital-status or education");
        }
        conf.setInt(GROUP_COLUMN, groupIndex);
        Job job = Job.getInstance(conf, "tp1-census-average-" + remaining[2]);
        job.setJarByClass(CensusIncomeAverage.class);
        job.setMapperClass(CensusMapper.class);
        job.setCombinerClass(PairSumReducer.class);
        job.setReducerClass(AverageReducer.class);
        job.setMapOutputKeyClass(Text.class);
        job.setMapOutputValueClass(NumPair.class);
        job.setOutputKeyClass(Text.class);
        job.setOutputValueClass(Text.class);
        FileInputFormat.addInputPath(job, new Path(remaining[0]));
        FileOutputFormat.setOutputPath(job, new Path(remaining[1]));
        System.exit(job.waitForCompletion(true) ? 0 : 1);
    }
}
