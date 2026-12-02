"""Operator signal capture: visual tracks and the radar, held open together.

The RD-03D driver stays in the radar repo (`rd03d_udp.py`). It sends `radar`
datagrams to UDP 47012. The drone sends `visual` datagrams to UDP 47010.
This process binds both ports at startup and reads them in one loop, so the
radar link is up for the whole time the operator is capturing tracks.

ROAREE fuses those same ports. If it is already bound, this process reports
that and exits instead of opening a second copy.
"""

from __future__ import annotations

import argparse
import json
import select
import socket
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path


VISUAL_PORT = 47010
RADAR_PORT = 47012


def classify(msg: dict) -> str | None:
    kind = msg.get("type")
    if kind in ("visual", "radar"):
        return kind
    return None


def open_link(bind: str, port: int) -> socket.socket:
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    sock.bind((bind, port))
    sock.setblocking(False)
    return sock


def format_report(kind: str, msg: dict, addr: str) -> str:
    tracks = msg.get("tracks") or []
    if kind == "radar":
        return f"{addr} radar src={msg.get('src')} plots={len(tracks)}"
    pursuer = msg.get("pursuer") or {}
    return (
        f"{addr} visual src={msg.get('src')} mode={pursuer.get('mode')} "
        f"reason={pursuer.get('reason')} tracks={len(tracks)}"
    )


def fresh_state() -> dict:
    return {"visual": None, "radar": None, "lock": threading.Lock()}


def snapshot(state: dict) -> dict:
    with state["lock"]:
        return {"visual": state["visual"], "radar": state["radar"]}


def remember(state: dict, kind: str, msg: dict) -> None:
    if kind not in ("visual", "radar"):
        return
    with state["lock"]:
        state[kind] = msg


def start_grid(port: int, state: dict):
    page = (Path(__file__).resolve().parent / "grid.html").read_bytes()

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *_args):
            return

        def do_GET(self):
            path = self.path.split("?", 1)[0]
            if path == "/state.json":
                body = json.dumps(snapshot(state)).encode()
                ctype = "application/json"
            else:
                body, ctype = page, "text/html; charset=utf-8"
            self.send_response(200)
            self.send_header("Content-Type", ctype)
            self.send_header("Cache-Control", "no-store")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

    server = ThreadingHTTPServer(("127.0.0.1", port), Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server


def serve(
    bind: str,
    visual_port: int,
    radar_port: int,
    log=print,
    stop=lambda: False,
    state: dict | None = None,
    http_port: int | None = None,
) -> None:
    """Bind the visual and radar sockets together, then read whichever is ready."""
    state = state or fresh_state()
    visual = open_link(bind, visual_port)
    radar = open_link(bind, radar_port)
    links = {visual: "visual", radar: "radar"}
    log(f"visual connected on udp/{visual.getsockname()[1]}")
    log(f"radar connected on udp/{radar.getsockname()[1]}")
    if http_port is not None:
        grid = start_grid(http_port, state)
        url = f"http://127.0.0.1:{grid.server_address[1]}"
        log(f"pursuit state {url}/state.json")
    try:
        while not stop():
            readable, _, _ = select.select(list(links), [], [], 0.2)
            for sock in readable:
                while True:
                    try:
                        data, addr = sock.recvfrom(65535)
                    except BlockingIOError:
                        break
                    try:
                        msg = json.loads(data.decode())
                    except (UnicodeDecodeError, json.JSONDecodeError):
                        continue
                    if not isinstance(msg, dict):
                        continue
                    kind = classify(msg) or links[sock]
                    remember(state, kind, msg)
                    log(format_report(kind, msg, addr[0]))
    finally:
        visual.close()
        radar.close()


def main() -> None:
    p = argparse.ArgumentParser(description="Capture drone tracks and radar plots together")
    p.add_argument("--bind", default="0.0.0.0")
    p.add_argument("--visual-port", type=int, default=VISUAL_PORT)
    p.add_argument("--radar-port", type=int, default=RADAR_PORT)
    p.add_argument("--http", type=int, default=8091, help="state feed for the dashboard; 0 disables it")
    args = p.parse_args()
    try:
        serve(
            args.bind,
            args.visual_port,
            args.radar_port,
            http_port=None if args.http == 0 else args.http,
        )
    except OSError as error:
        print(
            f"visual udp/{args.visual_port} and radar udp/{args.radar_port} "
            f"are already open ({error}). Leave that process running; "
            "the radar connection is already up."
        )


if __name__ == "__main__":
    main()
