"""08~12편 실습용 작은 웹 앱(표준 라이브러리). 포트 8000.

- GET /       → {"pid": ..., "user": ...}
- GET /slow   → 5초 뒤 응답(504 실습)
- GET /crash  → 프로세스를 비정상 종료(systemd 재시작 실습)
- SIGTERM을 받으면 처리 중인 요청을 마치고 종료 코드 0으로 끝난다.
"""
import getpass
import json
import os
import signal
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

PORT = int(os.environ.get("PORT", "8000"))
GREETING = os.environ.get("GREETING", "hello")


def log(level, msg):
    print(f"{level} pid={os.getpid()} {msg}", flush=True)


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path == "/slow":
            time.sleep(5)
        if self.path == "/crash":
            log("ERROR", "crash 요청으로 비정상 종료")
            os._exit(3)
        body = json.dumps({"pid": os.getpid(), "user": getpass.getuser(), "greeting": GREETING,
                           "forwarded_for": self.headers.get("X-Forwarded-For")}).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, fmt, *args):
        log("INFO", "request " + fmt % args)


def main():
    server = ThreadingHTTPServer(("127.0.0.1", PORT), Handler)
    # 기본값(daemon_threads=True)이면 종료할 때 처리 중인 요청 스레드를 기다리지 않는다
    server.daemon_threads = False
    server.block_on_close = True

    def on_term(signum, frame):
        log("INFO", f"signal {signal.Signals(signum).name} 받음, 정리 후 종료")
        threading.Thread(target=server.shutdown).start()

    signal.signal(signal.SIGTERM, on_term)
    log("INFO", f"listening 127.0.0.1:{PORT}")
    server.serve_forever()
    server.server_close()  # 처리 중인 요청 스레드가 끝날 때까지 기다린다
    log("INFO", "종료 완료")
    sys.exit(0)


if __name__ == "__main__":
    main()
