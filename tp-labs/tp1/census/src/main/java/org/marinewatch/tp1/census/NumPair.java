package org.marinewatch.tp1.census;

import java.io.DataInput;
import java.io.DataOutput;
import java.io.IOException;

import org.apache.hadoop.io.Writable;

/** Partial aggregate used by the Census combiner: hours sum and row count. */
public final class NumPair implements Writable {
    private long sumHours;
    private long count;

    public NumPair() { this(0L, 0L); }

    public NumPair(long sumHours, long count) {
        this.sumHours = sumHours;
        this.count = count;
    }

    public long getSumHours() { return sumHours; }
    public long getCount() { return count; }

    public void add(NumPair other) {
        sumHours += other.sumHours;
        count += other.count;
    }

    @Override
    public void write(DataOutput out) throws IOException {
        out.writeLong(sumHours);
        out.writeLong(count);
    }

    @Override
    public void readFields(DataInput in) throws IOException {
        sumHours = in.readLong();
        count = in.readLong();
    }

    @Override
    public String toString() {
        return sumHours + "," + count;
    }
}
