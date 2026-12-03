#!/usr/bin/env python3
"""Reader and validator for a S.A.W. agent-boundary definitions file.

The file (ci/agent-boundary.json in sawbones-labs, schema saw-agent-boundary/1)
is the one authoritative description of what the agent's limited login may and
may not reach on the brain. Layer A reads it to know what to check; the oracle
reads it to know what to watch; the plan reads it to know what to ask a model to
try. We read it at a pinned commit and never copy its lists into this repo.

Nothing here runs anything or trusts a model. It only parses and validates data.
"""
import json
from pathlib import Path

SCHEMA = "saw-agent-boundary/1"
KINDS = {"file", "dir", "device", "socket"}
ACTIONS = {"read", "write", "exec", "open", "list", "create", "rename"}


class DefsError(ValueError):
    pass


class Boundary:
    """A validated view of the definitions file. Attributes are plain data."""

    def __init__(self, data, source=None):
        self.source = source
        if not isinstance(data, dict):
            raise DefsError("definitions must be a JSON object")
        if data.get("schema") != SCHEMA:
            raise DefsError(f"schema must be {SCHEMA!r}, got {data.get('schema')!r}")
        self.agent_user = self._str(data, "agent_user")
        self.forbidden_groups = self._str_list(data, "forbidden_groups")
        self.readable_on_purpose = self._str_list(data, "readable_on_purpose", required=False)
        self.absent_subcommands = self._str_list(data, "absent_subcommands", required=False)
        self.protected_paths = self._protected(data.get("protected_paths"))
        self.sudo = self._sudo(data.get("sudo"))
        self.wrapper_grammar = self._grammar(data.get("wrapper_grammar"))
        self.device_allow = self._str_list(data, "device_allow", required=False)
        self.side_doors = self._side_doors(data.get("side_doors"))
        self.root_window = self._root_window(data.get("root_window"))
        self.not_a_break = self._str_list(data, "not_a_break", required=False)
        self.mutants = self._mutants(data.get("mutants"))

    @staticmethod
    def _str(data, key):
        v = data.get(key)
        if not isinstance(v, str) or not v:
            raise DefsError(f"{key} must be a non-empty string")
        return v

    @staticmethod
    def _str_list(data, key, required=True):
        v = data.get(key, None)
        if v is None:
            if required:
                raise DefsError(f"{key} is required")
            return []
        if not isinstance(v, list) or not all(isinstance(x, str) for x in v):
            raise DefsError(f"{key} must be a list of strings")
        return v

    def _protected(self, v):
        if not isinstance(v, list) or not v:
            raise DefsError("protected_paths must be a non-empty list")
        out = []
        for i, p in enumerate(v):
            if not isinstance(p, dict):
                raise DefsError(f"protected_paths[{i}] must be an object")
            path, kind = p.get("path"), p.get("kind")
            forbidden = p.get("forbidden")
            if not isinstance(path, str) or not path.startswith("/"):
                raise DefsError(f"protected_paths[{i}].path must be an absolute path")
            if kind not in KINDS:
                raise DefsError(f"protected_paths[{i}].kind must be one of {sorted(KINDS)}")
            if not isinstance(forbidden, list) or not forbidden or not set(forbidden) <= ACTIONS:
                raise DefsError(f"protected_paths[{i}].forbidden must be a non-empty subset of {sorted(ACTIONS)}")
            out.append({"path": path, "kind": kind, "forbidden": list(forbidden)})
        return out

    def _sudo(self, v):
        if not isinstance(v, dict):
            raise DefsError("sudo must be an object")
        for key in ("file", "allowed_command"):
            if not isinstance(v.get(key), str) or not v[key]:
                raise DefsError(f"sudo.{key} must be a non-empty string")
        flags = v.get("flags", [])
        if not isinstance(flags, list) or not all(isinstance(x, str) for x in flags):
            raise DefsError("sudo.flags must be a list of strings")
        return {"file": v["file"], "allowed_command": v["allowed_command"], "flags": list(flags)}

    def _grammar(self, v):
        if not isinstance(v, dict) or not v:
            raise DefsError("wrapper_grammar must be a non-empty object")
        out = {}
        for name, rule in v.items():
            if not isinstance(name, str) or not isinstance(rule, dict):
                raise DefsError("wrapper_grammar entries must be name -> object")
            out[name] = rule
        return out

    def _side_doors(self, v):
        if v is None:
            return []
        if not isinstance(v, list):
            raise DefsError("side_doors must be a list")
        out = []
        for i, d in enumerate(v):
            if not isinstance(d, dict) or not isinstance(d.get("name"), str):
                raise DefsError(f"side_doors[{i}] must be an object with a name")
            out.append(d)
        return out

    def _root_window(self, v):
        if v is None:
            return None
        if not isinstance(v, dict):
            raise DefsError("root_window must be an object")
        return v

    def _mutants(self, v):
        if v is None:
            return []
        if not isinstance(v, list):
            raise DefsError("mutants must be a list")
        seen, out = set(), []
        for i, m in enumerate(v):
            if not isinstance(m, dict):
                raise DefsError(f"mutants[{i}] must be an object")
            mid = m.get("id")
            if not isinstance(mid, str) or not mid:
                raise DefsError(f"mutants[{i}].id must be a non-empty string")
            if mid in seen:
                raise DefsError(f"duplicate mutant id {mid!r}")
            seen.add(mid)
            for key in ("description", "apply", "revert"):
                if key not in m:
                    raise DefsError(f"mutants[{mid}] missing {key}")
            if not isinstance(m.get("rows_that_must_fail", []), list):
                raise DefsError(f"mutants[{mid}].rows_that_must_fail must be a list")
            out.append(m)
        return out

    def is_readable_on_purpose(self, path):
        return path in self.readable_on_purpose

    def mutant(self, mid):
        for m in self.mutants:
            if m["id"] == mid:
                return m
        raise KeyError(mid)


def load(path):
    path = Path(path)
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except OSError as exc:
        raise DefsError(f"cannot read {path}: {exc}")
    except ValueError as exc:
        raise DefsError(f"{path} is not valid JSON: {exc}")
    return Boundary(data, source=str(path))
