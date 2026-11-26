
import subprocess
import json
from pathlib import Path
from datetime import datetime

ROOT = Path(__file__).resolve().parent
PROJECT = ROOT / "zgc-benchmark"

JAVA = Path(
    r"C:\Program Files\Java\jdk-17.0.4.1\bin\java.exe"
)

JAR = PROJECT / "target" / "benchmarks.jar"

HEAP_SIZES = [256, 512, 1024, 2048]
REPEATS = 3

RUN_ID = datetime.now().strftime("%Y%m%d_%H%M%S")

RESULTS = ROOT / "results" / RUN_ID
LOGS = ROOT / "logs" / RUN_ID

RESULTS.mkdir(parents=True, exist_ok=True)
LOGS.mkdir(parents=True, exist_ok=True)

if not JAVA.exists():
    raise FileNotFoundError(JAVA)

if not JAR.exists():
    raise FileNotFoundError(JAR)

total = len(HEAP_SIZES) * REPEATS
completed = 0

for heap in HEAP_SIZES:
    for repeat in range(1, REPEATS + 1):

        name = f"zgc_heap_{heap}m_run{repeat}"

        result_file = RESULTS / f"{name}.json"
        log_file = LOGS / f"{name}.log"
        console_file = LOGS / f"{name}_console.txt"

        log_relative = (
            f"../logs/{RUN_ID}/{name}.log"
        )

        jvm_args = (
            f"-XX:+UseZGC "
            f"-Xms{heap}m "
            f"-Xmx{heap}m "
            f"-Xlog:gc*:file={log_relative}"
        )

        command = [
            str(JAVA),
            "-jar",
            str(JAR),
            "org.example.HeapBenchmark.allocate",
            "-f", "1",
            "-wi", "5",
            "-w", "5s",
            "-i", "5",
            "-r", "5s",
            "-t", "1",
            "-bm", "thrpt",
            "-p", "objectSize=1024",
            "-p", "retainedObjects=65536",
            "-prof", "gc",
            "-foe", "true",
            "-rf", "json",
            "-rff", str(result_file),
            "-jvmArgs", jvm_args
        ]

        print(
            f"[{completed + 1}/{total}] "
            f"Heap={heap} MiB, Run={repeat}",
            flush=True
        )

        with console_file.open("wb") as output:
            process = subprocess.run(
                command,
                cwd=PROJECT,
                stdout=output,
                stderr=subprocess.STDOUT
            )

        if process.returncode != 0:
            print("FAILED:", console_file)
            raise SystemExit(1)

        if not result_file.exists() or not log_file.exists():
            raise RuntimeError(
                f"Missing output files: {name}"
            )

        with result_file.open(
            "r", encoding="utf-8"
        ) as f:
            data = json.load(f)

        if not data:
            raise RuntimeError(
                f"Empty benchmark result: {name}"
            )

        score = data[0]["primaryMetric"]["score"]

        completed += 1

        print(
            f"Completed: {score:,.2f} ops/s",
            flush=True
        )

print("\nAll experiments completed.")
print("Results:", RESULTS)
print("Logs:", LOGS)
