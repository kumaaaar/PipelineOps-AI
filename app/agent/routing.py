"""The 'decisions' of the workflow, written as tiny pure functions.

LangGraph calls these after a step to pick the next step. Keeping them free of
any framework code means we can unit-test every branch in milliseconds.
"""

from typing import Any


def after_parse(state: dict[str, Any]) -> str:
    """Rules found a category -> go on. Rules unsure -> ask the LLM classifier."""
    return "llm_classify" if state.get("failure_category", "unknown") == "unknown" else "run_diagnostic_tools"


def after_llm_classify(state: dict[str, Any]) -> str:
    """Still unknown after the LLM -> do not guess, hand over to a human."""
    return "escalate" if state.get("failure_category", "unknown") == "unknown" else "run_diagnostic_tools"


def after_tools(state: dict[str, Any]) -> str:
    """Partial loads get an extra read-only tool that compares record counts."""
    return "reconcile_counts" if state.get("failure_category") == "partial_data_load" else "retrieve_knowledge"
