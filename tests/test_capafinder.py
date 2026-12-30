import json
import re
import subprocess
import sys

import pytest

from capafinder.demo import bundled, recheck
from capafinder.evaluate import question, split
from capafinder.letters import Finding, findings, split_reply, strip_rules
from capafinder.plan import FRAME, build
from capafinder.search import Index, common_asks, fault, lacking, part_of, words

# A made-up letter in the layout that FDA uses. The firm and the facts are not real.
LETTER = """<html><nav>1. Your menu (21 CFR 211.1)</nav><article><p>Dear Sir or Madam:</p>
<p>We reviewed your response to our Form FDA 483 in detail.</p>
<p>1. Your firm failed to test each component for identity (21 CFR 211.84(d)(1) and 211.84(d)(2)).</p>
<p>You used corn&nbsp;syrup without a test. You accepted the supplier&rsquo;s certificate.</p>
<p>In your response, you state that you will test each lot. Your response is inadequate. You did not provide a risk assessment for the lots that were already sold.</p>
<p>In addition, you did not include the test method.</p>
<p>See FDA&rsquo;s guidance document on components at https://www.fda.gov/x.</p>
<p>In response to this letter, provide:</p><ul><li>A full risk assessment for all lots of syrup within expiry.</li><li>A description of how you will test each component lot from now on:<ul><li>The test methods and limits that you will use for each lot</li></ul></li></ul>
<p>2. Your quality unit failed to review batch records before release (21 CFR 211.22(a)).</p>
<p>Eleven batches were released without a signature.</p>
<p>Data Integrity Remediation</p><p>Your response must include 211.194 records.</p>
<p>1. Your firm failed to do a thing in a list that starts again (21 CFR 211.100).</p></article></html>"""


def make(n, heading, rules, detail="", lack=(), asks=(), date="2025-01-01", said=()):
    return Finding(f"letter-{n}", date, 1, heading, rules, [detail] if detail else [], list(said), list(lack), list(asks))


# 1. Taking a letter apart
def test_letter_is_taken_apart():
    a, b = findings(LETTER, "x", "2026-01-02")
    assert (a.number, a.rules, b.rules) == (1, ["211.84"], ["211.22"])
    assert a.detail == ["You used corn syrup without a test. You accepted the supplier\u2019s certificate."]
    assert a.promised == ["In your response, you state that you will test each lot."]
    assert a.lacking == ["Your response is inadequate.", "You did not provide a risk assessment for the lots that were already sold.", "In addition, you did not include the test method."]
    assert len(a.asks) == 3 and a.asks[0].startswith("A full risk") and b.asks == []


def test_findings_go_on_after_general_advice_but_not_after_the_conclusion():
    more = "<p>3. Your firm failed to follow written procedures (21 CFR 211.100(b)).</p>"
    page = LETTER.replace("</article>", more + "</article>")
    assert [f.number for f in findings(page, "x", "")] == [1, 2, 3]
    assert findings(page, "x", "")[1].detail == ["Eleven batches were released without a signature."]
    assert len(findings(LETTER.replace("</article>", "<p>Conclusion</p>" + more + "</article>"), "x", "")) == 2


def test_letter_that_lists_findings_without_discussion():
    page = LETTER.replace("<p>1. Your firm failed to test", "<p>Adulterated Drug Products</p><p>1. Your firm failed to test")
    assert [(len(f.detail), len(f.lacking), len(f.asks)) for f in findings(page, "x", "")] == [(0, 0, 0), (0, 0, 0)]


def test_page_without_findings():
    assert findings("<article><p>1. Your firm sold a cake.</p></article>", "x", "") == []


def test_promise_and_fault_in_one_paragraph():
    said, short = split_reply("In your response, you state that you did not find other failures. However, you did not provide the data. This is a repeat problem.")
    assert len(said) == 1 and short[0].startswith("However") and len(short) == 2


# 2. The search cannot win by matching rule numbers
@pytest.mark.parametrize("text", ["Your firm failed to clean equipment (21 CFR 211.67(a)).", "You did not test (21 CFR 211.84(d)(1) and 211.84(d)(2)).", "It is required by 21 CFR 211.165(a) and 211.22.", "Under 21 CFR parts 210 and 211, this is a failure."])
def test_rule_numbers_are_removed(text):
    assert not re.search(r"21[01]\.\d|211\b", strip_rules(text))


def test_questions_hold_no_rule_numbers():
    for x in bundled()["pool"]:
        for kind in ("heading", "detail"):
            assert not re.search(r"\b21[01]\.\d", question(Finding(**x), kind))


# 3. Searching
def test_right_case_first_and_one_per_letter():
    lib = [make(1, "Equipment was not cleaned between products", ["211.67"], "Residue was on the mixing tank."), make(2, "Glycerin was not tested for identity", ["211.84"]),
           make(3, "Stability data were missing", ["211.166"]), Finding("letter-1", "2025-01-01", 2, "Tank cleaning records were missing", ["211.182"])]
    got = Index(lib).search("dirty tank, no cleaning between two products", 5)
    assert got[0][0].rules == ["211.67"] and len({f.letter for f, _ in got}) == len(got)
    assert Index(lib).search("zebra", 5) == []


def test_section_vote_helps_a_case_with_other_words():
    lib = [make(i, "Glycerin component identity test missing", ["211.84"]) for i in range(4)] + [make(9, "Glycerin component spilled", ["211.56"]), make(10, "Water leak", ["211.42"])]
    i = Index(lib)
    s = i.score("glycerin component identity")
    assert s[0] - s[4] > i.by_words("glycerin component identity")[0] / i.by_words("glycerin component identity").max() - i.by_words("glycerin component identity")[4] / i.by_words("glycerin component identity").max()


# 4. The plan
def test_same_request_in_other_words_is_counted_once():
    a = "A full risk assessment for all drug lots within expiry that contain glycerin from the supplier."
    lib = [make(1, "glycerin", ["211.84"], asks=[a]), make(2, "glycerin", ["211.84"], asks=[a.replace("A full", "A complete")]), make(3, "glycerin", ["211.84"], asks=["The chemical limits used to accept each incoming lot of raw material."])]
    got = common_asks([(f, 1.0) for f in lib])
    assert [x.letters for x in got] == [2, 1]
    assert part_of(got[0].text) == "Risk to patients"
    assert part_of("The chemical limits you use for high-risk components") == "What you will change"


def test_plan_has_every_part_and_no_invented_line():
    i = Index(findings(LETTER, "x", "2026-01-02"))
    r = build(i, "syrup was used without an identity test")
    assert [p["part"] for p in r["plan"]] == [name for name, _, _ in FRAME]
    plain = re.sub(r"\s+", " ", LETTER.replace("&nbsp;", " ").replace("&rsquo;", "\u2019"))
    for q in [a["text"] for p in r["plan"] for a in p["asks"]] + [m["text"] for m in r["missing"]] + [x["said"] for x in r["pairs"]]:
        assert q in plain
    assert r["pairs"][0]["missing"].startswith("You did not provide a risk assessment")


def test_quotes_come_from_several_letters_first():
    long = "You did not provide the results of the tests that you promised in the reply to us "
    lib = [make(1, "glycerin", ["211.84"], lack=[long + "one.", long + "two."]), make(2, "glycerin", ["211.84"], lack=["Your response is inadequate.", long + "three."])]
    assert [f.letter for _, f in lacking([(f, 1.0) for f in lib])] == ["letter-1", "letter-2", "letter-1"]


# 5. Fair measurement
def test_split_is_by_date_and_keeps_letters_whole():
    f = [Finding(f"l{i // 2}", f"2025-01-{i // 2 + 1:02}", i % 2 + 1, "x", ["211.22"]) for i in range(40)]
    a, b, c = split(f)
    assert max(x.date for x in a) < min(x.date for x in b) and max(x.date for x in b) < min(x.date for x in c)
    assert len(a) + len(b) + len(c) == 40 and not {x.letter for x in b} & {x.letter for x in c}


# 6. What is in the package
def test_bundled_quotes_are_short_and_hold_no_contact_details():
    r = bundled()
    texts = [t for e in r["examples"] for t in [x["heading"] for x in e["similar"]] + [x["text"] for x in e["missing"]] + [a["text"] for p in e["plan"] for a in p["asks"]] + [y for x in e["pairs"] for y in (x["said"], x["missing"])]]
    texts += [t for x in r["pool"] for t in [x["heading"], *x["detail"], *x["promised"], *x["lacking"], *x["asks"]]]
    assert len(texts) > 100 and max(map(len, texts)) <= 340
    assert not [t for t in texts if re.search(r"@|\b(?:Mr|Ms|Mrs|Dr)\.|\d{3}[-. ]\d{3}[-. ]\d{4}", t)]
    assert recheck(r)["agree"] >= r["examples"].__len__() - 1
    assert all(words(e["question"]) for e in r["examples"])


def test_command_line(tmp_path):
    run = lambda *a: subprocess.run([sys.executable, "-m", "capafinder.cli", *a], capture_output=True, text=True, cwd=tmp_path)
    r = run("find", "glycerin was not tested for diethylene glycol")
    assert r.returncode == 0 and "211.84" in r.stdout and "small bundled set" in r.stderr and "not legal advice" in r.stdout
    assert json.loads(run("find", "glycerin was not tested", "--json").stdout)["similar"]
    r = run("find", "zzz qqq")
    assert r.returncode == 1 and "no past finding" in r.stderr


def test_praise_is_not_shown_as_a_fault():
    assert not fault("We acknowledge your commitment to conduct appropriate media fill simulations for your lines.", 60)
    assert fault("You did not provide a risk assessment for the lots that were already on the market.", 60)
    assert not any(p["missing"].startswith("We acknowledge") for e in bundled()["examples"] for p in e["pairs"])
