from pathlib import Path

import can
import cantools

from can_toolkit.decode import decode_frame

DBC_PATH = Path(__file__).parent.parent / "examples" / "example.dbc"


def test_decode_frame_known_message():
    db = cantools.database.load_file(str(DBC_PATH))
    message = db.get_message_by_name("EngineData")
    data = message.encode({"EngineRPM": 3000.0, "VehicleSpeed": 60, "CoolantTemp": 90})
    frame = can.Message(arbitration_id=message.frame_id, data=data, is_extended_id=False)

    decoded = decode_frame(db, frame)

    assert decoded is not None
    name, signals = decoded
    assert name == "EngineData"
    assert signals["VehicleSpeed"] == 60


def test_decode_frame_unknown_id_returns_none():
    db = cantools.database.load_file(str(DBC_PATH))
    frame = can.Message(arbitration_id=0x999, data=bytes(8), is_extended_id=False)

    assert decode_frame(db, frame) is None
