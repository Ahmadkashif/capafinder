"""Do we find past findings about the same rule? Older letters are the library, newer letters ask the questions."""
from __future__ import annotations

from collections import Counter

import numpy as np

from .letters import Finding, strip_rules
from .search import Index, common_asks, same, words


def split(findings: list[Finding], shares=(0.6, 0.15)) -> tuple[list[Finding], list[Finding], list[Finding]]:
    """By the date of the letter: library, then design, then test. A letter is never in two sets."""
    letters = sorted({(f.date, f.letter) for f in findings})
    a, b = round(shares[0] * len(letters)), round(sum(shares) * len(letters))
    place = {name: (i >= a) + (i >= b) for i, (_, name) in enumerate(letters)}
    return tuple([f for f in findings if place[f.letter] == k] for k in range(3))


def question(f: Finding, kind: str) -> str:
    """'heading' is FDA's first sentence. 'detail' is only the facts that follow, which is harder. No rule numbers in either."""
    return strip_rules(f.heading if kind == "heading" else " ".join(f.detail)[:1500])


def measure(library: list[Finding], questions: list[Finding], kind: str, weight: float = 1.0, near: int = 12, asks: int = 8) -> dict:
    index = Index(library)
    qs = [f for f in questions if len(words(question(f, kind))) >= 5]
    order = Counter(r for f in library for r in set(f.rules)).most_common()
    usual: list[Finding] = []
    for r, _ in order[:5]:                                                          # baseline: one finding for each of the most cited rules
        usual.append(next(f for f in library if r in f.rules))
    every = common_asks([(f, 1.0) for f in library], asks)
    got = {m: {"p5": [], "first": [], "asks": []} for m in ("capafinder", "keywords", "most cited")}
    for f in qs:
        text = question(f, kind)
        for m in got:
            found = [(x, 1.0) for x in usual] if m == "most cited" else index.search(text, near, weight if m == "capafinder" else 0.0)
            hit = [bool(set(x.rules) & set(f.rules)) for x, _ in found[:5]] + [False] * (5 - len(found[:5]))
            got[m]["p5"].append(float(np.mean(hit)))
            got[m]["first"].append(float(hit[0]))
            mine = [set(words(a)) for a in f.asks if len(set(words(a))) >= 5]
            if mine:
                plan = [set(words(a.text)) for a in (every if m == "most cited" else common_asks(found, asks))]
                got[m]["asks"].append(float(np.mean([any(same(a, p) for p in plan) for a in mine])))
    letters = np.array([f.letter for f in qs])
    out = {"questions": len(qs), "letters": len(set(letters)), "kind": kind}
    for m, v in got.items():
        out[m] = {k: float(np.mean(x)) for k, x in v.items()}
    d = np.array(got["capafinder"]["p5"]) - np.array(got["keywords"]["p5"])
    rng, names, boot = np.random.default_rng(24), sorted(set(letters)), []
    where = {n: np.flatnonzero(letters == n) for n in names}
    for _ in range(2000):                                                           # findings in one letter go together
        i = np.concatenate([where[names[j]] for j in rng.integers(0, len(names), len(names))])
        boot.append(d[i].mean())
    out["gain"], out["gain_range"] = float(d.mean()), np.quantile(boot, [0.025, 0.975]).tolist()
    return out
