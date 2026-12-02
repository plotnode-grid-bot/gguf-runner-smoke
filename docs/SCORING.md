> **Frozen baseline.** This page describes the frozen baseline (hidden tests, ties, optional votes). It is kept as written so old results stay readable, and it is not updated. The current design is in [ARCHITECTURE.md](ARCHITECTURE.md), sections "Trust model" and "The board and its statistics", which describe how v3 grades and ranks.
> Status as of 2026-12-02.

# Scoring

The arena has one rule: a model is better when its code passes more hidden tests. Everything else is a report, not a vote that can overturn that.

## What "best" means here

For one run:

1. Count tasks where every hidden test passed.
2. If that ties, count individual tests passed.
3. If that still ties, the result is a tie. Say so. Do not quietly pick the faster model.

Speed and peak RSS are on the leaderboard because they matter on a 4-core runner. They are not quality.

`scripts/rank.py` is the whole policy. The sort is `tasks_passed`, then `tests_passed`, then model id only so the file order is stable. The id is not a quality signal. The markdown calls a tie a tie before the id is used.

Temperature is 0 and the seed is 1 so a rerun of the same commit is as repeatable as llama.cpp on that runner allows. Threaded CPU math can still differ by a token. Tests, not string match, are what make that tolerable.

## Why not a regex

The fit smoke looked for `1..=n` in a Rust fix. Gemma 4 E2B wrote `(n * (n + 1)) / 2`, which is the right sum, and the regex marked it wrong. The arena does not do that. It runs the function.

## The three things that are not this suite

**HumanEval** is a fixed set of 164 small Python functions published by OpenAI in 2021. Each problem has a prompt and hidden unit tests. The usual number is pass@k: the fraction of problems where at least one of k samples passes the tests. It is free to run, and it is deterministic once you freeze the sample. It is a poor "which of these eight is best" test on its own, because many models trained after 2021 have seen the problems, and 164 tasks times 8 CPU models is most of a day of GitHub runners. The arena is the same idea (spec in, tests hidden, pass or fail) on five tasks written for this repo.

**SWE-bench** is a set of real GitHub issues. The model gets a repository and must produce a patch that makes that project's tests pass. It measures software engineering better than function-level tests do. It does not fit this runner. One instance is a whole repo, often a container, with a context far past 2048 tokens, and a single try can outlast a reasonable CPU job. Not built, and not the right next step until these models are being served with more context than a free `ubuntu-latest` box.

**An ensemble voter** means the eight models read the eight answers and pick a winner. That is a panel. It is not a measurement. Models prefer their own style, a stylish wrong answer can win, and a letter count can tie. It also costs another full download and another generation pass. The arena can run it. It does not change the leaderboard order.

## Why the vote exists at all

Turn the workflow input **vote** on when you want to know whether the models agree with the tests.

- Answers are labeled A, B, C, … in an order that is a SHA-256 of `run id + task id + model id`. The same run always gets the same letters. The models are not told which letter they are.
- Each voter replies `BEST X`. `scripts/parse_vote.py` accepts that line, or a line that is only the letter. A sentence that merely contains "best" does not count.
- `scripts/tally.py` writes `results/latest/votes.md`. It records the majority, ties, and how often a model picked itself.
- If the panel and the tests disagree, keep the tests.

Doing both is reasonable. Letting the panel override the tests is not. A combo that averages "tests passed" with "votes received" lets a popular wrong answer climb. This repo does not do that.

## What a pass requires

`scripts/grade_task.py` extracts the function from the llama.cpp transcript, writes `solution.py`, and runs `tasks/tests/<id>.py` in a subprocess. The subprocess does not receive `GITHUB_TOKEN` or the rest of the job environment. A timeout, a missing function, or a traceback is a failed task, and the job still succeeds so the other tasks and the other models still land in the board.

The model is asked for one fenced Python block. Extraction still accepts a bare `def` of the entry point, and it keeps the last block that defines that function, because models often echo the prompt first. The tests never see the prompt.

## Speed and tokens

Wall clock and tokens per second are on the board and in `metrics.jsonl`. They do not change the order and they do not turn a tie into a winner. Wall seconds include a cold load on every task. Decode tokens per second does not. Token counts are recorded only with `--perf` (protocol arena-v2). See [METRICS.md](METRICS.md).

Which eight models stay in `models.json` is a separate decision, in [LOOP.md](LOOP.md). A faster model can replace a slower one only when the tests already tie, and only by more than 5%. That swap is not a re-ranking of the board.
