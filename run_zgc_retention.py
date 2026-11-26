
import subprocess
import json
import math
from pathlib import Path
from datetime import datetime

ROOT = Path(__file__).resolve().parent
PROJECT = ROOT / "zgc-benchmark"

JAVA = Path(
    r"C:\Program Files\Java\jdk-17.0.4.1\bin\java.exe"
)

JAR = PROJECT / "target" / "benchmarks.jar"

HEAP_SIZE = 1024
OBJECT_SIZE = 1024
RETAINED_OBJECTS = [4096, 16384, 65536, 262144]
REPEATS = 3

RUN_ID = "retention_" + datetime.now().strftime(
    "%Y%m%d_%H%M%S"
)

RESULTS = ROOT / "results" / RUN_ID
LOGS = ROOT / "logs" / RUN_ID

RESULTS.mkdir(parents=True, exist_ok=True)
LOGS.mkdir(parents=True, exist_ok=True)

if not JAVA.exists():
    raise FileNotFoundError(JAVA)

if not JAR.exists():
    raise FileNotFoundError(JAR)

total = len(RETAINED_OBJECTS) * REPEATS
completed = 0

for retained in RETAINED_OBJECTS:
    for repeat in range(1, REPEATS + 1):

        name = (
            f"zgc_retention_{retained}_run{repeat}"
        )

        result_file = RESULTS / f"{name}.json"
        log_file = LOGS / f"{name}.log"
        console_file = LOGS / f"{name}_console.txt"

        log_relative = (
            f"../logs/{RUN_ID}/{name}.log"
        )

        jvm_args = (
            f"-XX:+UseZGC "
            f"-Xms{HEAP_SIZE}m "
            f"-Xmx{HEAP_SIZE}m "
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
            "-p", f"objectSize={OBJECT_SIZE}",
            "-p", f"retainedObjects={retained}",
            "-prof", "gc",
            "-foe", "true",
            "-rf", "json",
            "-rff", str(result_file),
            "-jvmArgs", jvm_args
        ]

        print(
            f"[{completed + 1}/{total}] "
            f"Retained={retained}, "
            f"Run={repeat}",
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

        if len(data) != 1:
            raise RuntimeError(
                f"Invalid benchmark result: {name}"
            )

        result = data[0]

        if result["params"]["retainedObjects"] != str(retained):
            raise RuntimeError(
                f"Incorrect parameter: {name}"
            )

        score = result["primaryMetric"]["score"]

        if not math.isfinite(score) or score <= 0:
            raise RuntimeError(
                f"Invalid throughput: {name}"
            )

        raw = result["primaryMetric"]["rawData"]

        if len(raw) != 1 or len(raw[0]) != 5:
            raise RuntimeError(
                f"Incomplete measurements: {name}"
            )

        completed += 1

        print(
            f"Completed: {score:,.2f} ops/s",
            flush=True
        )

print("\nAll experiments completed.")
print("Results:", RESULTS)
print("Logs:", LOGS)
