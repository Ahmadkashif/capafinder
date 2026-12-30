"""Download the letters in data/list.json into data/letters/, once each, 30 seconds apart. Can be stopped and started again."""
import json
import re
import time
import urllib.error
import urllib.request
from pathlib import Path

out = Path("data/letters")
out.mkdir(parents=True, exist_ok=True)
rows = [r for r in json.load(open("data/list.json")) if r["url"] and "CGMP" in r["subject"] and re.search("Pharmaceutical", r["subject"]) and "CDER" in r["office"]]
# Newest and oldest in turn, so that an unfinished download still has both.
order = [rows[i // 2] if i % 2 == 0 else rows[-1 - i // 2] for i in range(len(rows))]
print(len(rows), "letters", flush=True)
for r in order:
    f = out / (r["url"].rsplit("/", 1)[1] + ".html")
    if f.exists():
        continue
    try:
        req = urllib.request.Request("https://www.fda.gov" + r["url"], headers={"User-Agent": "capafinder-research/0.1"})
        f.write_bytes(urllib.request.urlopen(req, timeout=90).read())
    except urllib.error.HTTPError as e:
        print(e.code, f.name, flush=True)
        if e.code in (401, 403, 429):
            raise SystemExit("The site refused. Stopped.")
    time.sleep(30)
print("done", len(list(out.iterdir())), flush=True)
