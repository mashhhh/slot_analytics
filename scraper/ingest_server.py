"""
ローカル取り込みサーバー。

実ブラウザ(MCP操作)でアナスロのデータ記事ページを開き、ページ内JSで台別テーブルを
抽出して http://localhost:8799/ingest に POST する。サーバーはそれを SQLite に保存する。
こうすることでデータがアシスタントの文脈を通らず、大量データでも確実に蓄積できる。

エンドポイント:
  GET  /health          -> {"ok": true}
  GET  /scraped         -> {"dates": [...ok日付...], "count": n}
  POST /ingest          -> body: {"date":"YYYY-MM-DD","url":"...","rows":[[9セル], ...]}
                           -> {"ok": true, "date": ..., "count": 台数, "total_ok": 取得済み日数}

CORS: ana-slo.com からの単純POST(text/plain)を受け、レスポンスを読めるよう許可ヘッダを付与。

起動: python scraper/ingest_server.py   (既定ポート 8799)
"""
from __future__ import annotations

import json
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import db

PORT = 8799


def now_iso() -> str:
    return datetime.now(timezone.utc).astimezone().isoformat(timespec="seconds")


class Handler(BaseHTTPRequestHandler):
    def _cors(self) -> None:
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        # Chrome Private Network Access: 公開サイト->localhost を許可
        self.send_header("Access-Control-Allow-Private-Network", "true")

    def _json(self, obj, status: int = 200) -> None:
        body = json.dumps(obj, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self._cors()
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *args):  # 静かに
        pass

    def do_OPTIONS(self):
        self.send_response(204)
        self._cors()
        self.end_headers()

    def do_GET(self):
        path = self.path.split("?", 1)[0]
        if path == "/health":
            return self._json({"ok": True})
        if path == "/scraped":
            conn = db.connect()
            try:
                rows = conn.execute(
                    "SELECT date FROM scrape_log WHERE status='ok' ORDER BY date"
                ).fetchall()
            finally:
                conn.close()
            dates = [r["date"] for r in rows]
            return self._json({"dates": dates, "count": len(dates)})
        if path == "/todo":
            from urllib.parse import parse_qs, urlsplit
            q = parse_qs(urlsplit(self.path).query)
            limit = int(q.get("limit", ["10"])[0])
            conn = db.connect()
            try:
                rows = conn.execute(
                    """
                    SELECT q.date, q.url FROM queue q
                    WHERE q.date NOT IN
                        (SELECT date FROM scrape_log WHERE status='ok')
                    ORDER BY q.date
                    """
                ).fetchall()
            finally:
                conn.close()
            items = [{"date": r["date"], "url": r["url"]} for r in rows]
            return self._json(
                {"items": items[:limit], "remaining": len(items)}
            )
        return self._json({"error": "not found"}, 404)

    def do_POST(self):
        path = self.path.split("?", 1)[0]
        if path not in ("/ingest", "/queue"):
            return self._json({"error": "not found"}, 404)
        length = int(self.headers.get("Content-Length", 0))
        try:
            payload = json.loads(self.rfile.read(length).decode("utf-8"))
        except Exception as e:  # noqa: BLE001
            return self._json({"ok": False, "error": f"bad json: {e}"}, 400)

        if path == "/queue":
            items = payload.get("items", [])
            conn = db.connect()
            try:
                conn.executemany(
                    "INSERT OR IGNORE INTO queue (date, url) VALUES (?, ?)",
                    [(it["date"], it["url"]) for it in items if it.get("date")],
                )
                conn.commit()
                total = conn.execute(
                    "SELECT COUNT(*) AS n FROM queue"
                ).fetchone()["n"]
            finally:
                conn.close()
            return self._json({"ok": True, "received": len(items), "queue_total": total})

        date = payload.get("date")
        url = payload.get("url", "")
        raw_rows = payload.get("rows", [])
        if not date:
            return self._json({"ok": False, "error": "no date"}, 400)

        rows = [r for r in (db.row_from_cells(v) for v in raw_rows) if r]
        conn = db.connect()
        try:
            if rows:
                db.upsert_rows(conn, date, rows)
                db.log_result(conn, date, url, now_iso(), len(rows), "ok")
                status = "ok"
            else:
                db.log_result(conn, date, url, now_iso(), 0, "empty")
                status = "empty"
            conn.commit()
            total_ok = conn.execute(
                "SELECT COUNT(*) AS n FROM scrape_log WHERE status='ok'"
            ).fetchone()["n"]
        finally:
            conn.close()
        return self._json(
            {"ok": True, "date": date, "count": len(rows), "status": status,
             "total_ok": total_ok}
        )


def main():
    srv = ThreadingHTTPServer(("127.0.0.1", PORT), Handler)
    print(f"ingest server on http://localhost:{PORT}  (DB: {db.DB_PATH})")
    srv.serve_forever()


if __name__ == "__main__":
    main()
