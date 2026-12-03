#!/usr/bin/env python3
"""Task source for v3/gen/generate.py: one task per scenario of a QUORRA corpus.

Use with:  generate.py --task-source quorra:<corpus dir> --tasks all
A task dict carries id, req, req_text, labels and text. Replies are JSON, not Rust,
so this source asks the generator not to prefill a code fence (no_prefill).
"""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from v3.jobs.quorra.corpus import Corpus  # noqa: E402
from v3.jobs.quorra import prompt as QP  # noqa: E402


class QuorraTaskSource:
    kind = "quorra"
    protocols = (QP.PROTOCOL,)
    default_protocol = QP.PROTOCOL
    no_prefill = True

    def __init__(self, corpus_dir):
        self.corpus = Corpus(corpus_dir)

    def resolve(self, spec):
        spec = spec.strip()
        if spec == "all":
            return list(self.corpus.ids)
        want = []
        for part in (p.strip() for p in spec.split(",") if p.strip()):
            if part in self.corpus.scenarios:          # a whole REQ
                want += [s["id"] for s in self.corpus.scenarios[part]["scenarios"]]
            elif part in self.corpus.id_req:
                want.append(part)
            else:
                raise SystemExit(f"unknown quorra task or REQ: {part}")
        if not want:
            raise SystemExit("no quorra tasks given")
        return list(dict.fromkeys(want))

    def load(self, task_id):
        c = self.corpus
        req = c.id_req[task_id]
        # entry and signature exist only because the generator's records carry them.
        return {"id": task_id, "entry": "label", "signature": "", "req": req,
                "req_text": c.reqs[req], "labels": c.labels[req], "text": c.id_text[task_id]}

    def build_messages(self, task, protocol, system_line=None):
        return QP.build_messages(task, protocol, system_line)
