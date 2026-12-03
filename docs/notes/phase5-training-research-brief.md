# Research brief: can we train our own small coder models on the hardware we have?

Written 2026-12-03 for phase 5 of `docs/ROADMAP.md` ("Bigger brains"), to be handed
to outside researchers. It states what we have, what we would do with an answer, and
the questions we want settled. It is a request for evidence, not for encouragement.

A copy-pasteable prompt is in section 7. Hand sections 1 to 6 over with it.

---

## 1. What the system is

We run small open-weight coder models on free GitHub Actions runners and check what
they write. The governing rule is **propose, then prove**: a model only ever
proposes; a deterministic checker with no model in it decides whether the proposal is
good. No model is a judge or a voter. Nothing a model writes runs outside a sandbox.

The task the models do today: given prose and an exact Rust function signature, write
the function. A sandboxed evaluator compiles it and runs it against a reference
implementation on thousands of generated cases, half of them from a hidden seed the
model never sees. The verdict is one of: `pass`, `wrong_answer`, `compile_error`,
`signature_mismatch`, `banned_construct`, `extraction_failed`, `truncated`,
`timeout`, `infra`, `not_checkable`.

This matters for the research question because it means **every attempt we have ever
made carries an exact, mechanically-assigned label at zero labelling cost.** That is
the asset. The question is whether it is worth anything as training data on the
hardware we own.

## 2. The corpus we can supply today

Measured from `results/v3/log/*.jsonl` on 2026-12-03:

| Quantity | Value |
| --- | --- |
| Attempt rows | 7,352 |
| `pass` (accepted) | 1,927 — 26.2% |
| `wrong_answer` | 2,363 |
| `compile_error` | 1,131 |
| `truncated` | 792 |
| `missing` / `infra` / other | 1,139 |
| Distinct tasks | 84 |
| Distinct base models | 16 |
| Task families | 29 |
| Tasks having **both** an accepted and a rejected attempt | 74 of 84 |

Each row also carries the configuration (model, prompt protocol, sampler settings,
reasoning on/off, samples), token counts, the generation wall time, the runner
architecture and CPU, the suite hash, the evaluator hash, and — as of today — the
rustc error codes the build saw, the case index of the first failing case, and how
many cases failed.

The full raw reply text for every attempt, accepted and rejected, is committed
permanently under `results/v3/<run id>/candidates/<model>/<task>/s<N>.json`. So the
corpus can be assembled as either:

- **SFT pairs**: (prompt, accepted reply), about 1,900 examples today.
- **Preference pairs**: (prompt, accepted reply, rejected reply + exact failure
  label), available for 74 of 84 tasks.
- **Repair examples**: (prompt, failing reply, compiler diagnostics, accepted reply).
  A repair prompt protocol already exists in the pipeline.

**This corpus will grow.** A 24/7 scheduling loop is designed (not yet built) that
would keep the runners filling the configuration × task-family matrix continuously.
An order-of-magnitude increase over months is realistic. Answers should say how the
conclusion changes at 10k, 100k and 1M examples, because that tells us what to aim
for.

Honest limits of the corpus, which any answer must take seriously:

- **84 tasks is very few.** Thousands of attempts across 84 problems is not thousands
  of problems. The diversity ceiling is the task count, not the row count.
- The tasks are small, self-contained, standard-library-only Rust functions. Nothing
  about large codebases, dependencies, or async.
- Accepted answers are correct *as judged by our checker*, which is not the same as
  idiomatic, efficient, or good.

## 3. The hardware

- **Two Apple M3 laptops, 18 GB unified memory each.** Available overnight, roughly
  8 hours a night. No other GPU, and no budget for rented compute: a hard constraint,
  not a preference (the project has a standing rule against recurring bills).
- **Free GitHub Actions runners**: 4 vCPU, about 15.6 GiB RAM, no GPU, x64 and arm64.
  Unlimited minutes because the repository is public. A job may run 6 hours. We have
  measured a ceiling of about 6 concurrent arm64 jobs on this account.

The base models we would consider tuning, all of which already run on one 16 GB
runner and have measured scores on our suite (pass@4 on an 83-task suite in
brackets):

| Model | Size | Our measured pass@4 |
| --- | --- | --- |
| `gemma-4-E4B-it` | ~4B effective (matformer-style) | 40/83 |
| `Qwen3.5-9B` | 9B dense | 27/83 |
| `Qwen3-8B` | 8.2B dense | 17/83 |
| `gemma-4-E2B-it` | ~2B effective | 20/83 |
| `gemma-4-12b-it` | 12B dense | not yet on this suite |

For reference, our best models are far larger and far slower: `gemma-4-26B-A4B` at
IQ3 scores 63/83, `gpt-oss-20b` 54/83. **The prize is not a better big model. It is
making a cheap, fast 4B behave like a 26B on our specific task shapes**, because our
headline metric is accepted answers per runner-hour, and a 4B generates several times
faster than a 26B.

## 4. The decision this research informs

We will spend engineering time on exactly one of these, and we want evidence for
which:

- **(A) Fine-tune a base model** (LoRA/QLoRA SFT, or preference training) on the
  Macs, convert to GGUF, and evaluate it on GitHub through the identical sandbox as
  every other model.
- **(B) Don't train a generator; train or build something cheaper that captures most
  of the gain.** Candidates: few-shot exemplar selection from accepted answers;
  retrieval over the accepted corpus; prompt/protocol optimisation searched
  mechanically against the checker; or a small **reranker** that picks the best of K
  sampled answers (we already sample K=4 and take any pass, so a reranker's ceiling
  is bounded by whether a correct answer is present at all — quantifying that ceiling
  is itself a research question we want answered).
- **(C) Neither is worth it at this corpus size**, and the runners are better spent
  on measurement.

We would genuinely rather be told (C) with evidence than (A) with enthusiasm.

## 5. Questions we want answered

Ordered by how much they change the decision. Please answer the ones you can with
citations and measured numbers, and say plainly which you cannot.

### 5.1 Feasibility on 18 GB of unified memory

1. What is actually trainable with LoRA/QLoRA on an M3 with 18 GB unified memory,
   given macOS's default GPU working-set limit (and whether raising it via
   `iogpu.wired_limit_mb` is safe and effective)? Give the largest base size, the
   sequence length and the batch size that fit, with sources or measurements.
2. **MLX vs PyTorch/MPS vs llama.cpp's own finetune path** — which is the real
   choice in 2026 for this hardware, and what are the failure modes of each?
3. **Gemma 4 E2B/E4B are matformer-style "effective parameter" models.** Do standard
   LoRA implementations handle them correctly, or is a nested/elastic architecture a
   trap here? This is important: E4B is our best cheap candidate. If it is not
   cleanly trainable, say so early.
4. The round trip. We run GGUF quantisations, but training needs the original
   safetensors weights. Confirm the practical pipeline — download bf16 weights, LoRA,
   fuse, convert to GGUF, quantise — including the disk and memory high-water mark at
   each step, and whether quantising a fused adapter after training loses the gain.
5. How long does an epoch take? Give tokens/second for training on this hardware so
   we can tell whether a useful adapter fits in an 8-hour night, at 2k, 20k and 200k
   examples.

### 5.2 Whether it pays

6. What does the literature actually show for LoRA SFT of sub-10B code models on a
   **narrow** task distribution with **verifier-checked** labels? We want effect
   sizes, not vibes: how much pass@1 / pass@k improvement, at what corpus size, on
   what base. Note any result where it failed or regressed.
7. **SFT on accepted answers only, versus preference training (DPO and successors) on
   our accepted/rejected pairs, versus verifier-guided RL.** Which suits ~2k examples
   over 84 problems best, and at what corpus size does the ranking change?
8. What is the minimum corpus size below which this reliably does not pay? If our
   1,900 accepted examples over 84 tasks is simply too few, we want that stated
   bluntly with a citation.
9. **Catastrophic forgetting and overfitting to 84 problems.** How would we detect
   that we have taught the model our 84 tasks rather than the skill? Our held-out
   split is 20% of tasks by hash, which may not be enough. Propose a protocol.
10. Does training on **rejected** answers with their exact error labels (a model that
    has seen 1,131 real `compile_error`s with rustc codes) measurably reduce compile
    errors? This is the cheapest-looking win and we want to know if it is real.

### 5.3 The cheaper alternatives in (B)

11. For a narrow, verifier-checked task distribution, how does fine-tuning compare
    with (a) retrieval/few-shot from the accepted corpus, (b) mechanically searched
    prompt optimisation, and (c) best-of-K reranking? Evidence on which wins per unit
    of engineering effort.
12. Could a **reranker or correctness classifier** — small enough to train on these
    Macs or even to run on a 4-vCPU GitHub runner with no GPU — beat a tuned
    generator? We have exact labels for 7,352 attempts, which is a far better corpus
    for a classifier than for a generator.
13. Is there anything useful we could train **on the GitHub runners themselves** (no
    GPU, 4 vCPU, 16 GB, 6 hours)? We assume gradient training of a 4B is out, but
    embeddings, a reranker, or a classifier may not be. Say what is realistic.

### 5.4 Licensing — a potential hard blocker

14. For each base we might tune — Gemma 4 (Google terms), Qwen (Apache-2.0),
    LFM2.5 (LFM Open License v1.0), DeepSeek Coder ("other") — may we legally
    (a) fine-tune, (b) publish the adapter, (c) publish fused GGUF weights publicly,
    and (d) use the result in our own commercial repositories? Per model, with the
    clause that governs. **A licence that forbids publishing derivatives removes that
    model from consideration**, so this is worth getting right before any engineering.

### 5.5 Methodology we should adopt

15. Given that our labels come from our own checker, a model trained on them learns
    the checker's blind spots — and our board cannot detect that, because the board
    uses the same checker. The held-out split gives no protection either, being
    graded by the same judge. **What is the standard mitigation?** We currently plan a
    hand audit of a sample of accepted answers. Is there better practice?

## 6. What a useful answer looks like

- A recommendation of **(A)**, **(B)** or **(C)** in the first paragraph, with the
  single most load-bearing reason.
- Numbers with sources. "LoRA on a 4B fits in 18 GB at sequence length N with batch
  size M, measured here: <link>" is worth more than a page of discussion.
- Explicit uncertainty. Mark anything you are extrapolating rather than citing.
- A disconfirming section: what evidence would show the recommendation is wrong.
- Where you contradict this brief's assumptions, say so. We would rather have a
  premise corrected than a question answered on a false one.

Do not optimise for encouragement. A well-argued "your corpus is an order of
magnitude too small, spend the runners on measurement and revisit at 20k examples" is
a completely acceptable and useful answer.

---

## 7. The prompt to send

> I need a rigorous feasibility assessment, with citations, of whether a small
> software project should fine-tune its own small open-weight code models on the
> hardware it owns, or spend that effort elsewhere. The attached brief describes the
> system, the corpus, the hardware and the decision.
>
> Context in brief: the project runs small open-weight coder models (2B–26B, GGUF, on
> CPU) on free GitHub Actions runners and grades their Rust output with a
> deterministic sandboxed checker, so every attempt carries an exact,
> mechanically-assigned label at no labelling cost. It currently holds 7,352 labelled
> attempts over 84 small Rust function-writing tasks: 1,927 accepted, 2,363 wrong
> answers, 1,131 compile errors with rustc codes, and the full raw reply text for
> every attempt. Hardware available for training: two Apple M3 laptops with 18 GB
> unified memory each, roughly 8 hours a night, plus free GPU-less GitHub runners
> (4 vCPU, ~15.6 GB). There is no budget for rented compute — that is a hard
> constraint. The goal is not a better large model; it is making a cheap, fast ~4B
> behave like a 26B on this narrow task distribution, because the metric that matters
> is accepted answers per runner-hour.
>
> Answer the numbered questions in sections 5.1 to 5.5 of the brief. Lead with a
> single recommendation — fine-tune, pursue a cheaper alternative, or do neither yet —
> and the one reason that most drives it. Give measured numbers and citations rather
> than general advice; where you are extrapolating rather than citing a result, mark
> it. Pay particular attention to four things: (1) whether Gemma 4's
> matformer-style "effective parameter" E2B/E4B models can be LoRA-tuned correctly by
> standard tooling, since that is the most attractive candidate base; (2) whether
> ~1,900 accepted examples over only 84 distinct problems is simply too small a
> corpus to pay, stated bluntly if so; (3) whether a correctness reranker trained on
> all 7,352 labelled attempts would beat a tuned generator, given that best-of-K
> sampling is already in use; and (4) the licence position of each candidate base
> model on publishing fused derivative weights, since a licence that forbids that
> eliminates the model.
>
> Include a section on what evidence would show your recommendation to be wrong. Do
> not optimise for encouragement: a well-argued "not yet, and here is the threshold
> at which to revisit" is a valuable answer.
