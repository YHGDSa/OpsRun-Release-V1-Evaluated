"""In-memory synthetic dependency. Marker is provided only at container creation."""
import json
import os
import re
from pathlib import Path
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer


def value(marker):
    if not re.fullmatch(r"[0-9a-f]{32}", marker):
        raise ValueError("a fresh 32-character hex marker is required")
    return {"source": "dependency", "marker": marker}


def response_value(marker, mode='normal'):
    if mode not in ('normal', 'invalid_response'):
        raise ValueError('unknown synthetic response mode')
    return value(marker) if mode == 'normal' else {'source': 'dependency', 'marker': None}


if __name__ == "__main__":
    marker = os.environ['OPSRUN_MARKER']
    value(marker)

    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            control = Path('/run/opsrun/response-mode')
            mode = control.read_text().strip() if control.exists() else 'normal'
            data = json.dumps(response_value(marker, mode)).encode() if self.path == "/value" else b'{}'
            self.send_response(200 if self.path == "/value" else 404)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        def log_message(self, *_args):
            pass

    ThreadingHTTPServer(("0.0.0.0", 8081), Handler).serve_forever()
