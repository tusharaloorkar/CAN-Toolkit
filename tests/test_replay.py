import threading

import can

from can_toolkit.replay import replay_log


def test_replay_log_sends_frames(tmp_path):
    channel = "test-replay"
    log_path = tmp_path / "session.log"

    writer = can.Logger(str(log_path))
    writer.on_message_received(can.Message(arbitration_id=0x200, data=b"\x0a", is_extended_id=False, timestamp=0.0))
    writer.on_message_received(can.Message(arbitration_id=0x201, data=b"\x0b", is_extended_id=False, timestamp=0.05))
    writer.stop()

    received: list[int] = []
    listener_bus = can.interface.Bus(channel=channel, interface="virtual")

    def listen() -> None:
        for _ in range(2):
            msg = listener_bus.recv(timeout=2)
            if msg:
                received.append(msg.arbitration_id)

    thread = threading.Thread(target=listen)
    thread.start()

    count = replay_log(str(log_path), channel=channel, interface="virtual", speed=50.0)
    thread.join(timeout=3)
    listener_bus.shutdown()

    assert count == 2
    assert received == [0x200, 0x201]
