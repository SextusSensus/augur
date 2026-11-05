"""Self-check for npu_client against a fake NPU service: python -I local/test_npu_client.py"""
import json
import os
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

PNG = b"\x89PNG\r\n\x1a\n" + b"fake"


class Fake(BaseHTTPRequestHandler):
    def do_GET(self):
        self.send(200, json.dumps({"ok": True, "fallback": False}).encode())

    def do_POST(self):
        body = self.rfile.read(int(self.headers["Content-Length"]))
        if body == b"slow":
            time.sleep(1.5)
        if body == b"bad":
            return self.send(400, b'{"error": "not a decodable image"}')
        self.send(200, PNG if self.path == "/segment" else json.dumps({"detections": [{"className": "cup"}]}).encode())

    def send(self, code, body):
        try:
            self.send_response(code)
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
        except ConnectionError:  # the client already gave up (the timeout case)
            pass

    def log_message(self, *args):
        pass


def main():
    server = ThreadingHTTPServer(("127.0.0.1", 0), Fake)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    os.environ["AUGUR_NPU_URL"] = f"http://127.0.0.1:{server.server_port}/"
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import npu_client

    assert npu_client.health() == {"ok": True, "fallback": False}
    assert npu_client.segment(b"jpeg") == PNG
    assert npu_client.detect(b"jpeg")["detections"][0]["className"] == "cup"
    start = time.monotonic()
    assert npu_client.segment(b"slow", timeout=0.3) is None and time.monotonic() - start < 1.2  # timeout -> None
    assert npu_client.detect(b"bad") is None  # HTTP error -> None
    server.shutdown()
    server.server_close()
    assert npu_client.health(timeout=0.5) is None and npu_client.segment(b"jpeg", timeout=0.5) is None  # off -> None
    print("npu_client ok")


if __name__ == "__main__":
    main()
