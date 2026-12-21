"""A stand-in for the agent's front door, for working on the demo form without a model or a deploy.

    uv run python scripts/demo_stub.py [--port 8792] [--closed]

It answers every question with the same canned run, slowly enough to watch the steps arrive. Put a word in
the question to see another path: "limit" (a refusal), "broken" (an error event), "decline" (cannot answer).
It checks nothing: no Turnstile, no limits. Point a local build at it with a [demo] table whose endpoint is
http://127.0.0.1:8792 and whose turnstile_sitekey is Cloudflare's always-passing test key.
"""

from __future__ import annotations

import argparse
import json
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

SQL = (
    "select b.branch_code, sum(f.net_amount) as net_sales\n"
    "from marts.fct_sales_line f\n"
    "join marts.dim_branch b using (branch_key)\n"
    "where not f.is_voided\n"
    "group by 1\n"
    "order by 2 desc"
)
EVENTS = [
    (
        "step",
        {
            "tool": "run_sql",
            "sql": "select nope from marts.dim_branch",
            "error": 'Binder Error: column "nope" not found <b>',
        },
    ),
    (
        "step",
        {
            "tool": "run_sql",
            "sql": SQL,
            "columns": ["branch_code", "net_sales"],
            "rows": [["JKT-01", 112381250], ["BDG-01", 105064800], ["SBY-01", None]],
            "row_count": 8,
        },
    ),
    (
        "answer",
        {
            "stop_reason": "answered",
            "cannot_answer": False,
            "sql": SQL + "\nlimit 1",
            "text": "JKT-01 sold the most: IDR 112,381,250.\n\n<img src=x onerror=alert(1)> is shown as text.",
            "assumptions": ["Voided lines excluded", "Net sales, not gross"],
        },
    ),
    ("usage", {"model": "stub", "tool_calls": 2, "input_tokens": 8174, "output_tokens": 671, "seconds": 2.4}),
]


def events_for(question: str) -> list[tuple[str, dict]]:
    if "broken" in question:
        return [
            EVENTS[0],
            (
                "error",
                {"code": "model_unavailable", "message": "The model could not be reached. Try again in a moment."},
            ),
            EVENTS[3],
        ]
    if "decline" in question:
        declined = {
            "stop_reason": "answered",
            "cannot_answer": True,
            "sql": None,
            "assumptions": [],
            "text": "The warehouse holds no competitor prices.",
        }
        return [("answer", declined), EVENTS[3]]
    return EVENTS


def make_handler(closed: bool, delay: float):
    class Handler(BaseHTTPRequestHandler):
        def log_message(self, format, *args):  # noqa: A002
            pass

        def _cors(self) -> None:
            self.send_header("Access-Control-Allow-Origin", "*")
            self.send_header("Access-Control-Allow-Headers", "Content-Type")

        def _json(self, payload: dict) -> None:
            body = json.dumps(payload).encode()
            self.send_response(200)
            self._cors()
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def do_OPTIONS(self) -> None:  # noqa: N802
            self.send_response(204)
            self._cors()
            self.end_headers()

        def do_GET(self) -> None:  # noqa: N802
            self._json({"open": not closed})

        def do_POST(self) -> None:  # noqa: N802
            body = json.loads(self.rfile.read(int(self.headers.get("Content-Length", "0"))) or b"{}")
            question = str(body.get("question", ""))
            if "limit" in question:
                return self._json(
                    {
                        "refused": "visitor_limit",
                        "message": "You have asked your 5 questions for today. Come back tomorrow.",
                    }
                )
            self.send_response(200)
            self._cors()
            self.send_header("Content-Type", "text/event-stream; charset=utf-8")
            self.send_header("Connection", "close")
            self.end_headers()
            for name, data in events_for(question):
                time.sleep(delay)
                self.wfile.write(f"event: {name}\ndata: {json.dumps(data)}\n\n".encode())
                self.wfile.flush()

    return Handler


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--port", type=int, default=8792)
    parser.add_argument("--closed", action="store_true", help="answer /status with open: false")
    parser.add_argument("--delay", type=float, default=0.6, help="seconds between events")
    args = parser.parse_args()
    server = ThreadingHTTPServer(("127.0.0.1", args.port), make_handler(args.closed, args.delay))
    print(f"demo stub on http://127.0.0.1:{args.port}", flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
