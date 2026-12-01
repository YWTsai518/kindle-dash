#!/usr/bin/env python3
"""
Kindle Paperwhite 2 資訊看板產生器
支援：時鐘、天氣、Google Calendar、KOReader 進度、每日金句
"""

import argparse
import datetime
import os
import sys
import zoneinfo

import requests
from PIL import Image, ImageDraw, ImageFont

# ── 設定 ──────────────────────────────────────────────────────────────────
TZ      = zoneinfo.ZoneInfo("Asia/Taipei")
LAT     = 25.0330
LON     = 121.5654
W, H    = 758, 1024
BG      = 255
FG      = 0
GRAY    = 100       # E-ink 要夠深才看得到
MARGIN  = 45

# 字體（GitHub Actions 安裝 fonts-noto-cjk 後的路徑）
FONT_SANS_REG  = "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc"
FONT_SANS_BOLD = "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc"
FONT_SERIF_REG = "/usr/share/fonts/opentype/noto/NotoSerifCJK-Regular.ttc"
FONT_SERIF_BOLD= "/usr/share/fonts/opentype/noto/NotoSerifCJK-Bold.ttc"

WEEKDAY_ZH = ["一","二","三","四","五","六","日"]

WMO_MAP = {
    0:("晴天","晴"),   1:("晴時多雲","晴雲"), 2:("多雲時晴","多雲"),
    3:("陰天","陰"),  45:("霧","霧"),        48:("霧淞","霧"),
    51:("毛毛雨","小雨"),53:("毛毛雨","小雨"),55:("毛毛雨","小雨"),
    61:("小雨","小雨"),63:("中雨","中雨"),    65:("大雨","大雨"),
    71:("小雪","雪"),  73:("中雪","雪"),      75:("大雪","雪"),
    80:("陣雨","陣雨"),81:("陣雨","陣雨"),   82:("大陣雨","陣雨"),
    95:("雷雨","雷雨"),96:("雷雨冰雹","雷雨"),99:("雷雨冰雹","雷雨"),
}

QUOTES = [
    ("千里之行，始於足下。", "老子《道德經》"),
    ("學而時習之，不亦說乎？", "《論語》"),
    ("天行健，君子以自強不息。", "《周易》"),
    ("路漫漫其修遠兮，吾將上下而求索。", "屈原《離騷》"),
    ("不積跬步，無以至千里。", "荀子《勸學》"),
    ("知之者不如好之者，好之者不如樂之者。", "《論語》"),
    ("己所不欲，勿施於人。", "《論語》"),
    ("窮則獨善其身，達則兼善天下。", "孟子"),
    ("不以物喜，不以己悲。", "范仲淹《岳陽樓記》"),
    ("有志者，事竟成。", "《後漢書》"),
    ("讀書破萬卷，下筆如有神。", "杜甫"),
    ("少壯不努力，老大徒傷悲。", "《長歌行》"),
    ("吾生也有涯，而知也無涯。", "莊子"),
    ("勝人者有力，自勝者強。", "老子《道德經》"),
    ("生於憂患，死於安樂。", "孟子"),
    ("人生自古誰無死，留取丹心照汗青。", "文天祥"),
    ("山重水複疑無路，柳暗花明又一村。", "陸游"),
    ("莫道桑榆晚，為霞尚滿天。", "劉禹錫"),
    ("紙上得來終覺淺，絕知此事要躬行。", "陸游"),
    ("問渠那得清如許？為有源頭活水來。", "朱熹"),
    ("人有悲歡離合，月有陰晴圓缺。", "蘇軾《水調歌頭》"),
    ("天生我材必有用，千金散盡還復來。", "李白"),
    ("採菊東籬下，悠然見南山。", "陶淵明"),
    ("長風破浪會有時，直掛雲帆濟滄海。", "李白"),
    ("海內存知己，天涯若比鄰。", "王勃"),
    ("春風得意馬蹄疾，一日看盡長安花。", "孟郊"),
    ("抽刀斷水水更流，舉杯消愁愁更愁。", "李白"),
    ("安得廣廈千萬間，大庇天下寒士俱歡顏。", "杜甫"),
    ("橫看成嶺側成峰，遠近高低各不同。", "蘇軾"),
    ("莫愁前路無知己，天下誰人不識君。", "高適"),
]


# ── 工具函式 ──────────────────────────────────────────────────────────────
def lf(path, size, fallback=None):
    """載入字體，失敗時用 fallback 或預設字體"""
    for p in ([path] + ([fallback] if fallback else [])):
        try:
            return ImageFont.truetype(p, size)
        except Exception:
            pass
    return ImageFont.load_default()


def tw(draw, text, font):
    b = draw.textbbox((0, 0), text, font=font)
    return b[2] - b[0]


def cx_text(draw, y, text, font, color=FG):
    draw.text(((W - tw(draw, text, font)) / 2, y), text, font=font, fill=color)


def hline(draw, y, width=2):
    draw.line([(MARGIN, y), (W - MARGIN, y)], fill=FG, width=width)


def draw_weather_icon(draw, x, y, size, code):
    """用幾何圖形畫天氣圖示（避免 emoji 破圖）"""
    desc, _ = WMO_MAP.get(code, ("未知", "?"))
    cx2, cy2 = x + size // 2, y + size // 2
    r = size // 2 - 4

    if code == 0:                         # 太陽
        draw.ellipse([cx2-r, cy2-r, cx2+r, cy2+r], outline=FG, width=3)
        for angle in range(0, 360, 45):
            import math
            ax = math.cos(math.radians(angle))
            ay = math.sin(math.radians(angle))
            draw.line([
                (cx2 + ax*(r+4), cy2 + ay*(r+4)),
                (cx2 + ax*(r+14), cy2 + ay*(r+14))
            ], fill=FG, width=3)
    elif code in (1, 2):                  # 半雲
        cr = int(r * 0.7)
        draw.ellipse([cx2-cr, cy2-cr, cx2+cr, cy2+cr], outline=FG, width=3)
        draw.ellipse([cx2-r, cy2, cx2+r, cy2+r*2-4], outline=FG, fill=BG, width=3)
        draw.rectangle([cx2-r, cy2+r-2, cx2+r, cy2+r*2], fill=BG)
    elif code == 3:                       # 陰天（雲）
        draw.ellipse([cx2-r, cy2-4, cx2+r, cy2+r*2-8], outline=FG, width=3)
    elif code in (61,63,65,80,81,82):     # 雨
        draw.ellipse([cx2-r, cy2-r//2, cx2+r, cy2+r], outline=FG, width=3)
        for i in range(-2, 3):
            lx = cx2 + i * (r // 2)
            draw.line([(lx, cy2+r+4), (lx-6, cy2+r+18)], fill=FG, width=3)
    elif code in (71,73,75):              # 雪
        for i in range(-1, 2):
            draw.line([(cx2 + i*r//2, cy2+r+4), (cx2 + i*r//2, cy2+r+16)],
                      fill=FG, width=3)
    elif code in (95,96,99):             # 雷
        pts = [(cx2, cy2-r), (cx2-8, cy2+8), (cx2+4, cy2+8), (cx2-8, cy2+r+10)]
        for i in range(len(pts)-1):
            draw.line([pts[i], pts[i+1]], fill=FG, width=4)
    else:                                 # 其他：問號
        draw.text((cx2-10, cy2-15), "?", font=lf(FONT_SANS_BOLD, 25), fill=FG)


# ── 資料取得 ──────────────────────────────────────────────────────────────
def get_weather():
    url = (
        "https://api.open-meteo.com/v1/forecast"
        f"?latitude={LAT}&longitude={LON}"
        "&current=temperature_2m,weather_code"
        "&daily=weather_code,temperature_2m_max,temperature_2m_min,precipitation_probability_max"
        "&timezone=Asia%2FTaipei&forecast_days=6"
    )
    try:
        r = requests.get(url, timeout=10)
        r.raise_for_status()
        d = r.json()
        cur = d["current"]
        dl  = d["daily"]
        code = cur.get("weather_code", 0)
        desc, _ = WMO_MAP.get(code, ("未知", "?"))
        fc = []
        for i in range(1, 6):
            dc = dl["weather_code"][i]
            fc.append({
                "date": dl["time"][i],
                "hi":   int(round(dl["temperature_2m_max"][i])),
                "lo":   int(round(dl["temperature_2m_min"][i])),
                "rain": int(dl["precipitation_probability_max"][i] or 0),
                "code": dc,
            })
        return {
            "temp":  int(round(cur["temperature_2m"])),
            "code":  code,
            "desc":  desc,
            "hi":    int(round(dl["temperature_2m_max"][0])),
            "lo":    int(round(dl["temperature_2m_min"][0])),
            "rain":  int(dl["precipitation_probability_max"][0] or 0),
            "fc":    fc,
        }
    except Exception as e:
        print(f"[weather] {e}", file=sys.stderr)
        return None


def get_calendar_events(ical_url: str, max_events: int = 4):
    """從 Google Calendar iCal URL 取得今日行程"""
    try:
        from icalendar import Calendar
        from dateutil.rrule import rruleset, rrulestr
        import dateutil.parser

        r = requests.get(ical_url, timeout=15)
        r.raise_for_status()
        cal = Calendar.from_ical(r.content)

        now_tz  = datetime.datetime.now(tz=TZ)
        today   = now_tz.date()
        events  = []

        for comp in cal.walk():
            if comp.name != "VEVENT":
                continue
            try:
                dtstart = comp.get("DTSTART").dt
                dtend   = comp.get("DTEND").dt   if comp.get("DTEND")   else None
                summary = str(comp.get("SUMMARY", "（無標題）"))

                # 轉換為 date/datetime
                if isinstance(dtstart, datetime.date) and not isinstance(dtstart, datetime.datetime):
                    # 全天事件
                    if dtstart == today:
                        events.append({"time": "全天", "title": summary})
                else:
                    if hasattr(dtstart, "tzinfo") and dtstart.tzinfo:
                        dtstart = dtstart.astimezone(TZ)
                    if dtstart.date() == today:
                        events.append({
                            "time":  dtstart.strftime("%H:%M"),
                            "title": summary,
                        })
            except Exception:
                continue

        events.sort(key=lambda e: e["time"])
        return events[:max_events]
    except Exception as e:
        print(f"[calendar] {e}", file=sys.stderr)
        return []


def get_koreader_progress(sdr_base_dir: str = None):
    """讀取 KOReader .sdr 資料夾中的閱讀進度（本地 Kindle 用）"""
    if not sdr_base_dir or not os.path.isdir(sdr_base_dir):
        return None
    import json, glob
    best = None
    newest_time = 0
    for lua_file in glob.glob(os.path.join(sdr_base_dir, "**", "metadata.*.lua"), recursive=True):
        try:
            mtime = os.path.getmtime(lua_file)
            if mtime < newest_time:
                continue
            # 簡單 parse Lua table（KOReader 格式）
            with open(lua_file, encoding="utf-8", errors="ignore") as f:
                content = f.read()
            import re
            pct = re.search(r'"percent_finished"\s*=\s*([\d.]+)', content)
            title = re.search(r'"title"\s*=\s*"([^"]+)"', content)
            if pct:
                newest_time = mtime
                best = {
                    "title": title.group(1) if title else os.path.basename(lua_file),
                    "pct":   float(pct.group(1)) * 100,
                }
        except Exception:
            continue
    return best


# ── 主要繪圖 ──────────────────────────────────────────────────────────────
def generate(out_path: str,
             weather=None,
             events=None,
             koreader=None):

    now   = datetime.datetime.now(tz=TZ)
    today = now.date()
    q_text, q_src = QUOTES[today.timetuple().tm_yday % len(QUOTES)]

    # 字體
    f_date   = lf(FONT_SANS_REG,  21)
    f_time   = lf(FONT_SANS_BOLD, 134)
    f_temp   = lf(FONT_SANS_BOLD,  68)
    f_city   = lf(FONT_SANS_REG,   27)
    f_dtl    = lf(FONT_SANS_REG,   24)
    f_fc_day = lf(FONT_SANS_REG,   23)
    f_fc_hi  = lf(FONT_SANS_BOLD,  27)
    f_fc_lo  = lf(FONT_SANS_REG,   23)
    f_ev_tm  = lf(FONT_SANS_BOLD,  24)
    f_ev_ttl = lf(FONT_SANS_REG,   25)
    f_q      = lf(FONT_SERIF_BOLD, 33, FONT_SANS_BOLD)
    f_qsrc   = lf(FONT_SERIF_REG,  24, FONT_SANS_REG)
    f_ko     = lf(FONT_SANS_REG,   23)
    f_foot   = lf(FONT_SANS_REG,   21)

    img  = Image.new("L", (W, H), BG)
    draw = ImageDraw.Draw(img)
    y    = 56

    # ── 日期 ──────────────────────────────────────────────────────────────
    wd = WEEKDAY_ZH[today.weekday()]
    draw.text((MARGIN, y),
              f"{today.year} 年 {today.month} 月 {today.day} 日　星期{wd}",
              font=f_date, fill=FG)
    y += 56

    # ── 大日期顯示（時鐘由 KOReader overlay 負責）──────────────────────────
    cx_text(draw, y, f"{today.month}/{today.day}", f_time)
    y += 160
    cx_text(draw, y, f"星期{WEEKDAY_ZH[today.weekday()]}", f_temp)
    y += 70

    hline(draw, y); y += 36

    # ── 天氣 ──────────────────────────────────────────────────────────────
    if weather:
        wx = weather
        icon_size = 64
        draw_weather_icon(draw, MARGIN, y - 10, icon_size, wx["code"])

        temp_str = f"{wx['temp']}°"
        draw.text((MARGIN + icon_size + 20, y - 8), temp_str, font=f_temp, fill=FG)
        twd = tw(draw, temp_str, f_temp)

        draw.text((MARGIN + icon_size + twd + 36, y + 10), "台北", font=f_city, fill=FG)
        draw.text((MARGIN + icon_size + twd + 36, y + 56), wx["desc"], font=f_city, fill=FG)

        rx = W - MARGIN - 150
        draw.text((rx, y),       f"最高 {wx['hi']}°", font=f_dtl, fill=FG)
        draw.text((rx, y + 44),  f"最低 {wx['lo']}°", font=f_dtl, fill=FG)
        draw.text((rx, y + 88),  f"降雨 {wx['rain']}%", font=f_dtl, fill=FG)
        y += 148

        # 5日預報
        col_w = (W - 2 * MARGIN) // 5
        for i, day in enumerate(wx["fc"][:5]):
            d    = datetime.date.fromisoformat(day["date"])
            wd_i = WEEKDAY_ZH[d.weekday()]
            ccx  = MARGIN + i * col_w + col_w // 2

            dw_ = tw(draw, wd_i, f_fc_day)
            draw.text((ccx - dw_//2, y), wd_i, font=f_fc_day, fill=FG)

            hi_s = f"{day['hi']}°"
            hw   = tw(draw, hi_s, f_fc_hi)
            draw.text((ccx - hw//2, y + 40), hi_s, font=f_fc_hi, fill=FG)

            lo_s = f"{day['lo']}°"
            lw_  = tw(draw, lo_s, f_fc_lo)
            draw.text((ccx - lw_//2, y + 86), lo_s, font=f_fc_lo, fill=GRAY)
        y += 136
    else:
        draw.text((MARGIN, y), "（天氣資料取得失敗）", font=f_city, fill=GRAY)
        y += 80

    hline(draw, y); y += 32

    # ── 行事曆 ────────────────────────────────────────────────────────────
    if events is not None:
        label = "今日行程"
        draw.text((MARGIN, y), label, font=f_dtl, fill=GRAY)
        y += 46

        if events:
            for ev in events[:4]:
                # 時間 badge
                time_str = ev["time"]
                tw_tm = tw(draw, time_str, f_ev_tm)
                draw.text((MARGIN, y), time_str, font=f_ev_tm, fill=FG)

                # 標題（超出截斷）
                title = ev["title"]
                max_w = W - MARGIN - tw_tm - 24 - MARGIN
                while tw(draw, title, f_ev_ttl) > max_w and len(title) > 1:
                    title = title[:-1]
                if title != ev["title"]:
                    title = title[:-1] + "…"
                draw.text((MARGIN + tw_tm + 24, y + 2), title, font=f_ev_ttl, fill=FG)
                y += 50
        else:
            draw.text((MARGIN, y), "今日無行程", font=f_ev_ttl, fill=GRAY)
            y += 50

        y += 10
        hline(draw, y); y += 32

    # ── KOReader 閱讀進度 ─────────────────────────────────────────────────
    if koreader:
        pct_bar_w = W - 2 * MARGIN
        pct_fill  = int(pct_bar_w * koreader["pct"] / 100)
        title_disp = koreader["title"]
        # 截斷書名
        max_tw = W - 2 * MARGIN - 120
        while tw(draw, title_disp, f_ko) > max_tw and len(title_disp) > 1:
            title_disp = title_disp[:-1]
        if title_disp != koreader["title"]:
            title_disp = title_disp[:-1] + "…"

        draw.text((MARGIN, y), f"📖 {title_disp}", font=f_ko, fill=FG)
        pct_str = f"{koreader['pct']:.0f}%"
        draw.text((W - MARGIN - tw(draw, pct_str, f_ko), y), pct_str, font=f_ko, fill=FG)
        y += 44

        # 進度條
        draw.rectangle([MARGIN, y, MARGIN + pct_bar_w, y + 12], outline=FG, width=2)
        if pct_fill > 0:
            draw.rectangle([MARGIN + 2, y + 2, MARGIN + pct_fill - 2, y + 10], fill=FG)
        y += 30

        hline(draw, y); y += 32

    # ── 每日金句 ──────────────────────────────────────────────────────────
    draw.text((MARGIN, y), "每日金句", font=f_dtl, fill=GRAY)
    y += 50

    # 自動換行（以標點斷行）
    if len(q_text) > 16:
        mid = len(q_text) // 2
        lines = []
        for i in range(mid, 0, -1):
            if q_text[i] in "，。？！、；":
                lines = [q_text[:i+1], q_text[i+1:]]
                break
        if not lines:
            lines = [q_text[:mid], q_text[mid:]]
    else:
        lines = [q_text]

    for li, line in enumerate(lines):
        q_str = (f"「{line}」" if len(lines) == 1
                 else ("「" + line if li == 0 else line + "」"))
        qw_ = tw(draw, q_str, f_q)
        draw.text(((W - qw_) // 2, y), q_str, font=f_q, fill=FG)
        y += 64

    y += 8
    src_str = f"— {q_src}"
    draw.text((W - MARGIN - tw(draw, src_str, f_qsrc), y),
              src_str, font=f_qsrc, fill=GRAY)

    # ── Footer ────────────────────────────────────────────────────────────
    footer_y = H - 56
    draw.text((MARGIN, footer_y),
              f"更新於 {now.strftime('%m/%d %H:%M')}",
              font=f_foot, fill=GRAY)

    img.save(out_path, "PNG", optimize=True)
    print(f"✓ {out_path}  ({W}×{H})")


# ── CLI ───────────────────────────────────────────────────────────────────
def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", default="dashboard.png")
    parser.add_argument("--offline", action="store_true", help="不取天氣")
    args = parser.parse_args()

    out = args.out if args.out.endswith(".png") else args.out + ".png"

    # 天氣
    wx = None if args.offline else get_weather()

    # Google Calendar（環境變數 GCAL_ICAL_URL）
    ical_url = os.environ.get("GCAL_ICAL_URL", "")
    events = get_calendar_events(ical_url) if ical_url else None

    # KOReader 進度（環境變數 KOREADER_SDR_DIR，本地用）
    sdr_dir  = os.environ.get("KOREADER_SDR_DIR", "")
    ko       = get_koreader_progress(sdr_dir) if sdr_dir else None

    generate(out, weather=wx, events=events, koreader=ko)


if __name__ == "__main__":
    main()
