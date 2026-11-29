# Report sources

ACM journal-style report for the CS323 Compilers garbage-collection project.
The source uses `acmart` with the `acmsmall,nonacm` options.

## Build

Use a TeX distribution with `acmart` v2.21 or later and
`ACM-Reference-Format.bst`:

```powershell
pdflatex main.tex
bibtex main
pdflatex main.tex
pdflatex main.tex
```

Run the commands from this directory. The output is `main.pdf`;
`latexmk -pdf main.tex` is another option.

The current PDF was built with `acmart` v2.22. It has 22 pages in total:
the body, figures, and tables occupy pages 1--18; references occupy pages
19--22. There are 11 figures, 4 tables, and 52 references.

## Files and submission details

`main.tex` contains the title and preamble and includes the `sec_*.tex`
sections. `references.bib` holds the bibliography; `figures/` contains the
vector figures used by the report.

The authors are XIONG Zhouqin, ZHU Yanning, and LIU Yinuo. The affiliation
still identifies the course and should be checked before submission. The
`nonacm` option marks this as a course report rather than an ACM publication.

`references.bib` retains all 80 supplied records. The report includes the
works cited in the text and additional relevant entries selected with
`\nocite` in `main.tex`; unrelated or duplicate records are omitted to keep
the list within four pages. The supplied export lacks publisher or address
information for some entries, and the ACM BibTeX style does not automatically
format some article numbers. These produce metadata warnings and should be
checked before submission.

## Data and figures

* [JVM results and logs](../G1/g1-prototype/) contain the heap-size and
  retention experiments. The
  [512 MiB rerun](../G1/g1-prototype/measurement-512-20261127-040741/)
  includes JMH results, GC logs, iteration markers, and per-fork summaries.
* [CPython results](../cpython/) contain the allocation, cycle-collection,
  interleaved, and working-set experiments and their programs.
* [Comparison data and figures](../comparison_updated/) contain
  `measurement_summary.csv`, `measurement_fork_summary.csv`,
  `measurement_events.csv`, and `plot_data.csv`. Figure 5 incorporates
  `fig03_stw_pause_comparison.pdf` and `fig04_zgc_allocation_stall.pdf`;
  Figure 6 uses `fig10_measurement_stall_comparison.pdf` and
  `fig12_measurement_fork_throughput.pdf`. Figure 7 uses
  `fig11_measurement_latency_cdf.pdf`, and Figure 9 uses
  `fig06_peak_working_set.pdf`. Copies used for building are in `figures/`.

Pauses and stalls are pooled across three forks; p50 is the median and p95
and p99 use nearest rank. The marked rerun accepts events entirely within
JMH measurement iterations and at least 10 ms from each boundary. Its shares
divide the accepted event durations by the full recorded window lengths.
Earlier batches use the last 25 s of each fork as an approximation to the
measurement window. Figure 5 instead uses the entire JVM lifetime, including
startup and warmup, for each retention configuration.

STW pauses and allocation stalls are separate event types and may overlap.
Peak working set is a process statistic, not exclusive physical memory. The
working-set batch's throughput is excluded because one Python iteration took
3501 s; its sampled working-set values are retained with that limitation.
The measured JDK 17.0.4.1 ZGC is non-generational.
