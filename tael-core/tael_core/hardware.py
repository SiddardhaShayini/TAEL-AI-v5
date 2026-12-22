"""Core hardware monitoring and degradation policy exports."""

from __future__ import annotations

import tael_core  # noqa: F401

from ai.hardware import (
    DegradationPolicy,
    HardwareMonitor,
    HardwareSnapshot,
    evaluate_degradation,
)

__all__ = [
    "DegradationPolicy",
    "HardwareMonitor",
    "HardwareSnapshot",
    "evaluate_degradation",
]
