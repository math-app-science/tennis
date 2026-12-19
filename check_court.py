import os
import re
import requests
from playwright.sync_api import sync_playwright

# GitHub SecretsからDiscordのWebhook URLを取得
WEBHOOK_URL = os.environ.get("DISCORD_WEBHOOK_URL")
TARGET_URL = "https://funayoyaku.city.funabashi.chiba.jp/web/"

# 監視条件
FACILITY_KEYWORD = "高根木戸近隣公園"
TARGET_YEAR = "2027"
TARGET_MONTH = "1"
TARGET_DAY = "30"
TARGET_TIME = "9:00"  # 9:00〜11:00の枠

def send_discord(text: str):
    if not WEBHOOK_URL:
        print("DISCORD_WEBHOOK_URL が設定されていません")
        return
    res = requests.post(WEBHOOK_URL, json={"content": text}, timeout=10)
    print(f"Discord送信結果: {res.status_code}")

def main():
    with sync_playwright() as p:
        # 自治体システム側のBot検知を避けるためUser-Agentを指定
        browser = p.chromium.launch(headless=True)
        context = browser.new_context(
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
            locale="ja-JP",
            timezone_id="Asia/Tokyo"
        )
        page = context.new_page()

        try:
            # 1. トップページへアクセス
            page.goto(TARGET_URL, wait_until="networkidle", timeout=30000)

            # 2. ログインせず「施設の空き状況」をクリック
            page.get_by_text("施設の空き状況").first.click()
            page.wait_for_load_state("networkidle")

            # 3. 施設分類・施設名「高根木戸近隣公園」を選択
            # ※画面遷移構成に合わせてテキストリンクまたはボタンを順次クリック
            if page.get_by_text("屋外スポーツ").count() > 0:
                page.get_by_text("屋外スポーツ").first.click()
                page.wait_for_load_state("networkidle")
            elif page.get_by_text("体育施設").count() > 0:
                page.get_by_text("体育施設").first.click()
                page.wait_for_load_state("networkidle")

            page.get_by_text(FACILITY_KEYWORD).first.click()
            page.wait_for_load_state("networkidle")

            # テニスコート選択画面が出た場合
            if page.get_by_text("テニスコート").count() > 0:
                page.get_by_text("テニスコート").first.click()
                page.wait_for_load_state("networkidle")

            # 4. 2027年1月30日を選択
            # 月送りが必要な場合は「次月」をクリック
            for _ in range(3):
                body_text = page.inner_text("body")
                if f"{TARGET_YEAR}年{TARGET_MONTH}月" in body_text or f"{TARGET_YEAR}年0{TARGET_MONTH}月" in body_text:
                    break
                if page.get_by_text("次月").count() > 0:
                    page.get_by_text("次月").first.click()
                    page.wait_for_load_state("networkidle")

            # カレンダーから「30」日をクリック
            page.get_by_role("link", name=re.compile(rf"^{TARGET_DAY}$")).first.click()
            page.wait_for_load_state("networkidle")

            # 5. 時間割テーブルから「9:00〜11:00」の空き（○ や 空き 表示）を判定
            # テーブルの各行（コートA, B, Cなど）を確認
            rows = page.locator("table tr").all()
            available_courts = []

            for row in rows:
                row_text = row.inner_text()
                if "コート" in row_text or "面" in row_text:
                    # 該当時間帯のセルまたは行内に「○」「空き」「予約可」が含まれるか確認
                    # ※実際のセル位置（9:00〜11:00列）に合わせて調整可能
                    cells = row.locator("td, th").all()
                    for idx, cell in enumerate(cells):
                        cell_text = cell.inner_text().strip()
                        alt_texts = [img.get_attribute("alt") or "" for img in cell.locator("img").all()]
                        combined = cell_text + " ".join(alt_texts)
                        if any(k in combined for k in ["○", "空き", "予約可"]):
                            # 1列目（9:00〜11:00枠）かどうかを判定
                            if idx == 1:
                                court_name = cells[0].inner_text().strip().replace("\n", " ")
                                available_courts.append(court_name)

            if available_courts:
                courts_str = "、".join(available_courts)
                msg = (
                    f"🎾 **テニスコートに空きが出ました！**\n"
                    f"・施設：{FACILITY_KEYWORD}\n"
                    f"・日時：2027年1月30日(土) 9:00〜11:00\n"
                    f"・空き枠：{courts_str}\n"
                    f"・予約ページ：{TARGET_URL}"
                )
                send_discord(msg)
            else:
                print("2027/1/30 9:00〜11:00 の空きはありませんでした。")

        except Exception as e:
            print(f"実行エラー: {e}")
            # 画面構造のズレを確認したい場合はスクリーンショットを保存
            page.screenshot(path="debug.png")
            raise
        finally:
            browser.close()

if __name__ == "__main__":
    main()
