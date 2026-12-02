#!/usr/bin/env python3
"""Trade RPC endpoints on the split-live branch. The token is not written here."""
import json
import re
import sys
import time
from pathlib import Path


def parse_tcp(text):
    """Public Pinggy endpoint. Ignore every other line in the ssh banner."""
    found = re.findall(r"tcp://([A-Za-z0-9.-]+):(\d+)", text)
    if not found:
        return None
    host, port = found[-1]
    return host, int(port)


def parse_bore(text):
    """Only a real listening line. Port 7835 is bore's control port, not a tunnel."""
    for line in text.splitlines():
        if "listening at " not in line:
            continue
        host, _, port = line.strip().split()[-1].rpartition(":")
        if host.endswith("bore.pub") and port.isdigit() and int(port) != 7835:
            return host, int(port)
    return None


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
    if cmd == "parse-bore":
        deadline = time.time() + 20
        path = Path(sys.argv[2])
        while time.time() < deadline:
            text = path.read_text(errors="replace") if path.exists() else ""
            got = parse_bore(text)
            if got:
                print(f"{got[0]}:{got[1]}")
                return
            time.sleep(0.5)
        raise SystemExit("bore did not publish a listening address")
    if cmd == "parse-tcp":
        deadline = time.time() + 40
        path = Path(sys.argv[2])
        while time.time() < deadline:
            text = path.read_text(errors="replace") if path.exists() else ""
            got = parse_tcp(text)
            if got:
                print(f"{got[0]}:{got[1]}")
                return
            time.sleep(0.5)
        raise SystemExit(
            "tunnel did not publish a tcp address\n"
            + (path.read_text(errors="replace") if path.exists() else "")
        )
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
    raise SystemExit("usage: split_rendezvous.py parse-bore LOG | parse-tcp LOG | write-slot ROOT SLOT HOST PORT | endpoints ROOT COUNT")


if __name__ == "__main__":
    main()
