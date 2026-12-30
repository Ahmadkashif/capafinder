"""Find the most similar past findings, and turn what FDA said about them into the outline of a corrective plan."""
from __future__ import annotations

import math
import re
from collections import Counter
from dataclasses import dataclass

import numpy as np

from .letters import Finding, strip_rules

STOP = set("a an and any are as at be been by can did do does during each etc example failed fail firm firms for from further had has have however if in including into is it its may must no nor not of on or other our specifically such than that the their there these they this those through to under upon used use using was were when which while who with within without you your also adequate adequately inadequate drug drugs product products e.g b 4 7".split())
WORD = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*")


def stem(w: str) -> str:
    for end in ("ications", "ication", "ations", "ation", "ments", "ment", "ingly", "ings", "ing", "ies", "ied", "ed", "es", "s"):
        if w.endswith(end) and len(w) - len(end) >= 4:
            return w[: -len(end)]
    return w[:-1] if w.endswith(("e", "y")) and len(w) > 4 else w


def words(text: str) -> list[str]:
    return [stem(w) for w in WORD.findall(text.lower().replace("(b)(4)", " ")) if w not in STOP and len(w) > 1]


def described(f: Finding) -> str:
    return strip_rules(" ".join([f.heading, *f.detail]))


class Index:
    def __init__(self, library: list[Finding], k1: float = 1.2, b: float = 0.6):
        self.items = library
        docs = [Counter(words(described(f))) for f in library]
        self.vocab = {w: i for i, w in enumerate(sorted({w for d in docs for w in d}))}
        size = np.array([sum(d.values()) for d in docs], dtype=float)
        m = np.zeros((len(docs), len(self.vocab)), dtype=np.float32)
        for i, d in enumerate(docs):
            for w, n in d.items():
                m[i, self.vocab[w]] = n * (k1 + 1) / (n + k1 * (1 - b + b * size[i] / size.mean()))
        df = (m > 0).sum(0)
        self.m = m * np.log(1 + (len(docs) - df + 0.5) / (df + 0.5)).astype(np.float32)
        self.sections = sorted({r for f in library for r in f.rules})
        self.has = np.array([[r in f.rules for r in self.sections] for f in library], dtype=float)

    def by_words(self, text: str) -> np.ndarray:
        """Plain keyword score (BM25) of every past finding."""
        q = Counter(w for w in words(strip_rules(text)) if w in self.vocab)
        s = np.zeros(len(self.items))
        for w, n in q.items():
            s += (1 + math.log(n)) * self.m[:, self.vocab[w]]
        return s

    def section_votes(self, score: np.ndarray, near: int = 15) -> np.ndarray:
        """Which rule is this about? The nearest findings vote, and common rules do not get extra votes for being common."""
        top = np.argsort(-score, kind="stable")[:near]
        if score[top[0]] <= 0:
            return np.zeros(len(self.sections))
        w = (score[top] / score[top[0]]) ** 4
        votes = (w[:, None] * self.has[top]).sum(0) / np.sqrt(self.has.sum(0))
        return votes / max(votes.max(), 1e-9)

    def score(self, text: str, weight: float = 1.0) -> np.ndarray:
        s = self.by_words(text)
        if s.max() <= 0:
            return s
        return s / s.max() + weight * (self.has * self.section_votes(s)).max(1) * (s > 0)

    def search(self, text: str, count: int = 5, weight: float = 1.0) -> list[tuple[Finding, float]]:
        """The nearest findings, one from each letter."""
        s, out, seen = self.score(text, weight), [], set()
        for i in np.argsort(-s, kind="stable"):
            f = self.items[i]
            if s[i] <= 0 or len(out) == count:
                break
            if f.letter not in seen:
                seen.add(f.letter)
                out.append((f, float(s[i])))
        return out


@dataclass
class Ask:
    text: str               # FDA's words, from one letter
    source: Finding
    letters: int            # how many of the similar letters ask for nearly the same


def same(a: set, b: set) -> bool:
    """Nearly the same request: half of all words used are shared."""
    return bool(a and b) and len(a & b) / len(a | b) >= 0.5


def common_asks(found: list[tuple[Finding, float]], count: int = 8) -> list[Ask]:
    groups: list[dict] = []
    for f, s in found:
        for t in f.asks:
            w = set(words(t))
            if len(w) < 5:
                continue
            g = next((g for g in groups if same(g["words"], w)), None)
            if g is None:
                g = {"words": w, "text": t, "source": f, "weight": {}}
                groups.append(g)
            g["weight"][f.letter] = s
    groups.sort(key=lambda g: -sum(g["weight"].values()))
    return [Ask(g["text"], g["source"], len(g["weight"])) for g in groups[:count]]


PARTS = [
    ("Risk to patients", r"risk assessment|(?<!high-)\brisks?\b|recall|customer notification|within expiry|patient"),
    ("How far it goes", r"retrospective|all (?:lots|batches|drug products)|comprehensive(?:, independent)? (?:review|assessment)|independent (?:review|assessment)|extent|scope"),
    ("Checks that it worked", r"effectiveness|monitor|ongoing|continu|trend|periodic|verif|routine"),
    ("What you will change", r""),
]


def part_of(text: str) -> str:
    first = text[:260].lower()
    return next(name for name, pattern in PARTS if re.search(pattern, first))


def fault(text: str, size: int) -> bool:
    """Long enough to be useful, and not a sentence in which FDA welcomes something."""
    return len(text) >= size and not re.match(r"We (?:also )?(?:acknowledge|recognize|note) (?:that )?you", text)


def lacking(found: list[tuple[Finding, float]], count: int = 6) -> list[tuple[str, Finding]]:
    """What FDA found wrong in the replies to the similar findings. One quote per letter first, then more."""
    piles = []
    for f, _ in found:
        good = [t for t in f.lacking if fault(t, 70)]
        if good:
            piles.append((f, good))
    out = []
    for depth in range(3):
        out += [(g[depth], f) for f, g in piles if len(g) > depth]
    return out[:count]
