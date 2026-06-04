"""SQLite schema and access helpers for the Big March Isesaki slot database."""
from __future__ import annotations

import re
import sqlite3
from pathlib import Path

# data/isesaki.sqlite (repo_root/data/isesaki.sqlite)
DB_PATH = Path(__file__).resolve().parent.parent / "data" / "isesaki.sqlite"

SCHEMA = """
CREATE TABLE IF NOT EXISTS daily (
    date           TEXT    NOT NULL,   -- 営業日 YYYY-MM-DD
    dai_no         INTEGER NOT NULL,   -- 台番号
    machine_name   TEXT    NOT NULL,   -- 機種名
    games          INTEGER,            -- G数 (総回転数)
    diff           INTEGER,            -- 差枚 (符号付き)
    bb             INTEGER,            -- BB回数
    rb             INTEGER,            -- RB回数
    composite_prob REAL,               -- 合成確率の分母 (1/x の x)
    bb_prob        REAL,               -- BB確率の分母
    rb_prob        REAL,               -- RB確率の分母
    PRIMARY KEY (date, dai_no)
);

CREATE INDEX IF NOT EXISTS idx_daily_machine ON daily(machine_name);
CREATE INDEX IF NOT EXISTS idx_daily_dai     ON daily(dai_no);
CREATE INDEX IF NOT EXISTS idx_daily_date    ON daily(date);

-- 1日の取得結果ログ (冪等な再実行のため)
CREATE TABLE IF NOT EXISTS scrape_log (
    date       TEXT PRIMARY KEY,   -- 営業日 YYYY-MM-DD
    url        TEXT,
    scraped_at TEXT,               -- 取得日時 (ISO8601)
    row_count  INTEGER,
    status     TEXT                -- ok / empty / error
);

-- 取得対象キュー (一覧ページから登録)
CREATE TABLE IF NOT EXISTS queue (
    date TEXT PRIMARY KEY,   -- 営業日 YYYY-MM-DD
    url  TEXT
);
"""


def parse_int(text):
    """'7,051' / '+1,848' / '-500' -> int, それ以外 -> None"""
    if text is None:
        return None
    t = str(text).replace(",", "").replace("＋", "+").strip()
    m = re.search(r"[-+]?\d+", t)
    return int(m.group()) if m else None


def parse_prob(text):
    """'1/128.2' -> 128.2 (分母), '-' や空 -> None"""
    if text is None:
        return None
    t = str(text).replace(",", "").strip()
    if "/" in t:
        denom = t.split("/", 1)[1]
        m = re.search(r"\d+(?:\.\d+)?", denom)
        return float(m.group()) if m else None
    m = re.search(r"\d+(?:\.\d+)?", t)
    return float(m.group()) if m else None


def row_from_cells(vals):
    """日別テーブルの9セル文字列リスト -> dict。台番号が無ければ None。"""
    if not vals or len(vals) < 9:
        return None
    dai_no = parse_int(vals[1])
    if dai_no is None:
        return None
    return {
        "dai_no": dai_no,
        "machine_name": (vals[0] or "").strip(),
        "games": parse_int(vals[2]),
        "diff": parse_int(vals[3]),
        "bb": parse_int(vals[4]),
        "rb": parse_int(vals[5]),
        "composite_prob": parse_prob(vals[6]),
        "bb_prob": parse_prob(vals[7]),
        "rb_prob": parse_prob(vals[8]),
    }


def connect(db_path: Path | str = DB_PATH) -> sqlite3.Connection:
    db_path = Path(db_path)
    db_path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    return conn


def already_scraped(conn: sqlite3.Connection, date: str) -> bool:
    """date が status='ok' で取得済みなら True。"""
    row = conn.execute(
        "SELECT status FROM scrape_log WHERE date = ?", (date,)
    ).fetchone()
    return row is not None and row["status"] == "ok"


def upsert_rows(conn: sqlite3.Connection, date: str, rows: list[dict]) -> None:
    """1日分の台別データを INSERT OR REPLACE。"""
    conn.executemany(
        """
        INSERT OR REPLACE INTO daily
            (date, dai_no, machine_name, games, diff, bb, rb,
             composite_prob, bb_prob, rb_prob)
        VALUES
            (:date, :dai_no, :machine_name, :games, :diff, :bb, :rb,
             :composite_prob, :bb_prob, :rb_prob)
        """,
        [{"date": date, **r} for r in rows],
    )


def log_result(
    conn: sqlite3.Connection,
    date: str,
    url: str,
    scraped_at: str,
    row_count: int,
    status: str,
) -> None:
    conn.execute(
        """
        INSERT OR REPLACE INTO scrape_log (date, url, scraped_at, row_count, status)
        VALUES (?, ?, ?, ?, ?)
        """,
        (date, url, scraped_at, row_count, status),
    )
