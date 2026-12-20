import json
import os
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

# 1) 원본 데이터 누적 저장 (JSONL)
log_file = "google_trends_log.jsonl"
entry = {"time": now, "ranking": ranking}
with open(log_file, "a", encoding="utf-8") as f:
    f.write(json.dumps(entry, ensure_ascii=False) + "\n")

# 2) 최근 기록을 표로 읽기 쉽게 README.md 생성 (최근 20회만 표시)
entries = []
if os.path.exists(log_file):
    with open(log_file, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                entries.append(json.loads(line))

md_lines = [
    "# 📈 Google 트렌드 한국 급상승 검색어 아카이브",
    "",
    f"> 마지막 업데이트: **{now} (KST)**",
    "",
]

for e in reversed(entries[-20:]):
    md_lines.append(f"## 🕒 {e['time']}")
    md_lines.append("| 순위 | 검색어 | 대략적 검색량 |")
    md_lines.append("| :---: | :--- | :---: |")
    for idx, item in enumerate(e["ranking"], start=1):
        md_lines.append(f"| {idx} | {item['keyword']} | {item['traffic']} |")
    md_lines.append("")

with open("README.md", "w", encoding="utf-8") as f:
    f.write("\n".join(md_lines))

print(f"[{now}] saved {len(ranking)} items and updated README.md.")
