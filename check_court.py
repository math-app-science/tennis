import time
import random
import re
from playwright.sync_api import sync_playwright

HOST = "funayoyaku" + "." + "city.funabashi.chiba.jp"
TARGET_URL = f"https://{HOST}/web/"

def main():
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        context = browser.new_context(
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
            locale="ja-JP",
            timezone_id="Asia/Tokyo"
        )
        page = context.new_page()

        try:
            page.goto(TARGET_URL, wait_until="domcontentloaded", timeout=30000)
            time.sleep(random.uniform(1.0, 2.0))

            page.get_by_alt_text("施設の空き状況").first.click()
            page.wait_for_load_state("domcontentloaded")
            time.sleep(random.uniform(1.0, 2.0))

            page.get_by_alt_text("施設グループから").first.click()
            page.wait_for_load_state("domcontentloaded")
            time.sleep(random.uniform(1.0, 2.0))

            page.get_by_text("体育施設", exact=True).first.click()
            page.wait_for_load_state("domcontentloaded")
            time.sleep(random.uniform(1.0, 2.0))

            page.get_by_text("高根木戸近隣公園", exact=True).first.click()
            page.wait_for_load_state("domcontentloaded")
            time.sleep(random.uniform(1.5, 2.5))

            # 「次の月」をクリックして2027年1月を表示
            page.get_by_alt_text("次の月").first.click()
            page.wait_for_load_state("domcontentloaded")
            time.sleep(random.uniform(1.5, 2.5))

            # 「一部空き」になっている29日のセルをクリックして時間割画面の構造を確認
            day29_cell = page.locator("td").filter(has_text=re.compile(r"^29日")).first
            print("29日セル内のHTML:", day29_cell.inner_html())
            day29_cell.locator("a").first.click()
            page.wait_for_load_state("domcontentloaded")
            time.sleep(random.uniform(1.5, 2.5))

            print("=== 詳細画面タイトル:", page.title())
            for idx, tr in enumerate(page.locator("table tr").all()):
                txt = tr.inner_text().strip().replace("\n", " | ")
                alts = [img.get_attribute("alt") for img in tr.locator("img").all() if img.get_attribute("alt")]
                if any(k in txt for k in ["コート", "面", "9:00", "09:00", "時", "空き", "予約"]) or any(k in str(alts) for k in ["空き", "予約"]):
                    print(f"Row {idx}: text=[{txt}] imgs={alts}")

        except Exception as e:
            print(f"実行エラー: {e}")
        finally:
            browser.close()

if __name__ == "__main__":
    main()
