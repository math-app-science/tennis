import calendar
import os
import re
from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo
import requests
from playwright.sync_api import sync_playwright

WEBHOOK_URL = os.environ.get("DISCORD_WEBHOOK_URL")
TARGET_URL = "https://funayoyaku.city.funabashi.chiba.jp/web/"

FACILITY_KEYWORD = "高根木戸近隣公園"
DISCORD_MAX_LEN = 1900
AVAILABLE_KEYWORDS = ("○", "空き", "予約可")


def send_discord(text: str):
    if not WEBHOOK_URL:
        print("DISCORD_WEBHOOK_URL が設定されていません")
        return

    chunks = []
    current = ""
    for line in text.splitlines(keepends=True):
        if len(current) + len(line) > DISCORD_MAX_LEN:
            chunks.append(current)
            current = line
        else:
            current += line
    if current:
        chunks.append(current)

    for i, chunk in enumerate(chunks, start=1):
        res = requests.post(WEBHOOK_URL, json={"content": chunk}, timeout=15)
        print(f"Discord送信結果 ({i}/{len(chunks)}): {res.status_code}")


def get_current_and_next_month_weekends(
    start_date: date,
) -> tuple[dict[tuple[int, int], list[date]], date]:
    next_year = start_date.year + (1 if start_date.month == 12 else 0)
    next_month = 1 if start_date.month == 12 else start_date.month + 1
    target_months = {(start_date.year, start_date.month), (next_year, next_month)}

    last_day = calendar.monthrange(next_year, next_month)[1]
    end_date = date(next_year, next_month, last_day)

    grouped: dict[tuple[int, int], list[date]] = {}
    cur = start_date
    while cur <= end_date:
        if (cur.year, cur.month) in target_months and cur.weekday() in (5, 6):
            grouped.setdefault((cur.year, cur.month), []).append(cur)
        cur += timedelta(days=1)
    return grouped, end_date


def navigate_to_facility_top(page):
    page.goto(TARGET_URL, wait_until="networkidle", timeout=30000)
    page.get_by_text("施設の空き状況").first.click()
    page.wait_for_load_state("networkidle")

    for label in ("屋外スポーツ", "体育施設"):
        if page.get_by_text(label).count() > 0:
            page.get_by_text(label).first.click()
            page.wait_for_load_state("networkidle")
            break

    page.get_by_text(FACILITY_KEYWORD).first.click()
    page.wait_for_load_state("networkidle")

    if page.get_by_text("テニスコート").count() > 0:
        page.get_by_text("テニスコート").first.click()
        page.wait_for_load_state("networkidle")


def move_calendar_to_month(page, year: int, month: int, max_clicks: int = 12) -> bool:
    patterns = [f"{year}年{month}月", f"{year}年{month:02d}月"]
    for _ in range(max_clicks):
        body_text = page.inner_text("body")
        if any(p in body_text for p in patterns):
            return True
        if page.get_by_text("次月").count() > 0:
            page.get_by_text("次月").first.click()
            page.wait_for_load_state("networkidle")
        else:
            break
    return False


def extract_available_slots_for_day(page) -> list[tuple[str, str]]:
    """返り値: [(コート名, 時間帯ラベル), ...]"""
    slots: list[tuple[str, str]] = []
    tables = page.locator("table").all()

    for table in tables:
        rows = table.locator("tr").all()
        if len(rows) < 2:
            continue

        header_map: dict[int, str] = {}
        header_row_index = -1
        for r_idx, row in enumerate(rows):
            cells = row.locator("th, td").all()
            texts = [c.inner_text().strip().replace("\n", " ") for c in cells]
            matched = {
                c_idx: t for c_idx, t in enumerate(texts)
                if re.search(r"\d{1,2}:\d{2}", t)
            }
            if matched:
                header_map = matched
                header_row_index = r_idx
                break

        if not header_map:
            continue

        for r_idx, row in enumerate(rows):
            if r_idx <= header_row_index:
                continue
            cells = row.locator("th, td").all()
            if not cells:
                continue

            row_label = cells[0].inner_text().strip().replace("\n", " ")
            if not any(k in row_label for k in ("コート", "面")):
                continue

            for c_idx, time_label in header_map.items():
                if c_idx >= len(cells):
                    continue
                cell = cells[c_idx]
                cell_text = cell.inner_text().strip()
                alt_texts = [
                    (img.get_attribute("alt") or "")
                    for img in cell.locator("img").all()
                ]
                combined = f"{cell_text} {' '.join(alt_texts)}"
                if any(k in combined for k in AVAILABLE_KEYWORDS):
                    slots.append((row_label, time_label))

    return slots


def main():
    today = datetime.now(ZoneInfo("Asia/Tokyo")).date()
    weekend_by_month, end_date = get_current_and_next_month_weekends(today)
    findings: list[str] = []

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        context = browser.new_context(
            user_agent=(
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                "AppleWebKit/537.36 (KHTML, like Gecko) "
                "Chrome/131.0.0.0 Safari/537.36"
            ),
            locale="ja-JP",
            timezone_id="Asia/Tokyo",
        )
        page = context.new_page()

        try:
            for (year, month), dates in weekend_by_month.items():
                for d in dates:
                    navigate_to_facility_top(page)
                    if not move_calendar_to_month(page, year, month):
                        print(f"{year}/{month} のカレンダーへ移動できませんでした")
                        continue

                    day_link = page.get_by_role("link", name=re.compile(rf"^{d.day}$"))
                    if day_link.count() == 0:
                        continue
                    day_link.first.click()
                    page.wait_for_load_state("networkidle")

                    day_slots = extract_available_slots_for_day(page)
                    weekday_jp = ["月", "火", "水", "木", "金", "土", "日"][d.weekday()]
                    for court_name, time_label in day_slots:
                        findings.append(
                            f"- {d.strftime('%Y/%m/%d')}({weekday_jp}) {time_label} : {court_name}"
                        )

            if findings:
                msg = (
                    f"🎾 **テニスコート空き枠通知（今月・来月の土日・全時間帯）**\n"
                    f"・施設：{FACILITY_KEYWORD}\n"
                    f"・対象期間：{today} 〜 {end_date}\n"
                    + "\n".join(findings)
                    + f"\n・予約ページ：{TARGET_URL}"
                )
                send_discord(msg)
            else:
                print("今月・来月の土日・全時間帯に空きはありませんでした。")

        except Exception as e:
            print(f"実行エラー: {e}")
            page.screenshot(path="debug.png")
            raise
        finally:
            browser.close()


if __name__ == "__main__":
    main()
