# QUORRA contrarian formaliser (experimental, advisory)

Question (FlynnOS decision D-084): can a free small model, running on a free runner, be a
useful fourth "formaliser" next to the three that QUORRA already uses? Its only job would
be to disagree in useful places. It never judges and it never votes.

## What happens

1. **Task.** The model gets one requirement's text, the allowed labels, and one situation.
   It must answer with one JSON object: `{"label", "unsure", "assumption"}`. It sees no
   other scenario, no other answers, and not which ids are disputed. Protocol id:
   `v3-quorra-1` (`prompt.py`).
2. **Strict parse.** A reply that is not valid JSON, or whose label is not in the allowed
   set, is a failure. It is counted and never retried (`prompt.parse_reply`).
3. **Scoring by plain code** (`score.py`, `collect.py`). No model is involved.
   - recall: of the known disputed ids, how many the model flags (label differs from the
     human majority, or it says unsure);
   - new disagreements: scenarios where its label matches none of the human sets. This is
     a list for a person to adjudicate, not a verdict;
   - noise: extra questions per requirement, counted two ways (labels only, which is the
     committee rule; and with every unsure flag);
   - stability: how often all samples of the model give the same label;
   - cost: runner minutes per pass over the corpus.
4. **Samples.** Sample `s0` is temperature 0, seed 1. The others use the model's own
   sampler from `v3/models.json` with seeds 1001 and up. All are recorded in each reply
   record and in `generation.json`.

## Run it

Started by hand only: Actions, "v3 quorra", pick models, corpus and samples. Results go
to `results/v3-quorra/<run id>/` when publish is ticked.

Locally, with reply records already on disk:

    python3 v3/jobs/quorra/collect.py --corpus v3/jobs/quorra/corpora/E6 \
        --candidates <dir>/candidates --gen <dir>/gen --out out

## Adding a corpus

A new corpus arrives only from the FlynnOS lead, privacy-checked, in the same schema
(`reqs.md`, `scenarios.json`, `answers-*.json`, optional `disputed.json`). Bring it in with

    python3 v3/jobs/quorra/import_corpus.py --src <delivered dir> --name E7 --replace 'Name=the Owner'

and pass its name as the workflow's `corpus` input. No code changes. The importer swaps
a person's name for a role word and refuses to write if it still finds an e-mail address,
a handle, a token, a phone number or a home path. Never add personal data to a corpus.

## Rules that hold here

- No model output is trusted or executed. Replies are parsed as data.
- No model grades anything.
- Runs are bounded and hand-started. No schedule, no chaining.
- The result is advisory. Whether a "new disagreement" is real is decided by people,
  through a QUORRA card.
