# can-toolkit

A CLI toolkit for working with CAN bus traffic: **log** live frames, **decode**
them against a DBC file into human-readable signals, **replay** a recorded
session with accurate timing, and run a **virtual ECU** that broadcasts
DBC-encoded signals on synthetic waveforms — useful for exercising a
decoder, dashboard, or nav stack without real hardware.

Built after doing exactly this kind of work (CAN signal integration, fleet
debugging) on production autonomous vehicles — this project reimplements the
same workflows as a standalone, hardware-optional tool.

## Choosing a backend

SocketCAN is Linux-only. This toolkit is built on
[python-can](https://python-can.readthedocs.io/), which abstracts the bus
backend, so the exact same code runs against:

- `--bustype udp_multicast` — a real UDP multicast group, works across
  separate processes/terminals on any OS (including Windows). This is what
  the quickstart below uses.
- `--bustype virtual` — an in-process virtual bus. Only visible to code
  running in the *same* Python process, so it's what the test suite uses
  (logger/replay/sim all run on background threads within one pytest
  process) — not suitable for two separate CLI invocations talking to each
  other.
- `--bustype socketcan` — real `can0`/`vcan0` interfaces on Linux, for actual
  hardware (a PCAN/Vector/Kvaser adapter, or an embedded board's CAN
  transceiver).

Swapping backends is a single CLI flag; nothing else changes.

## Install

```bash
pip install -e ".[dev]"
```

## Quickstart

Open two terminals. Both connect to the same UDP multicast group, so this
works across processes on any OS without real hardware.

**Terminal 1** — start the virtual ECU, broadcasting engine/brake signals
defined in [`examples/sim_config.yaml`](examples/sim_config.yaml):

```bash
cantoolkit sim --config examples/sim_config.yaml --channel 239.0.0.1 --bustype udp_multicast
```

**Terminal 2** — decode that traffic live against the DBC:

```bash
cantoolkit decode --dbc examples/example.dbc --channel 239.0.0.1 --bustype udp_multicast
```

```
   0.101234  EngineData               EngineRPM=2500.0  VehicleSpeed=0.0  CoolantTemp=85.1
   0.151456  BrakeStatus              BrakePressure=42.0  BrakeActive=0
   ...
```

Or record a session to a log file and decode it offline:

```bash
cantoolkit log --channel 239.0.0.1 --bustype udp_multicast --out session.asc --duration 10
cantoolkit decode --dbc examples/example.dbc --log session.asc
```

Replay a recorded log back onto a bus, preserving original frame timing:

```bash
cantoolkit replay --log session.asc --channel 239.0.0.1 --bustype udp_multicast --speed 2.0
```

## On real hardware (Linux)

```bash
sudo ip link add dev vcan0 type vcan   # or bring up a real can0 with the adapter's driver
sudo ip link set up vcan0

cantoolkit log --channel vcan0 --bustype socketcan --out session.asc
```

## Project layout

```
src/can_toolkit/
  cli.py           click CLI: log / decode / replay / sim
  logger.py        records live bus traffic to a log file
  decode.py        DBC decoding, from a live bus or a log file
  replay.py        replays a log back onto a bus with original timing
  virtual_ecu.py   YAML-configured node that broadcasts DBC-encoded signals
  signal_gen.py    waveform generators (sine, ramp, random walk, constant)
examples/
  example.dbc      sample DBC: EngineData, BrakeStatus messages
  sim_config.yaml  virtual ECU config using example.dbc
tests/             pytest suite, all using python-can's virtual backend
```

## Testing

```bash
pytest -v
```

CI runs the same suite on GitHub Actions across Python 3.10 and 3.12.

## Roadmap

- Request/response simulation (e.g. a UDS-style diagnostic echo) in the
  virtual ECU, beyond periodic broadcast
- CSV/Parquet export for decoded sessions
- DBC lint/validation subcommand
