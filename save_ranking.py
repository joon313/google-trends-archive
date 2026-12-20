import json
import os
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timezone, timedelta
from email.utils import parsedate_to_datetime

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
    
    # 트렌드 시작 시각(KST 변환)
    pub_raw = item.findtext("pubDate", default="")
    pub_kst = ""
    if pub_raw:
        try:
            pub_kst = parsedate_to_datetime(pub_raw).astimezone(KST).strftime("%m-%d %H:%M")
        except Exception:
            pub_kst = pub_raw

    # 대표 관련 뉴스 1개 추출
    news_title = ""
    news_url = ""
    news_item = item.find("ht:news_item", namespaces=ns)
    if news_item is not None:
        news_title = (news_item.findtext("ht:news_item_title", default="", namespaces=ns) or "").strip()
        news_url = (news_item.findtext("ht:news_item_url", default="", namespaces=ns) or "").strip()
        # 마크다운 표가 깨지지 않도록 파이프(|) 및 줄바꿈 제거
        news_title = news_title.replace("|", " ").replace("\n", " ").strip()

    if title:
        ranking.append({
            "keyword": title,
            "traffic": traffic,
            "pub_time": pub_kst,
            "news_title": news_title,
            "news_url": news_url,
        })

# 1) 원본 데이터 누적 저장 (JSONL)
log_file = "google_trends_log.jsonl"
entry = {"time": now, "ranking": ranking}
with open(log_file, "a", encoding="utf-8") as f:
    f.write(json.dumps(entry, ensure_ascii=False) + "\n")

# 2) 전체 기록 불러와서 최근 20회만 README.md 표로 생성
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

# 최근 20회를 최신순으로 출력하되, 바로 이전 기록과 순위 비교
start_idx = max(0, len(entries) - 20)
for i in range(len(entries) - 1, start_idx - 1, -1):
    e = entries[i]
    prev_ranks = {}
    if i > 0:
        for p_idx, p_item in enumerate(entries[i - 1]["ranking"], start=1):
            prev_ranks[p_item["keyword"]] = p_idx

    md_lines.append(f"## 🕒 {e['time']}")
    md_lines.append("| 순위 | 변동 | 검색어 | 대략적 검색량 | 시작 시각 | 관련 뉴스 |")
    md_lines.append("| :---: | :---: | :--- | :---: | :---: | :--- |")

    for idx, item in enumerate(e["ranking"], start=1):
        kw = item["keyword"]
        if i == 0:
            change = "-"
        elif kw not in prev_ranks:
            change = "🆕"
        else:
            diff = prev_ranks[kw] - idx
            if diff > 0:
                change = f"▲{diff}"
            elif diff < 0:
                change = f"▼{abs(diff)}"
            else:
                change = "-"

        pub_time = item.get("pub_time", "-") or "-"
        news_title = item.get("news_title", "")
        news_url = item.get("news_url", "")
        if news_title and news_url:
            # 제목이 너무 길면 표 가독성을 위해 적당히 자름
            short_title = news_title if len(news_title) <= 28 else news_title[:28] + "…"
            news_cell = f"[{short_title}]({news_url})"
        else:
            news_cell = "-"

        md_lines.append(
            f"| {idx} | {change} | {kw} | {item['traffic']} | {pub_time} | {news_cell} |"
        )
    md_lines.append("")

with open("README.md", "w", encoding="utf-8") as f:
    f.write("\n".join(md_lines))

print(f"[{now}] saved {len(ranking)} items and updated README.md.")
