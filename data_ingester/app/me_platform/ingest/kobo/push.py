"""
push.py — REST-service receiver for KoboToolbox (deliverable 4, near real time).

Configure a REST Service on each Kobo form (Project settings → REST Services)
pointing at  http://<host>:8081/kobo/<asset_uid>  with a shared secret in the
X-Kobo-Secret header (KOBO_PUSH_SECRET). Each finalised submission arrives as
JSON and is written to kobo.inbox immediately; me_platform.ingest.kobo.sync
promotes inbox rows into kobo.submission (same UPSERT as the puller) on its
next run, or when invoked with --promote-inbox. Standard library only.

    python -m me_platform.ingest.kobo.push --port 8081
"""
from __future__ import annotations

import argparse
import json
import os
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from me_platform import db

SECRET = os.environ.get("KOBO_PUSH_SECRET")


class Handler(BaseHTTPRequestHandler):
    def do_POST(self):  # noqa: N802
        if SECRET and self.headers.get("X-Kobo-Secret") != SECRET:
            self.send_response(401); self.end_headers(); return
        parts = self.path.strip("/").split("/")
        if len(parts) != 2 or parts[0] != "kobo":
            self.send_response(404); self.end_headers(); return
        asset_uid = parts[1]
        body = self.rfile.read(int(self.headers.get("Content-Length", "0")))
        try:
            sub = json.loads(body or b"{}")
        except json.JSONDecodeError:
            self.send_response(400); self.end_headers(); return
        with db.connect() as conn, conn.cursor() as cur:
            cur.execute(
                "INSERT INTO kobo.inbox (asset_uid, sub_id, sub_uuid, data) VALUES (%s, %s, %s, %s)",
                (asset_uid, sub.get("_id"), sub.get("_uuid"), json.dumps(sub)),
            )
            conn.commit()
        self.send_response(202)
        self.end_headers()

    def log_message(self, fmt, *args):  # quieter default log
        print("push:", fmt % args)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--host", default="0.0.0.0")
    ap.add_argument("--port", type=int, default=int(os.environ.get("KOBO_PUSH_PORT", "8081")))
    args = ap.parse_args()
    print(f"kobo push receiver listening on {args.host}:{args.port}")
    ThreadingHTTPServer((args.host, args.port), Handler).serve_forever()


if __name__ == "__main__":
    main()
