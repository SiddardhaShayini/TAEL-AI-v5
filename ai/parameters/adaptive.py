"""Task-Adaptive Parameter System for TAEL AI v5 (TAEL_Vision_Plan.md §14)."""

from __future__ import annotations

from dataclasses import dataclass
import re
from typing import Any, Dict, Literal, Optional

from ai.providers.base import GenerationConfig

TaskType = Literal["math_logic", "programming", "rag_factual", "creative", "general"]

_TASK_PRESETS: Dict[TaskType, Dict[str, Any]] = {
    "math_logic": {"temperature": 0.1, "top_p": 0.85, "max_tokens": 1536},
    "programming": {"temperature": 0.2, "top_p": 0.90, "max_tokens": 2048},
    "rag_factual": {"temperature": 0.2, "top_p": 0.85, "max_tokens": 1536},
    "general": {"temperature": 0.7, "top_p": 0.92, "max_tokens": 1536},
    "creative": {"temperature": 0.8, "top_p": 0.95, "max_tokens": 1536},
}

_MATH_PATTERNS = re.compile(
    r"\b(solve|equation|integral|derivative|matrix|theorem|proof|probability|"
    r"calculate|arithmetic|algebra|geometry|calculus|logic puzzle|evaluate)\b|[=+\-*/^]{2,}|\d+\s*[+\-*/]\s*\d+",
    re.IGNORECASE,
)
_CODE_PATTERNS = re.compile(
    r"\b(python|rust|typescript|javascript|react|sql|sqlite|tauri|css|html|"
    r"debug|refactor|function|class|stack trace|traceback|compile|cargo|npm|"
    r"algorithm|regex|json|api|code|script|bug|error)\b|```",
    re.IGNORECASE,
)
_CREATIVE_PATTERNS = re.compile(
    r"\b(story|poem|creative|brainstorm|fiction|character|dialogue|metaphor|"
    r"slogan|essay|narrative|imagine|write a song)\b",
    re.IGNORECASE,
)


@dataclass
class AdaptiveResult:
    """Resolved task classification and final GenerationConfig."""

    task_type: TaskType
    adaptive_enabled: bool
    config: GenerationConfig


class AdaptiveParameterEngine:
    """Detects task complexity/type and produces hardware-bounded GenerationConfig."""

    def detect_task(self, prompt: str, *, has_rag_context: bool = False) -> TaskType:
        text = prompt.strip()
        if not text:
            return "general"
        if _CODE_PATTERNS.search(text):
            return "programming"
        if _MATH_PATTERNS.search(text):
            return "math_logic"
        if has_rag_context:
            return "rag_factual"
        if _CREATIVE_PATTERNS.search(text):
            return "creative"
        return "general"

    def resolve(
        self,
        prompt: str,
        app_config: Dict[str, Any],
        *,
        has_rag_context: bool = False,
        adaptive_enabled: Optional[bool] = None,
        manual_overrides: Optional[Dict[str, Any]] = None,
        hardware_caps: Optional[Dict[str, Any]] = None,
    ) -> AdaptiveResult:
        model_cfg = app_config.get("model", {})
        if adaptive_enabled is None:
            adaptive_enabled = bool(app_config.get("adaptive_parameters", {}).get("enabled", True))

        task_type = self.detect_task(prompt, has_rag_context=has_rag_context)

        if adaptive_enabled:
            preset = _TASK_PRESETS[task_type]
            temperature = float(preset["temperature"])
            top_p = float(preset["top_p"])
            max_tokens = int(preset["max_tokens"])
        else:
            temperature = float(model_cfg.get("temperature", 0.7))
            top_p = float(model_cfg.get("top_p", 0.9))
            max_tokens = int(model_cfg.get("max_tokens", 1024))

        context_length = int(model_cfg.get("context_length", 4096))
        threads = int(model_cfg.get("threads", 4))
        batch_size = int(model_cfg.get("batch_size", 256))

        if manual_overrides:
            if "temperature" in manual_overrides:
                temperature = float(manual_overrides["temperature"])
            if "top_p" in manual_overrides:
                top_p = float(manual_overrides["top_p"])
            if "max_tokens" in manual_overrides:
                max_tokens = int(manual_overrides["max_tokens"])

        # Hardware caps (Phase 5 integration) always take precedence to prevent OOM.
        if hardware_caps:
            if "max_context_length" in hardware_caps:
                context_length = min(context_length, int(hardware_caps["max_context_length"]))
            if "max_tokens" in hardware_caps:
                max_tokens = min(max_tokens, int(hardware_caps["max_tokens"]))
            if "max_threads" in hardware_caps:
                threads = min(threads, int(hardware_caps["max_threads"]))
            if "max_batch_size" in hardware_caps:
                batch_size = min(batch_size, int(hardware_caps["max_batch_size"]))

        return AdaptiveResult(
            task_type=task_type,
            adaptive_enabled=adaptive_enabled,
            config=GenerationConfig(
                temperature=temperature,
                top_p=top_p,
                max_tokens=max_tokens,
                context_length=context_length,
                threads=threads,
                batch_size=batch_size,
            ),
        )
