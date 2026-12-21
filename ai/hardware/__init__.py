"""TAEL AI v5 hardware awareness and graceful degradation package."""

from ai.hardware.monitor import (
    DegradationPolicy,
    DegradationTier,
    HardwareMonitor,
    HardwareSnapshot,
    default_psutil_sampler,
    evaluate_degradation,
)

__all__ = [
    "DegradationPolicy",
    "DegradationTier",
    "HardwareMonitor",
    "HardwareSnapshot",
    "default_psutil_sampler",
    "evaluate_degradation",
]
