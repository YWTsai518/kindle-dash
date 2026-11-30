# Kindle Paperwhite 3 資訊看板

每 30 分鐘自動更新的 Kindle 待機畫面。  
GitHub Actions 產生圖片 → 存在 repo → Kindle 透過 WiFi 抓取。

---

## 包含功能
- 🕐 大字時鐘 + 日期
- 🌤 台北即時天氣 + 5 日預報（open-meteo，免費無需 API key）
- 📅 Google Calendar 今日行程（選用）
- 📖 KOReader 閱讀進度（選用，需越獄）
- 💬 每日中文金句（循環 30 句）

---

## 設定步驟

### 1. Fork / 建立 repo

將這個 repo clone 或 fork 到你的 GitHub 帳號。

### 2. 設定 Google Calendar（選用）

1. 開啟 [Google Calendar](https://calendar.google.com) → 設定
2. 找到你的日曆 → **整合** → 複製「私人位址（iCal 格式）」
3. 在 GitHub repo 頁面 → **Settings → Secrets and variables → Actions**
4. 新增 secret：
   - 名稱：`GCAL_ICAL_URL`
   - 值：貼上 iCal URL

> 若不設定此 secret，行事曆區塊會自動隱藏。

### 3. 啟用 GitHub Actions

- 進入 repo 的 **Actions** 頁籤
- 若出現「Workflow disabled」，點選 **Enable**
- 點選 **Run workflow** 手動觸發一次，確認能正常產生 `dashboard.png`

### 4. 取得圖片 URL

圖片固定在：
```
https://raw.githubusercontent.com/你的帳號/kindle-dash/main/dashboard.png
```

### 5. Kindle 端設定（需越獄）

越獄後：

1. 把 `kindle_fetch.sh` 複製到 `/mnt/us/kindle_dash/`
2. 編輯腳本，填入你的 GitHub username 和 repo 名稱
3. 安裝 Custom Screensaver patch（MRPI）
4. 透過 KUAL 手動執行，或設定為自動喚醒後執行

---

## 本地測試

```bash
pip install -r requirements.txt
sudo apt install fonts-noto-cjk   # Ubuntu/Debian

# 純離線測試（無天氣）
python generate_dash.py --offline

# 含天氣
python generate_dash.py

# 含行事曆
GCAL_ICAL_URL="你的 iCal URL" python generate_dash.py
```

---

## 自訂

| 項目 | 位置 |
|------|------|
| 金句清單 | `generate_dash.py` → `QUOTES` |
| 城市座標 | `generate_dash.py` → `LAT`, `LON` |
| 更新頻率 | `.github/workflows/dashboard.yml` → `cron` |
| 字體大小 | `generate_dash.py` → `generate()` 函式內各 `lf(...)` |
