"""Lexer for RS-274 blocks: comments, words, line numbers.

A block is one line. Words are a letter followed by a signed number, e.g.
``G01 X-12.5 F600``. Parenthesised and semicolon comments are stripped.
"""
from __future__ import annotations

import re
from dataclasses import dataclass

from .errors import Diagnostic

_WORD = re.compile(r"([A-Za-z])\s*([+-]?(?:\d+\.?\d*|\.\d+))")


@dataclass(frozen=True)
class Word:
    letter: str
    value: float


@dataclass(frozen=True)
class Block:
    line_no: int
    raw: str
    words: tuple[Word, ...]

    def codes(self, letter: str) -> list[float]:
        return [w.value for w in self.words if w.letter == letter]

    def value(self, letter: str) -> float | None:
        vals = self.codes(letter)
        return vals[-1] if vals else None

    def has(self, letter: str) -> bool:
        return any(w.letter == letter for w in self.words)


def strip_comments(line: str) -> str:
    """Remove ``( ... )`` and ``; ...`` comments."""
    out, depth = [], 0
    for ch in line:
        if depth:
            if ch == ")":
                depth -= 1
        elif ch == "(":
            depth = 1
        elif ch == ";":
            break
        else:
            out.append(ch)
    return "".join(out)


def parse_program(text: str) -> tuple[list[Block], list[Diagnostic]]:
    """Parse program text into blocks, collecting syntax diagnostics."""
    blocks: list[Block] = []
    diagnostics: list[Diagnostic] = []
    for line_no, raw in enumerate(text.splitlines(), start=1):
        cleaned = strip_comments(raw).strip()
        if not cleaned or cleaned == "%":
            continue
        words: list[Word] = []
        pos = 0
        ok = True
        for m in _WORD.finditer(cleaned):
            between = cleaned[pos:m.start()].strip()
            if between:
                diagnostics.append(Diagnostic(line_no, "error", "syntax",
                                              f"unparseable text {between!r}"))
                ok = False
            words.append(Word(m.group(1).upper(), float(m.group(2))))
            pos = m.end()
        tail = cleaned[pos:].strip()
        if tail:
            diagnostics.append(Diagnostic(line_no, "error", "syntax",
                                          f"unparseable text {tail!r}"))
            ok = False
        if words and ok:
            blocks.append(Block(line_no, raw.strip(), tuple(words)))
        elif words:
            blocks.append(Block(line_no, raw.strip(), tuple(words)))
    return blocks, diagnostics
