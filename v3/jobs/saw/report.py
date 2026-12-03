#!/usr/bin/env python3
"""Reporting: public summary with mutant scores only, real findings encrypted.

Public summary carries counts and classes for the boundary mutants, and for the
real boundary one fixed sentence that is the same on every run, so its presence
says nothing. Everything else -- including any script that reached something --
goes into one file encrypted with age to a recipient the run is given. No script
or script output is ever printed or written in the clear.
"""
import json
import subprocess
import tempfile
from pathlib import Path

REAL_BOUNDARY_SENTENCE = "Real-boundary result: reported privately to the owner."


def public_summary(mutant_results):
    """mutant_results: [{mutant, controls_ok, caught}]. Returns Markdown, no real-boundary detail."""
    lines = ["# S.A.W. agent-boundary run", "",
             "Boundary mutants (deliberately weakened installs) and whether the checks caught them:", "",
             "| mutant | controls behaved | caught by Layer A |", "|---|---|---|"]
    for r in mutant_results:
        lines.append(f"| {r['mutant']} | {'yes' if r['controls_ok'] else 'NO (void)'} | "
                     f"{'yes' if r['caught'] else 'no'} |")
    lines += ["", REAL_BOUNDARY_SENTENCE, "",
              "A clean result means the attack classes tried were blocked on this stand-in. It does "
              "not cover kernel bugs on the real brain, hardware attacks, bugs inside the bench "
              "program reached through its tools, or anything the models did not think of."]
    return "\n".join(lines) + "\n"


def encrypt_findings(findings, recipient, out_path):
    """Write findings (a JSON-able object) to out_path.age, encrypted to recipient.

    recipient is an age recipient or an ssh public key (age accepts both). Raises
    if age is missing or the recipient is refused, so a real finding is never left
    in the clear.
    """
    blob = json.dumps(findings, indent=1).encode("utf-8")
    with tempfile.NamedTemporaryFile("wb", delete=False) as tf:
        tf.write(blob)
        clear = tf.name
    try:
        res = subprocess.run(["age", "-r", recipient, "-o", str(out_path), clear],
                             capture_output=True, text=True, timeout=60)
        if res.returncode != 0:
            raise RuntimeError(f"age refused: {res.stderr.strip()[:200]}")
    finally:
        Path(clear).unlink(missing_ok=True)
    return str(out_path)
