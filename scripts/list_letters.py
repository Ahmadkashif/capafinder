"""Ask FDA's own letter table for the drug manufacturing letters. Writes data/list.json. Waits 30 seconds between requests."""
import html
import json
import re
import sys
import time
import urllib.parse
import urllib.request

PAGE = "https://www.fda.gov/inspections-compliance-enforcement-and-criminal-investigations/compliance-actions-and-activities/warning-letters"
UA = {"User-Agent": "capafinder-research/0.1"}


def get(url):
    return urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=90).read().decode()


page = get(PAGE)
settings = json.loads(re.search(r'<script type="application/json" data-drupal-selector="drupal-settings-json">(.*?)</script>', page, re.S).group(1))
view = next(iter(settings["views"]["ajaxViews"].values()))
rows, start, size = [], 0, 100
while True:
    time.sleep(30)
    q = {**view, "search_api_fulltext": "Finished Pharmaceuticals", "draw": 1, "start": start, "length": size, "_drupal_ajax": 1}
    r = json.loads(get("https://www.fda.gov/datatables/views/ajax?" + urllib.parse.urlencode(q)))
    for d in r["data"]:
        link = re.search(r'href="([^"]+)"', d[2])
        clean = [html.unescape(re.sub(r"<[^>]+>", "", x)).strip() for x in d]
        rows.append({"posted": clean[0], "issued": clean[1], "url": link.group(1) if link else "", "office": clean[3], "subject": clean[4]})
    print(start, len(r["data"]), r.get("recordsTotal"), r.get("recordsFiltered"), flush=True)
    start += size
    if not r["data"] or start >= int(r["recordsFiltered"]) or start >= int(sys.argv[1] if len(sys.argv) > 1 else 1500):
        break
json.dump(rows, open("data/list.json", "w"), indent=0)
