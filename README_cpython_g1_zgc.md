# 垃圾回收算法比较研究

## 项目主题

**中文题目：** 从经典算法到现代运行时：垃圾回收策略的吞吐量、停顿时间与内存利用权衡  
**英文题目（暂定）：** *From Classic Algorithms to Modern Runtimes: Trade-offs in Garbage Collection Throughput, Pause Time, and Memory Use*

本项目比较 Mark-and-sweep（标记-清除）、Copying（复制）、Generational（分代）和 Reference counting（引用计数）四种经典垃圾回收策略，并通过 Java G1/ZGC 和 CPython 的实现讨论它们如何影响吞吐量、暂停时间、内存开销和碎片。

### 核心研究问题

1. 四种策略分别如何识别并回收不可达对象？各自的主要代价和限制是什么？
2. 它们在吞吐量、Stop-the-world（STW）停顿、空间开销、内存碎片和循环引用处理上如何权衡？
3. 现代运行时为何会组合多种策略？G1、ZGC 和 CPython 如何体现这些设计选择？

### 研究范围与比较原则

- **算法部分：** 解释四种经典策略及其适用场景。
- **运行时案例：** Java G1、Java ZGC、CPython 的引用计数与循环垃圾回收。
- **比较指标：** 应用吞吐量、GC CPU 开销、暂停时间（p50/p95/p99/最大值）、峰值内存、碎片和循环引用处理。
- **公平比较：** 公开 benchmark 数据必须注明运行时版本、硬件、堆大小、参数和工作负载。不同语言或不同 benchmark 的结果不应直接用于排名。
- **结论依据：** 将理论分析、已发表数据和团队实测分开标注，不把某个版本或工作负载的结果概括成普遍结论。

## 报告结构与内容计划

建议将正文控制在 **10–14 页左右**，正文、图表不超过 18 页，参考文献另计且不超过 4 页。以下是可直接扩展为论文的章节骨架。

### Abstract

简要说明研究问题、比较的方法、覆盖的算法和运行时，以及主要发现。完成实验或资料分析后再写结论，避免在没有数据时预先声称某种算法全面更优。

### 1. Introduction

- 介绍自动内存管理和垃圾回收要解决的问题。
- 提出吞吐量、延迟和内存占用之间的权衡。
- 给出本文的研究问题、范围和贡献。
- 说明本文会分析四种经典策略，并讨论现代运行时案例。

### 2. Background

- 解释堆、对象引用、根集合、可达性、Mutator 和 Collector。
- 说明 STW、并行回收和并发回收的区别。
- 介绍比较时使用的指标及其含义，尤其区分“单次暂停时间”和“总 GC 时间”。

### 3. Classic Garbage Collection Algorithms

#### 3.1 Mark-and-sweep（标记-清除）

从根集合遍历对象图，标记可达对象，再扫描并回收未标记对象。讨论实现简单、可处理循环引用等优点，以及扫描成本、暂停时间和可能产生的外部碎片。指出增量式或并发式实现可能改变暂停特征。

#### 3.2 Copying（复制）

从一块空间复制存活对象到另一块空间，并在复制过程中更新引用。讨论快速分配、整理空间、减少外部碎片等优点，以及复制存活对象的成本和经典半空间实现的额外空间需求。

#### 3.3 Generational（分代）

按对象存活时间将堆划分为不同代，通常优先回收较年轻的对象；解释“多数对象较早死亡”的分代假设。讨论较频繁的年轻代回收、对象晋升，以及写屏障/记忆集等维护代际引用所需的成本。强调分代是一种堆组织与回收策略，通常会与其他回收算法结合，而不是单一的回收步骤。

#### 3.4 Reference counting（引用计数）

对象引用数归零时回收对象。讨论回收及时、实现直观等特点，以及引用更新开销、级联析构延迟和纯引用计数无法自行回收循环引用等限制。说明实现可能需要额外的循环检测机制。

### 4. Comparative Analysis

使用统一指标总结四种策略，并解释结论适用的前提。以下表格是写作起点，最终描述应由教材、官方资料和实验数据支持。

| 策略 | 回收依据 | 暂停/延迟特征 | 吞吐量相关成本 | 空间与碎片 | 循环引用 |
|---|---|---|---|---|---|
| Mark-and-sweep | 从根标记可达对象，再清除未标记对象 | 简单实现常有 STW 阶段；并发/增量变体会改变暂停分布 | 标记和扫描堆的工作量 | 不移动存活对象时可能产生外部碎片 | 可回收 |
| Copying | 将存活对象复制到另一空间 | 简单实现常有 STW 阶段；工作量与存活对象相关 | 需要复制存活对象并更新引用 | 经典半空间方案需要额外空间；复制后可整理空间 | 可回收 |
| Generational | 按对象年龄分区，优先检查年轻代 | 年轻代回收可能较短；老年代回收仍可能造成较长暂停 | 写屏障、记忆集和对象晋升带来额外工作 | 取决于所组合的回收器和堆布局 | 取决于所组合的回收器 |
| Reference counting | 引用计数归零即回收 | 通常不需要一次遍历全堆，但析构可能同步发生并形成延迟尖峰 | 引用更新需要维护计数 | 取决于分配器；纯引用计数本身不负责整理碎片 | 纯引用计数不能回收不可达环，需补充机制 |

> 注意：上表是定性概述，不等同于跨语言 benchmark 排名。实际表现取决于实现、工作负载和运行时配置。

### 5. Modern Runtime Case Studies

#### 5.1 Java G1

介绍 G1 的区域化堆、年轻代/老年代回收、并发标记和停顿目标。说明其暂停目标是运行时调优目标，而不是对任意负载的硬性保证。引用时记录 JDK 版本。

#### 5.2 Java ZGC

介绍 ZGC 的并发工作和低延迟设计，并讨论并发回收所需的 CPU 资源及堆空间余量。ZGC 的特性会随 JDK 版本演进；报告中应注明版本，并以对应版本的官方文档为准。

#### 5.3 CPython

介绍 CPython 的引用计数，以及补充处理循环引用的垃圾回收机制。Python 版本可能影响代际设计和 `gc` 接口行为，引用文档或实验结果时必须注明 Python 版本。

### 6. Evaluation and Benchmark Evidence

优先整理可追溯的公开 benchmark 数据；若时间和环境允许，再补充一组可复现实验。

建议的实验记录：

- 固定并报告 CPU、内存、操作系统、JDK/Python 版本和所有 GC 参数。
- 使用相同程序、数据集和负载比较同一运行时中的不同配置。
- 记录吞吐量、GC CPU 时间、暂停时间分位数、最大暂停和峰值内存。
- 进行多次重复运行，记录预热方式，并报告统计汇总。
- 附上原始日志、处理方式和命令，避免只展示最终图表。
- 将团队实测与文献中的结果分开展示；不同语言的 benchmark 只作为案例，不直接互相排名。

### 7. Discussion and Threats to Validity

- 讨论各策略适合的负载，以及吞吐量、尾延迟和内存余量之间的取舍。
- 说明 benchmark 对象、硬件、运行时版本、堆大小和参数带来的限制。
- 说明公开数据与团队实测不可直接横向比较的原因。
- 避免将单一应用或单一配置的结果推广到所有程序。

### 8. Conclusion

回答研究问题，总结算法层面的权衡和运行时案例的启示。结论仅陈述正文证据能够支持的内容，并指出后续可研究的问题。

### References

按照 ACM 模板要求维护引用。优先使用教材、同行评审论文、官方运行时文档和有完整实验设置的 benchmark 报告。

## 建议绘制的图表

1. **对象引用图：** 根集合指向存活对象，并展示不可达对象。
2. **Mark-and-sweep 示意图：** 标记前、标记后和清除后的堆状态。
3. **Copying 示意图：** `from-space`、存活对象复制过程和 `to-space`。
4. **Generational 示意图：** 年轻代、Survivor 区和老年代；标注对象晋升及代际引用。
5. **循环引用图：** 两个对象互相引用，但不再从根可达。
6. **现代运行时结构图：** G1 的 region 概念，以及 G1/ZGC 的主要回收阶段。
7. **结果图表：** 在相同 benchmark 和环境下展示吞吐量、暂停分位数和内存用量。

所有图注明确标为示意图或实测图，并在图注中给出来源、运行时版本和实验设置。


## 初始资料清单

### 教材与理论资料

- Richard Jones, Antony Hosking, Eliot Moss, *The Garbage Collection Handbook: The Art of Automatic Memory Management*.
- Alfred V. Aho, Monica S. Lam, Ravi Sethi, Jeffrey D. Ullman, *Compilers: Principles, Techniques, and Tools*（龙书）。
- Randal E. Bryant, David R. O'Hallaron, *Computer Systems: A Programmer's Perspective*（CSAPP）。
- Paul R. Wilson, *Uniprocessor Garbage Collection Techniques*（经典综述，可作为补充阅读）。

### 官方模板与运行时资料

- [ACM Author Submissions](https://www.acm.org/publications/authors/submissions)：ACM 投稿与模板入口。
- [Preparing Your Article with LaTeX](https://authors.acm.org/proceedings/production-information/preparing-your-article-with-latex)：ACM LaTeX 准备说明。
- [Oracle G1 文档](https://docs.oracle.com/en/java/javase/26/gctuning/garbage-first-g1-garbage-collector1.html)：G1 的官方说明；核对所引用的 JDK 版本。
- [JEP 333: ZGC](https://openjdk.org/jeps/333)：ZGC 设计目标和早期评估资料；作为特定版本/历史数据使用。
- [JEP 439: Generational ZGC](https://openjdk.org/jeps/439)：Generational ZGC 的设计说明和相关评估。
- [Python `gc` 模块文档](https://docs.python.org/3/library/gc.html)：循环垃圾回收接口；引用时注明 Python 版本。
- [DaCapo Benchmarks](https://www.dacapobench.org/)：Java benchmark 套件资料，可评估是否适合本项目。
- [Renaissance Benchmark Suite](https://renaissance.dev/)：现代 JVM benchmark 套件资料，可评估是否适合本项目。

> benchmark 套件是否采用，需由团队根据可复现性、运行时间和课程要求决定。不得把不同论文中不同环境的数字拼成同一组可直接比较的数据。

## ACM 写作与格式

- 以 ACM 官方页面提供的当前模板和说明为准。LaTeX 初稿通常使用 `acmart` 的 `manuscript` 选项，例如：

  ```latex
  \documentclass[manuscript]{acmart}
  ```

- 先使用单栏稿件格式集中写作和评审；最终模板选项以课程要求为准。
- 使用 BibTeX 管理参考文献，检查每个图表、数据和非原创观点都有出处。
- 正文、图表与参考文献分别检查页数；目标不超过 18 页正文和图表，参考文献不超过 4 页。

## 文献与实验记录模板

### 文献条目

```text
标题：
作者/机构、年份：
来源链接或 DOI：
研究对象与运行时版本：
实验硬件、工作负载和参数：
支持的结论：
局限性：
计划引用的章节/图表：
```

### 实验条目

```text
日期与负责人：
硬件/操作系统：
运行时与版本：
GC 类型及参数：
程序、数据集与负载：
预热与重复次数：
吞吐量：
暂停时间（p50/p95/p99/最大值）：
GC CPU 时间与峰值内存：
原始日志位置：
已知局限：
```

## 待团队确认

- [ ] 确认题目、研究问题和案例范围。
- [ ] 确认报告语言、成员人数和分工。
- [ ] 选定公开 benchmark，并决定是否进行团队实测。
- [ ] 确认 JDK、Python、硬件和实验配置。
- [ ] 检查课程要求的 ACM 模板选项和页数计算方式。


$java = 'D:\tools\jdk-17.0.4.1\bin\java.exe'
$jar = 'D:\fall111\report\G1\g1-prototype\target\benchmarks.jar'
$python = 'D:\fall111\report\cpython\.venv\Scripts\python.exe'
$pythonScript = 'D:\fall111\report\cpython\benchmark.py'

# 创建独立结果目录，不覆盖之前的结果
$results = "D:\fall111\report\cpython\interleaved-$(Get-Date -Format 'yyyyMMdd-HHmmss')"
New-Item -ItemType Directory -Path $results -ErrorAction Stop | Out-Null
Push-Location $results

try {
    $orders = @(
        @('g1', 'zgc', 'python'),
        @('zgc', 'python', 'g1'),
        @('python', 'g1', 'zgc')
    )

    for ($round = 0; $round -lt 3; $round++) {
        $number = $round + 1

        foreach ($kind in $orders[$round]) {
            Write-Host "第 $number 轮：运行 $kind"

            if ($kind -eq 'python') {
                & $python $pythonScript --output "python-$number.json"
            }
            else {
                $gcFlag = if ($kind -eq 'g1') {
                    '-XX:+UseG1GC'
                } else {
                    '-XX:+UseZGC'
                }

                $vmArgs = "-Xms512m -Xmx512m $gcFlag -Xlog:gc*:file=gc-$kind-$number-%p.log:time,uptime,level,tags"

                & $java -jar $jar org.sample.MyBenchmark.allocateAndRetain `
                    -wi 5 -i 5 -w 5s -r 5s -f 3 -t 1 -prof gc -foe true `
                    -jvm $java -jvmArgs $vmArgs -rf json `
                    -rff "$kind-$number.json" -o "$kind-$number.txt"
            }

            if ($LASTEXITCODE -ne 0) {
                throw "第 $number 轮 $kind 运行失败，已停止后续实验。"
            }
        }
    }

    Write-Host "实验完成，结果目录：$results"
}                                                                                                                                                                                                                                                                                                               
finally {
    Pop-Location
}