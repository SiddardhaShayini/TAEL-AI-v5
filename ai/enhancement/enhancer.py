"""Human-verified Prompt Enhancement pipeline for TAEL AI v5 (TAEL_Vision_Plan.md §13)."""

from __future__ import annotations

from dataclasses import dataclass
import re
from typing import Literal, Optional
import uuid

from ai.prompts.system_prompt import PROMPT_ENHANCER_INSTRUCTION
from ai.providers.base import GenerationConfig, IModelProvider
from database.db_manager import DatabaseManager

DraftStatus = Literal["pending_review", "approved", "edited", "skipped"]
ReviewAction = Literal["approve", "edit", "skip"]


class PromptNotVerifiedError(RuntimeError):
    """Raised if an enhanced prompt draft is dispatched without user verification."""


@dataclass
class EnhancedPromptDraft:
    """Represents a prompt enhancement awaiting or resolved by human verification."""

    draft_id: str
    original_prompt: str
    enhanced_prompt: str
    status: DraftStatus = "pending_review"
    final_prompt: Optional[str] = None
    method: Literal["deterministic", "model"] = "deterministic"


_BUG_FIX_RE = re.compile(
    r"\b(bug|error|fix|debug|exception|traceback|failing|broken|crash|issue|not working)\b",
    re.IGNORECASE,
)
_CODE_EXAMPLE_RE = re.compile(
    r"\b(example|snippet|sample|implement|write|create|build|python|rust|typescript|sql|code|script|function)\b",
    re.IGNORECASE,
)
_COMPARE_RE = re.compile(r"\b(compare|difference between|vs\.?|versus|pros and cons)\b", re.IGNORECASE)
_EXPLAIN_RE = re.compile(r"\b(explain|what is|how does|how do|how to|why does|summarize|summary|overview)\b", re.IGNORECASE)
_CREATIVE_RE = re.compile(r"\b(story|poem|creative|brainstorm|ideas|slogan|essay|dialogue)\b", re.IGNORECASE)


def _deterministic_enhance(raw_prompt: str) -> str:
    """Clarify and structure prompts according to actual user intent without inventing facts."""
    cleaned = " ".join(raw_prompt.strip().split())
    if not cleaned:
        return ""

    word_count = len(cleaned.split())
    if word_count >= 35 or "\n" in raw_prompt.strip():
        return cleaned

    is_bug_fix = bool(_BUG_FIX_RE.search(cleaned))
    is_code_example = bool(_CODE_EXAMPLE_RE.search(cleaned))
    is_explain = bool(_EXPLAIN_RE.search(cleaned))

    if is_bug_fix and not is_code_example:
        return (
            f"{cleaned}\n\n"
            "Please identify the likely root cause, explain why it occurs concisely, "
            "and provide a clean working fix with key edge cases noted."
        )

    if is_code_example and is_explain:
        return (
            f"{cleaned}\n\n"
            "Provide a clean, minimal, runnable code example first, followed by a clear "
            "step-by-step explanation of how the flow works."
        )

    if is_code_example:
        return (
            f"{cleaned}\n\n"
            "Provide clean, well-structured, runnable code with brief comments and a short "
            "usage note."
        )

    if _COMPARE_RE.search(cleaned):
        return (
            f"{cleaned}\n\n"
            "Compare the key differences, trade-offs, and practical scenarios for choosing each option."
        )

    if is_explain:
        return (
            f"{cleaned}\n\n"
            "Explain clearly in plain language, cover the core steps or mechanism, "
            "and include a concise practical example."
        )

    if _CREATIVE_RE.search(cleaned):
        return (
            f"{cleaned}\n\n"
            "Keep the tone natural and engaging with clear structure and vivid details."
        )

    if word_count <= 6:
        return (
            f"{cleaned}\n\n"
            "Provide a clear, accurate, and well-structured response. "
            "If anything is ambiguous, state your assumptions briefly."
        )

    return cleaned


class PromptEnhancer:
    """Generates enhanced prompt drafts and enforces mandatory human verification."""

    def enhance(
        self,
        raw_prompt: str,
        *,
        provider: Optional[IModelProvider] = None,
        use_model: bool = False,
    ) -> EnhancedPromptDraft:
        """Create a pending-review draft. Never auto-dispatches to inference."""
        original = raw_prompt.strip()
        method: Literal["deterministic", "model"] = "deterministic"
        enhanced = _deterministic_enhance(original)

        if use_model and provider is not None and provider.health().get("loaded"):
            rewriter_prompt = (
                f"[SYSTEM]\n{PROMPT_ENHANCER_INSTRUCTION}\n\n"
                f"[USER]\n{original}\n\n[ASSISTANT]\n"
            )
            candidate = provider.generate(
                rewriter_prompt,
                GenerationConfig(temperature=0.2, top_p=0.9, max_tokens=256, threads=2),
            ).strip()
            candidate = re.sub(r"^[\"']|[\"']$", "", candidate).strip()
            if candidate:
                enhanced = candidate
                method = "model"

        return EnhancedPromptDraft(
            draft_id=str(uuid.uuid4()),
            original_prompt=original,
            enhanced_prompt=enhanced,
            status="pending_review",
            final_prompt=None,
            method=method,
        )

    def resolve(
        self,
        draft: EnhancedPromptDraft,
        action: ReviewAction,
        *,
        edited_prompt: Optional[str] = None,
        db: Optional[DatabaseManager] = None,
    ) -> str:
        """Apply human verification decision and optionally record in prompt_history."""
        if action == "approve":
            draft.status = "approved"
            draft.final_prompt = draft.enhanced_prompt
            accepted = True
        elif action == "edit":
            if edited_prompt is None or not edited_prompt.strip():
                raise ValueError("edited_prompt must be non-empty when action is 'edit'")
            draft.status = "edited"
            draft.final_prompt = edited_prompt.strip()
            draft.enhanced_prompt = draft.final_prompt
            accepted = True
        elif action == "skip":
            draft.status = "skipped"
            draft.final_prompt = draft.original_prompt
            accepted = False
        else:
            raise ValueError(f"Unsupported review action: {action}")

        if db is not None:
            db.prompt_history.record(
                original_prompt=draft.original_prompt,
                enhanced_prompt=draft.enhanced_prompt,
                accepted=accepted,
            )

        return draft.final_prompt

    @staticmethod
    def verify_ready_to_send(draft: EnhancedPromptDraft) -> str:
        """Ensure a draft has passed human verification before model dispatch."""
        if draft.status == "pending_review" or draft.final_prompt is None:
            raise PromptNotVerifiedError(
                "Prompt enhancement draft must be approved, edited, or skipped by the user before sending."
            )
        return draft.final_prompt
