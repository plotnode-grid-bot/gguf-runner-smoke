"""A small Rust lexer.

It splits source into identifiers, punctuation, literals and lifetimes, and
drops comments. It does not parse. It is good enough to tell code from text
inside comments, strings, raw strings and char literals, which is what the
scanner and the extractor need.

Input is untrusted text. The lexer never fails: anything it cannot classify
becomes a one-character punctuation token. An unterminated string or comment
runs to the end of the input.
"""
from dataclasses import dataclass


@dataclass(frozen=True)
class Token:
    kind: str   # ident, punct, str, char, num, lifetime
    text: str   # identifier text without any r# prefix; punct text; literal text
    line: int   # 1-based line of the first character
    start: int  # offset in the source
    end: int


def _is_ident_start(c: str) -> bool:
    return c == "_" or c.isalpha()


def _is_ident_char(c: str) -> bool:
    return c == "_" or c.isalnum()


class _Lexer:
    def __init__(self, src: str):
        self.s = src
        self.n = len(src)
        self.i = 0
        self.line = 1
        self.out = []

    def _advance_to(self, j: int):
        self.line += self.s.count("\n", self.i, j)
        self.i = j

    def _emit(self, kind, text, start):
        line = self.line - self.s.count("\n", start, self.i)
        self.out.append(Token(kind, text, line, start, self.i))

    def _block_comment(self):
        depth = 0
        j = self.i
        while j < self.n:
            if self.s.startswith("/*", j):
                depth += 1
                j += 2
            elif self.s.startswith("*/", j):
                depth -= 1
                j += 2
                if depth == 0:
                    break
            else:
                j += 1
        self._advance_to(min(j, self.n))

    def _quoted(self, j: int) -> int:
        """j points after the opening quote. Return offset after the closing quote."""
        while j < self.n:
            c = self.s[j]
            if c == "\\":
                j += 2
                continue
            if c == '"':
                return j + 1
            j += 1
        return self.n

    def _raw(self, j: int):
        """j points at the r of a raw string. Return end offset or None if not raw."""
        k = j + 1
        hashes = 0
        while k < self.n and self.s[k] == "#":
            hashes += 1
            k += 1
        if k >= self.n or self.s[k] != '"':
            return None
        close = '"' + "#" * hashes
        end = self.s.find(close, k + 1)
        return self.n if end < 0 else end + len(close)

    def _char_or_lifetime(self, start: int):
        s, j = self.s, start + 1
        if j < self.n and s[j] == "\\":
            k = j + 2
            while k < self.n and s[k] != "'" and s[k] != "\n":
                k += 1
            self._advance_to(min(k + 1, self.n))
            self._emit("char", s[start:self.i], start)
            return
        if j + 1 < self.n and s[j + 1] == "'" and s[j] != "\n":
            self._advance_to(j + 2)
            self._emit("char", s[start:self.i], start)
            return
        k = j
        while k < self.n and _is_ident_char(s[k]):
            k += 1
        self._advance_to(max(k, j))
        self._emit("lifetime", s[start:self.i], start)

    def run(self):
        s = self.s
        while self.i < self.n:
            c = s[self.i]
            start = self.i
            if c.isspace():
                self._advance_to(self.i + 1)
            elif s.startswith("//", self.i):
                end = s.find("\n", self.i)
                self._advance_to(self.n if end < 0 else end)
            elif s.startswith("/*", self.i):
                self._block_comment()
            elif c in "rbc" and self._literal_prefix(start):
                pass
            elif c == '"':
                self._advance_to(self._quoted(self.i + 1))
                self._emit("str", s[start:self.i], start)
            elif c == "'":
                self._char_or_lifetime(start)
            elif c.isdigit():
                j = self.i + 1
                while j < self.n and (_is_ident_char(s[j]) or (s[j] == "." and j + 1 < self.n and s[j + 1].isdigit())):
                    j += 1
                self._advance_to(j)
                self._emit("num", s[start:self.i], start)
            elif _is_ident_start(c):
                j = self.i + 1
                while j < self.n and _is_ident_char(s[j]):
                    j += 1
                self._advance_to(j)
                self._emit("ident", s[start:self.i], start)
            elif s.startswith("::", self.i):
                self._advance_to(self.i + 2)
                self._emit("punct", "::", start)
            else:
                self._advance_to(self.i + 1)
                self._emit("punct", c, start)
        return self.out

    def _literal_prefix(self, start: int) -> bool:
        """Handle r"..", r#".."#, b"..", br"..", b'x', c"..", cr"..", r#ident."""
        s = self.s
        j = start
        if s[j] in "bc" and j + 1 < self.n and s[j + 1] == "r":
            j += 1
        if s[j] == "r":
            end = self._raw(j)
            if end is not None:
                self._advance_to(end)
                self._emit("str", s[start:self.i], start)
                return True
            if j == start and s.startswith("r#", j) and j + 2 < self.n and _is_ident_start(s[j + 2]):
                k = j + 2
                while k < self.n and _is_ident_char(s[k]):
                    k += 1
                self._advance_to(k)
                self.out.append(Token("ident", s[start + 2:k], self.line - s.count("\n", start, k), start, k))
                return True
            return False
        if s[start] in "bc" and start + 1 < self.n:
            nxt = s[start + 1]
            if nxt == '"':
                self._advance_to(self._quoted(start + 2))
                self._emit("str", s[start:self.i], start)
                return True
            if nxt == "'" and s[start] == "b":
                self.i = start + 1
                self._char_or_lifetime(start + 1)
                return True
        return False


def tokenize(src: str):
    """Return the list of tokens in src, comments removed."""
    return _Lexer(src).run()


def defines_fn(tokens, name: str) -> bool:
    """True if the tokens contain `fn <name>`."""
    for a, b in zip(tokens, tokens[1:]):
        if a.kind == "ident" and a.text == "fn" and b.kind == "ident" and b.text == name:
            return True
    return False


ITEM_KEYWORDS = {"fn", "struct", "enum", "trait", "type", "const", "static", "mod", "union", "macro_rules"}


def defined_names(tokens) -> set:
    """Names introduced by item keywords. Rough, used only to join blocks."""
    names = set()
    for i, tok in enumerate(tokens[:-1]):
        if tok.kind != "ident" or tok.text not in ITEM_KEYWORDS:
            continue
        nxt = tokens[i + 1]
        if tok.text == "macro_rules" and nxt.text == "!" and i + 2 < len(tokens):
            nxt = tokens[i + 2]
        if nxt.kind == "ident":
            names.add(nxt.text)
    return names
