"""Candidate record: what a generation job uploads.

A candidate record is untrusted. It is written by a job that ran a model, and
anything in it may be wrong or hostile. The validator below only checks shape
and types. It keeps the known fields and drops every other field, so a field
such as "passed" or "status" in a candidate record never reaches the grader.

Identity fields (model, task, sample_id) are used to build file paths, so they
must match a strict pattern.
"""
import re

MAX_COMPLETION_BYTES = 200_000
ID_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,127}$")
HEX64_RE = re.compile(r"^[0-9a-f]{64}$")
STOP_REASONS = ("stop", "length", "error", "unknown")


class CandidateError(ValueError):
    """The record does not have the candidate shape."""


def is_id(value) -> bool:
    return isinstance(value, str) and bool(ID_RE.match(value)) and ".." not in value


def _is_int(value) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def _is_num(value) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def _opt(check):
    return lambda v: v is None or check(v)


def _short_str(limit):
    return lambda v: isinstance(v, str) and len(v) <= limit


def _tokens(value) -> bool:
    if not isinstance(value, dict):
        return False
    for key in ("prompt", "generated"):
        if key in value and not (value[key] is None or _is_int(value[key])):
            return False
    return True


def _timings(value) -> bool:
    if not isinstance(value, dict) or len(value) > 32:
        return False
    return all(isinstance(k, str) and len(k) <= 64 and (v is None or _is_num(v)) for k, v in value.items())


def _completion(value) -> bool:
    return isinstance(value, str) and len(value.encode("utf-8", "surrogatepass")) <= MAX_COMPLETION_BYTES


REQUIRED = {
    "model": is_id,
    "task": is_id,
    "sample_id": is_id,
    "protocol": lambda v: isinstance(v, str) and 0 < len(v) <= 64,
    "raw_completion": _completion,
    "stop_reason": lambda v: v in STOP_REASONS,
}

OPTIONAL = {
    "temperature": _opt(_is_num),
    "seed": _opt(_is_int),
    "prompt_sha256": _opt(lambda v: isinstance(v, str) and bool(HEX64_RE.match(v))),
    "tokens": _opt(_tokens),
    "timings": _opt(_timings),
    "llama_build": _opt(_short_str(128)),
    "gguf_sha256": _opt(lambda v: isinstance(v, str) and bool(HEX64_RE.match(v))),
    "cpu": _opt(_short_str(256)),
    "run_id": _opt(_short_str(64)),
    # Set by body-only protocols: the reply wrapped in the entry signature by
    # the generator. Same cap as raw_completion. Used only when protocol is
    # BODY_ONLY_PROTOCOL; raw_completion stays the identity of the sample.
    "wrapped_completion": _opt(_completion),
}

BODY_ONLY_PROTOCOL = "v3-body-only-1"

FIELDS = tuple(REQUIRED) + tuple(OPTIONAL)


def validate_candidate(obj) -> dict:
    """Return a clean copy with only known fields, or raise CandidateError."""
    if not isinstance(obj, dict):
        raise CandidateError("record is not a JSON object")
    clean = {}
    for name, check in REQUIRED.items():
        if name not in obj:
            raise CandidateError(f"missing field {name}")
        if not check(obj[name]):
            raise CandidateError(f"bad value for {name}")
        clean[name] = obj[name]
    for name, check in OPTIONAL.items():
        value = obj.get(name)
        if not check(value):
            raise CandidateError(f"bad value for {name}")
        clean[name] = value
    if isinstance(clean.get("tokens"), dict):
        clean["tokens"] = {k: clean["tokens"].get(k) for k in ("prompt", "generated")}
    return clean
