"""DBC-based CAN frame decoding, from a live bus or a recorded log."""
from __future__ import annotations

from typing import Iterator, Optional

import can
import cantools
from cantools.database import Database
from cantools.database.errors import DecodeError


def load_database(dbc_path: str) -> Database:
    return cantools.database.load_file(dbc_path)


def decode_frame(db: Database, frame: can.Message) -> Optional[tuple[str, dict]]:
    """Decode a single CAN frame against the DBC.

    Returns (message_name, signals) or None if the arbitration ID isn't in
    the database, or the payload doesn't match the message's layout.
    """
    try:
        message = db.get_message_by_frame_id(
            frame.arbitration_id, force_extended_id=frame.is_extended_id
        )
    except KeyError:
        return None
    try:
        signals = message.decode(frame.data)
    except DecodeError:
        return None
    return message.name, signals


def format_decoded(timestamp: float, name: str, signals: dict) -> str:
    signal_str = "  ".join(f"{key}={value}" for key, value in signals.items())
    return f"{timestamp:14.6f}  {name:<24} {signal_str}"


def decode_log(dbc_path: str, log_path: str) -> Iterator[str]:
    db = load_database(dbc_path)
    with can.LogReader(log_path) as reader:
        for frame in reader:
            decoded = decode_frame(db, frame)
            if decoded is None:
                continue
            name, signals = decoded
            yield format_decoded(frame.timestamp or 0.0, name, signals)


def decode_live(dbc_path: str, channel: str, interface: str) -> None:
    db = load_database(dbc_path)
    bus = can.interface.Bus(channel=channel, interface=interface)
    try:
        for frame in bus:
            decoded = decode_frame(db, frame)
            if decoded is None:
                continue
            name, signals = decoded
            print(format_decoded(frame.timestamp or 0.0, name, signals))
    except KeyboardInterrupt:
        pass
    finally:
        bus.shutdown()