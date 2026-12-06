import operator
from typing import Annotated, Any

from typing_extensions import TypedDict


class TriageState(TypedDict, total=False):
    """Everything the workflow remembers about one incident."""

    incident_id: str
    raw_log: str
    parsed_fields: dict[str, str]
    job_name: str
    error_code: str
    failure_category: str
    classification_method: str  # error_code | keyword | llm | none
    tool_evidence: dict[str, Any]
    retrieved_documents: list[dict[str, Any]]
    diagnosis: str
    proposed_action: str
    approval_status: str  # APPROVED_SIMULATED | REJECTED | ESCALATED
    approval_note: str
    action_result: dict[str, str]
    # Each node appends its own name. operator.add means "join the lists".
    route: Annotated[list[str], operator.add]
