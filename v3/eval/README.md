# v3 evaluator

The trusted half of "propose, then prove". Generation jobs upload raw replies only (candidate records, see `v3/schema/README.md`). This evaluator has no secrets and treats everything it receives as data. It produces every grade.

## Run it

```
python3 -m v3.eval.run_eval --candidates DIR --tasks v3/tasks --out OUT \
    --sandbox docker --seed 12345 [--cases N] [--jobs J] [--judge-cache DIR]
python3 -m v3.eval.complete --expected expected.json --grades OUT/grades --tasks v3/tasks \
    --evaluator-hash <hash from OUT/evaluation.json>
```

`--sandbox local` is for development only. It is not a security boundary.

## Two programs per task

Following "Contract change 2" in `CONTRACT.md`, the candidate never shares a process, a build or an output stream with the reference.

- **runner**: the candidate crate plus the task's driver. It is built in a workspace made by `materialize_candidate`, which holds no reference source and no judge code. It writes one line per case to an outputs file.
- **judge**: the reference plus the driver, trusted code only. It is built by `materialize_judge`, once per task, and cached by task hash, evaluator hash and build image. It regenerates the inputs from the seed, compares them with the outputs file, and prints the only `CHECKER_RESULT` line the evaluator reads.

## Pipeline for one candidate (`evaluate.py`)

| Stage | Trusts | Does not trust |
| --- | --- | --- |
| validate | the schema | any field of the record; unknown fields are dropped, so a `passed` field never reaches the grader |
| extract (`extract.py`) | nothing | the reply text |
| scan (`scan.py`) | its own lexer | the extracted source |
| materialize | the taskkit | the candidate source (copied unchanged); the evaluator checks no reference or judge crate is present |
| check, autofix, recheck, build_runner | the pinned toolchain image | compiler output, which quotes candidate source |
| judge | the task dir, taskkit and toolchain | nothing from the candidate |
| run_public, run_hidden | the judge's last result line | the runner's stdout, stderr, exit code and outputs file |

## Status rule

The judge decides from the outputs file. A runner crash (such as a stack overflow), a kill by the pid or memory limit, or a wall clock kill leaves partial outputs. Missing cases fail, so the result is:

- `wrong_answer` if any case that ran differs from the reference, or if cases are missing;
- `timeout` if no case differed and the runner wrote `TIMEOUT` or was killed on the wall clock.

A pass needs the judge to report every case correct and the runner to exit 0. `infra` happens only when trusted code or the machine fails: the judge build or run fails, the judge output is unreadable, or docker fails. Candidate code cannot cause it.

## Sandboxes (`sandbox.py`)

Docker is used in CI. Every command gets a fresh, named container: `--network none --read-only --cap-drop ALL --security-opt no-new-privileges --ipc none`, a non-root user, `--pids-limit`, `--memory` equal to `--memory-swap`, `--cpus`, and a noexec tmpfs on `/tmp`. The wall clock limit is enforced from outside with `docker kill`. Containers and volumes are removed in a `finally` and at exit.

- **Build:** `rust:1.97-slim`, pinned by digest. The fresh workspace is bind-mounted at `/work`. Candidate builds have no reference in it.
- **Runner:** `gcr.io/distroless/cc-debian13:nonroot`, pinned by digest (glibc and libgcc only, no shell). It gets the runner binary read-only at `/sandbox`, and the outbox read-write at `/out`. The outbox is an 8 MiB tmpfs volume, plus `--ulimit fsize`.
- **Judge:** a second container from the same image, with the judge binary and the outbox read-only.
- **Holder:** a small idle holder container keeps the tmpfs volume mounted between the two runs.

Images are listed in `images.json` with their digests and sources, tried in order: `mirror.gcr.io` (Google's cache of Docker Hub official images) first, then `docker.io`. `V3_BUILD_IMAGE` and `V3_RUN_IMAGE` override with one full reference.

## Residual risk

1. **The runner holds the inputs.** It contains the edge-case inputs and the random generator (inputs only, never expected outputs). A candidate that breaks out of safe Rust (scan bypass, or a compiler soundness bug) could read them. But it can only change its own answers. It has no network, and its stdout is never read. The contract accepts this exposure.
2. **The outputs file is candidate-controlled.** Code in the runner process can write anything into it. It cannot learn the right answers that way. The judge parses it as untrusted bytes, in its own sandbox, with a size cap.
3. **Hidden failing inputs** are dropped from grade records by default. `--keep-hidden-failures` keeps them; never publish grades made with it.
4. **Unsound code.** A compiler soundness bug in safe code is still possible, but it now only reaches the runner's memory, which holds nothing secret.
5. **Timing and resources.** The candidate shares the runner's CPU and memory limits, so a slow or greedy candidate is graded as timeout or wrong_answer. It cannot affect the judge, which runs afterwards in its own container.
