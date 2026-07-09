"""Replay a previously recorded CAN log back onto a bus, honoring the
original inter-frame timing captured in the log."""
from __future__ import annotations

import time

import can


def replay_log(log_path: str, channel: str, interface: str, speed: float = 1.0) -> int:
    """Send frames from log_path onto the given bus.

    speed > 1 replays faster than real time, speed < 1 replays slower.
    Returns the number of frames sent.
    """
    bus = can.interface.Bus(channel=channel, interface=interface)
    count = 0
    last_timestamp: float | None = None
    try:
        with can.LogReader(log_path) as reader:
            for frame in reader:
                if last_timestamp is not None and frame.timestamp is not None:
                    gap = (frame.timestamp - last_timestamp) / speed
                    if gap > 0:
                        time.sleep(gap)
                last_timestamp = frame.timestamp
                bus.send(
                    can.Message(
                        arbitration_id=frame.arbitration_id,
                        data=frame.data,
                        is_extended_id=frame.is_extended_id,
                    )
                )
                count += 1
    finally:
        bus.shutdown()
    return count
