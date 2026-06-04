"""
SQLite -> GitHub Pages 閲覧サイト用の JSON を書き出す。

出力 (docs/data/ 配下):
  meta.json            … {dates:[...], generated_at, dai:[...], machines:[...]}
  daily/<date>.json    … その日の全台データ + 当日サマリー
  dai/<dai_no>.json    … 台番号ごとの日別推移
  machines.json        … 機種別の集計(全期間)

使い方:
    python export/export_json.py
"""
from __future__ import annotations

import json
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scraper"))
import db  # noqa: E402

OUT = ROOT / "docs" / "data"


def w(path: Path, obj) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")


def row_dict(r) -> dict:
    return {
        "dai": r["dai_no"],
        "name": r["machine_name"],
        "g": r["games"],
        "diff": r["diff"],
        "bb": r["bb"],
        "rb": r["rb"],
        "comp": r["composite_prob"],
        "bbp": r["bb_prob"],
        "rbp": r["rb_prob"],
    }


def day_summary(rows: list[dict]) -> dict:
    n = len(rows)
    tg = sum(x["g"] or 0 for x in rows)
    td = sum(x["diff"] or 0 for x in rows)
    wins = sum(1 for x in rows if (x["diff"] or 0) > 0)
    return {
        "machines": n,
        "total_games": tg,
        "total_diff": td,
        "avg_diff": round(td / n, 1) if n else 0,
        "win_rate": round(wins / n * 100, 1) if n else 0,
        "wins": wins,
    }


def main() -> int:
    conn = db.connect()
    try:
        dates = [r["date"] for r in conn.execute(
            "SELECT DISTINCT date FROM daily ORDER BY date").fetchall()]
        dai_list = [r["dai_no"] for r in conn.execute(
            "SELECT DISTINCT dai_no FROM daily ORDER BY dai_no").fetchall()]

        # 機種別 集計(全期間)
        machines = {}
        for r in conn.execute("SELECT * FROM daily").fetchall():
            m = machines.setdefault(r["machine_name"], {
                "name": r["machine_name"], "days": 0, "total_games": 0,
                "total_diff": 0, "wins": 0})
            m["days"] += 1
            m["total_games"] += r["games"] or 0
            m["total_diff"] += r["diff"] or 0
            if (r["diff"] or 0) > 0:
                m["wins"] += 1
        machine_list = []
        for m in machines.values():
            d = m["days"]
            m["avg_diff"] = round(m["total_diff"] / d, 1) if d else 0
            m["win_rate"] = round(m["wins"] / d * 100, 1) if d else 0
            machine_list.append(m)
        machine_list.sort(key=lambda x: x["avg_diff"], reverse=True)

        # 日別ファイル
        for date in dates:
            rows = [row_dict(r) for r in conn.execute(
                "SELECT * FROM daily WHERE date=? ORDER BY dai_no", (date,)).fetchall()]
            w(OUT / "daily" / f"{date}.json", {"date": date, "summary": day_summary(rows), "rows": rows})

        # 台番号別 推移
        for dai in dai_list:
            series = []
            for r in conn.execute(
                "SELECT * FROM daily WHERE dai_no=? ORDER BY date", (dai,)).fetchall():
                series.append({"date": r["date"], "name": r["machine_name"],
                               "g": r["games"], "diff": r["diff"], "bb": r["bb"],
                               "rb": r["rb"], "comp": r["composite_prob"]})
            w(OUT / "dai" / f"{dai}.json", {"dai": dai, "series": series})

        w(OUT / "machines.json", {"machines": machine_list})
        w(OUT / "meta.json", {
            "generated_at": datetime.now(timezone.utc).astimezone().isoformat(timespec="seconds"),
            "dates": dates,
            "dai": dai_list,
            "machines": [m["name"] for m in machine_list],
            "machine_count": len(machine_list),
        })
    finally:
        conn.close()

    print(f"エクスポート完了: {len(dates)}日, {len(dai_list)}台, {len(machine_list)}機種 -> {OUT}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
