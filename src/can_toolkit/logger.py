"""Live CAN bus logging to file. Output format is inferred by python-can from
the file extension (.asc, .blf, .csv, .log, .trc)."""
from __future__ import annotations

import time
from typing import Optional

import can


class _CountingListener(can.Listener):
    def __init__(self) -> None:
        self.count = 0

    def on_message_received(self, msg: can.Message) -> None:
        self.count += 1


def log_bus(channel: str, interface: str, out_path: str, duration: Optional[float] = None) -> int:
    """Record frames from a CAN bus to out_path until interrupted or duration elapses.

    Returns the number of frames logged.
    """
    bus = can.interface.Bus(channel=channel, interface=interface)
    writer = can.Logger(out_path)
    counter = _CountingListener()
    notifier = can.Notifier(bus, [writer, counter])
    start = time.monotonic()
    try:
        while duration is None or time.monotonic() - start < duration:
            time.sleep(0.1)
    except KeyboardInterrupt:
        pass
    finally:
        notifier.stop()
        writer.stop()
        bus.shutdown()
    return counter.count
