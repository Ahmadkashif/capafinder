"""Run the full comparison on data/findings.json and save the summary and short quotes that the demo needs."""
import gzip
import json
import re
import sys
from collections import Counter
from datetime import date

from capafinder.evaluate import measure, split
from capafinder.letters import Finding
from capafinder.plan import build
from capafinder.search import Index, fault

# Made up for this demo, in the words an inspector or an auditor might use. They are not from a real inspection.
QUESTIONS = [
    ("Glycerin not tested", "Drums of glycerin went into cough syrup without a test for diethylene glycol. The site relied on the certificate from the supplier."),
    ("Failed test repeated until it passed", "Two assay results were out of specification. The analyst retested until a result passed, and nobody opened an investigation into the first results."),
    ("Shared laboratory login", "Analysts share one administrator password for the chromatography computer, and could delete raw data. Audit trails were switched off."),
    ("Mould in the filling room", "Mould was seen on the wall next to the sterile filling line, and an operator leaned over open vials during aseptic filling."),
    ("Cleaning never proven", "The same mixing tank is used for several products. There is no study to show that cleaning removes residue of the previous product."),
    ("No stability data", "The expiry date on the label is three years, but no stability study supports it."),
]
LIMIT = 330
F = [Finding(**x) for x in json.load(open("data/findings.json"))]


def cut(t: str) -> str:
    t = t.strip()
    if len(t) <= LIMIT:
        return t
    return t[:LIMIT].rsplit(" ", 1)[0] + " [...]"


def clean(t: str) -> bool:
    """No names of people, addresses, phone numbers or mailboxes."""
    return not re.search(r"\b(?:Mr|Ms|Mrs|Dr)\.|@|\b\d{3}[-. ]\d{3}[-. ]\d{4}\b", t)


if sys.argv[1:] == ["design"]:
    lib, design, test = split(F)
    print(len({f.letter for f in lib}), len({f.letter for f in design}), len({f.letter for f in test}), "letters")
    for kind in ("heading", "detail"):
        for w in (0.0, 0.25, 0.5, 1.0, 2.0):
            m = measure(lib, design, kind, w)
            print(kind, w, m["questions"], {k: {a: round(b, 3) for a, b in m[k].items()} for k in ("capafinder", "keywords", "most cited")})
    sys.exit()

lib, design, test = split(F)
result = {
    "measured": date.today().isoformat(),
    "letters": len({f.letter for f in F}), "findings": len(F), "from": min(f.date for f in F), "to": max(f.date for f in F),
    "library": {"letters": len({f.letter for f in lib}), "findings": len(lib)},
    "test": {"letters": len({f.letter for f in test}), "findings": len(test), "from": min(f.date for f in test)},
    "heading": measure(lib, test, "heading"), "detail": measure(lib, test, "detail"),
    "rules": Counter(r for f in F for r in set(f.rules)).most_common(8),
    "replies": {"with_reply": sum(bool(f.promised or f.lacking) for f in F), "faulted": sum(bool(f.lacking) for f in F)},
}
index, examples, pool = Index(F), [], {}
for name, q in QUESTIONS:
    r = build(index, q)
    r["name"] = name
    for row in r["similar"]:
        row["heading"] = cut(row["heading"])
    for row in r["pairs"]:
        row["said"], row["missing"] = cut(row["said"]), cut(row["missing"])
    for row in r["missing"] + [a for p in r["plan"] for a in p["asks"]]:
        row["text"] = cut(row["text"])
    r["missing"] = [m for m in r["missing"] if clean(m["text"])]
    examples.append(r)
    for f, _ in index.search(q, 6):
        pool[f.key] = Finding(f.letter, f.date, f.number, cut(f.heading), f.rules, [cut(f.detail[0])] if f.detail else [], [cut(t) for t in f.promised[:1]],
                              [cut(t) for t in f.lacking if fault(t, 60)][:2], [cut(t) for t in f.asks[:3]]).to_dict()
result["examples"], result["pool"] = examples, list(pool.values())
text = json.dumps(result, ensure_ascii=False)
assert clean(text), "a name, a phone number or a mailbox is in the quotes"
with gzip.GzipFile("src/capafinder/bundled/results.json.gz", "wb", mtime=0) as g:
    g.write(text.encode())
print(len(text), "characters,", len(pool), "findings in the small set")
for k in ("heading", "detail"):
    print(k, json.dumps({a: b for a, b in result[k].items()}, indent=1))
