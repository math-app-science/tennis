import os
import re
import time
import random
import requests
from playwright.sync_api import sync_playwright

# GitHub SecretsからDiscordのWebhook URLを取得
WEBHOOK_URL = os.environ.get("DISCORD_WEBHOOK_URL")

HOST = "funayoyaku" + "." + "city.funabashi.chiba.jp"
TARGET_URL = f"https://{HOST}/web/"

FACILITY_NAME = "高根木戸近隣公園"
TARGET_YEAR = "2027"
TARGET_MONTH = "1"
TARGET_DAY = "30"


def send_discord(text: str):
    if not WEBHOOK_URL:
        print("エラー: DISCORD_WEBHOOK_URL が設定されていません。")
        return
    res = requests.post(WEBHOOK_URL, json={"content": text}, timeout=10)
    print(f"Discord通知送信完了 (status: {res.status_code})")


def human_sleep(min_sec=1.2, max_sec=2.8):
    time.sleep(random.uniform(min_sec, max_sec))


def main():
    # 定期実行のタイミングを少しずらす（0〜20秒のランダム待機）
    time.sleep(random.uniform(0, 20))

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
            human_sleep()

            # 2. 「施設の空き状況」をクリック
            page.get_by_alt_text("施設の空き状況").first.click()
            page.wait_for_load_state("domcontentloaded")
            human_sleep()

            # 3. 「施設グループから」をクリック
            page.get_by_alt_text("施設グループから").first.click()
            page.wait_for_load_state("domcontentloaded")
            human_sleep()

            # 4. 「体育施設」を選択
            page.get_by_text("体育施設", exact=True).first.click()
            page.wait_for_load_state("domcontentloaded")
            human_sleep()

            # 5. 「高根木戸近隣公園」を選択
            page.get_by_text(FACILITY_NAME, exact=True).first.click()
            page.wait_for_load_state("domcontentloaded")
            human_sleep()

            # 6. 2027年1月のカレンダーが表示されるまで「次の月」をクリック（最大2回）
            for _ in range(2):
                body_text = page.inner_text("body")
                if f"{TARGET_YEAR}年{TARGET_MONTH}月" in body_text:
                    break
                if page.get_by_alt_text("次の月").count() > 0:
                    page.get_by_alt_text("次の月").first.click()
                    page.wait_for_load_state("domcontentloaded")
                    human_sleep()

            # 7. 「30日」のセルを確認（リンク<a>がなければ空きゼロなのでここで終了）
            day_cell = page.locator("td").filter(has_text=re.compile(rf"^{TARGET_DAY}日")).first
            day_link = day_cell.locator("a")

            if day_link.count() == 0:
                print(f"{TARGET_YEAR}年{TARGET_MONTH}月{TARGET_DAY}日: 全時間帯で空きなし（カレンダー確認のみ完了）")
                return

            # 空きがある場合のみ詳細画面（時間割表）を開く
            print(f"{TARGET_YEAR}年{TARGET_MONTH}月{TARGET_DAY}日: 空きマーク検知！時間帯を確認します...")
            day_link.first.click()
            page.wait_for_load_state("domcontentloaded")
            human_sleep()

            # 8. 各コート行の1枠目（9:00〜11:00）が「空き」になっているか判定
            available_courts = []
            for tr in page.locator("table tr").all():
                cells = tr.locator("td, th").all()
                if len(cells) >= 2:
                    court_label = cells[0].inner_text().strip().replace("\n", "")
                    if "庭球場" in court_label or "コート" in court_label:
                        # cells[1] が 9時〜11時の枠
                        first_slot_imgs = [
                            img.get_attribute("alt") or ""
                            for img in cells[1].locator("img").all()
                        ]
                        if "空き" in first_slot_imgs:
                            available_courts.append(court_label)

            if available_courts:
                courts_str = "、".join(available_courts)
                msg = (
                    f"🎾 **テニスコートに空きが出ました！**\n"
                    f"・施設：{FACILITY_NAME}\n"
                    f"・日時：{TARGET_YEAR}年{TARGET_MONTH}月{TARGET_DAY}日(土) 9:00〜11:00\n"
                    f"・空き枠：**{courts_str}**\n"
                    f"・予約ページ：{TARGET_URL}"
                )
                print(msg)
                send_discord(msg)
            else:
                print(f"{TARGET_YEAR}年{TARGET_MONTH}月{TARGET_DAY}日: 他の時間帯には空きがありますが、9:00〜11:00は埋まっています。")

        except Exception as e:
            print(f"実行エラー: {e}")
            page.screenshot(path="debug.png")
            raise
        finally:
            browser.close()


if __name__ == "__main__":
    main()
