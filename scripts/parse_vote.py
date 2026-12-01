#!/usr/bin/env python3
"""Read BEST X, or a lone letter, out of a vote completion."""
import re
import sys


def isolate(text: str) -> str:
    body = text.replace("\r\n", "\n")
    if "\n> " in "\n" + body:
        body = ("\n" + body).split("\n> ")[-1]
    return re.split(r"(?m)^\[ Prompt:", body)[0]


def parse_vote(text: str):
    body = isolate(text)
    match = re.search(r"(?im)\bBEST[:\s]+([A-H])\b", body)
    if match:
        return match.group(1).upper()
    for line in body.splitlines():
        line = line.strip().strip("`").strip().rstrip(".").upper()
        if re.fullmatch(r"[A-H]", line):
            return line
    return None


if __name__ == "__main__":
    letter = parse_vote(sys.stdin.read())
    if letter:
        print(letter)
    else:
        sys.exit(1)
