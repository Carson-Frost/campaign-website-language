"""Finds the uses of a term: its words, less the set phrases where the same word means something else.

terms.toml holds every term's words, its skip phrases, and how to read them. This module turns one entry
into a finder, and nothing else decides what counts.
"""
import re

from common import STATES

NEAR = 60  # characters either side of a word in which a phrase holding it must fit; longer than any phrase


def regex(phrase):
    """The regular expression of one phrase, in the notation terms.toml explains."""
    out = []
    for part in re.split(r"(\{state\}|[ *-]|[a-z]+)", phrase):
        if part == "{state}":
            out.append("(?:%s)" % "|".join(sorted(STATES, key=len, reverse=True)))
        elif part == "*":
            out.append(r"\w*")
        elif part in (" ", "-"):
            out.append("[ -]")
        elif part.islower():
            out.append(f"(?i:{part})")
        else:
            out.append(re.escape(part))
    return "".join(out)


def _any(phrases):
    longest_first = sorted(phrases, key=len, reverse=True)
    return re.compile(r"(?<!\w)(?:%s)(?!\w)" % "|".join(map(regex, longest_first))) if phrases else None


class Finder:
    """The uses of one term in a text. finditer and search give match objects, as a compiled pattern does."""

    def __init__(self, words, skip=(), unless=()):
        self._words, self._skip, self._unless = _any(words), _any(skip), _any(unless)
        self._each = [(p, _any([p])) for p in sorted(skip, key=len, reverse=True)]

    def excluded(self, text):
        """Every match of the words, each with the longest skip phrase that excludes it, or "" when it counts."""
        for m in self._words.finditer(text):
            out = _inside(self._skip, text, m) and not _inside(self._unless, text, m)
            yield m, next(p for p, rx in self._each if _inside(rx, text, m)) if out else ""

    def finditer(self, text):
        return (m for m, phrase in self.excluded(text) if not phrase)

    def search(self, text):
        return next(self.finditer(text), None)


def _inside(phrases, text, m):
    """Whether the word m is part of one of the phrases."""
    at, end = max(0, m.start() - NEAR), m.end() + NEAR
    while phrases and (p := phrases.search(text, at, end)) and p.start() <= m.start():
        if p.end() >= m.end():
            return True
        at = p.start() + 1
    return False
