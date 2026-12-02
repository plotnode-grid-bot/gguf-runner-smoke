#!/usr/bin/env python3
"""Build the formaliser prompt for one scenario. Protocol id: v3-quorra-1.

The model sees ONE requirement's text, its allowed label set, and ONE scenario.
It must answer as strict JSON in the answers-*.json shape:
    {"label": "<one of the allowed labels>", "unsure": <bool>, "assumption": "<text>"}
The model never sees other scenarios, other requirements, the Claude answers, or
which ids are disputed. It never judges anything. Scoring is done later, by code.
"""
import json

PROTOCOL = "v3-quorra-1"

SYSTEM = (
    "You are a careful requirements formaliser. You are given one requirement, the "
    "exact set of labels you may use, and one situation. Decide which single label "
    "the requirement assigns to the situation, using only the requirement text. "
    "If the requirement text does not settle it, set unsure to true and say in "
    "assumption what reading you had to pick. Reply with one JSON object and nothing "
    "else: {\"label\": \"...\", \"unsure\": true or false, \"assumption\": \"...\"}. "
    "The label must be exactly one of the allowed labels. No prose, no code fence."
)


def user_message(req_text, labels, scenario_text):
    lines = [
        "Requirement:",
        req_text,
        "",
        "Allowed labels (choose exactly one):",
    ]
    lines += [f"  - {lab}" for lab in labels]
    lines += [
        "",
        "Situation:",
        scenario_text,
        "",
        'Answer with one JSON object: {"label": "...", "unsure": true/false, "assumption": "..."}',
    ]
    return "\n".join(lines)


def build_messages(task, protocol=PROTOCOL, system_line=None):
    """task is a dict {id, req, req_text, labels, text}. Returns chat messages."""
    return [
        {"role": "system", "content": SYSTEM},
        {"role": "user", "content": user_message(task["req_text"], task["labels"], task["text"])},
    ]


def parse_reply(raw, allowed):
    """Return (answer_dict, error). A strict parse: one JSON object, label in the set.
    Invalid JSON or an out-of-set label is a failure, never a retry."""
    s = raw.strip()
    if s.startswith("```"):
        s = s.split("```", 2)[1] if s.count("```") >= 2 else s
        if s.startswith("json"):
            s = s[4:]
    # take the first balanced {...}
    start = s.find("{")
    if start < 0:
        return None, "no object"
    depth, end = 0, -1
    for i in range(start, len(s)):
        if s[i] == "{":
            depth += 1
        elif s[i] == "}":
            depth -= 1
            if depth == 0:
                end = i + 1
                break
    if end < 0:
        return None, "unbalanced object"
    try:
        obj = json.loads(s[start:end])
    except ValueError as exc:
        return None, f"bad json: {exc}"
    if not isinstance(obj, dict) or "label" not in obj:
        return None, "no label field"
    if obj["label"] not in allowed:
        return None, f"label {obj['label']!r} not allowed"
    return ({"label": obj["label"],
             "unsure": bool(obj.get("unsure", False)),
             "assumption": str(obj.get("assumption", ""))[:500]}, None)
