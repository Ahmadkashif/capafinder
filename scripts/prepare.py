"""Take the downloaded letters apart. Writes data/findings.json, which stays on your computer."""
import json
from datetime import datetime
from pathlib import Path

from capafinder.letters import findings

out, empty = [], []
for r in json.load(open("data/list.json")):
    name = r["url"].rsplit("/", 1)[-1]
    f = Path("data/letters") / (name + ".html")
    if r["url"] and f.exists():
        got = findings(f.read_text(), name, datetime.strptime(r["issued"], "%m/%d/%Y").strftime("%Y-%m-%d"))
        out += [x.to_dict() for x in got]
        if not got:
            empty.append(name)
json.dump(out, open("data/findings.json", "w"), indent=0)
print(len({x["letter"] for x in out}), "letters with findings,", len(out), "findings,", len(empty), "letters without a numbered finding that cites 21 CFR 210 or 211")
print(*empty[:12], sep="\n")
