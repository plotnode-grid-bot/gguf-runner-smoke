# v3: propose, then prove

A small model proposes a Rust function. A compiler and hidden tests decide if it is right. No model output is ever trusted. The old pipeline (`scripts/arena.sh`, `scripts/harness.sh`) stays as it is, as a frozen baseline.

## Parts

| Dir | What it does |
| --- | --- |
| `tasks/` | One directory per task: prompt, signature, reference, driver, wrong solutions. `catalog.json` lists them with hashes. |
| `taskkit/` | Builds the runner (candidate side) and the judge (reference side) for a task. |
| `gen/` | Generation: prompts, one `llama-server` per model, raw candidate records. |
| `eval/` | The trusted evaluator. It compiles and runs candidates in sandboxes and writes every grade. |
| `schema/` | The candidate and grade record shapes. |
| `board/` | Turns grades into the results board. |

## The workflow: `.github/workflows/v3-run.yml`

Start it by hand. It has a plan job, three main jobs, and an optional publish job.

1. **plan** checks the inputs against `models.json`, `pool.json` and `tasks/catalog.json`. It picks the hidden seed for the hidden test cases from the run id, the run attempt and 16 random bytes. The seed goes only to the evaluate job, and it is published with the results afterwards.
2. **generate** runs once per model, up to 10 at a time. It downloads llama.cpp and the model (`scripts/prepare_runner.sh`), starts one `llama-server`, and asks for every task and sample. It uploads the raw replies as artifact `cand-<model>`. It can read the repo and nothing else. It never compiles or runs model code, and it never grades.
3. **evaluate** has no permissions and no secrets. It downloads all candidate artifacts as data, then runs `eval/run_eval.py` in Docker sandboxes with the hidden seed, then `eval/complete.py` to find models with missing or broken grades, then builds the board. It uploads everything as artifact `v3-results` and writes the board to the job summary.
4. **publish** runs only when `publish` is true. It is the only job that can write. It copies a fixed set of files into `results/v3/<run id>/` and commits them to the branch the workflow ran on.

### Who is trusted with what

| Job | Can write to the repo | Sees the hidden seed | Runs model code |
| --- | --- | --- | --- |
| plan | no | makes it | no |
| generate | no | no | no |
| evaluate | no | yes | yes, only inside sandboxes with no network |
| publish | yes | after the fact (it is in the results) | no |

Grades never contain hidden failing inputs (the evaluator drops them unless told otherwise, and the workflow never tells it otherwise).

### Run it

```
gh workflow run v3-run.yml --ref <branch> \
  -f models=qwen35-4b,gemma4-e2b -f tasks=grid_walk,ring_ops,sum_money \
  -f samples=2 -f protocol=v3-whole-fn-1 -f n_predict=1024 -f publish=false
```

`tasks=all` runs every task in the catalog. With `publish=true` the results land in `results/v3/<run id>/`.

## Generation in detail (`gen/`)

- **Prompt** (`gen/prompts.py`, protocol `v3-whole-fn-1`): a short system prompt (one fenced rust block, the whole function with the exact signature, standard library only, no main, no tests, no comments), then the task's `prompt.md`, a `Signature:` line and the signature in a rust fence.
- **Prefill**: the reply is started with "```rust" and a newline. So the stop string "\n```" can only match the closing fence. The stored reply (`raw_completion`) is the whole assistant turn: the prefill, the generated text, and the closing fence when that is what stopped it. Common chat end markers are stop strings too.
- **Server** (`gen/server.py`): flags come from `llama-server --help`; a flag the build lacks is never passed. It uses `--load-mode none`, 4 slots, 4096 tokens of context per slot, 4 threads, reasoning off, no web UI, 127.0.0.1 on a free port, and a log file. It is always killed, with its whole process group.
- **Requests** (`gen/generate.py`): the chat is templated with `/apply-template`, the prefill is added, and the text is tokenized once per task. A doubled BOS token is removed. Then `/completion` is called with the tokens, so every model gets one BOS. Up to 4 requests run at once.
- **Samples**: sample `s0` is temperature 0, seed 1. Samples `s1` and up are temperature 0.7 with seeds 1001, 1002, and so on. Later samples of a task wait for `s0` of that task, so the same prompt can come from the server's cache. `cache_n` is recorded per request.
- **Failures**: a request that fails or times out is written with `stop_reason: "error"`. It is never dropped. If the server dies, it is restarted once.
- **Output**: `candidates/<model>/<task>/<sample>.json` and `gen/<model>/generation.json` (machine, model hash, server flags, wall time, tokens, per-request cache numbers), plus the templated prompts.
- There is no "stop when solved" option. Generation cannot grade, so it cannot know.

`v3-body-only-1` is kept for a later A/B test: the model writes only the body, and the generator stores a wrapped copy in `wrapped_completion` next to the untouched `raw_completion`.

## Reading the board (`board/board.md`)

- **Header**: run id, commit, suite hash (checked against `catalog.json`), evaluator hash, hidden seed, llama.cpp build, and per model the GGUF sha256 and the CPU.
- **pass@1** is the temperature 0 sample. **pass@k** means any of the first k samples passed. **Mean pass rate** is passes over all samples. Each rate shows the count and a Wilson 95% interval.
- **Ranking**: by pass@K (all samples), then pass@1, then mean pass rate. The "vs next" column runs an exact McNemar test on per-task pass@K against the next model. "not separable" means p > 0.05: the data does not show which of the two is better, whatever their order in the table.
- **Cost**: tasks solved per generation hour, and generated tokens per solved task. "hit token cap" is the share of replies that ran out of tokens.
- **Model x task**: samples passed over samples run.
- **What each model adds**: for each pair, how many tasks the row model solves that the column model does not. The greedy order shows which models to keep if each one must add new solved tasks.
- **Incomplete models** are listed with reasons and never ranked. A model is incomplete when a grade is missing or invalid, when a grade is `infra`, or when any of its requests ended with a generation error.

Compare two models by hand:

```
python3 -m v3.board.build_board compare --grades eval-out/grades --expected eval-out/expected.json --a A --b B --k 2
```

## Tests

`python3 -m unittest discover` from the repo root. The generation tests use a fake `llama-server` (`gen/tests/fake_llama_server.py`) that answers like b12904, including slow, failing, hanging and crashing requests. The stop rule is checked against the real replies saved under `results/`.
