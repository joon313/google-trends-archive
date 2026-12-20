import json
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timezone, timedelta

URL = "https://trends.google.com/trending/rss?geo=KR"
KST = timezone(timedelta(hours=9))
now = datetime.now(KST).strftime("%Y-%m-%d %H:%M:%S")

req = urllib.request.Request(
    URL,
    headers={"User-Agent": "Mozilla/5.0"}
)

with urllib.request.urlopen(req, timeout=15) as res:
    xml_data = res.read()

root = ET.fromstring(xml_data)
ns = {"ht": "https://trends.google.com/trending/rss"}

ranking = []
for item in root.findall("./channel/item"):
    title = item.findtext("title")
    traffic = item.findtext("ht:approx_traffic", default="", namespaces=ns)
    if title:
        ranking.append({"keyword": title, "traffic": traffic})

entry = {"time": now, "ranking": ranking}

with open("google_trends_log.jsonl", "a", encoding="utf-8") as f:
    f.write(json.dumps(entry, ensure_ascii=False) + "\n")

print(f"[{now}] saved {len(ranking)} items.")
