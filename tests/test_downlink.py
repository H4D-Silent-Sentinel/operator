import json
import socket
import threading
import time
import urllib.request

from capture.downlink import classify, format_report, fresh_state, serve, snapshot


def test_classify_keeps_visual_and_radar():
    assert classify({"type": "visual"}) == "visual"
    assert classify({"type": "radar"}) == "radar"
    assert classify({"type": "cue"}) is None


def test_both_links_receive_in_one_process():
    seen = []
    stop = threading.Event()

    def log(line):
        seen.append(line)

    thread = threading.Thread(
        target=serve,
        args=("127.0.0.1", 0, 0),
        kwargs={"log": log, "stop": stop.is_set},
        daemon=True,
    )
    thread.start()
    deadline = time.time() + 2
    while time.time() < deadline and not (
        any(line.startswith("visual connected") for line in seen)
        and any(line.startswith("radar connected") for line in seen)
    ):
        time.sleep(0.01)
    visual_port = int(next(line.rsplit("/", 1)[-1] for line in seen if line.startswith("visual connected")))
    radar_port = int(next(line.rsplit("/", 1)[-1] for line in seen if line.startswith("radar connected")))
    sender = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    sender.sendto(json.dumps({"type": "visual", "src": "chaser-1", "tracks": []}).encode(), ("127.0.0.1", visual_port))
    sender.sendto(
        json.dumps({"type": "radar", "src": "radar-1", "tracks": [{"id": 1}]}).encode(),
        ("127.0.0.1", radar_port),
    )
    deadline = time.time() + 2
    while time.time() < deadline and not (
        any("visual src=chaser-1" in line for line in seen)
        and any("radar src=radar-1" in line for line in seen)
    ):
        time.sleep(0.01)
    stop.set()
    thread.join(1)
    text = "\n".join(seen)
    assert "visual connected" in text
    assert "radar connected" in text
    assert "visual src=chaser-1" in text
    assert "radar src=radar-1" in text
    assert "plots=1" in text


def test_report_lines_name_the_sensor():
    assert "plots=2" in format_report("radar", {"src": "radar-1", "tracks": [{}, {}]}, "10.0.0.2")
    assert "tracks=0" in format_report("visual", {"src": "chaser-1", "tracks": []}, "10.0.0.3")


def _wait_until(pred, timeout=2):
    deadline = time.time() + timeout
    while time.time() < deadline and not pred():
        time.sleep(0.01)
    return pred()


def _port(seen, prefix):
    line = next(item for item in seen if item.startswith(prefix))
    return int(line.rsplit("/", 1)[-1].rsplit(":", 1)[-1])


def test_serve_stores_visual_sticks_and_radar():
    seen = []
    stop = threading.Event()
    state = fresh_state()
    visual = {
        "type": "visual",
        "src": "chaser-1",
        "tracks": [],
        "pursuer": {
            "mode": "autonomous",
            "reason": "locked",
            "sticks": {"roll": 0.2, "pitch": -0.1, "yaw": 0.0, "throttle": 0.55},
        },
    }
    radar = {"type": "radar", "src": "radar-1", "tracks": [{"id": 7}]}
    thread = threading.Thread(
        target=serve,
        args=("127.0.0.1", 0, 0),
        kwargs={"log": seen.append, "stop": stop.is_set, "state": state, "http_port": 0},
        daemon=True,
    )
    thread.start()
    try:
        assert _wait_until(
            lambda: any(line.startswith("visual connected") for line in seen)
            and any(line.startswith("radar connected") for line in seen)
        )
        sender = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        sender.sendto(json.dumps(visual).encode(), ("127.0.0.1", _port(seen, "visual connected")))
        sender.sendto(json.dumps(radar).encode(), ("127.0.0.1", _port(seen, "radar connected")))
        assert _wait_until(
            lambda: any("visual src=chaser-1" in line for line in seen)
            and any("radar src=radar-1" in line for line in seen)
        )
        stored = snapshot(state)
        assert stored["visual"] == visual
        assert stored["visual"]["pursuer"]["sticks"] == visual["pursuer"]["sticks"]
        assert stored["radar"] == radar
    finally:
        stop.set()
        thread.join(1)


def test_state_json_returns_visual_sticks():
    seen = []
    stop = threading.Event()
    visual = {
        "type": "visual",
        "src": "chaser-1",
        "tracks": [{"id": 3}],
        "pursuer": {
            "mode": "manual",
            "reason": "switch",
            "sticks": {"roll": -0.4, "pitch": 0.15, "yaw": 0.05, "throttle": 0.3},
        },
    }
    thread = threading.Thread(
        target=serve,
        args=("127.0.0.1", 0, 0),
        kwargs={"log": seen.append, "stop": stop.is_set, "http_port": 0},
        daemon=True,
    )
    thread.start()
    try:
        assert _wait_until(lambda: any(line.startswith("pursuit grid http://") for line in seen))
        assert _wait_until(lambda: any(line.startswith("visual connected") for line in seen))
        grid = next(line for line in seen if line.startswith("pursuit grid http://"))
        http_port = int(grid.rsplit(":", 1)[-1])
        sender = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        sender.sendto(json.dumps(visual).encode(), ("127.0.0.1", _port(seen, "visual connected")))
        assert _wait_until(lambda: any("visual src=chaser-1" in line for line in seen))
        with urllib.request.urlopen(f"http://127.0.0.1:{http_port}/state.json", timeout=2) as resp:
            body = json.load(resp)
        assert body["visual"] == visual
        assert body["visual"]["pursuer"]["sticks"]["throttle"] == 0.3
    finally:
        stop.set()
        thread.join(1)
