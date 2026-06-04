"""
ビックマーチ伊勢崎店 スロットデータ スクレイパー (アナスロ / ana-slo.com)

- 日別データ一覧ページから対象日(既定: 2025-12-26 以降)のURLを列挙
- 各日の台別テーブルを Selenium で取得し SQLite に保存
- DDoS対策で締められないよう、ページ間に 12〜28 秒のランダム待機
- 取得済みの日 (scrape_log.status='ok') はスキップ (冪等)

使い方:
    python scraper/scrape.py                 # 既定: 12/26以降の未取得日を全部
    python scraper/scrape.py --limit 20      # 1回の実行で最大20日まで(分割取得向け)
    python scraper/scrape.py --since 2026-01-01
    python scraper/scrape.py --headless      # 画面を出さずに実行
    python scraper/scrape.py --refresh        # 取得済みでも再取得
"""
from __future__ import annotations

import argparse
import random
import re
import sys
import time
from datetime import datetime, timezone

from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait

import db

LIST_URL = (
    "https://ana-slo.com/ホールデータ/群馬県/"
    "ビックマーチ伊勢崎店-データ一覧/"
)
DEFAULT_SINCE = "2025-12-26"  # 新装開店日

USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/148.0.0.0 Safari/537.36"
)

# 台別テーブルの列順 (アナスロの日別ページ table[0])
COLUMNS = ["機種名", "台番号", "G数", "差枚", "BB", "RB", "合成確率", "BB確率", "RB確率"]


def build_driver(headless: bool) -> webdriver.Chrome:
    opts = Options()
    if headless:
        opts.add_argument("--headless=new")
    opts.add_argument("--window-size=1280,950")
    opts.add_argument("--disable-blink-features=AutomationControlled")
    opts.add_experimental_option("excludeSwitches", ["enable-automation"])
    opts.add_experimental_option("useAutomationExtension", False)
    opts.add_argument(f"--user-agent={USER_AGENT}")
    opts.add_argument("--lang=ja-JP")
    # 広告/画像など全リソースを待たず、DOM構築完了で先へ進む(日別ページは重いため)
    opts.page_load_strategy = "eager"
    driver = webdriver.Chrome(options=opts)  # Selenium Manager がドライバ自動取得
    driver.set_page_load_timeout(90)
    return driver


# ---- パース用ヘルパ -------------------------------------------------------

def parse_int(text: str):
    """'7,051' / '+1,848' / '-500' -> int, それ以外 -> None"""
    if text is None:
        return None
    t = text.replace(",", "").replace("＋", "+").strip()
    m = re.search(r"[-+]?\d+", t)
    return int(m.group()) if m else None


def parse_prob(text: str):
    """'1/128.2' -> 128.2 (分母), '-' や空 -> None"""
    if text is None:
        return None
    t = text.replace(",", "").strip()
    if "/" in t:
        denom = t.split("/", 1)[1]
        m = re.search(r"\d+(?:\.\d+)?", denom)
        return float(m.group()) if m else None
    m = re.search(r"\d+(?:\.\d+)?", t)
    return float(m.group()) if m else None


# ---- スクレイプ本体 -------------------------------------------------------

def collect_date_urls(driver: webdriver.Chrome, since: str) -> list[tuple[str, str]]:
    """データ一覧ページから (date, url) を since 以降だけ昇順で返す。"""
    driver.get(LIST_URL)
    WebDriverWait(driver, 30).until(
        EC.presence_of_element_located((By.TAG_NAME, "a"))
    )
    anchors = driver.find_elements(By.TAG_NAME, "a")
    seen: dict[str, str] = {}
    for a in anchors:
        href = a.get_attribute("href") or ""
        if "data" not in href:
            continue
        m = re.search(r"(\d{4}-\d{2}-\d{2}).*data", href)
        if not m:
            continue
        date = m.group(1)
        if date >= since and date not in seen:
            seen[date] = href
    return sorted(seen.items())


# 「台番号」と「合成確率」を見出しに持つテーブルから各行の9セルを2次元配列で返すJS
_EXTRACT_JS = r"""
const tables = [...document.querySelectorAll('table')];
let target = null;
for (const t of tables) {
  const h = (t.querySelector('tr') ? t.querySelector('tr').innerText : '');
  if (h.includes('台番号') && h.includes('合成確率')) { target = t; break; }
}
if (!target) return [];
const out = [];
for (const tr of target.querySelectorAll('tr')) {
  const tds = tr.querySelectorAll('td');
  if (tds.length < 9) continue;
  const row = [];
  for (let i = 0; i < 9; i++) row.push(tds[i].innerText.trim());
  out.push(row);
}
return out;
"""


def parse_daily_table(driver: webdriver.Chrome) -> list[dict]:
    """現在開いている日別ページから台別データの list[dict] を返す。"""
    raw = driver.execute_script(_EXTRACT_JS) or []
    rows = []
    for vals in raw:
        dai_no = parse_int(vals[1])
        if dai_no is None:
            continue  # ヘッダ行などをスキップ
        rows.append(
            {
                "dai_no": dai_no,
                "machine_name": vals[0],
                "games": parse_int(vals[2]),
                "diff": parse_int(vals[3]),
                "bb": parse_int(vals[4]),
                "rb": parse_int(vals[5]),
                "composite_prob": parse_prob(vals[6]),
                "bb_prob": parse_prob(vals[7]),
                "rb_prob": parse_prob(vals[8]),
            }
        )
    return rows


def now_iso() -> str:
    return datetime.now(timezone.utc).astimezone().isoformat(timespec="seconds")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--since", default=DEFAULT_SINCE, help="取得開始日 YYYY-MM-DD")
    ap.add_argument("--limit", type=int, default=0, help="1回の最大取得日数 (0=無制限)")
    ap.add_argument("--headless", action="store_true", help="画面を出さない")
    ap.add_argument("--refresh", action="store_true", help="取得済みでも再取得")
    ap.add_argument("--min-wait", type=float, default=12.0)
    ap.add_argument("--max-wait", type=float, default=28.0)
    args = ap.parse_args()

    conn = db.connect()
    driver = build_driver(args.headless)

    try:
        print(f"[一覧] {LIST_URL}")
        all_dates = collect_date_urls(driver, args.since)
        print(f"[一覧] {args.since} 以降 {len(all_dates)} 日分のリンクを検出")

        # 未取得だけに絞る
        todo = [
            (d, u)
            for d, u in all_dates
            if args.refresh or not db.already_scraped(conn, d)
        ]
        if args.limit > 0:
            todo = todo[: args.limit]
        print(f"[対象] 今回取得する日数: {len(todo)} (済みスキップ後)")

        for i, (date, url) in enumerate(todo, 1):
            try:
                driver.get(url)
                WebDriverWait(driver, 40).until(
                    EC.presence_of_element_located((By.TAG_NAME, "table"))
                )
                rows = parse_daily_table(driver)
                if rows:
                    db.upsert_rows(conn, date, rows)
                    db.log_result(conn, date, url, now_iso(), len(rows), "ok")
                    status = "ok"
                else:
                    db.log_result(conn, date, url, now_iso(), 0, "empty")
                    status = "empty"
                conn.commit()
                print(f"  ({i}/{len(todo)}) {date}: {len(rows)}台 [{status}]")
            except Exception as e:  # noqa: BLE001
                db.log_result(conn, date, url, now_iso(), 0, "error")
                conn.commit()
                print(
                    f"  ({i}/{len(todo)}) {date}: ERROR {type(e).__name__}: "
                    f"{str(e).splitlines()[0] if str(e).strip() else '(no message)'}",
                    file=sys.stderr,
                )

            # 最後以外は人間らしい間隔を空ける
            if i < len(todo):
                wait = random.uniform(args.min_wait, args.max_wait)
                print(f"      ...次まで {wait:.1f}s 待機")
                time.sleep(wait)

        print("[完了]")
        return 0
    finally:
        driver.quit()
        conn.close()


if __name__ == "__main__":
    raise SystemExit(main())
