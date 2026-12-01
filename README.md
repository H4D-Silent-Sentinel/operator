# operator

Ground station UI for Silent Sentinel. This repo is the operator's screen: the Visual Tracker dashboard, the desktop window, and a display-only capture of the drone's track reports.

The on-drone checkout is the sibling repo drone-backend (`../drone-backend`). Models and footage stay there. The Python package inside that checkout is still named `visual_tracker`. Set `DRONE_BACKEND` if it is not the sibling folder `../drone-backend`. `VISUAL_TRACKER` still works when `DRONE_BACKEND` is unset.

## What does not live here

These already have their own repos. This tree does not copy them.

| Concern | Repo |
|---|---|
| YOLO, ByteTrack, pursuit, flight-controller commands | drone-backend (`on_drone/`) |
| Fusion, map, TAK, sensor mute | [roaree](https://github.com/H4D-Silent-Sentinel/roaree) |
| Acoustic nodes and LoRa | [sentinel](https://github.com/H4D-Silent-Sentinel/sentinel) |
| RD-03D bench radar | [radar](https://github.com/H4D-Silent-Sentinel/radar) |
| TBS Tango 2 sticks and the manual/autonomous switch | [tango](https://github.com/H4D-Silent-Sentinel/tango) (`tango` for the C2, `tango fly` for pursuit) |

`capture/downlink.py` opens the drone track port (UDP 47010) and the radar port (UDP 47012) in the same process and keeps both open. The RD-03D itself is still read by the radar repo:

```sh
python rd03d_udp.py --port /dev/cu.usbmodemXXXX --lat LAT --lon LON --yaw YAW --c2 127.0.0.1:47012
python -m capture.downlink
```

ROAREE fuses those same two ports. If it is already running, the downlink leaves the ports to it. The radar driver is not copied into this repo.

When capture is running, the pursuit grid is at http://127.0.0.1:8091.

## Run

From the on-drone checkout, create `.venv` and install `requirements.txt` (see that repo). Then from this folder:

```sh
export DRONE_BACKEND="../drone-backend"
"$DRONE_BACKEND/.venv/bin/python" dashboard/app.py
```

Or double-click **Start Tracker.command** / **Start Tracker.bat**. Those launchers use the sibling drone-backend virtualenv.

Bench the downlink against a simulated pursuit loop:

```sh
# terminal 1, from operator
python3 -m capture.downlink
# terminal 2, from drone-backend
PYTHONPATH=. python3 -m on_drone.main --sim --backend null
```
