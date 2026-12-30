"""Check the bundled quotes offline, search the small set live, and write the page."""
from __future__ import annotations

import gzip
import json
from importlib import resources
from pathlib import Path

from .letters import Finding
from .search import Index


def bundled() -> dict:
    return json.loads(gzip.decompress(resources.files("capafinder.bundled").joinpath("results.json.gz").read_bytes()))


def recheck(r: dict) -> dict:
    """Search only the bundled quotes again: does the first match cite the same rule as in the full run?"""
    index = Index([Finding(**x) for x in r["pool"]])
    agree = sum(bool(set(index.search(e["question"], 1)[0][0].rules) & set(e["similar"][0]["rules"])) for e in r["examples"])
    return {"agree": agree, "of": len(r["examples"]), "pool": len(r["pool"])}


def pct(x: float) -> str:
    return f"{100 * x:.0f}%"


def points(x: float) -> str:
    return f"{100 * x:+.1f}".replace("-", "\u2212")


def verdict(h: dict, d: dict) -> str:
    """Say plainly what the rule vote adds to keyword search, from the recorded figures."""
    def side(m: dict) -> str:
        lo, hi = m["gain_range"]
        t = f"{points(m['gain'])} points, 95% range {points(lo)} to {points(hi)}"
        return ("better than keyword search" if lo > 0 else "worse than keyword search" if hi < 0 else "no clear difference from keyword search") + f" ({t})"

    asks = d["capafinder"]["asks"] - d["keywords"]["asks"]
    return (f"For the first five matches, Capafinder's extra step, a vote on which rule the finding is about, gives this. With only the facts: {side(d)}. With FDA's opening sentence: {side(h)}. "
            f"The vote does not help to foresee FDA's requests: {points(asks)} points against keyword search with only the facts." if asks <= 0 else
            f"For the first five matches, with only the facts: {side(d)}. With FDA's opening sentence: {side(h)}. Requests foreseen with only the facts: {points(asks)} points against keyword search.")


def write(out: Path) -> None:
    r = bundled()
    c = recheck(r)
    names = [("capafinder", "Capafinder"), ("keywords", "Keyword search alone"), ("most cited", "Always the five most cited rules")]

    def table(m: dict) -> str:
        return "".join(f"<tr{' class=us' if k == 'capafinder' else ''}><th>{n}</th><td data-l='First match, same rule'>{pct(m[k]['first'])}</td><td data-l='First five, same rule'>{pct(m[k]['p5'])}</td>"
                       f"<td data-l='Requests foreseen'>{pct(m[k]['asks'])}</td></tr>" for k, n in names)

    h, d = r["heading"], r["detail"]
    fields = {
        "DATA": json.dumps(r["examples"], ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/"),
        "HEADING": table(h), "DETAIL": table(d), "LETTERS": str(r["letters"]), "FINDINGS": str(r["findings"]), "FROM": r["from"], "TO": r["to"], "MEASURED": r["measured"],
        "LIBL": str(r["library"]["letters"]), "LIBF": str(r["library"]["findings"]), "TESTL": str(r["test"]["letters"]), "QH": str(h["questions"]), "QD": str(d["questions"]),
        "GH": points(h["gain"]), "GH0": points(h["gain_range"][0]), "GH1": points(h["gain_range"][1]), "GD": points(d["gain"]), "GD0": points(d["gain_range"][0]), "GD1": points(d["gain_range"][1]),
        "VERDICT": verdict(h, d), "REPLIED": str(r["replies"]["with_reply"]), "FAULTED": str(r["replies"]["faulted"]),
    }
    page = resources.files("capafinder.bundled").joinpath("page.html").read_text()
    for k, v in fields.items():
        page = page.replace("{{" + k + "}}", v)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(page)
    print(f"Full run, recorded on {r['measured']}: {r['letters']} FDA letters, {r['findings']} findings, {r['from']} to {r['to']}.")
    print(f"Questions from {r['test']['letters']} newer letters, answered from {r['library']['letters']} older ones:")
    for k, n in names:
        print(f"  {n:34} first match on the same rule {pct(h[k]['first']):>4} (facts only {pct(d[k]['first'])}), first five {pct(h[k]['p5'])} ({pct(d[k]['p5'])}), requests foreseen {pct(h[k]['asks'])} ({pct(d[k]['asks'])})")
    print(f"Checked now, offline: in the {c['pool']} short bundled findings, {c['agree']} of {c['of']} examples find the same rule first as in the full run.")
    print("Page:", out)
