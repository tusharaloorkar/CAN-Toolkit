from pathlib import Path

import can
import cantools
from cantools.database import Database
from cantools.database.can.message import Message
from cantools.database.can.signal import Signal
from cantools.database.conversion import LinearConversion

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


def test_decode_frame_respects_extended_id_flag_on_colliding_frame_id():
    # A standard-ID message and an extended-ID message can legally share the
    # same numeric frame ID (extended IDs are 29-bit, standard are 11-bit).
    # decode_frame must use is_extended_id to pick the right one.
    std_signal = Signal(
        name="StdSignal", start=0, length=8, conversion=LinearConversion(scale=1, offset=0, is_float=False)
    )
    std_message = Message(
        frame_id=0x123, name="StdMsg", length=1, signals=[std_signal], is_extended_frame=False
    )
    ext_signal = Signal(
        name="ExtSignal", start=0, length=8, conversion=LinearConversion(scale=2, offset=0, is_float=False)
    )
    ext_message = Message(
        frame_id=0x123, name="ExtMsg", length=1, signals=[ext_signal], is_extended_frame=True
    )
    db = Database(messages=[std_message, ext_message])

    data = ext_message.encode({"ExtSignal": 100})
    frame = can.Message(arbitration_id=0x123, data=data, is_extended_id=True)

    decoded = decode_frame(db, frame)

    assert decoded is not None
    name, signals = decoded
    assert name == "ExtMsg"
    assert signals["ExtSignal"] == 100
