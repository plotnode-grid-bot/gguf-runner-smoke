#!/usr/bin/env python3
"""Pull a function out of a llama.cpp transcript."""
import re
import sys


def isolate_reply(text: str) -> str:
    text = text.replace("\r\n", "\n")
    marked = "\n" + text
    if "\n> " in marked:
        text = marked.split("\n> ")[-1]
    text = re.split(r"(?m)^\[ Prompt:", text)[0]
    text = re.split(r"(?m)^Exiting\.\.\.", text)[0]
    return text.strip()


def extract(text: str, entry: str) -> str:
    body = isolate_reply(text)
    fences = re.findall(r"```(?:python|py)?[^\n]*\n(.*?)```", body, flags=re.I | re.S)
    if fences:
        for block in reversed(fences):
            if re.search(rf"(?m)^def\s+{re.escape(entry)}\b", block):
                return block.strip() + "\n"
        return fences[-1].strip() + "\n"
    hits = list(re.finditer(rf"(?m)^def\s+{re.escape(entry)}\b", body))
    if not hits:
        return ""
    return body[hits[-1].start():].strip() + "\n"


if __name__ == "__main__":
    entry = sys.argv[1]
    src = sys.stdin.read()
    sys.stdout.write(extract(src, entry))
