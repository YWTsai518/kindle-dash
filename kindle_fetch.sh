#!/bin/sh
# Kindle 端更新腳本（越獄後放到 Kindle 上執行）
# 路徑：/mnt/us/kindle_dash/kindle_fetch.sh
#
# 功能：從 GitHub 抓最新 dashboard.png → 存到 screensavers 資料夾
# 使用方式：KUAL 手動觸發，或設定為喚醒後自動執行

GITHUB_USER="你的帳號"       # ← 改成你的 GitHub username
GITHUB_REPO="kindle-dash"    # ← 改成你的 repo 名稱
RAW_URL="https://raw.githubusercontent.com/${GITHUB_USER}/${GITHUB_REPO}/main/dashboard.png"

DEST="/mnt/us/screensavers/dashboard.png"
TMP="/tmp/dashboard_new.png"
LOG="/mnt/us/kindle_dash/fetch.log"

echo "$(date '+%Y-%m-%d %H:%M') 開始更新..." >> "$LOG"

# 下載新圖
if wget -q -O "$TMP" "$RAW_URL" 2>> "$LOG"; then
    mv "$TMP" "$DEST"
    echo "$(date '+%Y-%m-%d %H:%M') ✓ 更新成功" >> "$LOG"
else
    echo "$(date '+%Y-%m-%d %H:%M') ✗ 下載失敗" >> "$LOG"
    rm -f "$TMP"
fi
