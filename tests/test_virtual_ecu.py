from pathlib import Path

import can

from can_toolkit.virtual_ecu import VirtualECU

CONFIG_DIR = Path(__file__).parent.parent / "examples"


def test_virtual_ecu_broadcasts_dbc_encoded_signals():
    channel = "test-ecu"
    listener_bus = can.interface.Bus(channel=channel, interface="virtual")

    ecu = VirtualECU(str(CONFIG_DIR / "sim_config.yaml"), channel=channel, interface="virtual")
    ecu.start()
    try:
        frame = listener_bus.recv(timeout=2)
        assert frame is not None
        assert frame.arbitration_id in (256, 512)
    finally:
        ecu.stop()
        listener_bus.shutdown()
