"""Lay out a corrective plan. Every line is a quote with its source, or a blank that only the firm can fill."""
from __future__ import annotations

from .letters import Finding
from .search import Index, common_asks, fault, lacking, part_of

GUIDANCE = {
    "title": "Responding to FDA Form 483 Observations at the Conclusion of a Drug CGMP Inspection, draft guidance, March 2026",
    "url": "https://www.fda.gov/media/191427/download",
    "note": "Draft, not for implementation. It contains recommendations that are not binding.",
}
# The order of the plan. Each quote is from the draft guidance, opened 2026-12-31.
FRAME = [
    ("Risk to patients", "A patient- and product-focused risk assessment of the observations, with an assessment of inventory and distributed drugs still within expiry", "Lots affected, and lots still on the market"),
    ("How far it goes", "Establishments should determine if deficiencies described in an observation affect other drugs, processes, or associated facilities and contract organizations", "Other products, lines and sites checked"),
    ("Root cause", "A thorough CAPA plan should address the root cause or causes identified during the investigation", "Root cause, and the evidence for it"),
    ("What you will change", "The proposed CAPA plan and commitments should be realistic, measurable, and achievable.", "Action, owner and due date"),
    ("Checks that it worked", "An adequate effectiveness check should consist of more than routine sampling and testing.", "Measure, target and date of the check"),
]
DEADLINE = "FDA recommends that those establishments that choose to respond submit their responses within 15 business days after the FDA 483 was issued."


def source(f: Finding) -> dict:
    return {"url": "https://www.fda.gov/inspections-compliance-enforcement-and-criminal-investigations/warning-letters/" + f.letter, "date": f.date, "number": f.number, "rules": f.rules}


def pairs(found: list[tuple[Finding, float]], count: int = 4) -> list[dict]:
    """What a firm promised, next to what FDA said was missing. Only findings that have both."""
    out = []
    for f, _ in found:
        said = [t for t in f.promised if len(t) > 50]
        short = [t for t in f.lacking if fault(t, 60)]
        if said and short:
            out.append({"said": said[0], "missing": short[0], **source(f)})
    return out[:count]


def build(index: Index, text: str, near: int = 12, asks: int = 8) -> dict:
    found = index.search(text, near)
    wanted = [{"part": part_of(a.text), "text": a.text, "letters": a.letters, **source(a.source)} for a in common_asks(found, asks)]
    return {
        "question": text,
        "found": len(found),
        "similar": [{"heading": f.heading, "score": round(s, 3), **source(f)} for f, s in found[:5]],
        "pairs": pairs(found),
        "missing": [{"text": t, **source(f)} for t, f in lacking(found)],
        "plan": [{"part": name, "guidance": quote, "blank": blank, "asks": [w for w in wanted if w["part"] == name]} for name, quote, blank in FRAME],
        "deadline": DEADLINE,
        "guidance": GUIDANCE,
    }
