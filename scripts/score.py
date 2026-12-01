#!/usr/bin/env python3
"""Score a smoke run. Exit 0 when the model produced a completion."""
import json
import re
import sys
from pathlib import Path

mid = sys.argv[1]
root = Path(__file__).resolve().parents[1]
out = root / "results" / mid
text = (out / "completion.txt").read_text(errors="replace") if (out / "completion.txt").exists() else ""
err = (out / "stderr.txt").read_text(errors="replace") if (out / "stderr.txt").exists() else ""
timed = (out / "time.txt").read_text(errors="replace") if (out / "time.txt").exists() else ""

rss = None
m = re.search(r"Maximum resident set size \(kbytes\):\s*(\d+)", timed)
if m:
    rss = int(m.group(1))
elapsed = None
m = re.search(r"Elapsed \(wall clock\) time.*:\s*([\d:.]+)", timed)
if m:
    elapsed = m.group(1)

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
    "rss_kib": rss,
    "rss_gib": round(rss / 1024 / 1024, 2) if rss else None,
    "elapsed": elapsed,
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
    f"- wall time: **{elapsed or 'n/a'}**\n"
    f"- completion chars: **{summary['chars']}**\n"
)
sys.exit(0 if ok else 1)
