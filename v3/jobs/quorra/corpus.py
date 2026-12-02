#!/usr/bin/env python3
"""Load a QUORRA formaliser corpus. A corpus is a directory with:

  reqs.md            the requirement texts (one paragraph per REQ, "REQ-N ...")
  scenarios.json     { "REQ-1": {"labels": [...], "scenarios": [{"id","text"}, ...]}, ... }
  answers-A.json     { "<id>": {"label","unsure","assumption"}, ... }  (and B, C, ...)
  RESULT.md          method note; its "disputed ids" line is NOT read by code

A new corpus version is a new directory in the same shape. Nothing here hard-codes
E6, the REQ names, the label sets or the disputed ids: all are read from the files.
The disputed ids come from disputed.json (below), never parsed out of prose, so a
new version drops in by adding its own disputed.json.

  disputed.json      { "ids": ["1.09", ...], "note": "..." }   (optional)

No model is run here and nothing in a model reply is trusted. This is plain loading.
"""
import json
import re
from pathlib import Path


class CorpusError(ValueError):
    pass


def _read_json(path):
    try:
        return json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise CorpusError(f"{path}: {exc}")


def req_texts(corpus_dir):
    """Map REQ id -> its paragraph from reqs.md. A REQ starts a line with 'REQ-<n>'."""
    text = Path(corpus_dir, "reqs.md").read_text(encoding="utf-8")
    out, cur, buf = {}, None, []
    for line in text.splitlines():
        m = re.match(r"^(REQ-\d+)\b", line.strip())
        if m:
            if cur:
                out[cur] = "\n".join(buf).strip()
            cur, buf = m.group(1), [line.strip()]
        elif cur and line.strip():
            buf.append(line.strip())
    if cur:
        out[cur] = "\n".join(buf).strip()
    return out


class Corpus:
    def __init__(self, directory):
        self.dir = Path(directory)
        if not self.dir.is_dir():
            raise CorpusError(f"no corpus directory {directory}")
        self.version = self.dir.name
        self.scenarios = _read_json(self.dir / "scenarios.json")
        self.reqs = req_texts(self.dir)
        self.answers = {}
        for p in sorted(self.dir.glob("answers-*.json")):
            tag = p.stem.split("answers-", 1)[1]
            self.answers[tag] = _read_json(p)
        disp = self.dir / "disputed.json"
        self.disputed = list(_read_json(disp).get("ids", [])) if disp.exists() else []
        self._index()
        self._check()

    def _index(self):
        self.id_req, self.id_text, self.labels = {}, {}, {}
        self.ids = []
        for req, block in self.scenarios.items():
            self.labels[req] = list(block["labels"])
            for sc in block["scenarios"]:
                sid = sc["id"]
                if sid in self.id_req:
                    raise CorpusError(f"duplicate scenario id {sid}")
                self.id_req[sid] = req
                self.id_text[sid] = sc["text"]
                self.ids.append(sid)

    def _check(self):
        for req, block in self.scenarios.items():
            if req not in self.reqs:
                raise CorpusError(f"{req} has scenarios but no text in reqs.md")
            if not block["labels"]:
                raise CorpusError(f"{req} has no labels")
        for tag, ans in self.answers.items():
            for sid, v in ans.items():
                if sid not in self.id_req:
                    raise CorpusError(f"answers-{tag}: unknown id {sid}")
                if v.get("label") not in self.labels[self.id_req[sid]]:
                    raise CorpusError(f"answers-{tag}: id {sid} label {v.get('label')!r} not allowed")
        for sid in self.disputed:
            if sid not in self.id_req:
                raise CorpusError(f"disputed id {sid} is not a scenario")

    def allowed(self, sid):
        return self.labels[self.id_req[sid]]

    def human_tags(self):
        return sorted(self.answers)


if __name__ == "__main__":
    import sys
    c = Corpus(sys.argv[1])
    print(f"corpus {c.version}: {len(c.ids)} scenarios, {len(c.scenarios)} reqs, "
          f"human sets {c.human_tags()}, disputed {c.disputed or '(none listed)'}")
