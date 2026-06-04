"""
ブラウザ(MCP)で収集してダウンロードした JSON を SQLite に取り込む。

入力JSON形式:  { "YYYY-MM-DD": [ [台番号, 機種名, G数, 差枚, BB, RB], ... ], ... }
  ※ 合成確率/BB確率/RB確率 は G数・BB・RB から再計算して保存する。

使い方:
    python scraper/ingest_file.py                       # 既定: ~/Downloads/isesaki_all.json
    python scraper/ingest_file.py path/to/file.json
"""
from __future__ import annotations

import json
import sys
from datetime import datetime, timezone
from pathlib import Path

import db

DEFAULT_FILE = Path.home() / "Downloads" / "isesaki_all.json"


def prob_denom(games, hits):
    """1/x の分母 x = G数 / 回数。回数0や不明なら None。"""
    if not games or not hits:
        return None
    return round(games / hits, 1)


def build_row(cells: list) -> dict | None:
    dai_no = db.parse_int(cells[0])
    if dai_no is None:
        return None
    games = db.parse_int(cells[2])
    diff = db.parse_int(cells[3])
    bb = db.parse_int(cells[4])
    rb = db.parse_int(cells[5])
    bb = bb or 0
    rb = rb or 0
    return {
        "dai_no": dai_no,
        "machine_name": (cells[1] or "").strip(),
        "games": games,
        "diff": diff,
        "bb": bb,
        "rb": rb,
        "composite_prob": prob_denom(games, bb + rb),
        "bb_prob": prob_denom(games, bb),
        "rb_prob": prob_denom(games, rb),
    }


def now_iso() -> str:
    return datetime.now(timezone.utc).astimezone().isoformat(timespec="seconds")


def main() -> int:
    path = Path(sys.argv[1]) if len(sys.argv) > 1 else DEFAULT_FILE
    if not path.is_file():
        print(f"見つかりません: {path}", file=sys.stderr)
        return 1
    data = json.loads(path.read_text(encoding="utf-8"))

    conn = db.connect()
    days = 0
    total_rows = 0
    try:
        for date in sorted(data):
            rows = [r for r in (build_row(c) for c in data[date]) if r]
            if not rows:
                db.log_result(conn, date, "", now_iso(), 0, "empty")
                continue
            db.upsert_rows(conn, date, rows)
            db.log_result(conn, date, "", now_iso(), len(rows), "ok")
            days += 1
            total_rows += len(rows)
        conn.commit()
        grand = conn.execute("SELECT COUNT(*) AS n FROM daily").fetchone()["n"]
    finally:
        conn.close()

    print(f"取り込み完了: {days}日 / {total_rows}行 (DB総行数: {grand})  -> {db.DB_PATH}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
