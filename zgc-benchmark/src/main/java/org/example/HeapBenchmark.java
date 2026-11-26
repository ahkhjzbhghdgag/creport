
package org.example;

import org.openjdk.jmh.annotations.*;
import java.util.concurrent.TimeUnit;

@BenchmarkMode(Mode.Throughput)
@OutputTimeUnit(TimeUnit.SECONDS)
@State(Scope.Thread)
@Warmup(iterations = 5, time = 5)
@Measurement(iterations = 5, time = 5)
@Fork(3)
@Threads(1)
public class HeapBenchmark {

    @Param({"1024"})
    public int objectSize;

    @Param({"65536"})
    public int retainedObjects;

    private byte[][] retained;
    private int index;

    @Setup(Level.Trial)
    public void setup() {
        retained = new byte[retainedObjects][];
        index = 0;
    }

    @Benchmark
    public byte[] allocate() {
        byte[] object = new byte[objectSize];
        object[0] = (byte) index;

        retained[index] = object;

        index++;

        if (index == retainedObjects) {
            index = 0;
        }

        return object;
    }
}
/*
- 每次操作创建一个有效载荷为 1024 bytes 的数组。
- 使用循环数组保留最近创建的 65536 个对象。
- 被覆盖的旧对象会失去引用。
- 保留的对象数量有上限，不会无限增加。
- 对象被存入数组并返回，避免简单的无效对象分配被 JIT 消除。
保留对象的有效载荷约为 64 MiB，实际占用还包括对象头、数组引用等额外开销。
*/