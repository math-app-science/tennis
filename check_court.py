import socket
from playwright.sync_api import sync_playwright

# 船橋市生涯学習施設予約管理システムの正しいURL
HOST = "funayoyaku" + "." + "city.funabashi.chiba.jp"
TARGET_URL = f"https://{HOST}/web/"

def main():
    print(f"接続先URL: {TARGET_URL}")
    try:
        ip = socket.gethostbyname(HOST)
        print(f"DNS解決成功: {HOST} -> {ip}")
    except Exception as dns_err:
        print(f"DNS解決エラー: {dns_err}")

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
            page.wait_for_timeout(3000)

            print("=== 現在のURL ===")
            print(page.url)

            print("=== ページタイトル ===")
            print(page.title())

            print("=== 画面のテキスト一覧 ===")
            print(page.inner_text("body"))

            print("=== クリック可能な要素(リンク/ボタン/画像alt) ===")
            elements = page.locator("a, button, input[type='button'], input[type='submit'], img").all()
            for el in elements:
                tag = el.evaluate("e => e.tagName")
                txt = el.inner_text().strip().replace("\n", " ")
                alt = el.get_attribute("alt") or ""
                val = el.get_attribute("value") or ""
                href = el.get_attribute("href") or ""
                if any([txt, alt, val]):
                    print(f"tag={tag} text={txt} alt={alt} value={val} href={href}")

            if len(page.frames) > 1:
                print(f"=== フレーム数: {len(page.frames)} ===")
                for idx, frame in enumerate(page.frames):
                    print(f"--- Frame {idx}: {frame.url} ---")
                    try:
                        print(frame.inner_text("body")[:500])
                    except Exception as fe:
                        print(f"フレーム読み取りスキップ: {fe}")

        except Exception as e:
            print(f"エラー発生: {e}")
        finally:
            browser.close()

if __name__ == "__main__":
    main()
