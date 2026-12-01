#!/usr/bin/env python3
"""Parser regressions. No model and no network."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from metrics import measure, parse_elapsed  # noqa: E402

TIME = """
\tUser time (seconds): 25.72
\tSystem time (seconds): 1.26
\tPercent of CPU this job got: 350%
\tElapsed (wall clock) time (h:mm:ss or m:ss): 0:07.69
\tMaximum resident set size (kbytes): 5253212
\tMajor (requiring I/O) page faults: 1
\tMinor (reclaiming a frame) page faults: 749891
\tVoluntary context switches: 367
\tInvoluntary context switches: 5129
\tFile system inputs: 216
\tFile system outputs: 8
\tExit status: 0
"""

COMPLETION = """build      : b12904-b7a59f3f5
def stable_dedupe(items):
    return items
[ Prompt: 88.4 t/s | Generation: 7.6 t/s ]
"""

PERF = """
common_perf_print:        load time =     544.28 ms
common_perf_print: prompt eval time =     121.99 ms /    12 tokens (   10.17 ms per token,    98.37 tokens per second)
common_perf_print:        eval time =   11021.11 ms /   127 runs   (   86.78 ms per token,    11.52 tokens per second)
common_perf_print:       total time =   11218.72 ms /   139 tokens
"""


def main():
    assert abs(parse_elapsed(TIME) - 7.69) < 1e-9
    assert abs(parse_elapsed("Elapsed (wall clock) time (h:mm:ss or m:ss): 1:02:03.50") - 3723.50) < 1e-9
    assert parse_elapsed("Elapsed (wall clock) time (h:mm:ss or m:ss): 07.69") is None
    row = measure(TIME, COMPLETION)
    assert row["elapsed_sec"] == 7.69
    assert row["rss_kib"] == 5253212
    assert row["user_sec"] == 25.72
    assert row["cpu_pct"] == 350
    assert row["prompt_tps"] == 88.4
    assert row["gen_tps"] == 7.6
    assert row["llama_build"] == "b12904-b7a59f3f5"
    assert row["prompt_tokens"] is None
    assert row["hit_cap"] is None
    rich = measure(TIME, COMPLETION + PERF)
    assert rich["prompt_tokens"] == 12
    assert rich["eval_tokens"] == 127
    assert rich["total_tokens"] == 139
    assert rich["gen_tps"] == 11.52
    assert rich["load_ms"] == 544.28
    assert rich["hit_cap"] is False
    print("metrics ok")


if __name__ == "__main__":
    main()
