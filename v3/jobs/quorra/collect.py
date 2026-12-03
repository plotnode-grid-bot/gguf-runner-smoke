#!/usr/bin/env python3
"""Turn raw candidate records into answer files, score them, and write a table.

Input:  candidates/<model>/<scenario id>/<sample id>.json  (untrusted, from generation)
        gen/<model>/generation.json                         (timings)
Output: <out>/<model>/answers-<sample id>.json   one per sample, answers-*.json shape
        <out>/<model>/score.json                 from score.py
        <out>/table.md, <out>/table.json         one row per model

Nothing a model wrote is trusted or executed. A reply is parsed as strict JSON; a
reply that does not parse, or whose label is outside the allowed set, is recorded as
{"failed": "<why>"} and counted as a failure. There is no retry.
"""
import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from v3.jobs.quorra.corpus import Corpus  # noqa: E402
from v3.jobs.quorra import prompt as QP  # noqa: E402
from v3.jobs.quorra import score as S  # noqa: E402


def reply_text(rec):
    """The model's answer text. Never the reasoning channel."""
    raw = rec.get("raw_completion")
    return raw if isinstance(raw, str) else ""


def collect_model(corpus, cand_dir):
    samples = {}
    for sid in corpus.ids:
        d = cand_dir / sid
        if not d.is_dir():
            continue
        for f in sorted(d.glob("*.json")):
            try:
                rec = json.loads(f.read_text(encoding="utf-8"))
            except ValueError:
                rec = {}
            sample = f.stem
            if rec.get("stop_reason") == "error":
                ans = {"failed": "generation error"}
            else:
                parsed, err = QP.parse_reply(reply_text(rec), corpus.allowed(sid))
                ans = parsed if parsed else {"failed": err}
            samples.setdefault(sample, {})[sid] = ans
    for sample in samples.values():           # an id with no record at all is a failure too
        for sid in corpus.ids:
            sample.setdefault(sid, {"failed": "no reply"})
    return samples


def minutes_for(gen_dir, n_samples):
    g = gen_dir / "generation.json"
    if not g.exists():
        return None, {}
    d = json.loads(g.read_text(encoding="utf-8"))
    wall = d.get("wall_s")
    facts = {"arch": (d.get("machine") or {}).get("arch"), "cpu": (d.get("machine") or {}).get("cpu"),
             "generated_tokens": (d.get("totals") or {}).get("generated_tokens"),
             "sampler": d.get("sampler"), "samples": d.get("samples"), "wall_s": wall,
             "gguf_sha256": (d.get("model_meta") or {}).get("gguf_sha256")}
    if not isinstance(wall, (int, float)) or not n_samples:
        return None, facts
    return round(wall / 60.0 / n_samples, 2), facts


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--corpus", required=True, type=Path)
    ap.add_argument("--candidates", required=True, type=Path)
    ap.add_argument("--gen", type=Path, default=None)
    ap.add_argument("--out", required=True, type=Path)
    args = ap.parse_args(argv)

    corpus = Corpus(args.corpus)
    adj_path = Path(args.corpus) / "adjudicated.json"
    adj = json.loads(adj_path.read_text(encoding="utf-8")) if adj_path.exists() else {}
    gaps, settled = set(adj.get("gap", {})), set(adj.get("settled", []))
    rows = []
    for mdir in sorted(p for p in args.candidates.iterdir() if p.is_dir()):
        model = mdir.name
        samples = collect_model(corpus, mdir)
        if not samples:
            continue
        out = args.out / model
        out.mkdir(parents=True, exist_ok=True)
        order = sorted(samples)
        for name in order:
            (out / f"answers-{name}.json").write_text(json.dumps(samples[name], indent=1) + "\n", encoding="utf-8")
        per = [S.score_sample(corpus, samples[n]) for n in order]
        minutes, facts = minutes_for(args.gen / model, len(order)) if args.gen else (None, {})
        stab = S.stability(corpus, [samples[n] for n in order])
        stable_new = S.union_new(per)
        first = per[0]
        result = {"model": model, "corpus": corpus.version, "protocol": QP.PROTOCOL, "samples": order,
                  "per_sample": dict(zip(order, per)), "stability": stab, "new_in_every_sample": stable_new,
                  "minutes_per_60_scenarios": minutes, "generation": facts}
        (out / "score.json").write_text(json.dumps(result, indent=1) + "\n", encoding="utf-8")
        nreq = max(1, len(corpus.scenarios))
        rows.append({
            "model": model,
            "recall": f"{first['recall']}/{first['recall_of']}",
            "recall_ids": first["recall_ids"],
            "new_disagreements": first["new_disagreements"],
            "new_ids": [n["id"] for n in first["new"]],
            "new_in_every_sample": stable_new,
            "extra_per_req_labels_only": round(first["label_extra_total"] / nreq, 2),
            "max_extra_in_a_req_labels_only": first["max_label_extra_in_a_req"],
            "extra_per_req_with_unsure": round(first["extra_total"] / nreq, 2),
            "failures": first["failures"],
            "stability_all_agree": stab.get("all_samples_agree_share"),
            "stability_pairwise": stab.get("mean_pairwise_agreement"),
            "minutes_per_60": minutes,
            "confirmed_gaps": sorted(gaps & set(stable_new)),
            "settled_flagged": sorted(settled & {n["id"] for n in first["new"]}),
            "unadjudicated_new": sorted({n["id"] for n in first["new"]} - gaps - settled),
        })
    (args.out / "table.json").write_text(json.dumps({"corpus": corpus.version, "rows": rows}, indent=1) + "\n",
                                         encoding="utf-8")
    lines = [f"# QUORRA contrarian formaliser, corpus {corpus.version}", "",
             f"{len(corpus.ids)} scenarios, {len(corpus.scenarios)} requirements. Disputed ids: "
             f"{', '.join(corpus.disputed) or 'none listed'}. First sample is temperature 0.", "",
             "| model | recall | new disagreements (in every sample) | extra questions per REQ, labels only (worst REQ) "
             "| extra per REQ with unsure flags | failures | stability: all samples agree / pairwise | minutes per 60 |",
             "|---|---|---|---|---|---|---|---|"]
    for r in rows:
        lines.append(f"| {r['model']} | {r['recall']} | {r['new_disagreements']} ({len(r['new_in_every_sample'])}) "
                     f"| {r['extra_per_req_labels_only']} ({r['max_extra_in_a_req_labels_only']}) "
                     f"| {r['extra_per_req_with_unsure']} | {r['failures']} "
                     f"| {r['stability_all_agree']} / {r['stability_pairwise']} | {r['minutes_per_60']} |")
    lines += ["", "New disagreements are scenarios where the model's label matches none of the human sets. "
              "They are a list for a person to adjudicate, not a verdict.", ""]
    if adj:
        lines += ["## Against people's decisions (adjudicated.json)", "",
                  f"Real gaps the formalisers missed: {', '.join(f'{k} ({v})' for k, v in sorted(adj.get('gap', {}).items())) or 'none'}. "
                  f"Already settled: {', '.join(sorted(settled)) or 'none'}.", "",
                  "| model | real gaps found in every sample | settled ids flagged (sample 0) | new ids not yet adjudicated (sample 0) |",
                  "|---|---|---|---|"]
        for r in sorted(rows, key=lambda r: (-len(r["confirmed_gaps"]), len(r["settled_flagged"]), r["model"])):
            lines.append(f"| {r['model']} | {', '.join(r['confirmed_gaps']) or '-'} | {len(r['settled_flagged'])} "
                         f"| {', '.join(r['unadjudicated_new']) or '-'} |")
        lines.append("")
    for r in rows:
        if r["new_ids"]:
            lines.append(f"- {r['model']}: new {', '.join(r['new_ids'])}; in every sample: "
                         f"{', '.join(r['new_in_every_sample']) or 'none'}")
    (args.out / "table.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))
    return 0


if __name__ == "__main__":
    sys.exit(main())
