"""Signal value generators used by the virtual ECU simulator.

Each generator is a function of elapsed time (seconds) -> signal value,
so the virtual ECU can sample them independently of its broadcast rate.
"""
from __future__ import annotations

import math
import random
from typing import Callable

Generator = Callable[[float], float]


def constant(value: float) -> Generator:
    return lambda t: value


def sine(amplitude: float, period_s: float, offset: float = 0.0) -> Generator:
    return lambda t: offset + amplitude * math.sin(2 * math.pi * t / period_s)


def ramp(rate_per_s: float, minimum: float, maximum: float) -> Generator:
    span = maximum - minimum

    def _gen(t: float) -> float:
        return minimum + (rate_per_s * t) % span

    return _gen


def random_walk(minimum: float, maximum: float, step: float) -> Generator:
    state = {"value": (minimum + maximum) / 2}

    def _gen(_t: float) -> float:
        state["value"] += random.uniform(-step, step)
        state["value"] = max(minimum, min(maximum, state["value"]))
        return state["value"]

    return _gen


BUILDERS: dict[str, Callable[..., Generator]] = {
    "constant": constant,
    "sine": sine,
    "ramp": ramp,
    "random_walk": random_walk,
}


def build_generator(spec: dict) -> Generator:
    kind = spec["type"]
    kwargs = {k: v for k, v in spec.items() if k != "type"}
    return BUILDERS[kind](**kwargs)
