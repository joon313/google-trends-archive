import json
from datetime import datetime, timezone, timedelta
from playwright.sync_api import sync_playwright

KST = timezone(timedelta(hours=9))
now = datetime.now(KST).strftime("%Y-%m-%d %H:%M:%S")

def fetch_namu_ranking():
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        context = browser.new_context(
            user_agent=(
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                "AppleWebKit/537.36 (KHTML, like Gecko) "
                "Chrome/131.0.0.0 Safari/537.36"
            ),
            locale="ko-KR",
            viewport={"width": 1280, "height": 800},
        )
        page = context.new_page()

        page.goto("https://namu.wiki", wait_until="domcontentloaded", timeout=30000)
        page.wait_for_timeout(5000)  # JS 렌더링 및 Cloudflare 체크 통과 대기

        ranking = page.evaluate("""() => {
            const headings = Array.from(document.querySelectorAll('*'))
                .filter(el => el.children.length === 0 && /실시간 검색어/.test(el.textContent || ''));
            for (const h of headings) {
                let box = h.parentElement;
                for (let i = 0; i < 4 && box; i++) {
                    const links = Array.from(box.querySelectorAll('a'))
                        .map(a => a.innerText.trim())
                        .filter(t => t.length > 0 && t.length <= 40);
                    if (links.length >= 5) return links.slice(0, 10);
                    box = box.parentElement;
                }
            }
            return [];
        }""")

        if not ranking:
            title = page.title()
            print(f"[경고] 실검 추출 실패. 현재 페이지 제목: {title}")
            snippet = page.inner_text("body")[:300].replace("\n", " ")
            print(f"[페이지 일부]: {snippet}")

        browser.close()
        return ranking

ranking = fetch_namu_ranking()

if ranking:
    entry = {"time": now, "ranking": ranking}
    with open("namu_ranking_log.jsonl", "a", encoding="utf-8") as f:
        f.write(json.dumps(entry, ensure_ascii=False) + "\n")
    print(f"[{now}] saved: {ranking}")
else:
    raise RuntimeError("실시간 검색어 목록을 가져오지 못했습니다.")
