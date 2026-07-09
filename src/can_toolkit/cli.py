"""Command-line entry point for can-toolkit."""
from __future__ import annotations

import time
from typing import Optional

import click

from can_toolkit.decode import decode_live, decode_log
from can_toolkit.logger import log_bus
from can_toolkit.replay import replay_log
from can_toolkit.virtual_ecu import VirtualECU


@click.group()
def main() -> None:
    """CAN bus logging, DBC decoding, replay, and virtual ECU simulation."""


@main.command()
@click.option("--channel", default="vcan0", show_default=True, help="CAN channel/interface name.")
@click.option("--bustype", "interface", default="virtual", show_default=True, help="python-can backend (virtual, socketcan, pcan, vector, ...).")
@click.option("--out", "out_path", required=True, help="Output log file. Format inferred from extension (.asc, .blf, .csv, .log).")
@click.option("--duration", type=float, default=None, help="Stop after this many seconds (default: run until Ctrl+C).")
def log(channel: str, interface: str, out_path: str, duration: Optional[float]) -> None:
    """Record live CAN traffic to a log file."""
    click.echo(f"Logging {channel} ({interface}) -> {out_path}. Press Ctrl+C to stop.")
    count = log_bus(channel=channel, interface=interface, out_path=out_path, duration=duration)
    click.echo(f"Logged {count} frames.")


@main.command()
@click.option("--dbc", "dbc_path", required=True, help="Path to DBC file.")
@click.option("--log", "log_path", default=None, help="Decode frames from a log file instead of a live bus.")
@click.option("--channel", default="vcan0", show_default=True)
@click.option("--bustype", "interface", default="virtual", show_default=True)
def decode(dbc_path: str, log_path: Optional[str], channel: str, interface: str) -> None:
    """Decode CAN frames against a DBC file, from a log file or a live bus."""
    if log_path:
        for line in decode_log(dbc_path, log_path):
            click.echo(line)
    else:
        click.echo(f"Decoding live traffic on {channel} ({interface}). Press Ctrl+C to stop.")
        decode_live(dbc_path, channel=channel, interface=interface)


@main.command()
@click.option("--log", "log_path", required=True, help="Log file to replay.")
@click.option("--channel", default="vcan0", show_default=True)
@click.option("--bustype", "interface", default="virtual", show_default=True)
@click.option("--speed", type=float, default=1.0, show_default=True, help="Playback speed multiplier.")
def replay(log_path: str, channel: str, interface: str, speed: float) -> None:
    """Replay a recorded log back onto a CAN bus, preserving original timing."""
    count = replay_log(log_path, channel=channel, interface=interface, speed=speed)
    click.echo(f"Replayed {count} frames.")


@main.command()
@click.option("--config", "config_path", required=True, help="YAML config describing the simulated ECU.")
@click.option("--channel", default="vcan0", show_default=True)
@click.option("--bustype", "interface", default="virtual", show_default=True)
def sim(config_path: str, channel: str, interface: str) -> None:
    """Run a virtual ECU that broadcasts DBC-encoded signals on a CAN bus."""
    ecu = VirtualECU(config_path, channel=channel, interface=interface)
    ecu.start()
    click.echo(f"Virtual ECU running on {channel} ({interface}). Press Ctrl+C to stop.")
    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        pass
    finally:
        ecu.stop()


if __name__ == "__main__":
    main()
