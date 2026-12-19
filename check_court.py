import os
import re
import requests
from playwright.sync_api import sync_playwright

WEBHOOK_URL = os.environ.get("DISCORD_WEBHOOK_URL")
HOST = "funayoyaku" + "." + "city.funabashi.chiba.jp"
TARGET_URL = f"https://{HOST}/web/"

FACILITY_KEYWORD = "高根木戸"
TARGET_YEAR = "2027"
TARGET_MONTH = "1"
TARGET_DAY = "30"


def send_discord(text: str):
    if not WEBHOOK_URL:
        print("DISCORD_WEBHOOK_URL が未設定です")
        return
    res = requests.post(WEBHOOK_URL, json={"content": text}, timeout=10)
    print(f"Discord送信結果: {res.status_code}")


def dump_page_info(page, step_name: str):
    print(f"\n=== [{step_name}] 現在のタイトル: {page.title()} ===")
    print(page.inner_text("body")[:800])
    print(f"--- [{step_name}] クリック要素一覧 ---")
    for el in page.locator("a, button, input[type='button'], input[type='submit'], img[alt]").all():
        tag = el.evaluate("e => e.tagName")
        txt = el.inner_text().strip().replace("\n", " ")
        alt = el.get_attribute("alt") or ""
        val = el.get_attribute("value") or ""
        if any([txt, alt, val]) and alt not in ["loading", "本文へスキップ", "案内", "ここから本文です"]:
            print(f"  tag={tag} text={txt} alt={alt} value={val}")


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
            # 1. トップページへアクセス
            page.goto(TARGET_URL, wait_until="domcontentloaded", timeout=30000)
            page.wait_for_timeout(2000)

            # 2. 画像ボタン「施設の空き状況」をクリック
            page.get_by_alt_text("施設の空き状況").first.click()
            page.wait_for_timeout(3000)
            dump_page_info(page, "施設の空き状況クリック後")

            # 3. 施設分類または施設検索から「高根木戸近隣公園」へ進む
            # テキストまたは画像altで検索してクリック
            for keyword in ["体育施設", "屋外", "スポーツ", "テニス", "庭球場", FACILITY_KEYWORD]:
                loc_txt = page.get_by_text(keyword)
                loc_alt = page.get_by_alt_text(re.compile(keyword))
                if loc_txt.count() > 0:
                    print(f"テキスト '{keyword}' をクリック")
                    loc_txt.first.click()
                    page.wait_for_timeout(3000)
                    dump_page_info(page, f"{keyword}クリック後")
                elif loc_alt.count() > 0:
                    print(f"画像alt '{keyword}' をクリック")
                    loc_alt.first.click()
                    page.wait_for_timeout(3000)
                    dump_page_info(page, f"{keyword}クリック後")

                if FACILITY_KEYWORD in page.inner_text("body") and keyword != FACILITY_KEYWORD:
                    page.get_by_text(FACILITY_KEYWORD).first.click()
                    page.wait_for_timeout(3000)
                    dump_page_info(page, "高根木戸クリック後")
                    break

        except Exception as e:
            print(f"実行エラー: {e}")
            dump_page_info(page, "エラー発生時点")
            page.screenshot(path="debug.png")
            raise
        finally:
            browser.close()


if __name__ == "__main__":
    main()
