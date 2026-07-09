"""Virtual ECU: broadcasts DBC-encoded signals on a CAN bus using
configurable waveform generators (sine, ramp, random walk, constant).

Useful for exercising a decoder/dashboard/nav stack without real hardware,
and for CI, since it runs over python-can's virtual backend.
"""
from __future__ import annotations

import threading
import time
from pathlib import Path
from typing import Any

import can
import cantools
import yaml

from can_toolkit.signal_gen import Generator, build_generator


class VirtualECU:
    def __init__(self, config_path: str, channel: str, interface: str) -> None:
        config_file = Path(config_path)
        config: dict[str, Any] = yaml.safe_load(config_file.read_text())

        dbc_path = Path(config["dbc"])
        if not dbc_path.is_absolute():
            dbc_path = config_file.parent / dbc_path
        self.db = cantools.database.load_file(str(dbc_path))

        self.channel = channel
        self.interface = interface
        self._bus: can.BusABC | None = None
        self._nodes: list[tuple[Any, float, dict[str, Generator]]] = []
        for node_cfg in config["messages"]:
            message = self.db.get_message_by_name(node_cfg["name"])
            generators = {
                signal_name: build_generator(spec)
                for signal_name, spec in node_cfg["signals"].items()
            }
            self._nodes.append((message, node_cfg["cycle_ms"] / 1000.0, generators))

        self._stop = threading.Event()
        self._threads: list[threading.Thread] = []

    def start(self) -> None:
        self._bus = can.interface.Bus(channel=self.channel, interface=self.interface)
        start_time = time.monotonic()
        for message, cycle_s, generators in self._nodes:
            thread = threading.Thread(
                target=self._broadcast_loop,
                args=(message, cycle_s, generators, start_time),
                daemon=True,
            )
            self._threads.append(thread)
            thread.start()

    def _broadcast_loop(self, message: Any, cycle_s: float, generators: dict[str, Generator], start_time: float) -> None:
        assert self._bus is not None
        while not self._stop.is_set():
            t = time.monotonic() - start_time
            values = {name: gen(t) for name, gen in generators.items()}
            data = message.encode(values)
            self._bus.send(
                can.Message(
                    arbitration_id=message.frame_id,
                    data=data,
                    is_extended_id=message.is_extended_frame,
                )
            )
            self._stop.wait(cycle_s)

    def stop(self) -> None:
        self._stop.set()
        for thread in self._threads:
            thread.join(timeout=1)
        if self._bus is not None:
            self._bus.shutdown()
