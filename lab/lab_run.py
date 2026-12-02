#!/usr/bin/env python3
"""Lab entry point.

  lab_run.py plan     build the job matrix (used by the workflow's plan job)
  lab_run.py resolve  print REPO= and FILE= for a model id
  lab_run.py run      run one or more experiments for one model
  lab_run.py collect  gather artifacts into results/lab/<run_id>/

Exit code is 0 whenever the lab ran, even if arms failed or ran out of memory.
Read the `ok`, `oom` and `error` fields in the JSON.
"""
import argparse
import json
import os
import re
import shlex
import shutil
import sys
import traceback

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import lab_common as C  # noqa: E402
import lab_experiments as E  # noqa: E402
import lab_tables as T  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
TRIM_BYTES = 200_000
NO_TRIM_PREFIX = ("help-",)


def load_json_list(path):
    try:
        with open(path, encoding="utf-8") as fh:
            return json.load(fh)
    except (OSError, ValueError):
        return []


def gh_output(key, value):
    path = os.environ.get("GITHUB_OUTPUT")
    line = "%s=%s\n" % (key, value)
    if path:
        with open(path, "a", encoding="utf-8") as fh:
            fh.write(line)
    else:
        sys.stdout.write(line)


# ---------------------------------------------------------------- plan / resolve

def cmd_plan(a):
    try:
        plan = T.plan_matrix(a.experiment, a.models, a.hf_repo, a.hf_file, a.runner,
                             load_json_list("models.json"), load_json_list("pool.json"))
    except ValueError as e:
        print("plan error: %s" % e, file=sys.stderr)
        return 1
    gh_output("matrix", json.dumps(plan["matrix"], separators=(",", ":")))
    gh_output("label", plan["label"])
    gh_output("arch", plan["arch"])
    gh_output("experiments", ",".join(plan["experiments"]))
    print(json.dumps(plan, indent=2))
    return 0


def cmd_resolve(a):
    for item in load_json_list("models.json") + load_json_list("pool.json"):
        if item["id"] == a.id:
            print("REPO=%s\nFILE=%s" % (shlex.quote(item["repo"]), shlex.quote(item["file"])))
            return 0
    print("unknown model id: %s" % a.id, file=sys.stderr)
    return 1


# ---------------------------------------------------------------- run

def trim_raw(root, limit=TRIM_BYTES):
    """Cut very large raw text files so the commit stays small."""
    for dirpath, _, files in os.walk(root):
        for n in files:
            if n.startswith(NO_TRIM_PREFIX):
                continue
            p = os.path.join(dirpath, n)
            try:
                size = os.path.getsize(p)
                if size <= limit:
                    continue
                with open(p, "rb") as fh:
                    head = fh.read(limit // 2)
                    fh.seek(-(limit // 2), os.SEEK_END)
                    tail = fh.read()
                with open(p, "wb") as fh:
                    fh.write(head + ("\n...[trimmed %d bytes]...\n" % (size - limit)).encode()
                             + tail)
            except OSError:
                pass


def make_meta(lab, a, build):
    machine = C.machine_info()
    machine["runner_label"] = os.environ.get("LAB_RUNNER_LABEL", machine.get("runner_label", ""))
    return {
        "run_id": os.environ.get("GITHUB_RUN_ID", "local"),
        "run_attempt": os.environ.get("GITHUB_RUN_ATTEMPT", ""),
        "sha": os.environ.get("GITHUB_SHA", ""),
        "model_id": a.model_id,
        "hf_repo": a.hf_repo, "hf_file": a.hf_file,
        "gguf": lab.gguf_facts(),
        "machine": machine,
        "llama_build": build,
        "protocol": {"prompt_file": a.prompt_file, "system_file": a.system_file,
                     "temp": 0, "seed": 1, "n_predict": a.n_predict, "ctx": 2048,
                     "threads": lab.threads, "ngl": 0},
        "started_at": E.now(),
    }


def cmd_run(a):
    out = a.out
    os.makedirs(out, exist_ok=True)
    lab = E.Lab(a)
    exps = []
    for name in a.experiments.split(","):
        exps.extend(E.expand(name.strip()))
    exps = [x for x in exps if x]
    meta_error = None
    try:
        build = lab.build_info()
        meta = make_meta(lab, a, build)
    except Exception as e:  # noqa: BLE001
        meta_error = "%s: %s" % (type(e).__name__, e)
        meta = {"run_id": os.environ.get("GITHUB_RUN_ID", "local"), "model_id": a.model_id,
                "meta_error": meta_error}
    lab.meta = meta
    model_ok = bool(a.model_path) and os.path.isfile(a.model_path)
    summary = []
    for name in exps:
        fn = E.EXPERIMENTS.get(name)
        if fn is None:
            result = {"error": "unknown experiment %s" % name}
        elif name != "probe" and not model_ok:
            result = {"error": "model file not available: %s" % (a.fetch_error or a.model_path)}
        else:
            try:
                print("== experiment %s on %s" % (name, a.model_id), flush=True)
                result = fn(lab)
            except Exception as e:  # noqa: BLE001
                result = {"error": "harness error: %s: %s" % (type(e).__name__, e),
                          "traceback": traceback.format_exc()[-2000:]}
        doc = {"meta": lab.make_meta(name), "experiment": name, "result": result}
        C.write_json(os.path.join(out, name + ".json"), doc)
        try:
            summary.append(T.render_summary(doc))
        except Exception as e:  # noqa: BLE001
            summary.append("### %s: could not render summary (%s)\n" % (name, e))
    with open(os.path.join(out, "SUMMARY.md"), "w", encoding="utf-8") as fh:
        fh.write("\n".join(summary))
    trim_raw(out)
    print("\n".join(summary))
    return 0


# ---------------------------------------------------------------- collect

def flat_artifact_model(src):
    """Return the model id when --src holds one artifact's files directly."""
    names = os.listdir(src)
    if any(n.startswith("lab-") and os.path.isdir(os.path.join(src, n)) for n in names):
        return None
    for n in sorted(names):
        if not n.endswith(".json"):
            continue
        try:
            with open(os.path.join(src, n), encoding="utf-8") as fh:
                mid = json.load(fh).get("meta", {}).get("model_id")
        except (OSError, ValueError, AttributeError):
            continue
        if isinstance(mid, str) and re.fullmatch(r"[A-Za-z0-9._-]+", mid):
            return mid
    return None

def cmd_collect(a):
    """Copy every artifact dir under --src to --dest/<model id>/ and index it."""
    run_id = os.environ.get("GITHUB_RUN_ID", "local")
    os.makedirs(a.dest, exist_ok=True)
    models, summaries = [], []
    if os.path.isdir(a.src):
        flat = flat_artifact_model(a.src)
        if flat:
            # A single artifact can be unpacked straight into --src with no
            # lab-<id> directory of its own. Give it one.
            staged = os.path.join(a.src, "lab-" + flat)
            os.makedirs(staged)
            for name in os.listdir(a.src):
                if name != "lab-" + flat:
                    shutil.move(os.path.join(a.src, name), os.path.join(staged, name))
        for entry in sorted(os.listdir(a.src)):
            src = os.path.join(a.src, entry)
            if not os.path.isdir(src) or not entry.startswith("lab-"):
                continue
            mid = entry[len("lab-"):]
            dst = os.path.join(a.dest, mid)
            if os.path.exists(dst):
                shutil.rmtree(dst)
            shutil.copytree(src, dst)
            trim_raw(dst)
            models.append(mid)
            s = os.path.join(dst, "SUMMARY.md")
            if os.path.exists(s):
                summaries.append("## %s\n\n%s" % (mid, C.read_text(s)))
    files = sorted(os.path.relpath(os.path.join(d, f), a.dest)
                   for d, _, fs in os.walk(a.dest) for f in fs if f.endswith(".json"))
    C.write_json(os.path.join(a.dest, "index.json"), {
        "run_id": run_id, "sha": os.environ.get("GITHUB_SHA", ""),
        "experiment": a.experiment, "runner": a.runner, "models": models, "json_files": files})
    with open(os.path.join(a.dest, "SUMMARY.md"), "w", encoding="utf-8") as fh:
        fh.write("\n".join(summaries) if summaries else "no artifacts collected\n")
    print("collected", models)
    return 0


# ---------------------------------------------------------------- main

def build_parser():
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(dest="cmd", required=True)

    s = sub.add_parser("plan")
    s.add_argument("--experiment", required=True)
    s.add_argument("--models", default="qwen35-9b")
    s.add_argument("--hf-repo", default="")
    s.add_argument("--hf-file", default="")
    s.add_argument("--runner", default="x64")
    s.set_defaults(fn=cmd_plan)

    s = sub.add_parser("resolve")
    s.add_argument("id")
    s.set_defaults(fn=cmd_resolve)

    s = sub.add_parser("run")
    s.add_argument("--experiments", required=True, help="comma list; all-light is expanded")
    s.add_argument("--model-id", required=True)
    s.add_argument("--model-path", default="")
    s.add_argument("--hf-repo", default="")
    s.add_argument("--hf-file", default="")
    s.add_argument("--out", required=True)
    s.add_argument("--bin-dir", default="llama-bin")
    s.add_argument("--threads", type=int, default=0)
    s.add_argument("--n-predict", type=int, default=128)
    s.add_argument("--prompt-file", default="tasks/rung2/prompts/grid_walk.txt")
    s.add_argument("--system-file", default="prompts/system-rust.txt")
    s.add_argument("--task-prompts", nargs="*", default=None,
                   help="override the three prompts used by the server experiment")
    s.add_argument("--arm-timeout", type=int, default=1800, help="seconds per arm")
    s.add_argument("--fetch-error", default="")
    s.set_defaults(fn=cmd_run)

    s = sub.add_parser("collect")
    s.add_argument("--src", default="collected")
    s.add_argument("--dest", required=True)
    s.add_argument("--experiment", default="")
    s.add_argument("--runner", default="")
    s.set_defaults(fn=cmd_collect)
    return p


def main(argv=None):
    a = build_parser().parse_args(argv)
    return a.fn(a)


if __name__ == "__main__":
    sys.exit(main())
