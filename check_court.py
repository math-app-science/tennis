import time
import random
from playwright.sync_api import sync_playwright

HOST = "funayoyaku" + "." + "city.funabashi.chiba.jp"
TARGET_URL = f"https://{HOST}/web/"

def dump_page_info(page, step_name: str):
    print(f"\n=== [{step_name}] タイトル: {page.title()} ===")
    print(page.inner_text("body")[:1200])
    print(f"--- [{step_name}] クリック要素 ---")
    ignore_alts = ["loading", "本文へスキップ", "案内", "ここから本文です", "終了", "もどる", "ここからパンくずリスト", "現在位置", "パンくずリストここまで"]
    for el in page.locator("a, button, input[type='button'], input[type='submit'], img[alt]").all():
        tag = el.evaluate("e => e.tagName")
        txt = el.inner_text().strip().replace("\n", " ")
        alt = el.get_attribute("alt") or ""
        val = el.get_attribute("value") or ""
        if any([txt, alt, val]) and alt not in ignore_alts:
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
            # 1. トップページ
            page.goto(TARGET_URL, wait_until="domcontentloaded", timeout=30000)
            time.sleep(random.uniform(1.0, 2.0))

            # 2. 「施設の空き状況」
            page.get_by_alt_text("施設の空き状況").first.click()
            page.wait_for_load_state("domcontentloaded")
            time.sleep(random.uniform(1.0, 2.0))

            # 3. 「施設グループから」
            page.get_by_alt_text("施設グループから").first.click()
            page.wait_for_load_state("domcontentloaded")
            time.sleep(random.uniform(1.0, 2.0))

            # 4. 「体育施設」をクリック
            page.get_by_role("link", name="体育施設").first.click()
            page.wait_for_load_state("domcontentloaded")
            time.sleep(random.uniform(1.5, 2.5))
            dump_page_info(page, "体育施設クリック後（館一覧）")

            # 5. 「高根木戸」を含むリンクがあればクリックして一ヶ月検索結果へ
            takane = page.get_by_role("link", name="高根木戸")
            if takane.count() > 0:
                takane.first.click()
                page.wait_for_load_state("domcontentloaded")
                time.sleep(random.uniform(1.5, 2.5))
                dump_page_info(page, "高根木戸クリック後（一ヶ月検索結果）")

        except Exception as e:
            print(f"実行エラー: {e}")
            dump_page_info(page, "エラー時点")
        finally:
            browser.close()

if __name__ == "__main__":
    main()
