#!/usr/bin/env python3
"""Trade RPC endpoints on the split-live branch.

An endpoint is a worker's tailnet IPv4 and the RPC port. No auth key and no
token is written here.
"""
import json
import sys
from pathlib import Path


def publish(root: Path, slot: str, host: str, port: str):
    path = root / ".split" / f"slot-{slot}.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps({"slot": int(slot), "host": host, "port": int(port)}) + "\n")


def slots(root: Path):
    base = root / ".split"
    found = []
    if not base.is_dir():
        return found
    for path in sorted(base.glob("slot-*.json")):
        found.append(json.loads(path.read_text()))
    return found


def main():
    cmd = sys.argv[1]
    if cmd == "endpoints":
        root = Path(sys.argv[2])
        count = int(sys.argv[3])
        got = slots(root)
        if len(got) < count:
            raise SystemExit(f"have {len(got)} of {count} slots")
        ordered = sorted(got, key=lambda item: item["slot"])[:count]
        print(",".join(f"{item['host']}:{item['port']}" for item in ordered))
        return
    if cmd == "write-slot":
        publish(Path(sys.argv[2]), sys.argv[3], sys.argv[4], sys.argv[5])
        return
    raise SystemExit("usage: split_rendezvous.py write-slot ROOT SLOT HOST PORT | endpoints ROOT COUNT")


if __name__ == "__main__":
    main()
