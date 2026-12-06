"""What the copilot is allowed to PROPOSE for each failure type.

These are fixed, reviewed sentences, not LLM output. The LLM explains the
incident; it does not decide what action a human is asked to approve.
"""

PROPOSED_ACTIONS = {
    "database_connection": (
        "Check that the target database is reachable, then simulate ONE controlled retry of {job}."
    ),
    "missing_source_file": (
        "Confirm the upstream delivery and file path first, then simulate a retry of {job}."
    ),
    "schema_mismatch": (
        "Do not retry {job} yet. Compare the source schema with the mapping and fix the mapping first."
    ),
    "permission_failure": (
        "Do not retry {job}. Ask the access owner to verify the service account's grants first."
    ),
    "partial_data_load": (
        "Do not blindly retry {job}. Reconcile source and target counts and check for "
        "partially committed or duplicate records first."
    ),
    "duplicate_records": (
        "Do not retry {job}. Identify the duplicate keys and decide on a clean-up before any rerun."
    ),
    "disk_space": (
        "Free or extend storage first. Only then simulate a retry of {job}."
    ),
    "upstream_dependency": (
        "Check whether the upstream job has finished. Simulate a retry of {job} only after it has."
    ),
    "data_quality": (
        "Quarantine the bad records and confirm the fix with the data owner before simulating a rerun of {job}."
    ),
}

ESCALATION_ACTION = "Escalate to the on-call engineer. No automated action is proposed."


def propose_action(category: str, job_name: str) -> str:
    template = PROPOSED_ACTIONS.get(category)
    if template is None:
        return ESCALATION_ACTION
    return template.format(job=job_name) + " The approval button only records a local simulation."
