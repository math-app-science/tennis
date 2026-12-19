name: Watch Funabashi Tennis Court

on:
  schedule:
    # 15分おきに実行（UTC時間指定）
    - cron: '*/15 * * * *'
  # 手動テスト実行ボタンを有効化
  workflow_dispatch:

jobs:
  check:
    runs-on: ubuntu-latest
    steps:
      - name: Checkout repository
        uses: actions/checkout@v4

      - name: Set up Python
        uses: actions/setup-python@v5
        with:
          python-version: '3.11'

      - name: Install dependencies
        run: |
          pip install -r requirements.txt
          playwright install chromium

      - name: Test Discord notification (manual run only)
        if: github.event_name == 'workflow_dispatch'
        env:
          DISCORD_WEBHOOK_URL: ${{ secrets.DISCORD_WEBHOOK_URL }}
        run: |
          python -c 'import os, requests; requests.post(os.environ["DISCORD_WEBHOOK_URL"], json={"content": "✅ テスト通知：GitHub ActionsからのDiscord通知は正常に連携できています！"})'

      - name: Run court checker
        env:
          DISCORD_WEBHOOK_URL: ${{ secrets.DISCORD_WEBHOOK_URL }}
        run: python check_court.py

      - name: Upload debug screenshot on failure
        if: failure()
        uses: actions/upload-artifact@v4
        with:
          name: debug-screenshot
          path: debug.png
