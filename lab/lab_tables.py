"""Markdown tables and the matrix planner. Pure functions. Standard library only."""
import json
import re

RUNNERS = {
    # label the job runs on, llama.cpp asset suffix
    "x64": ("ubuntu-26.04", "x64"),
    "x64-24.04": ("ubuntu-24.04", "x64"),
    "arm64": ("ubuntu-24.04-arm", "arm64"),
}
EXPERIMENT_CHOICES = ["probe", "memory", "threads", "determinism", "batched", "server",
                      "bigmodel", "all-light"]


def fmt(v, digits=2, dash="-"):
    if v is None:
        return dash
    if isinstance(v, bool):
        return "yes" if v else "no"
    if isinstance(v, float):
        return ("%." + str(digits) + "f") % v
    return str(v)


def gib(kb):
    return None if kb is None else kb / 1048576.0


def md_table(headers, rows):
    out = ["| " + " | ".join(headers) + " |", "|" + "|".join("---" for _ in headers) + "|"]
    for r in rows:
        out.append("| " + " | ".join(str(c) for c in r) + " |")
    return "\n".join(out)


# ---------------------------------------------------------------- planner

def plan_matrix(experiment, models, hf_repo, hf_file, runner, models_json, pool_json):
    """Matrix for the workflow. Raises ValueError with a plain message."""
    if experiment not in EXPERIMENT_CHOICES:
        raise ValueError("unknown experiment: %s" % experiment)
    if runner not in RUNNERS:
        raise ValueError("unknown runner: %s" % runner)
    label, arch = RUNNERS[runner]
    known = {}
    for m in list(models_json) + list(pool_json):
        known.setdefault(m["id"], m)
    include = []
    hf_repo, hf_file = (hf_repo or "").strip(), (hf_file or "").strip()
    if experiment == "bigmodel" and hf_repo and hf_file:
        if not re.fullmatch(r"[\w.-]+/[\w.-]+", hf_repo):
            raise ValueError("hf_repo must look like owner/name")
        if not re.fullmatch(r"[\w./+-]+\.gguf", hf_file) or ".." in hf_file:
            raise ValueError("hf_file must be a .gguf file name")
        include.append({"id": "hf-" + re.sub(r"[^a-z0-9]+", "-", (hf_repo + "-" + hf_file).lower())[:60].strip("-"),
                        "repo": hf_repo, "file": hf_file})
    else:
        ids = [i.strip() for i in (models or "").split(",") if i.strip()]
        if not ids:
            raise ValueError("models is empty")
        for i in ids:
            if i not in known:
                raise ValueError("model id not in models.json or pool.json: %s" % i)
            if known[i].get("split"):
                raise ValueError("model %s is a split model, not for the lab" % i)
            include.append({"id": i, "repo": known[i]["repo"], "file": known[i]["file"]})
    seen = set()
    include = [m for m in include if not (m["id"] in seen or seen.add(m["id"]))]
    return {"matrix": {"include": include}, "label": label, "arch": arch,
            "experiments": ["probe", "threads", "determinism", "memory"]
            if experiment == "all-light" else [experiment]}


# ---------------------------------------------------------------- tables

def threads_table(res):
    rows = []
    def order(kv):
        digits = "".join(ch for ch in kv[0] if ch.isdigit())
        return int(digits) if digits else 0

    for t, a in sorted(res.get("arms", {}).items(), key=order):
        if "skipped" in a:
            rows.append([a.get("threads", t), "skipped", "", ""])
            continue
        status = "ok" if a.get("ok") else ("OOM" if a.get("oom") else "fail")
        rows.append([a.get("threads", t), fmt(a.get("pp_tps")), fmt(a.get("tg_tps")), status])
    return md_table(["threads", "prompt tok/s", "generation tok/s", "status"], rows)


def memory_table(res):
    rows = []
    for name, a in res.get("arms", {}).items():
        if "skipped" in a:
            rows.append([name, "skipped", "", "", "", "", "", "", ""])
            continue
        if "same_as" in a:
            a = a.get("result") or {}
            name = name + " (= default)"
        pk = a.get("peak_kb", {}) or {}
        tv = (a.get("time_v") or {}).get("max_rss_kb")
        status = "ok" if a.get("ok") else ("OOM" if a.get("oom") else (a.get("error") or "fail")[:40])
        rows.append([name, status,
                     fmt(gib(pk.get("VmHWM"))), fmt(gib(pk.get("RssAnon"))),
                     fmt(gib(pk.get("RssFile"))), fmt(gib(pk.get("RssShmem"))),
                     fmt(gib(tv)), fmt((a.get("n_ctx") or {}).get("effective")),
                     "%s / %s" % (fmt(a.get("prompt_tps"), 1), fmt(a.get("gen_tps"), 2))])
    return md_table(["arm", "status", "VmHWM GiB", "RssAnon GiB", "RssFile GiB",
                     "RssShmem GiB", "time -v GiB", "n_ctx", "pp / tg tok/s"], rows)


def determinism_text(res):
    cmp_ = res.get("comparison", {})
    rows = []
    for k, v in cmp_.get("pairs", {}).items():
        rows.append([k, fmt(v["identical"]), fmt(v["first_diff_offset"])])
    sha = cmp_.get("sha256", {})
    lines = [md_table(["pair", "identical", "first differing char"], rows), ""]
    for k, v in sha.items():
        lines.append("- %s sha256 `%s`" % (k, v[:16]))
    return "\n".join(lines)


def batched_table(res):
    rows = []
    for pl, a in sorted(res.get("levels", {}).items(), key=lambda kv: int(kv[0])):
        if "skipped" in a:
            rows.append([pl, "skipped", "", "", ""])
            continue
        total = a.get("total_tps", a.get("total_gen_tps"))
        gen = a.get("gen_tps", a.get("total_gen_tps"))
        pk = (a.get("peak_kb") or {}).get("VmHWM")
        status = "ok" if a.get("ok") else ("OOM" if a.get("oom") else "fail")
        rows.append([pl, fmt(total), fmt(gen), fmt(gib(pk)), status])
    return md_table(["parallel", "total tok/s", "generation tok/s", "VmHWM GiB", "status"], rows)


def server_table(res):
    cold = res.get("cold_cli", {})
    srv = res.get("server", {})
    lines = [md_table(
        ["mode", "total wall s", "peak VmHWM GiB", "notes"],
        [["cold llama-cli x%d" % len(cold.get("requests", [])), fmt(cold.get("total_wall_s")),
          fmt(gib((cold.get("peak_kb") or {}).get("VmHWM"))), "model loaded every time"],
         ["one llama-server", fmt(srv.get("total_wall_s")),
          fmt(gib((srv.get("peak_kb") or {}).get("VmHWM"))),
          "load %s s, wall incl. load %s s" % (fmt(srv.get("load_s"), 1),
                                              fmt(srv.get("total_wall_incl_load_s"), 1))]]), ""]
    rows = []
    cold_reqs = cold.get("requests", [])
    for i, r in enumerate(srv.get("requests", [])):
        c = cold_reqs[i] if i < len(cold_reqs) else {}
        rows.append([i + 1, r.get("prompt"), fmt(c.get("prompt_tokens_evaluated")),
                     fmt(r.get("prompt_tokens_evaluated")), fmt(r.get("cache_n")),
                     fmt(r.get("gen_tps")), fmt(r.get("stop_type")), fmt(r.get("wall_s"), 1)])
    lines.append(md_table(["#", "prompt", "cold prompt tokens", "server prompt tokens",
                           "server cache_n", "server gen tok/s", "stop_type", "server wall s"], rows))
    return "\n".join(lines)


def probe_text(res):
    lines = ["- lscpu: %s" % json.dumps(res.get("lscpu", {})),
             "- rustc: %s" % res.get("rustc", ""), "- docker: %s" % res.get("docker", ""),
             "- image: %s" % json.dumps(res.get("image", {})),
             "- llama binaries: %s" % ", ".join(res.get("llama_tarball", {}).get("binaries", []))]
    for b, h in res.get("helps", {}).items():
        have = [f for f, ok in h.get("flags_of_interest", {}).items() if ok]
        lack = [f for f, ok in h.get("flags_of_interest", {}).items() if not ok]
        lines.append("- %s: present=%s; flags found: %s; not found: %s" % (
            b, h.get("present"), " ".join(have) or "-", " ".join(lack) or "-"))
    return "\n".join(lines)


def render_summary(doc):
    """Markdown for one result document {meta, experiment, result}."""
    meta, exp, res = doc.get("meta", {}), doc.get("experiment"), doc.get("result", {})
    head = "### %s on %s (%s, %s cpus, %s GiB)" % (
        exp, meta.get("model_id"), meta.get("machine", {}).get("arch"),
        meta.get("machine", {}).get("nproc"),
        fmt(gib(meta.get("machine", {}).get("mem_total_kib")), 1))
    body = ""
    if res.get("error"):
        body = "error: %s" % res["error"]
    elif exp == "threads":
        body = threads_table(res)
    elif exp == "memory":
        body = memory_table(res)
    elif exp == "determinism":
        body = determinism_text(res)
    elif exp == "batched":
        body = "method: %s\n\n%s" % (res.get("method"), batched_table(res))
    elif exp == "server":
        body = server_table(res)
    elif exp == "probe":
        body = probe_text(res)
    elif exp == "bigmodel":
        body = "loaded: %s, any OOM: %s\n\n%s\n\nbench: pp %s tok/s, tg %s tok/s (%s)" % (
            fmt(res.get("loaded")), fmt(res.get("any_oom")),
            memory_table(res.get("memory", {})),
            fmt(res.get("bench", {}).get("pp_tps")), fmt(res.get("bench", {}).get("tg_tps")),
            "ok" if res.get("bench", {}).get("ok") else (res.get("bench", {}).get("error") or "fail"))
    return head + "\n\n" + body + "\n"
