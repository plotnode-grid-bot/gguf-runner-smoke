# v3 evaluator

The trusted half of "propose, then prove". Generation jobs upload raw replies only (candidate records, see `v3/schema/README.md`). This evaluator has no secrets and treats everything it receives as data. It produces every grade.

## Run it

```
python3 -m v3.eval.run_eval --candidates DIR --tasks v3/tasks --out OUT \
    --sandbox docker --seed 12345 [--cases N] [--jobs J]
python3 -m v3.eval.complete --expected expected.json --grades OUT/grades --tasks v3/tasks \
    --evaluator-hash <hash from OUT/evaluation.json>
```

`--sandbox local` is for development only. It is not a security boundary.

## Pipeline for one candidate (`evaluate.py`)

| Stage | Trusts | Does not trust |
| --- | --- | --- |
| validate | the schema | any field of the record; unknown fields are dropped, so a `passed` field never reaches the grader |
| extract (`extract.py`) | nothing | the reply text |
| scan (`scan.py`) | its own lexer | the extracted source |
| materialize | the task dir and taskkit | the candidate source (copied unchanged) |
| check, autofix, recheck | the pinned toolchain image | compiler output, which quotes candidate source |
| build_checker | the pinned toolchain image | same |
| run_public, run_hidden | the checker's result line only if it carries the nonce | anything else the process prints |

Statuses are listed in `v3/schema/README.md`.

## Sandboxes (`sandbox.py`)

Docker, used in CI. Every command gets a fresh, named container: `--network none --read-only --cap-drop ALL --security-opt no-new-privileges --ipc none`, a non-root user, `--pids-limit`, `--memory` equal to `--memory-swap`, `--cpus`, and a noexec tmpfs on `/tmp`. The wall clock limit is enforced from outside with `docker kill`; every container is removed with `docker rm -f` in a `finally` and at exit.

- Build stage: `rust:1.97-slim` pinned by digest. The fresh workspace is bind-mounted at `/work`.
- Run stage: `gcr.io/distroless/cc-debian13:nonroot` pinned by digest (glibc and libgcc only, no shell). It gets one read-only dir holding only a copy of the checker binary. No source, no repo, no host environment.

Image digests live in `sandbox.py`. `V3_BUILD_IMAGE` and `V3_RUN_IMAGE` override them, for example to pull the same digest through a mirror.

## Checker output rule

The evaluator passes `--nonce <128 random bits>` to the checker. Only a `CHECKER_RESULT ` line whose JSON has that nonce counts, and there must be exactly one. The line may start after other text, since candidate code can print without a newline. Every field is checked against what was asked. Anything else is `infra`, never a pass. This needs two additions to the checker contract (see below).

## Residual risk

1. **The candidate runs in the checker's process.** The checker binary holds the reference, the edge cases, the seed and the nonce. Safe Rust cannot read them. But rustc has known soundness bugs that give arbitrary memory access from safe code (for example the lifetime-variance holes used by `cve-rs`). A candidate that uses one could read the nonce and forge a passing line, or copy the reference. The scan cannot reliably spot those patterns.
2. **Compile-time reads are stopped by the scan alone.** The build stage must see the reference source to link the checker. So `include_str!` and similar are blocked only by `scan.py`, not by the sandbox. `test_include_str_blocked_without_scan` is an expected failure that documents this.
3. **A candidate can turn a fail into `infra`.** A stack overflow, or a double panic during unwinding, aborts the whole checker before it prints a result. That gives `infra`, which makes the model incomplete instead of failed. Exhausting the pid limit so the checker cannot start its next case thread does the same with the stand-in checker.
4. **Hidden failing inputs** are dropped from grade records by default. `--keep-hidden-failures` keeps them; never publish grades made with it.

## Cheapest stronger design

Split the run into two processes:

- a **runner** binary built from the candidate crate plus a small generated `main` that reads inputs on stdin and writes `call_candidate` outputs on stdout. It contains no reference, no edge cases, no seed, no nonce;
- the **checker** as the parent. It holds the reference, generates the cases, and sends inputs to the runner over a pipe, one at a time, with a per-case timeout. It compares the outputs and prints the only result line.

The runner gets its own container (same flags as today), or a child process under a tighter seccomp profile. A memory bug in candidate code can then only read the runner's memory, which holds nothing secret, and a crash is a crash of the runner: the checker records it as a candidate failure, which closes risk 3. Build the runner in a container that has only the candidate crate, which closes risk 2 as well. The cost is one more binary in the materialized workspace, and a line-based encoding of `Input` in the driver (`show` already gives one direction).

## Contract additions needed

- The checker accepts `--nonce <hex>` and echoes it as `"nonce"` in the result JSON.
- The checker prints a newline before `CHECKER_RESULT ` so a candidate's unterminated `print!` cannot glue onto it. (The evaluator copes either way.)
