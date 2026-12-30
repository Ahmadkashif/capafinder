from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from .demo import bundled
from .letters import Finding
from .plan import build
from .search import Index


def library(path: str) -> tuple[list[Finding], bool]:
    """All downloaded findings, or the small set of short quotes that comes with the package."""
    p = Path(path)
    if p.exists():
        return [Finding(**x) for x in json.loads(p.read_text())], True
    return [Finding(**x) for x in bundled()["pool"]], False


def show(r: dict) -> None:
    def src(x: dict) -> str:
        return f"      {x['date']}, item {x['number']}, 21 CFR {', '.join(x['rules'])}\n      {x['url']}"

    print("SIMILAR PAST FINDINGS")
    for x in r["similar"]:
        print("  -", x["heading"], "\n" + src(x))
    print("\nWHAT FDA SAID WAS MISSING IN THE REPLIES")
    for x in r["missing"]:
        print("  -", x["text"], "\n" + src(x))
    print("\nOUTLINE OF A PLAN")
    for p in r["plan"]:
        print(f"  {p['part']}\n    Draft guidance: \"{p['guidance']}\"\n    To fill in: {p['blank']}: ______")
        for a in p["asks"]:
            print(f"    FDA asked for this in {a['letters']} of {r['found']} similar letters: \"{a['text']}\"\n" + src(a))
    print(f"\n{r['deadline']}\nSource: {r['guidance']['title']}. {r['guidance']['note']}\n{r['guidance']['url']}")
    print("This is not legal advice.")


def main() -> None:
    ap = argparse.ArgumentParser(prog="capafinder", description="Finds how FDA described the same drug factory problem before, and why it called replies inadequate.")
    sub = ap.add_subparsers(dest="cmd", required=True)
    d = sub.add_parser("demo", help="check the bundled quotes and write the page")
    d.add_argument("--out", default="demo/index.html")
    f = sub.add_parser("find", help="search with your own finding")
    f.add_argument("text", help="the finding, in your own words")
    f.add_argument("--data", default="data/findings.json", help="findings made by scripts/prepare.py")
    f.add_argument("--json", action="store_true")
    a = ap.parse_args()
    if a.cmd == "demo":
        from .demo import write
        write(Path(a.out))
        return
    items, full = library(a.data)
    if not full:
        print(f"Only the small bundled set is searched ({len(items)} findings, shortened). The README tells how to download the letters.\n", file=sys.stderr)
    r = build(Index(items), a.text)
    if not r["similar"]:
        sys.exit("capafinder: no past finding shares a word with this text. Describe what was seen, in English.")
    print(json.dumps(r, indent=1, ensure_ascii=False)) if a.json else show(r)


if __name__ == "__main__":
    main()
