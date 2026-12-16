"""Local receiver for ChatGPT images (art/concepts only).

The browser tab navigates to  http://127.0.0.1:8765/#<id>__p<K>_<N>|<base64 chunk>
This page posts the hash to /save; the server stores chunk K of N and, once all N are in,
writes art/concepts/chatgpt/sheets/<id>.png, then the page goes back to ChatGPT.

Run:  python receiver.py   (listens on 127.0.0.1:8765 only)
"""
import base64
import os
import re
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

HERE = os.path.dirname(os.path.abspath(__file__))
SHEETS = os.path.normpath(os.path.join(HERE, "..", "chatgpt", "sheets"))
PARTS = os.path.join(SHEETS, "_parts")
PAGE = b"""<!doctype html><meta charset="utf-8"><title>receiver</title><body style="background:#111;color:#888">
<script>
const h = decodeURIComponent(location.hash.slice(1));
fetch('/save', {method: 'POST', body: h}).then(r => r.text()).then(t => {
  document.body.textContent = t; setTimeout(() => history.back(), 300);
}).catch(e => { document.body.textContent = 'error ' + e; });
</script></body>"""
NAME = re.compile(r"^([A-Za-z0-9_\-]+)__p(\d+)_(\d+)\|(.*)$", re.S)


class H(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def do_GET(self):
        self.send_response(200)
        self.send_header("Content-Type", "text/html")
        self.end_headers()
        self.wfile.write(PAGE)

    def do_POST(self):
        n = int(self.headers.get("Content-Length", 0))
        body = self.rfile.read(n).decode("ascii", "replace")
        m = NAME.match(body)
        if not m:
            msg = b"bad request"
        else:
            sid, k, total, data = m.group(1), int(m.group(2)), int(m.group(3)), m.group(4)
            os.makedirs(PARTS, exist_ok=True)
            with open(os.path.join(PARTS, f"{sid}.{k}"), "wb") as f:
                f.write(base64.b64decode(data))
            have = [os.path.exists(os.path.join(PARTS, f"{sid}.{i}")) for i in range(total)]
            if all(have):
                with open(os.path.join(SHEETS, sid + ".png"), "wb") as out:
                    for i in range(total):
                        p = os.path.join(PARTS, f"{sid}.{i}")
                        out.write(open(p, "rb").read())
                        os.remove(p)
                msg = f"saved {sid}.png".encode()
            else:
                msg = f"part {k + 1}/{total} of {sid}".encode()
        self.send_response(200)
        self.send_header("Content-Type", "text/plain")
        self.end_headers()
        self.wfile.write(msg)


if __name__ == "__main__":
    os.makedirs(SHEETS, exist_ok=True)
    print("receiver on 127.0.0.1:8765 ->", SHEETS, flush=True)
    ThreadingHTTPServer(("127.0.0.1", 8765), H).serve_forever()
