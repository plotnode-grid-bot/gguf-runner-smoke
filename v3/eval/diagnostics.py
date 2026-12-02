"""Compiler diagnostics, made safe for a later repair prompt.

Input is cargo's JSON output from a build sandbox. It is produced by the
toolchain, but the text in it quotes candidate source, so treat it as
untrusted text.

The repair text must never carry anything from the reference, the driver, the
runner or the judge. A message is dropped when any of its spans (or its children's
spans) points at a workspace file outside the candidate crate. Paths are made
relative, errors come before warnings, and the text has a hard length cap.
"""
import json
import re

DIAG_CAP = 4000
CANDIDATE_PREFIX = "candidate/"
WORKSPACE_DIRS = ("reference/", "checker/", "runner/", "judge/", "candidate/")


def parse_messages(stdout: str):
    """Return compiler messages from `cargo --message-format=json` output."""
    out = []
    for line in stdout.splitlines():
        line = line.strip()
        if not line.startswith("{"):
            continue
        try:
            obj = json.loads(line)
        except ValueError:
            continue
        if obj.get("reason") == "compiler-message" and isinstance(obj.get("message"), dict):
            out.append(obj["message"])
    return out


def _span_files(message):
    files = [s.get("file_name", "") for s in message.get("spans") or []]
    for child in message.get("children") or []:
        files += _span_files(child)
    return files


def _norm(path: str) -> str:
    return re.sub(r"^(/work/|\./)", "", path)


def from_candidate_only(message) -> bool:
    """True when no span points into the reference, driver, runner or judge."""
    for name in _span_files(message):
        name = _norm(name)
        if name.startswith(WORKSPACE_DIRS) and not name.startswith(CANDIDATE_PREFIX):
            return False
        if any(word in name for word in ("reference", "driver.rs", "checker", "runner", "judge", "task_meta")):
            return False
    return True


def error_codes(messages):
    codes = set()
    for m in messages:
        code = (m.get("code") or {}).get("code") if isinstance(m.get("code"), dict) else None
        if code and re.fullmatch(r"E\d{4}", code):
            codes.add(code)
    return sorted(codes)


def _clean(text: str, workspace: str) -> str:
    if workspace:
        text = text.replace(workspace.rstrip("/") + "/", "")
    text = text.replace("/work/", "")
    text = text.replace("candidate/src/lib.rs", "src/lib.rs")
    text = re.sub(r"/rustc/[0-9a-f]+/", "<toolchain>/", text)
    text = re.sub(r"(/usr/local|/root|/home/[^/\s]+)/[^\s:]*", "<toolchain>", text)
    return text


def repair_text(messages, workspace: str = "") -> str:
    """Errors before warnings, candidate spans only, paths cleaned, capped."""
    keep = [m for m in messages if from_candidate_only(m)
            and not (m.get("message", "").startswith("aborting due to") or re.match(r"\d+ warnings? emitted", m.get("message", "")))
            and m.get("level") in ("error", "warning")]
    keep.sort(key=lambda m: 0 if m.get("level") == "error" else 1)
    parts = [_clean(m.get("rendered") or m.get("message", ""), workspace).rstrip() for m in keep]
    text = "\n\n".join(p for p in parts if p)
    if len(text) > DIAG_CAP:
        text = text[:DIAG_CAP].rstrip() + "\n[... diagnostics cut ...]"
    return text


def summarize(stdout: str, workspace: str = "") -> dict:
    messages = parse_messages(stdout)
    errors = [m for m in messages if m.get("level") == "error"]
    return {
        "errors": len([m for m in errors if not m.get("message", "").startswith("aborting due to")]),
        "warnings": len([m for m in messages if m.get("level") == "warning"]),
        "codes": error_codes(errors),
        "text": repair_text(messages, workspace),
    }
