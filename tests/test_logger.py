import threading
import time

import can

from can_toolkit.logger import log_bus


def test_log_bus_records_frames(tmp_path):
    channel = "test-logger"
    out_path = tmp_path / "session.asc"

    def sender() -> None:
        time.sleep(0.2)
        sender_bus = can.interface.Bus(channel=channel, interface="virtual")
        sender_bus.send(can.Message(arbitration_id=0x100, data=b"\x01\x02", is_extended_id=False))
        sender_bus.shutdown()

    thread = threading.Thread(target=sender)
    thread.start()

    count = log_bus(channel=channel, interface="virtual", out_path=str(out_path), duration=0.6)
    thread.join()

    assert count == 1
    assert out_path.exists()
    assert out_path.stat().st_size > 0
