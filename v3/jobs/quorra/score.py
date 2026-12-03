#!/usr/bin/env python3
"""Deterministic scorer for a QUORRA contrarian formaliser. No model is run here
and no model grades anything. It reads a corpus and a model's answers and counts.

A model's answers are one JSON file per sample, in the answers-*.json shape:
    { "<id>": {"label","unsure","assumption"} }   or   { "<id>": {"failed": "<why>"} }
An id that is missing or failed is a FAILURE: it is counted, never retried, and it
is left out of the agreement figures.

Metrics (all per the task brief):
  (a) recall     of the corpus's disputed ids, how many the model would surface:
                 it disagrees with the human majority, or flags unsure.
  (b) new        ids where the model's label matches NONE of the human sets.
                 These are listed for human adjudication; a count is not a verdict.
  (c) noise      extra questions per REQ, counted two ways. "labels only" is the
                 committee rule QUORRA uses: the model's label differs from the human
                 majority on a scenario that is not already disputed. "with unsure"
                 also counts every unsure flag. Budget is about 5 per round.
  (d) stability  across samples: share of ids where every sample gives the same
                 label, and mean pairwise label agreement.
  (e) cost       runner minutes per 60 scenarios, from the generation timings.
"""
import argparse
import itertools
import json
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from v3.jobs.quorra.corpus import Corpus  # noqa: E402


def majority_label(corpus, sid):
    """Label held by at least two human sets, else None (the humans split three ways)."""
    labs = [corpus.answers[t][sid]["label"] for t in corpus.human_tags() if sid in corpus.answers[t]]
    if not labs:
        return None
    lab, n = Counter(labs).most_common(1)[0]
    return lab if n >= 2 else None


def human_labels(corpus, sid):
    return {corpus.answers[t][sid]["label"] for t in corpus.human_tags() if sid in corpus.answers[t]}


def valid(ans):
    return isinstance(ans, dict) and "label" in ans and "failed" not in ans


def raises_question(corpus, sid, ans):
    if not valid(ans):
        return False
    maj = majority_label(corpus, sid)
    return bool(ans.get("unsure")) or (maj is not None and ans["label"] != maj)


def score_sample(corpus, answers):
    failures = [sid for sid in corpus.ids if not valid(answers.get(sid))]
    recall_hits = [sid for sid in corpus.disputed if raises_question(corpus, sid, answers.get(sid))]
    new = []
    for sid in corpus.ids:
        a = answers.get(sid)
        if valid(a) and a["label"] not in human_labels(corpus, sid):
            new.append({"id": sid, "req": corpus.id_req[sid], "model_label": a["label"],
                        "human_labels": sorted(human_labels(corpus, sid)),
                        "unsure": bool(a.get("unsure")), "assumption": a.get("assumption", "")})
    per_req = {}
    for req in corpus.scenarios:
        ids = [s["id"] for s in corpus.scenarios[req]["scenarios"]]
        raised = [sid for sid in ids if raises_question(corpus, sid, answers.get(sid))]
        extra = [sid for sid in raised if sid not in corpus.disputed]
        # Committee rule: QUORRA's script diffs LABELS. A scenario where this model's
        # label differs from the majority becomes a question whether or not it said
        # unsure. An unsure flag on its own does not.
        label_diff = [sid for sid in ids if valid(answers.get(sid)) and majority_label(corpus, sid) is not None
                      and answers[sid]["label"] != majority_label(corpus, sid)]
        label_extra = [sid for sid in label_diff if sid not in corpus.disputed]
        per_req[req] = {"scenarios": len(ids), "raised": len(raised), "extra": len(extra),
                        "raised_ids": raised, "label_diff": len(label_diff),
                        "label_extra": len(label_extra), "label_extra_ids": label_extra}
    return {
        "scenarios": len(corpus.ids),
        "failures": len(failures), "failure_ids": failures,
        "recall": len(recall_hits), "recall_of": len(corpus.disputed), "recall_ids": recall_hits,
        "new_disagreements": len(new), "new": new,
        "questions_total": sum(r["raised"] for r in per_req.values()),
        "extra_total": sum(r["extra"] for r in per_req.values()),
        "max_questions_in_a_req": max((r["raised"] for r in per_req.values()), default=0),
        "label_extra_total": sum(r["label_extra"] for r in per_req.values()),
        "max_label_extra_in_a_req": max((r["label_extra"] for r in per_req.values()), default=0),
        "per_req": per_req,
    }


def stability(corpus, samples):
    """samples: list of answer dicts. Uses only ids valid in every sample."""
    if len(samples) < 2:
        return {"samples": len(samples), "note": "needs at least two samples"}
    common = [sid for sid in corpus.ids if all(valid(s.get(sid)) for s in samples)]
    if not common:
        return {"samples": len(samples), "ids_compared": 0}
    all_same = sum(1 for sid in common if len({s[sid]["label"] for s in samples}) == 1)
    pair_agree, pairs = 0.0, 0
    for a, b in itertools.combinations(samples, 2):
        pair_agree += sum(1 for sid in common if a[sid]["label"] == b[sid]["label"]) / len(common)
        pairs += 1
    return {"samples": len(samples), "ids_compared": len(common),
            "all_samples_agree": all_same, "all_samples_agree_share": round(all_same / len(common), 4),
            "mean_pairwise_agreement": round(pair_agree / pairs, 4)}


def union_new(per_sample):
    """An id counts as a stable new disagreement only if it is new in EVERY sample."""
    if not per_sample:
        return []
    sets = [{n["id"] for n in s["new"]} for s in per_sample]
    return sorted(set.intersection(*sets)) if sets else []


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--corpus", required=True, type=Path)
    ap.add_argument("--answers", required=True, nargs="+", type=Path,
                    help="one model answer file per sample")
    ap.add_argument("--minutes", type=float, default=None, help="generation minutes for one full pass")
    ap.add_argument("--model", default="model")
    ap.add_argument("--out", type=Path, default=None)
    args = ap.parse_args(argv)

    corpus = Corpus(args.corpus)
    samples = [json.loads(p.read_text(encoding="utf-8")) for p in args.answers]
    per_sample = [score_sample(corpus, s) for s in samples]
    first = per_sample[0]
    result = {
        "model": args.model, "corpus": corpus.version, "protocol": "v3-quorra-1",
        "scenarios": len(corpus.ids), "disputed": corpus.disputed,
        "per_sample": per_sample,
        "stability": stability(corpus, samples),
        "new_in_every_sample": union_new(per_sample),
        "minutes_per_pass": args.minutes,
        "headline": {
            "recall": f"{first['recall']}/{first['recall_of']}",
            "new_disagreements": first["new_disagreements"],
            "new_in_every_sample": len(union_new(per_sample)),
            "extra_questions_per_req_labels_only": round(first["label_extra_total"] / max(1, len(corpus.scenarios)), 2),
            "max_extra_in_a_req_labels_only": first["max_label_extra_in_a_req"],
            "extra_questions_per_req_with_unsure": round(first["extra_total"] / max(1, len(corpus.scenarios)), 2),
            "max_questions_in_a_req_with_unsure": first["max_questions_in_a_req"],
            "failures": first["failures"],
        },
    }
    text = json.dumps(result, indent=1)
    if args.out:
        args.out.write_text(text + "\n", encoding="utf-8")
    print(json.dumps(result["headline"] | {"stability": result["stability"]}, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
