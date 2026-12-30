"""Take an FDA drug manufacturing letter apart: findings, rules cited, what was wrong with the reply, and what FDA asked for."""
from __future__ import annotations

import html
import re
from dataclasses import asdict, dataclass, field

CITE = re.compile(r"\b(21[01]\.\d+)((?:\([a-z0-9]+\))*)")
CITE_NOTE = re.compile(r"\s*\(?(?:\bsee |\bunder )?\b21 CFR\b(?:,? ?(?:parts?|sections?))?(?:[ ,]*(?:and |or )?\d{2,3}(?:\.\d+)?(?:\([a-z0-9]{1,3}\))*)+\)?", re.I)
END = re.compile(r"^(?:Additional .{0,60}(?:Concerns|Guidance|Observations)|Data Integrity Remediation|Quality (?:Systems?|Unit Authority)|(?:Inadequate |Ineffective )?Quality (?:System|Unit)\b(?! oversight of).{0,40}|CGMP Consultant.*|Conclusion|Unapproved New Drug.*|Misbranded.*|Drug Production Ceased|Use of Contract Manufacturers|Responsibilities as a Contractor.*|Repeat .{0,60}|Drug Listing.*|Charges.*|Violations? (?:at|of) .*Multiple.*|Drug Production Suspended|Drug Recalls?|Request for a Meeting.*|Cosmetics Manufactured .*|Quality Specifications Regarding .*|Additional Guidance on .*)$", re.I)
STOP = re.compile(r"^(?:Conclusion|Adulterated Drug Products|In addition to the issues discussed above, you should note.*)$", re.I)
ASK = re.compile(r"^In (?:your )?response to this letter,? (?:please )?(?:provide|also provide|include|submit)", re.I)
BAD = re.compile(r"\b(?:response|responses|reply|it|you|your|this|these)\b[^.]{0,110}?\b(?:inadequate|insufficient|deficient|incomplete|unacceptable|not (?:adequately |fully |sufficiently )?(?:adequate|sufficient|acceptable|provide|include|address|describe|explain|evaluate|assess|extend|commit|specify|demonstrate|consider|addressed|provided|included|described)|"
                 r"lack(?:s|ed)?|fail(?:s|ed)? to|unable to|cannot|without)\b", re.I)
REPLY = re.compile(r"\b(?:in|within) your (?:\w+ )?(?:response|reply)|\byour (?:\w+ ){0,3}(?:response|responses|reply)\b", re.I)


@dataclass
class Finding:
    letter: str                 # last part of the address on fda.gov
    date: str                   # day the letter was issued, YYYY-MM-DD
    number: int
    heading: str
    rules: list[str]            # sections, such as 211.84
    detail: list[str] = field(default_factory=list)
    promised: list[str] = field(default_factory=list)   # what the firm said it would do, in FDA's words
    lacking: list[str] = field(default_factory=list)    # why FDA said that this falls short
    asks: list[str] = field(default_factory=list)

    @property
    def key(self) -> str:
        return f"{self.letter}#{self.number}"

    def to_dict(self) -> dict:
        return asdict(self)


def lines(page: str) -> list[str]:
    i = page.find("<article")
    s = re.sub(r"<(script|style)\b.*?</\1>", "", page[max(i, 0):], flags=re.S)
    s = re.sub(r"\s+", " ", s)
    s = re.sub(r"</(?:p|li|h\d|div|ol|ul|tr)>|<br ?/?>|<li[^>]*>", "\n", s)
    s = html.unescape(re.sub(r"<[^>]+>", "", s)).replace("\u200b", "")
    return [t for t in (re.sub(r"\s+", " ", x).strip(" \u2022\u00b7") for x in s.split("\n")) if t]


def strip_rules(text: str) -> str:
    """Take the rule numbers out, so that a search cannot win by matching them."""
    s = CITE.sub("", CITE_NOTE.sub("", text))
    return re.sub(r"\s+([.,;])", r"\1", s).strip()


def rules(text: str) -> list[str]:
    return list(dict.fromkeys(m.group(1) for m in CITE.finditer(text)))


def sentences(text: str) -> list[str]:
    return [s for s in re.split(r"(?<=[.!?])\s+(?=[A-Z(\"\u201c])", text) if s]


def split_reply(text: str, verdict: bool = False) -> tuple[list[str], list[str]]:
    """Cut a paragraph about the reply at the first sentence in which FDA finds fault."""
    ss = [x for x in sentences(text) if not re.match(r"(?:Please )?(?:See|Refer to) ", x)]
    for i, x in enumerate(ss):
        own_words = re.search(r"\b(?:you|your response) (?:also )?(?:states?|stated|commit|committed|acknowledge|acknowledged|indicate|indicated|explain|explained|claim|claimed|agree|agreed|admit|attributed?)", x, re.I)
        if BAD.search(x) and not (own_words and not re.search(r"\b(?:however|but|although|while)\b", x, re.I)):
            return ss[:i], ss[i:]
    return (ss, []) if not verdict else ([], ss)


def findings(page: str, letter: str, date: str) -> list[Finding]:
    """Numbered findings that cite 21 CFR 210 or 211."""
    out: list[Finding] = []
    asking = False
    replying = False
    between = False     # in a general section that belongs to no finding
    page_lines = []
    for t in lines(page):
        if t.startswith("(21 CFR") and page_lines:      # the rule number sometimes has a line of its own
            page_lines[-1] += " " + t
        else:
            page_lines.append(t)
    # Letters to compounding pharmacies list all findings in one line each and discuss the reply later on,
    # so nothing can be tied to one finding except its heading.
    for t in page_lines:
        if t == "Adulterated Drug Products":
            headings_only = True
            break
        if re.match(r"1\. ?[A-Z]", t):
            headings_only = False
            break
    else:
        headings_only = False
    for t in page_lines:
        m = re.match(r"(\d{1,2})\. ?(?=[A-Z])(.*)", t)
        text = m.group(2) if m else t
        opens = bool(re.match(r"(?:Your (?:firm|company|quality)|You |Failure |The |There )", text)) and bool(rules(text)) and len(text) < 900
        if opens and (m and int(m.group(1)) == len(out) + 1 or not m and not out):
            out.append(Finding(letter, date, len(out) + 1, text, rules(text)))
            asking = replying = between = False
        elif not out:
            continue
        elif STOP.match(t):
            break
        elif END.match(t):
            between = True
        elif between or headings_only:
            continue
        elif ASK.match(t):
            asking = True
            rest = re.sub(ASK, "", t).strip(" :,")
            if len(rest) > 40:
                out[-1].asks.append(rest[0].upper() + rest[1:])
        elif re.match(r"(?:See|For more information|For additional)\b.{0,60}FDA", t):
            continue
        elif asking and len(t) <= 80 and not re.match(r"(?:See |For more|You |Your |In )", t) and not t.endswith("."):
            if len(t) > 30:
                out[-1].asks.append(re.sub(r"^o ", "", t))
        elif asking and (len(t) > 30 and not re.match(r"(?:See |For more|You |Your firm )", t)):
            out[-1].asks.append(re.sub(r"^o ", "", t))
        else:
            asking = False
            verdict = re.match(r"(?:However, )?(?:Your|This|The) (?:\w+ ){0,3}(?:response|responses|commitments?)\b(?! (?:also )?(?:acknowledges?|states?|indicates?|includes?|says?|commits?))", t)
            if REPLY.search(t) or (replying and BAD.search(sentences(t)[0])):
                said, short = split_reply(t, bool(verdict))
                out[-1].promised += said
                out[-1].lacking += short
                replying = True
            else:
                replying = False
                out[-1].detail.append(t)
    return [f for f in out if f.rules]
