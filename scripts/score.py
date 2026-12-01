#!/usr/bin/env python3
"""Score a smoke run. Exit 0 when the model produced a completion."""
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from metrics import measure  # noqa: E402

mid = sys.argv[1]
root = Path(__file__).resolve().parents[1]
out = root / "results" / mid
text = (out / "completion.txt").read_text(errors="replace") if (out / "completion.txt").exists() else ""
err = (out / "stderr.txt").read_text(errors="replace") if (out / "stderr.txt").exists() else ""
timed = (out / "time.txt").read_text(errors="replace") if (out / "time.txt").exists() else ""
row = measure(timed, text, err)

fixed = bool(re.search(r"1\s*\.\.=\s*n|1\s*\.\.\s*n\s*\+\s*1", text))
crash_needles = (
    "failed to load model",
    "error loading model",
    "ggml_abort",
    "cuda error",
    "unknown model architecture",
)
low = (err + text).lower()
crash = any(n in low for n in crash_needles)
ok = len(text.strip()) > 40 and not crash

summary = {
    "id": mid,
    "ok": ok,
    "fixed": fixed,
    "chars": len(text.strip()),
    "rss_kib": row["rss_kib"],
    "rss_gib": round(row["rss_kib"] / 1024 / 1024, 2) if row["rss_kib"] else None,
    "elapsed_sec": row["elapsed_sec"],
    "elapsed": None if row["elapsed_sec"] is None else round(row["elapsed_sec"], 2),
    "prompt_tps": row["prompt_tps"],
    "gen_tps": row["gen_tps"],
    "prompt_tokens": row["prompt_tokens"],
    "eval_tokens": row["eval_tokens"],
    "crash": crash,
}
out.mkdir(parents=True, exist_ok=True)
(out / "summary.json").write_text(json.dumps(summary, indent=2) + "\n")
print(json.dumps(summary, indent=2))

step = Path("/tmp/step-summary.md")
rss_s = f"{summary['rss_gib']} GiB" if summary["rss_gib"] is not None else "n/a"
step.write_text(
    f"### {mid}\n\n"
    f"- loaded and answered: **{ok}**\n"
    f"- fixed the off-by-one: **{fixed}**\n"
    f"- peak RSS: **{rss_s}**\n"
    f"- wall time: **{summary['elapsed'] if summary['elapsed'] is not None else 'n/a'} s**\n"
    f"- generation: **{summary['gen_tps'] if summary['gen_tps'] is not None else 'n/a'} t/s**\n"
    f"- completion chars: **{summary['chars']}**\n"
)
sys.exit(0 if ok else 1)
