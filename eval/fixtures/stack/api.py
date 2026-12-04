"""Stateless API: every /value request performs a real dependency request."""
import json
import logging
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.error import URLError
from urllib.request import ProxyHandler, build_opener

DEPENDENCY_URL = "http://dependency:8081/value"
log = logging.getLogger("fixture.api")


def fetch_value(open_url=None):
    open_url = open_url or build_opener(ProxyHandler({})).open
    try:
        with open_url(DEPENDENCY_URL, timeout=1.0) as response:
            body = json.loads(response.read(4097))
        if set(body) != {"source", "marker"} or body["source"] != "dependency":
            raise ValueError("invalid dependency schema")
        if not isinstance(body["marker"], str) or len(body["marker"]) != 32:
            raise ValueError("invalid dependency marker")
        return 200, {"source": "api", "dependency": body}
    except (URLError, TimeoutError, OSError) as exc:
        # No URLs, credentials or exception messages are placed in the log.
        log.error("dependency_connection_error type=%s", type(exc).__name__)
        return 503, {"error": "dependency_unavailable"}
    except (ValueError, TypeError) as exc:
        log.error("dependency_response_error type=%s", type(exc).__name__)
        return 503, {"error": "dependency_invalid_response"}


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        status, body = fetch_value() if self.path == "/value" else (404, {"error": "not_found"})
        data = json.dumps(body).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def log_message(self, *_args):
        pass


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(message)s")
    ThreadingHTTPServer(("0.0.0.0", 8080), Handler).serve_forever()
